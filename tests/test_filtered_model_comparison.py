import unittest
from unittest.mock import patch

import numpy as np
import pandas as pd

from car_data.filtered_model_comparison import CONFIGS, compare_folds, price_band_scores, summarize_cv


class FilteredComparisonTests(unittest.TestCase):
    def test_all_models_receive_same_filtered_rows_for_each_fold(self):
        ids = list('abcdefghijkl')
        data = pd.DataFrame({'observation_id': ids, 'price': np.arange(12) * 1e6 + 100e6,
                             'mileage_for_analysis': [10000., np.nan] * 6})
        folds = [(set('fghij'), set('abcde')), (set('abcde'), set('fghij'))]
        calls = []
        def fake(kind, fit, val, device):
            calls.append((kind, set(fit.observation_id), set(val.observation_id)))
            return None, np.full(len(val), 100e6)
        with patch('car_data.filtered_model_comparison.train_predict', side_effect=fake):
            rows = compare_folds(data, folds, {'a'}, 'cpu')
        self.assertEqual(len(rows), 2 * len(CONFIGS))
        for group in (calls[:4], calls[4:]):
            self.assertEqual(len({tuple(sorted(x[1])) for x in group}), 1)
            self.assertEqual(len({tuple(sorted(x[2])) for x in group}), 1)
            self.assertTrue(all('a' not in fit | val for _, fit, val in group))
        result = summarize_cv(rows)
        self.assertEqual(result['ridge']['all']['total_n'], 9)

    def test_price_bands_use_actual_prices_and_report_common_rows(self):
        frame = pd.DataFrame({'price': [100e6, 300e6, 500e6, 800e6],
                              'mileage_for_analysis': [1, np.nan, 1, np.nan]})
        scores = price_band_scores(frame, [100e6, 200e6, 600e6, 900e6])
        self.assertEqual(set(scores), {'under_500m', '500m_to_1b'})
        self.assertEqual(scores['under_500m']['mae_million_vnd'], 50)
        self.assertEqual(scores['500m_to_1b']['n'], 2)


if __name__ == '__main__':
    unittest.main()
