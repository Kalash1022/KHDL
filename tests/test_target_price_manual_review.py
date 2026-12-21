"""Checks for the reviewed candidate set and recorded provenance."""

import csv
import json
import unittest
from collections import Counter
from pathlib import Path

from car_data.data import sha256_file
from car_data.target_price_manual_review import DATASET, REVIEWS


class TargetPriceManualReviewTests(unittest.TestCase):
    def test_all_manual_decisions_have_evidence(self):
        self.assertEqual(len(REVIEWS), 34)
        self.assertEqual(Counter(review[1] for review in REVIEWS.values()),
                         {"tin_cho_thue": 8, "gia_tra_truoc": 3, "gia_mau_thuan": 2,
                          "ban_hoac_thue_chua_ro": 1, "gia_khop_mo_ta": 3,
                          "gia_ban_chua_xac_nhan": 17})
        self.assertTrue(all(price > 0 and evidence and note for price, _, evidence, note in REVIEWS.values()))

    def test_result_matches_candidates_and_recorded_hash(self):
        folder = Path("data") / "analysis" / DATASET / "rq2_extended"
        review = folder / "target_price_34_manual_review.csv"
        summary = folder / "target_price_34_manual_review_summary.json"
        candidates = folder / "suspect_target_titles.csv"
        if not all(path.is_file() for path in (review, summary, candidates)):
            self.skipTest("Manual review artifacts are not installed")
        with review.open(encoding="utf-8-sig", newline="") as handle:
            rows = list(csv.DictReader(handle))
        with candidates.open(encoding="utf-8-sig", newline="") as handle:
            original = list(csv.DictReader(handle))
        meta = json.loads(summary.read_text(encoding="utf-8"))
        self.assertEqual(len(rows), 34)
        self.assertEqual({row["observation_id"] for row in rows}, {row["observation_id"] for row in original})
        self.assertEqual(meta["review_csv_sha256"], sha256_file(review))
        self.assertEqual(meta["candidates_sha256"], sha256_file(candidates))
        self.assertEqual(Counter(row["split"] for row in rows), {"train": 24, "test": 10})


if __name__ == "__main__":
    unittest.main()
