import json
from pathlib import Path
import tempfile
import unittest

import pandas as pd

from car_data.data import sha256_file
from car_data.mileage_rq1_price_sensitivity import require_fixed_brand_set, validate_price_exclusions


class MileageRQ1PriceSensitivityTests(unittest.TestCase):
    def test_price_exclusions_check_hash_ids_and_count(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            exclusions = folder / 'exclusions.csv'
            pd.DataFrame({'observation_id': ['a']}).to_csv(exclusions, index=False)
            manifest = {'artifacts': {'observations.csv': 'snapshot-hash'}}
            policy = {'dataset_id': 'dataset', 'observations_sha256': 'snapshot-hash',
                      'artifacts': {'exclusions.csv': sha256_file(exclusions)}, 'excluded_rows': 1}
            (folder / 'manifest.json').write_text(json.dumps(policy), encoding='utf-8')
            data = pd.DataFrame({'observation_id': ['a', 'b']})
            self.assertEqual(validate_price_exclusions(data, manifest, 'dataset', folder), {'a'})
            # A different but well-formed exclusion list must fail its original hash check.
            pd.DataFrame({'observation_id': ['b']}).to_csv(exclusions, index=False)
            with self.assertRaisesRegex(ValueError, 'do not match'):
                validate_price_exclusions(data, manifest, 'dataset', folder)
            policy['artifacts']['exclusions.csv'] = sha256_file(exclusions)
            policy['excluded_rows'] = 2
            (folder / 'manifest.json').write_text(json.dumps(policy), encoding='utf-8')
            with self.assertRaisesRegex(ValueError, 'observation IDs'):
                validate_price_exclusions(data, manifest, 'dataset', folder)

    def test_brand_threshold_must_not_change(self):
        train = pd.DataFrame({'brand': ['A'] * 301 + ['B'] * 299})
        reduced = train.drop(index=0)
        self.assertEqual(require_fixed_brand_set(train, reduced), {'A'})
        with self.assertRaisesRegex(ValueError, 'Brand threshold changed'):
            require_fixed_brand_set(train, reduced.drop(index=1))


if __name__ == '__main__':
    unittest.main()
