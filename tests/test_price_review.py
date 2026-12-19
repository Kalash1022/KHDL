"""Price corrections require explicit evidence; uncertainty remains auditable."""

import csv
import json
from pathlib import Path
import tempfile
import unittest

from car_crawler.pipelines.csv_writer import RAW_SCHEMA, atomic_csv
from car_crawler.pipelines.normalizer import normalize_item, quantity
from car_crawler.pipelines.price import asking_price_claims, assess_price
from car_crawler.pipelines.validator import validate_item
from car_data.dashboard import load_dataset
from car_data.data import prepare_data, verify_dataset


class PriceReviewTests(unittest.TestCase):
    def raw(self, identifier="1", **changes):
        return {"source": "bonbanh", "listing_id": identifier, "title": "Mazda 626 2000",
                "brand": "Mazda", "model": "626", "year": 2000, "condition": "used",
                "seats": 5, "seller_type": "dealer", "description": "Xe gia đình",
                "url": f"https://example.test/car/{identifier}",
                "crawl_time": "2026-12-10T10:00:00+07:00", **changes}

    def test_existing_unit_parser_keeps_mixed_units_and_expensive_cars(self):
        for text, expected in [("52 Triệu", 52_000_000), ("57 Triệu", 57_000_000),
                               ("1 Tỷ 90 Triệu", 1_090_000_000), ("66 Tỷ", 66_000_000_000),
                               ("52.000.000 đ", 52_000_000)]:
            with self.subTest(text=text):
                item = normalize_item(self.raw(price_raw=text))
                self.assertEqual(item["price"], expected)
                self.assertFalse(item["_price_requires_review"])
        self.assertEqual(quantity("6 vạn", "mileage"), 60_000)

    def test_unverified_mazda_price_is_quarantined_without_guessing(self):
        for price in ("52000 Tỷ", "52.000.000 Triệu"):
            item = normalize_item(self.raw(price_raw=price))
            self.assertTrue(item["_price_requires_review"])
            self.assertIn("price_out_of_range_high", item["_price_flags"])
            self.assertEqual(item["_price_audit"][0]["action"], "review")
            self.assertIn("asking price requires source verification", validate_item(item))

    def test_only_extreme_prices_with_one_explicit_total_can_be_corrected(self):
        item = normalize_item(self.raw(price=5_000_000, description="Xe CX-8. Giá chào bán 1 tỷ 90 triệu."))
        self.assertEqual(item["price"], 1_090_000_000)
        self.assertFalse(item["_price_requires_review"])
        self.assertEqual(item["_price_audit"][0]["reported_price"], 5_000_000)
        self.assertIn("price_corrected_from_description", item["_price_flags"])
        item = normalize_item(self.raw(price_raw="52000 Tỷ", description="Giá bán 52 triệu."))
        self.assertEqual(item["price"], 52_000_000)
        item = normalize_item(self.raw(price=5_000_000, description="Giá 295.000.000 ₫."))
        self.assertEqual(item["price"], 295_000_000)

    def test_regular_conflicts_and_multiple_prices_are_not_silently_overwritten(self):
        item = normalize_item(self.raw(price=500_000_000, description="Giá 520 triệu."))
        self.assertEqual(item["price"], 500_000_000)
        self.assertIn("price_conflict_description", item["_price_flags"])
        item = normalize_item(self.raw(price=5_000_000, description="Giá 295 triệu. Giá 320 triệu."))
        self.assertEqual(item["price"], 5_000_000)
        self.assertTrue(item["_price_requires_review"])

    def test_deposits_installments_ranges_and_accessories_are_not_total_prices(self):
        for text in ("Trả trước giá 52 triệu.", "Giá 7 triệu/1 tháng", "Giá 52 triệu - 60 triệu",
                     "Phụ kiện giá 52 triệu", "Giá -52 triệu", "Giá 52 triệu tiền đồ", "Giá 7 triệu mỗi tháng",
                     "Giá 52 triệu trả trước", "Giá 52 triệu (trả trước)", "Giá 7 triệu cho 1 tháng",
                     "Giá 52 triệu tiền cọc", "Giá 52 triệu phí dịch vụ", "Giá 52 triệu/năm"):
            with self.subTest(text=text):
                self.assertEqual(asking_price_claims(text), [])
                self.assertTrue(normalize_item(self.raw(price=5_000_000, description=text))["_price_requires_review"])

    def test_rental_is_excluded_but_explicit_damaged_sale_is_retained(self):
        item = normalize_item(self.raw(price=7_000_000, description="Cho thuê xe. Giá 7 triệu/1 tháng"))
        self.assertTrue(item["_price_requires_review"])
        self.assertIn("price_non_sale_listing", item["_price_flags"])
        item = normalize_item(self.raw(price=8_000_000, description="Lanos bó máy cần bán xác 8 triệu"))
        self.assertFalse(item["_price_requires_review"])
        self.assertEqual(item["price"], 8_000_000)
        self.assertIn("price_damaged_vehicle", item["_price_flags"])
        item = normalize_item(self.raw(price=8_000_000, description="Xe không bó máy, không tai nạn"))
        self.assertTrue(item["_price_requires_review"])

    def test_fresh_source_observation_wins_and_price_audit_is_hash_verified(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            old = self.raw(price_raw="52000 Tỷ", crawl_time="2026-12-08T10:00:00+07:00")
            new = self.raw(price_raw="52 Triệu")
            corrected = self.raw("2", price=5_000_000, description="Giá 295 triệu.")
            for run, rows in (("old", [old]), ("new", [new, corrected])):
                atomic_csv(root / "raw" / f"bonbanh_{run}.csv", RAW_SCHEMA,
                           ({**row, "raw_json": row} for row in rows))
            dataset = prepare_data(root)
            manifest = verify_dataset(dataset)
            self.assertEqual((manifest["accepted"], manifest["excluded"]), (2, 1))
            with (dataset / "price_audit.csv").open(encoding="utf-8-sig", newline="") as stream:
                audit = list(csv.DictReader(stream))
            self.assertEqual({row["action"] for row in audit}, {"review", "corrected"})
            served = load_dataset(dataset)
            self.assertEqual([row["price"] for row in served["rows"]], [52_000_000, 295_000_000])
            self.assertIn("price_needs_review", served["excluded_rows"][0]["reasons"])
            self.assertNotIn("price_corrected_from_description", served["quality"]["review_flags"])
            (dataset / "price_audit.csv").write_text("tampered", encoding="utf-8")
            for check in (verify_dataset, load_dataset):
                with self.assertRaisesRegex(ValueError, "price_audit"):
                    check(dataset)


if __name__ == "__main__":
    unittest.main()
