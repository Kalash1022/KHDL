"""Regression checks for splitting, train-only baseline and model inference."""

import tempfile
import unittest
from pathlib import Path

try:
    import joblib
    import numpy as np
    import pandas as pd
    from car_data.modeling import FEATURES, MedianBaseline, candidate_groups, make_model, make_split, predict_vehicle
except ImportError:
    joblib = None


@unittest.skipIf(joblib is None, "modeling dependencies are not installed")
class ModelingTests(unittest.TestCase):
    def fixture(self):
        rows = []
        for i in range(60):
            rows.append({"group_id": f"id{i}", "observation_id": f"obs{i}",
                         "source": "bonbanh" if i % 2 else "oto", "brand": "Toyota", "model": f"model{i % 3}",
                         "year": 2018, "fuel": "gasoline", "location": "Hanoi", "mileage_for_analysis": 12345 + i,
                         "car_age": 8, "transmission": "automatic", "body_type": "sedan", "origin": "domestic",
                         "price": 300_000_000 + i * 1_000_000})
        rows[1].update({"model": rows[0]["model"], "mileage_for_analysis": rows[0]["mileage_for_analysis"],
                        "price": 900_000_000})
        return pd.DataFrame(rows)

    def test_candidates_ignore_price_and_never_cross_splits(self):
        data = self.fixture()
        groups, indices = candidate_groups(data)
        self.assertEqual(groups[0], groups[1])
        self.assertIn(0, indices)
        train, test, folds = make_split(data, groups)
        self.assertFalse(set(groups.iloc[train]) & set(groups.iloc[test]))
        self.assertEqual(len(folds), 5)
        for fit, validation in folds:
            self.assertFalse(set(groups.iloc[train].iloc[fit]) & set(groups.iloc[train].iloc[validation]))

    def test_round_mileage_is_not_a_matching_key(self):
        data = self.fixture()
        data.loc[[0, 1], "mileage_for_analysis"] = 50000
        groups, _ = candidate_groups(data)
        self.assertNotEqual(groups[0], groups[1])

    def test_baseline_uses_training_values_only(self):
        data = self.fixture()
        train = data.iloc[:30].copy()
        test = data.iloc[30:].copy()
        baseline = MedianBaseline().fit(train)
        before = baseline.predict(test)
        test["price"] = 999_999_999_999
        np.testing.assert_array_equal(before, baseline.predict(test))

    def test_prediction_validates_inputs(self):
        data = self.fixture()
        model = make_model("ridge").fit(data[FEATURES], np.log(data.price))
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "model.joblib"
            joblib.dump(model, path)
            payload = {k: data.iloc[0][k] for k in FEATURES}
            self.assertGreater(predict_vehicle(path, payload)["price_vnd"], 0)
            payload["car_age"] = -1
            with self.assertRaises(ValueError):
                predict_vehicle(path, payload)
            payload["car_age"] = 5
            payload["mileage_for_analysis"] = 0
            with self.assertRaisesRegex(ValueError, "km"):
                predict_vehicle(path, payload)


if __name__ == "__main__":
    unittest.main()
