"""Artifact provenance and prediction selection regressions."""

import json
import tempfile
import unittest
from pathlib import Path

from car_data.data import sha256_file
from car_data.dashboard import _available_alternative_models


class AlternativeModelTests(unittest.TestCase):
    def test_available_only_when_all_provenance_matches(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder) / "dataset"
            original = root / "modeling"
            alternative = root / "alternative_models"
            original.mkdir(parents=True)
            alternative.mkdir()
            split = original / "split.json"
            split.write_text("split", encoding="utf-8")
            result = original / "results.json"
            report = {"metadata": {"dataset_observations_sha256": "data", "split_sha256": sha256_file(split),
                                   "code_sha256": "code", "train": 5}}
            result.write_text(json.dumps(report), encoding="utf-8")
            model = alternative / "ridge.joblib"
            model.write_bytes(b"model")
            info = {"dataset_id": "dataset", "model_kind": "ridge", "dataset_sha256": "data",
                    "split_sha256": sha256_file(split), "original_results_sha256": sha256_file(result),
                    "original_code_sha256": "code", "train_rows": 5,
                    "model_sha256": sha256_file(model), "training_device": "cpu"}
            (alternative / "ridge.json").write_text(json.dumps(info), encoding="utf-8")
            self.assertEqual(list(_available_alternative_models(result, "dataset", report)), ["ridge"])
            self.assertEqual(_available_alternative_models(result, "other", report), {})
            model.write_bytes(b"tampered")
            self.assertEqual(_available_alternative_models(result, "dataset", report), {})


if __name__ == "__main__":
    unittest.main()
