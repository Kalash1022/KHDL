import csv
import hashlib
import json
import tempfile
import unittest
from pathlib import Path

from car_data.duplicate_scan import canonical_url, description_words, scan


class DuplicateScanTest(unittest.TestCase):
    def test_contact_text_removed_before_matching(self):
        words = description_words("Gọi 0912 345 678 hoặc email test@example.com, xe còn đẹp")
        self.assertNotIn("0912", words)
        self.assertNotIn("test", words)
        self.assertIn("xe", words)
        self.assertEqual(canonical_url("https://www.example.com/car/1/?token=secret"),
                         "https://example.com/car/1")

    def test_readonly_scan_emits_unverified_candidates_without_description(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            dataset_id = "fixture"
            folder = root / "data" / "datasets" / dataset_id
            raw = folder / "inputs" / "raw" / "all_sources.csv"
            raw.parent.mkdir(parents=True)
            desc = ("Chiếc xe gia đình đã bảo dưỡng đầy đủ động cơ hộp số nguyên bản "
                    "nội thất sạch sẽ đèn sáng hoạt động tốt lốp mới không tai nạn liên hệ 0912 345 678")
            with raw.open("w", encoding="utf-8", newline="") as f:
                writer = csv.DictWriter(f, fieldnames=["source", "listing_id", "raw_json"])
                writer.writeheader()
                for source, listing in [("a", "1"), ("b", "2")]:
                    writer.writerow({"source": source, "listing_id": listing,
                                     "raw_json": json.dumps({"description": desc}, ensure_ascii=False)})
            obs = folder / "observations.csv"
            fields = ["source", "listing_id", "source_file", "source_row", "observation_id", "group_id", "brand",
                      "model", "year", "fuel", "location", "mileage_for_analysis", "url"]
            with obs.open("w", encoding="utf-8", newline="") as f:
                writer = csv.DictWriter(f, fieldnames=fields)
                writer.writeheader()
                for i, source in enumerate(["a", "b"]):
                    writer.writerow({"source": source, "listing_id": str(i + 1), "source_file": "raw/all_sources.csv",
                                     "source_row": str(i + 2), "observation_id": f"o{i}", "group_id": f"g{i}",
                                     "brand": "Toyota", "model": "Vios", "year": "2020", "fuel": "gasoline",
                                     "location": f"city{i}", "mileage_for_analysis": "12567",
                                     "url": f"https://example.com/{i}?token=secret"})
            digest = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
            (folder / "manifest.json").write_text(json.dumps({"artifacts": {"observations.csv": digest(obs)},
                "inputs": [{"path": "raw/all_sources.csv", "archived_path": "inputs/raw/all_sources.csv", "sha256": digest(raw)}]}), encoding="utf-8")
            before = digest(obs)
            scan(root, dataset_id)
            path = root / "data" / "analysis" / dataset_id / "modeling" / "duplicate_scan_additional_pairs.csv"
            text = path.read_text(encoding="utf-8-sig")
            rows = list(csv.DictReader(text.splitlines()))
            self.assertEqual(len(rows), 1)
            self.assertEqual(rows[0]["review_status"], "unverified")
            self.assertEqual(rows[0]["priority"], "review_first")
            self.assertEqual(rows[0]["in_original_candidate_group"], "False")
            self.assertNotIn("0912", text)
            self.assertNotIn("secret", text)
            self.assertEqual(before, digest(obs))

            with raw.open("a", encoding="utf-8", newline="") as f:
                writer = csv.DictWriter(f, fieldnames=["source", "listing_id", "raw_json"])
                writer.writerow({"source": "c", "listing_id": "3",
                                 "raw_json": json.dumps({"description": desc}, ensure_ascii=False)})
            excluded = folder / "excluded.csv"
            with excluded.open("w", encoding="utf-8", newline="") as f:
                writer = csv.DictWriter(f, fieldnames=fields)
                writer.writeheader()
                writer.writerow({"source": "c", "listing_id": "3", "source_file": "raw/all_sources.csv",
                                 "source_row": "4", "observation_id": "o2", "group_id": "g2", "brand": "Toyota",
                                 "model": "Vios", "year": "2020", "fuel": "gasoline", "location": "city2",
                                 "mileage_for_analysis": "12567", "url": "https://example.com/2"})
            (folder / "manifest.json").write_text(json.dumps({"artifacts": {"observations.csv": digest(obs),
                "excluded.csv": digest(excluded)}, "inputs": [{"path": "raw/all_sources.csv",
                "archived_path": "inputs/raw/all_sources.csv", "sha256": digest(raw)}]}), encoding="utf-8")
            scan(root, dataset_id, include_excluded=True)
            extra_path = path.with_name("duplicate_scan_excluded_pairs.csv")
            with extra_path.open(encoding="utf-8-sig", newline="") as f:
                extra = list(csv.DictReader(f))
            self.assertEqual(len(extra), 2)
            self.assertTrue(all("excluded" in (r["status_a"], r["status_b"]) for r in extra))
            self.assertEqual(text, path.read_text(encoding="utf-8-sig"))
            self.assertEqual(before, digest(obs))
            with excluded.open("a", encoding="utf-8") as f:
                f.write("\n")
            with self.assertRaisesRegex(ValueError, "excluded.csv does not match"):
                scan(root, dataset_id, include_excluded=True)


if __name__ == "__main__":
    unittest.main()
