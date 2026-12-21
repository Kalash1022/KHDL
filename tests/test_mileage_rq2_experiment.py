import json
from pathlib import Path
import tempfile
import unittest

import numpy as np
import pandas as pd
from sklearn.base import clone

from car_data.data import sha256_file
from car_data.mileage_rq2_experiment import MileageNumeric, NativeNumeric, validate_split


class MileageExperimentTests(unittest.TestCase):
    def test_age_imputer_learns_rate_from_fit_only_and_flags_missing(self):
        train = pd.DataFrame({"car_age": [2., 5., 0.], "mileage_for_analysis": [20000., 100000., np.nan]})
        imputer = clone(MileageNumeric("age")).fit(train)
        future = pd.DataFrame({"car_age": [4., 0., 3.], "mileage_for_analysis": [np.nan, np.nan, 7.]})
        got = imputer.transform(future)
        np.testing.assert_allclose(np.expm1(got[:, 1]), [60000., 7500., 7.])
        np.testing.assert_array_equal(got[:, 2], [1, 1, 0])
        self.assertEqual(imputer.rate_, 15000.)

    def test_median_log_and_age_fallback_when_no_usable_age_rate(self):
        train = [[0., 12.], [0., 28.]]
        sample = [[3., np.nan]]
        for strategy in ("median", "age"):
            imputer = MileageNumeric(strategy).fit(train)
            self.assertAlmostEqual(np.expm1(imputer.transform(sample)[0, 1]), 20.)
        with self.assertRaises(ValueError):
            MileageNumeric("age").fit([[1., -1.]])

    def test_native_preserves_missing_value_and_explicit_flag(self):
        rows = [[2., np.nan], [3., 45000.]]
        result = NativeNumeric(indicator=True).fit(rows).transform(rows)
        self.assertTrue(np.isnan(result[0, 1]))
        np.testing.assert_array_equal(result[:, 2], [1., 0.])

    def test_validate_split_checks_group_isolation_and_hashes(self):
        with tempfile.TemporaryDirectory() as tmp_dir:
            tmp_path = Path(tmp_dir)
            ids = [str(x) for x in range(7)]
            data = pd.DataFrame({"observation_id": ids})
            split = {"train": ids[:5], "test": ids[5:], "fold_validation": [[x] for x in ids[:5]]}
            (tmp_path / "split.json").write_text(json.dumps(split), encoding="utf8")
            pd.DataFrame({"observation_id": ids, "reviewed_group": ids}).to_csv(tmp_path / "group_membership.csv", index=False)
            metadata = {"dataset_observations_sha256": "a", "new_split_sha256": sha256_file(tmp_path / "split.json"),
                        "membership_sha256": sha256_file(tmp_path / "group_membership.csv")}
            (tmp_path / "results.json").write_text(json.dumps({"metadata": metadata}), encoding="utf8")
            manifest = {"artifacts": {"observations.csv": "a"}}
            train, test, folds, _ = validate_split(data, manifest, tmp_path)
            self.assertEqual((len(train), len(test), len(folds)), (5, 2, 5))
            pd.DataFrame({"observation_id": ids, "reviewed_group": ids[:5] + [ids[0], ids[6]]}).to_csv(
                tmp_path / "group_membership.csv", index=False)
            metadata["membership_sha256"] = sha256_file(tmp_path / "group_membership.csv")
            (tmp_path / "results.json").write_text(json.dumps({"metadata": metadata}), encoding="utf8")
            with self.assertRaisesRegex(ValueError, "Groups cross train/test"):
                validate_split(data, manifest, tmp_path)
            (tmp_path / "split.json").write_text("{}", encoding="utf8")
            with self.assertRaisesRegex(ValueError, "hash mismatch"):
                validate_split(data, manifest, tmp_path)


if __name__ == "__main__":
    unittest.main()
