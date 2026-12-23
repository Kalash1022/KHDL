import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import numpy as np
import pandas as pd

from car_data.data import sha256_file
from car_data.filtered_research import paired_rq2, price_view, summary_eda


class ConstantModel:
    def fit(self, x, y):
        return self

    def predict(self, x):
        return np.repeat(np.log(100e6), len(x))


class FilteredResearchTests(unittest.TestCase):
    def test_price_view_verifies_exclusion_and_retained_csv(self):
        data = pd.DataFrame([{'observation_id': 'a', 'price': 57e6, 'source': 'oto', 'listing_id': '1', 'url': 'https://example.test/1'},
                             {'observation_id': 'b', 'price': 100e6, 'source': 'oto', 'listing_id': '2', 'url': 'https://example.test/2'}])
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            pd.DataFrame([{'observation_id': 'a', 'price_vnd': '57000000', 'source': 'oto', 'listing_id': '1',
                           'url': 'https://example.test/1', 'decision': 'proposed_exclude'}]).to_csv(root / 'exclusions.csv', index=False)
            data.iloc[[1]].to_csv(root / 'observations.csv', index=False)
            policy = {'dataset_id': 'fixture', 'observations_sha256': 'hash', 'excluded_rows': 1, 'retained_rows': 1,
                      'artifacts': {name: sha256_file(root / name) for name in ('observations.csv', 'exclusions.csv')}}
            (root / 'manifest.json').write_text(json.dumps(policy), encoding='utf8')
            manifest = {'artifacts': {'observations.csv': 'hash'}}
            view, ids, _, _ = price_view(data, manifest, 'fixture', root)
            self.assertEqual(ids, {'a'})
            self.assertEqual(view.observation_id.tolist(), ['b'])
            (root / 'observations.csv').write_text('observation_id,price\nb,999\n', encoding='utf8')
            with self.assertRaisesRegex(ValueError, 'hash mismatch'):
                price_view(data, manifest, 'fixture', root)

    def test_eda_does_not_replace_observed_mileage_with_estimates(self):
        data = pd.DataFrame({'mileage_for_analysis': [20000., np.nan], 'mileage_estimated': [np.nan, 60000.],
                             'price': [100e6, 200e6], 'car_age': [2, 4], 'source': ['A', 'B'],
                             'brand': ['A', 'B'], 'fuel': ['x', 'y'], 'transmission': ['x', 'y'],
                             'body_type': ['x', 'y'], 'mileage_status': ['observed', 'zero_unverified']})
        result = summary_eda(data)
        self.assertEqual((result['rows'], result['mileage_observed'], result['mileage_unavailable'], result['mileage_estimated_separately']), (2, 1, 1, 1))
        self.assertEqual(result['median_observed_mileage_km'], 20000)

    def test_paired_models_share_filtered_train_validation_and_test(self):
        ids = list('abcdefghij')
        data = pd.DataFrame({'observation_id': ids, 'price': np.arange(10) * 1e6 + 100e6,
                             'mileage_for_analysis': [10000., np.nan] * 5,
                             'car_age': [2.] * 10, 'brand': ['A'] * 10, 'model': ['B'] * 10,
                             'fuel': ['gasoline'] * 10, 'transmission': ['auto'] * 10,
                             'body_type': ['sedan'] * 10, 'origin': ['domestic'] * 10})
        folds = [(set('efgh'), set('abcd')), (set('abcd'), set('efgh'))]
        seen = []
        def median(frame):
            seen.append(set(frame.observation_id))
            return ConstantModel()
        with patch('car_data.filtered_research.fit_median_model', side_effect=median), \
             patch('car_data.filtered_research.experiment_model', return_value=ConstantModel()):
            result, pred = paired_rq2(data, set('abcdefgh'), set('ij'), folds, {'a'})
        self.assertEqual(seen, [set('efgh'), set('bcd'), set('bcdefgh')])
        self.assertEqual(pred.observation_id.tolist(), ['i', 'j'])
        self.assertEqual([x['validation_rows'] for x in result['folds']], [3, 4])
        for fold in result['folds']:
            self.assertEqual(fold['median_mileage']['all']['n'], fold['no_mileage']['all']['n'])


if __name__ == '__main__':
    unittest.main()
