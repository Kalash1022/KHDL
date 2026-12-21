"""Dashboard must not attach results from an unrelated dataset or split."""

import json
import tempfile
import unittest
from pathlib import Path

from car_data.dashboard import _supplemental_model_reports
from car_data.data import sha256_file


class SupplementalReportsTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name) / "used-cars-v1-example"
        self.model = self.root / "modeling"
        self.model.mkdir(parents=True)
        self.result_path = self.model / "results.json"
        self.split = self.model / "split.json"
        self.review = self.model / "cross_split_72_manual_review.csv"
        self.split.write_text("original split", encoding="utf-8")
        self.review.write_text("review", encoding="utf-8")
        self.report = {"metadata": {"split_sha256": sha256_file(self.split),
                                    "dataset_observations_sha256": "dataset-hash"},
                       "rq2": {"selected_model": "ridge", "test_selected": {"n": 1}}}
        self.result_path.write_text(json.dumps(self.report), encoding="utf-8")

    def write(self, path, value):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(value), encoding="utf-8")

    def read(self):
        return _supplemental_model_reports(self.result_path, self.root.name, self.report)

    def make_reports(self):
        split_hash = sha256_file(self.split)
        self.write(self.root / "rq1_extended" / "rq1_extended.json",
                   {"dataset_id": self.root.name, "dataset_sha256": "dataset-hash",
                    "original_split_sha256": split_hash, "original_results_sha256": sha256_file(self.result_path)})
        self.write(self.model / "cross_split_72_manual_review_summary.json",
                   {"dataset_id": self.root.name, "split_sha256": split_hash,
                    "review_csv_sha256": sha256_file(self.review)})
        run = self.root / "duplicate_group_sensitivity" / "20261220T151559_563401Z"
        run.mkdir(parents=True)
        (run / "split.json").write_text("new split", encoding="utf-8")
        self.write(run / "results.json", {
            "metadata": {"dataset_id": self.root.name, "dataset_observations_sha256": "dataset-hash",
                         "old_split_sha256": split_hash, "review_sha256": sha256_file(self.review),
                         "new_split_sha256": sha256_file(run / "split.json")},
            "old_results": {"selected_model": "ridge", "test": {"n": 1}},
            "fixed_test_sensitivity": {}, "new_split_rq2": {}})
        return run

    def test_missing_reports_do_not_break_original(self):
        self.assertEqual(set(self.read()["supplemental_status"].values()), {"missing"})

    def test_matching_reports_and_incomplete_newer_run(self):
        self.make_reports()
        (self.root / "duplicate_group_sensitivity" / "20261221T151559_563401Z").mkdir()
        data = self.read()
        self.assertEqual(data["supplemental_status"]["rq2"], "missing")
        self.assertEqual({data["supplemental_status"][key] for key in ("rq1", "duplicate_review", "sensitivity")}, {"available"})
        self.assertEqual(data["sensitivity"]["run_id"], "20261220T151559_563401Z")

    def test_changed_split_suppresses_all_reports(self):
        self.make_reports()
        self.split.write_text("changed", encoding="utf-8")
        data = self.read()
        self.assertEqual({data["supplemental_status"][key] for key in ("rq1", "duplicate_review", "sensitivity")}, {"stale"})
        self.assertNotIn("sensitivity", data)

    def test_corrupt_report_is_isolated(self):
        self.make_reports()
        (self.root / "rq1_extended" / "rq1_extended.json").write_text("{", encoding="utf-8")
        data = self.read()
        self.assertEqual(data["supplemental_status"]["rq1"], "invalid")
        self.assertEqual(data["supplemental_status"]["sensitivity"], "available")

    def test_wrong_old_metrics_suppress_sensitivity(self):
        run = self.make_reports()
        path = run / "results.json"
        data = json.loads(path.read_text(encoding="utf-8"))
        data["old_results"]["test"]["n"] = 2
        self.write(path, data)
        self.assertEqual(self.read()["supplemental_status"]["sensitivity"], "stale")

    def test_rq2_checks_predictions_and_model_hash(self):
        model = self.model / "model.joblib"
        predictions = self.model / "test_predictions.csv"
        model.write_text("model", encoding="utf-8")
        predictions.write_text("predictions", encoding="utf-8")
        self.report["metadata"]["model_sha256"] = sha256_file(model)
        self.result_path.write_text(json.dumps(self.report), encoding="utf-8")
        self.write(self.root / "rq2_extended" / "rq2_extended.json",
                   {"dataset_id": self.root.name, "dataset_sha256": "dataset-hash",
                    "split_sha256": sha256_file(self.split), "results_sha256": sha256_file(self.result_path),
                    "model_sha256": sha256_file(model), "predictions_sha256": sha256_file(predictions)})
        self.assertEqual(self.read()["supplemental_status"]["rq2"], "available")
        predictions.write_text("tampered", encoding="utf-8")
        self.assertEqual(self.read()["supplemental_status"]["rq2"], "stale")


if __name__ == "__main__":
    unittest.main()
