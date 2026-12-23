import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import numpy as np
import pandas as pd

from car_data.data import sha256_file
from car_data.dashboard import _filtered_hgb_nan_report, _predict_group_baseline
from car_data.filtered_hgb_nan import fit_native
from car_data.modeling import FEATURES


class NativeHgbTests(unittest.TestCase):
    def test_training_pipeline_passes_missing_mileage_to_hgb(self):
        data = pd.DataFrame({
            'car_age': np.arange(60) % 10,
            'mileage_for_analysis': [np.nan if i % 3 == 0 else 10000. + i * 300 for i in range(60)],
            'brand': ['Toyota'] * 60, 'model': ['Vios'] * 60, 'fuel': ['gasoline'] * 60,
            'transmission': ['automatic'] * 60, 'body_type': ['sedan'] * 60, 'origin': ['domestic'] * 60,
            'price': [500e6 - i * 1e6 for i in range(60)]})
        model = fit_native(data)
        values = model.named_steps['prepare'].transform(data[FEATURES].iloc[:2])
        self.assertTrue(np.isnan(values[0, 1]))
        self.assertFalse(np.isnan(values[1, 1]))
        self.assertTrue(np.isfinite(model.predict(data[FEATURES].iloc[:2])).all())

    def test_baseline_requires_explicit_year_and_uses_group_median(self):
        from car_data.modeling import MedianBaseline
        frame = pd.DataFrame({'brand':['Toyota']*10,'model':['Vios']*10,'year':[2020]*10,'price':[500e6]*10})
        baseline = MedianBaseline().fit(frame)
        with patch('joblib.load', return_value=baseline):
            self.assertEqual(_predict_group_baseline('model', {'brand':'Toyota','model':'Vios','year':'2020'})['price_vnd'], 500e6)
            for year in ('', '20', '2101', 'nan'):
                with self.assertRaises(ValueError):
                    _predict_group_baseline('model', {'brand':'Toyota','model':'Vios','year':year})

    def test_report_rejects_different_folds_and_changed_model(self):
        with tempfile.TemporaryDirectory() as directory:
            run = Path(directory) / '20261223T042812_051826Z'
            run.mkdir()
            (run / 'model.joblib').write_bytes(b'model')
            (run / 'test_predictions.csv').write_text('predictions', encoding='utf8')
            reference = dict(dataset_sha256='dataset', derived_view_sha256='view', exclusions_sha256='exclusions',
                             split_sha256='split', membership_sha256='membership', rows=10, train_rows=5, test_rows=5)
            folds = [dict(fold=i, fit_ids_sha256=f'fit{i}', validation_ids_sha256=f'val{i}',
                          scores={'all': {'mae_million_vnd': 1., 'rmse_million_vnd': 2.,
                                          'mape_pct': 3., 'mdape_pct': 4.}}) for i in range(1, 6)]
            comparison = {'fold_ids': [dict(item) for item in folds]}
            result = {**{k: reference[k] for k in ('dataset_sha256','derived_view_sha256','exclusions_sha256',
                                                   'split_sha256','membership_sha256')},
                      'dataset_id':'fixture', 'strategy':'hgb_native_nan', 'scope_rows':10, 'train_rows':5, 'test_rows':5,
                      'model_sha256':sha256_file(run/'model.joblib'),
                      'predictions_sha256':sha256_file(run/'test_predictions.csv'), 'cv_folds':folds,
                      'cv': {'mae_million_vnd':1., 'rmse_million_vnd':2., 'mape_pct':3., 'mdape_pct':4., 'total_n':5},
                      'exploratory_test': {'all': {'mae_million_vnd':1., 'rmse_million_vnd':2.,
                                                   'mape_pct':3., 'mdape_pct':4., 'n':5}}}
            result_path = run / 'results.json'
            result_path.write_text(json.dumps(result), encoding='utf8')
            self.assertEqual(_filtered_hgb_nan_report('.', 'fixture', reference, comparison, directory)['run_id'], run.name)
            result['cv_folds'][0]['fit_ids_sha256'] = 'wrong'
            result_path.write_text(json.dumps(result), encoding='utf8')
            self.assertIsNone(_filtered_hgb_nan_report('.', 'fixture', reference, comparison, directory))
            result['cv_folds'][0]['fit_ids_sha256'] = 'fit1'
            result_path.write_text(json.dumps(result), encoding='utf8')
            (run / 'model.joblib').write_bytes(b'tampered')
            self.assertIsNone(_filtered_hgb_nan_report('.', 'fixture', reference, comparison, directory))


if __name__ == '__main__':
    unittest.main()
