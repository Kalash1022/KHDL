import json
import tempfile
import unittest
from pathlib import Path

import numpy as np
import pandas as pd

from car_data.data import sha256_file
from car_data.mileage_rq1_sensitivity import describe_mileage, fit_models, validate_split


class MileageRQ1SensitivityTests(unittest.TestCase):
    def test_descriptives_distinguish_analysis_ineligibility_from_missing_status(self):
        frame = pd.DataFrame({
            'observation_id': ['1', '2', '3'], 'source': ['oto', 'oto', 'bonbanh'],
            'mileage_for_analysis': [1000, np.nan, np.nan],
            'mileage_status': ['observed', 'zero_unverified', 'conflict'],
            'car_age': [2, 1, 8], 'price': [200, 300, 100],
        })
        before = frame.copy(deep=True)
        groups, _, statuses, young = describe_mileage(frame)
        counts = groups.set_index('analysis_mileage_group').n.to_dict()
        assert counts == {'eligible': 1, 'not_eligible': 2}
        assert set(statuses.mileage_status) == {'observed', 'zero_unverified', 'conflict'}
        assert young.set_index('source').loc['oto', 'n'] == 1
        pd.testing.assert_frame_equal(frame, before)


    def test_ols_samples_are_controlled_and_missing_mileage_is_not_an_observation(self):
        rng = np.random.default_rng(5)
        n = 320
        age = rng.integers(1, 20, n)
        mileage = age * 12000 + rng.integers(1000, 5000, n)
        prices = np.exp(21 - age * .08 + rng.normal(0, .08, n))
        frame = pd.DataFrame({
            'observation_id': [str(i) for i in range(n)], 'source': 'oto', 'brand': 'A',
            'fuel': 'petrol', 'transmission': 'automatic', 'body_type': 'sedan', 'origin': 'imported',
            'car_age': age, 'mileage_for_analysis': mileage.astype(float), 'price': prices,
        })
        frame.loc[:39, 'mileage_for_analysis'] = np.nan
        before = frame.copy(deep=True)
        models, _, full_n, complete_n = fit_models(frame)
        result = models.set_index('model')
        assert (full_n, complete_n) == (320, 280)
        assert result.loc['complete_with_mileage', 'n'] == result.loc['complete_without_mileage', 'n'] == 280
        assert result.loc['full_without_mileage', 'n'] == result.loc['full_mileage_missing_indicator', 'n'] == 320
        assert result.loc['complete_with_mileage', 'beta_age'] < 0
        assert np.isfinite(result.ci_beta_lower).all()
        pd.testing.assert_frame_equal(frame, before)


    def test_split_validation_rejects_tampering(self):
        with tempfile.TemporaryDirectory() as tmp:
            self.check_split_validation(Path(tmp))

    def check_split_validation(self, tmp_path):
        split = {'dataset_id': 'sample', 'train': ['a'], 'test': ['b']}
        split_file = tmp_path / 'split.json'
        split_file.write_text(json.dumps(split), encoding='utf-8')
        manifest = {'artifacts': {'observations.csv': 'observation-fingerprint'}}
        result = {'metadata': {'dataset_id': 'sample', 'dataset_observations_sha256': 'observation-fingerprint',
                               'new_split_sha256': sha256_file(split_file)}}
        (tmp_path / 'results.json').write_text(json.dumps(result), encoding='utf-8')
        frame = pd.DataFrame({'observation_id': ['a', 'b']})
        train, _ = validate_split(frame, manifest, 'sample', tmp_path)
        assert train.observation_id.tolist() == ['a']
        split_file.write_text(json.dumps({'dataset_id': 'sample', 'train': ['b'], 'test': ['a']}), encoding='utf-8')
        with self.assertRaisesRegex(ValueError, 'SHA-256'):
            validate_split(frame, manifest, 'sample', tmp_path)


if __name__ == '__main__':
    unittest.main()
