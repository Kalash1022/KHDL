import json
from pathlib import Path
import tempfile
import unittest

import numpy as np
import pandas as pd

from car_data.data import sha256_file
from car_data.mileage_median_model import fit_median_model, reviewed_exclusions


class MedianModelTests(unittest.TestCase):
    def test_median_is_learned_from_train_and_missing_is_flagged(self):
        train = pd.DataFrame({'car_age': [3., 5., 7., 9.],
                              'mileage_for_analysis': [20000., 60000., np.nan, 100000.],
                              'brand': ['A'] * 4, 'model': ['B'] * 4,
                              'fuel': ['petrol'] * 4, 'transmission': ['auto'] * 4,
                              'body_type': ['sedan'] * 4, 'origin': ['local'] * 4,
                              'price': [200e6, 300e6, 350e6, 400e6]})
        model = fit_median_model(train)
        imp = model.named_steps['prepare'].named_transformers_['numbers'].named_steps['impute']
        self.assertEqual(imp.statistics_[1], 60000.)
        transformed = imp.transform([[4., np.nan], [4., 1000000.]])
        np.testing.assert_array_equal(transformed[:, 1], [60000., 1000000.])
        np.testing.assert_array_equal(transformed[:, -1], [1., 0.])
        self.assertEqual(imp.statistics_[1], 60000.)
        with self.assertRaisesRegex(ValueError, 'no usable mileage'):
            fit_median_model(train.assign(mileage_for_analysis=np.nan))

    def test_reviewed_exclusions_require_valid_hash_and_exact_identity(self):
        data = pd.DataFrame([{'observation_id': 'abc', 'source': 'oto', 'listing_id': '12',
                              'url': 'https://example.test/12', 'price': 57e6}])
        row = {'observation_id': 'abc', 'source': 'oto', 'listing_id': '12',
               'url': 'https://example.test/12', 'price_vnd': '57000000',
               'decision': 'proposed_exclude'}
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            path = root / 'exclusions.csv'
            pd.DataFrame([row]).to_csv(path, index=False)
            manifest = {'artifacts': {'observations.csv': 'sourcehash'}}
            policy = {'dataset_id': 'example', 'observations_sha256': 'sourcehash',
                      'artifacts': {'exclusions.csv': sha256_file(path)}, 'excluded_rows': 1}
            (root / 'manifest.json').write_text(json.dumps(policy), encoding='utf8')
            self.assertEqual(reviewed_exclusions(data, manifest, 'example', root)[0], {'abc'})
            row['price_vnd'] = '58000000'
            pd.DataFrame([row]).to_csv(path, index=False)
            with self.assertRaisesRegex(ValueError, 'hash mismatch'):
                reviewed_exclusions(data, manifest, 'example', root)
            policy['artifacts']['exclusions.csv'] = sha256_file(path)
            (root / 'manifest.json').write_text(json.dumps(policy), encoding='utf8')
            with self.assertRaisesRegex(ValueError, 'identity, price or decision'):
                reviewed_exclusions(data, manifest, 'example', root)


if __name__ == '__main__':
    unittest.main()
