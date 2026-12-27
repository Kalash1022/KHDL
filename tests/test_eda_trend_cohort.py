import base64
import csv
import hashlib
import json
from pathlib import Path
import tempfile
import unittest

from car_data import eda_trend_cohort as trend


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write_json(path, value):
    path.write_text(json.dumps(value), encoding="utf-8")


def write_ids(path, ids):
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=["observation_id"])
        writer.writeheader()
        writer.writerows({"observation_id": item} for item in ids)


class TrendCohortTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.dataset = self.root / "datasets" / trend.DATASET_ID
        self.analysis = self.root / "analysis" / trend.DATASET_ID
        self.split = self.analysis / "duplicate_group_sensitivity" / trend.SPLIT_ID
        self.policy = self.analysis / "price_policy_versions" / trend.POLICY_ID
        for directory in (self.dataset, self.split, self.policy):
            directory.mkdir(parents=True)
        self.output = self.root / "out" / "cohort.json"
        source = self.dataset / "observations.csv"
        view = self.policy / "observations.csv"
        excluded = self.policy / "exclusions.csv"
        write_ids(source, ["a", "b", "c", "d"])
        write_ids(view, ["a", "c", "d"])
        write_ids(excluded, ["b"])
        write_json(self.dataset / "manifest.json", {"dataset_id": trend.DATASET_ID,
                   "accepted": 4, "artifacts": {"observations.csv": digest(source)}})
        write_json(self.policy / "manifest.json", {"dataset_id": trend.DATASET_ID,
                   "retained_rows": 3, "excluded_rows": 1, "observations_sha256": digest(source),
                   "artifacts": {"observations.csv": digest(view), "exclusions.csv": digest(excluded)}})
        write_json(self.split / "split.json", {"dataset_id": trend.DATASET_ID,
                   "train": ["a", "b", "c"], "test": ["d"]})
        write_json(self.split / "results.json", {"metadata": {"dataset_id": trend.DATASET_ID,
                   "dataset_observations_sha256": digest(source),
                   "new_split_sha256": digest(self.split / "split.json")}})

    def test_uses_saved_train_and_reviewed_view(self):
        result = trend.build_cohort(self.root, self.output)
        self.assertEqual(result["train_rows"], 2)
        self.assertEqual(base64.b64decode(result["membership_bits_base64"]), bytes([0b101]))
        self.assertEqual(result["membership_sha256"], hashlib.sha256(bytes([0b101])).hexdigest())
        self.assertEqual(result["row_order_sha256"], hashlib.sha256(b"a\nb\nc\nd").hexdigest())
        self.assertEqual(json.loads(self.output.read_text(encoding="utf-8")), result)

    def test_hash_mismatch_does_not_replace_existing_output(self):
        self.output.parent.mkdir()
        self.output.write_text("keep", encoding="utf-8")
        write_ids(self.policy / "observations.csv", ["a", "b", "c"])
        with self.assertRaisesRegex(ValueError, "hashes"):
            trend.build_cohort(self.root, self.output)
        self.assertEqual(self.output.read_text(encoding="utf-8"), "keep")

    def test_split_overlap_is_rejected_even_when_hash_matches(self):
        split = self.split / "split.json"
        write_json(split, {"dataset_id": trend.DATASET_ID, "train": ["a", "b", "c"], "test": ["c", "d"]})
        source = self.dataset / "observations.csv"
        write_json(self.split / "results.json", {"metadata": {"dataset_id": trend.DATASET_ID,
                   "dataset_observations_sha256": digest(source), "new_split_sha256": digest(split)}})
        with self.assertRaisesRegex(ValueError, "partitions"):
            trend.build_cohort(self.root, self.output)
        self.assertFalse(self.output.exists())


if __name__ == "__main__":
    unittest.main()
