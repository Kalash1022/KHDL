import csv
import json
import tempfile
import unittest
from pathlib import Path

from car_data.data import sha256_file
from car_data.price_policy import apply_price_policy, assess_observation, preview_price_policy


def save_csv(path, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)


def save_json(path, value):
    path.write_text(json.dumps(value), encoding="utf-8")


class PricePolicyTests(unittest.TestCase):
    def test_keywords_cannot_exclude_or_replace_price(self):
        row = {"observation_id": "1", "source": "a", "listing_id": "1", "price": "500000000"}
        candidate = {"down_payment": "True", "evidence_keyword": "tra truoc 100tr"}
        result = assess_observation(row, candidate)
        self.assertEqual(result["decision"], "needs_review")
        self.assertEqual(result["price_vnd"], "500000000")
        self.assertEqual(assess_observation(row)["decision"], "retain_unverified")
        self.assertEqual(assess_observation({**row, "price": "0"})["decision"], "proposed_exclude")

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.dataset_id = "example-v1"
        self.dataset = self.root / "datasets" / self.dataset_id
        self.scan = self.root / "analysis" / self.dataset_id / "price_review_scan"
        rows = [{"observation_id": str(i), "source": "chotot", "listing_id": str(i),
                 "url": f"https://example.org/{i}", "price": p, "crawl_time": "2026-01-01T00:00:00Z"}
                for i, p in enumerate(("15000000", "500000000", "300000000", ""), 1)]
        save_csv(self.dataset / "observations.csv", rows)
        common = lambda row: {"observation_id": row["observation_id"], "source": row["source"],
                              "listing_id": row["listing_id"], "url": row["url"], "price_vnd": row["price"]}
        candidates = [{**common(row), "down_payment": "True", "evidence_keyword": "tra truoc"} for row in rows[:2]]
        save_csv(self.scan / "candidates.csv", candidates)
        reviewed = [{**common(rows[0]), "category": "gia_tra_truoc", "evidence": "trả trước 15tr", "origin": "manual"}]
        save_csv(self.scan / "reviewed_proposed_exclusion_subset.csv", reviewed)
        obs_hash = sha256_file(self.dataset / "observations.csv")
        save_json(self.dataset / "manifest.json", {"dataset_id": self.dataset_id, "accepted": 4,
                                                    "artifacts": {"observations.csv": obs_hash}})
        save_json(self.scan / "summary.json", {"dataset_id": self.dataset_id, "observations_sha256": obs_hash,
                                                "candidates_sha256": sha256_file(self.scan / "candidates.csv"),
                                                "counts": {"any_candidate": 2}})
        save_json(self.scan / "manual_review_summary.json", {"reviewed_unique_subset": 1,
                    "subset_sha256": sha256_file(self.scan / "reviewed_proposed_exclusion_subset.csv")})

    def test_preview_and_immutable_application(self):
        preview = preview_price_policy(self.root, self.dataset_id)
        self.assertEqual(preview["decisions"], {"needs_review": 1, "proposed_exclude": 2, "retain_unverified": 1})
        result = apply_price_policy(self.root, self.dataset_id)
        self.assertEqual((result["input_rows"], result["retained_rows"], result["excluded_rows"]), (4, 2, 2))
        path = Path(result["output_dir"])
        with (path / "observations.csv").open(encoding="utf-8-sig", newline="") as handle:
            self.assertEqual([row["observation_id"] for row in csv.DictReader(handle)], ["2", "3"])
        with (path / "exclusions.csv").open(encoding="utf-8-sig", newline="") as handle:
            excluded = list(csv.DictReader(handle))
        self.assertEqual([row["observation_id"] for row in excluded], ["1", "4"])
        self.assertEqual(excluded[0]["evidence"], "trả trước 15tr")
        with self.assertRaisesRegex(ValueError, "already exists"):
            apply_price_policy(self.root, self.dataset_id)
        self.assertEqual(sha256_file(self.dataset / "observations.csv"), result["observations_sha256"])

    def test_modified_evidence_or_identity_is_rejected(self):
        path = self.scan / "reviewed_proposed_exclusion_subset.csv"
        with path.open("a", encoding="utf-8") as handle:
            handle.write("tamper")
        with self.assertRaisesRegex(ValueError, "hash mismatch"):
            preview_price_policy(self.root, self.dataset_id)
        rows = [{"observation_id": "1", "source": "chotot", "listing_id": "1", "url": "wrong",
                 "price_vnd": "15000000", "category": "gia_tra_truoc", "evidence": "proof", "origin": "manual"}]
        save_csv(path, rows)
        meta_path = self.scan / "manual_review_summary.json"
        meta = json.loads(meta_path.read_text(encoding="utf-8"))
        meta["subset_sha256"] = sha256_file(path)
        save_json(meta_path, meta)
        with self.assertRaisesRegex(ValueError, "identity mismatch"):
            preview_price_policy(self.root, self.dataset_id)


if __name__ == "__main__":
    unittest.main()
