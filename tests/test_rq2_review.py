"""Checks for group boundaries and conservative title screening."""

import unittest

import pandas as pd
from car_data.rq2_review import build_diagnostics


class Rq2ReviewTests(unittest.TestCase):
    def test_errors_groups_and_title_screen(self):
        frame = pd.DataFrame([
            {"price": 100e6, "predicted_vnd": 110e6, "baseline_vnd": 120e6, "car_age": 5,
             "mileage_for_analysis": None, "source": "a", "brand": "X", "title": "Cho thuê xe"},
            {"price": 500e6, "predicted_vnd": 400e6, "baseline_vnd": 500e6, "car_age": 6,
             "mileage_for_analysis": 10000, "source": "a", "brand": "X", "title": "Bán xe"},
            {"price": 1e9, "predicted_vnd": 1e9, "baseline_vnd": 900e6, "car_age": 16,
             "mileage_for_analysis": 1, "source": "b", "brand": "Y", "title": "Trả trước 100 triệu"},
        ])
        result, rows = build_diagnostics(frame, minimum=1)
        self.assertEqual(result["target_title_screen"]["test_flagged"], 2)
        self.assertEqual(int(rows.suspect_target_title.sum()), 2)
        self.assertAlmostEqual(result["within_10_pct"], 200 / 3)
        prices = {v["group"]: v["n"] for v in result["groups"]["price_band"]}
        self.assertEqual(prices["Dưới 500 triệu"], 1)
        self.assertEqual(prices["500 triệu–dưới 1 tỷ"], 1)
        self.assertEqual(prices["1 tỷ–dưới 2 tỷ"], 1)
        ages = {v["group"]: v["n"] for v in result["groups"]["age_band"]}
        self.assertEqual((ages["0–5"], ages["6–10"], ages["16+"]), (1, 1, 1))

    def test_small_groups_are_not_displayed(self):
        frame = pd.DataFrame([
            {"price": 100e6, "predicted_vnd": 110e6, "baseline_vnd": 120e6, "car_age": 5,
             "mileage_for_analysis": None, "source": "a", "brand": "X", "title": "Bán xe"},
            {"price": 200e6, "predicted_vnd": 190e6, "baseline_vnd": 180e6, "car_age": 5,
             "mileage_for_analysis": None, "source": "b", "brand": "X", "title": "Bán xe"},
        ])
        result, _ = build_diagnostics(frame, minimum=2)
        self.assertEqual(result["groups"]["source"], [])
        self.assertEqual(result["groups"]["brand"][0]["n"], 2)
        self.assertIsNone(result["target_title_screen"]["flagged"])


if __name__ == "__main__":
    unittest.main()
