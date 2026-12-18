"""Offline regressions for decoded Chotot seat counts and archived raw input."""

import csv
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from car_crawler.core.response import Response
from car_crawler.parsers.chotot_parser import ChoTotParser
from car_crawler.pipelines.normalizer import normalize_item
from car_crawler.pipelines.vehicle import vehicle_fields
from car_data.data import prepare_data, verify_dataset


class ChototSeatsTests(unittest.TestCase):
    def setUp(self):
        self.response = Response(
            "https://xe.chotot.com/mua-ban-oto/123456.htm", 200, {}, b"",
            fetched_at="2026-11-29T14:00:00+07:00",
        )

    def test_parser_uses_decoded_parameter_instead_of_ad_category_code(self):
        ad = {
            "list_id": 123456,
            "carseats": 3,
            "params": [{"id": "carseats", "value": "7 chỗ"}],
        }
        item = ChoTotParser().item(ad, self.response)
        self.assertEqual(item["seats"], "7 chỗ")
        self.assertEqual(normalize_item(item)["seats"], 7)

        # Detail parameters have priority over the listing's decoded parameters.
        item = ChoTotParser().item(
            ad, self.response, [{"id": "carseats", "value": "5 chỗ"}],
        )
        self.assertEqual(item["seats"], "5 chỗ")
        self.assertEqual(item["attributes_raw"]["carseats"], "5 chỗ")
        self.assertEqual(normalize_item(item)["seats"], 5)

    def test_parser_does_not_interpret_ad_category_code_as_a_seat_count(self):
        for code in (3, 5, 7):
            with self.subTest(code=code):
                item = ChoTotParser().item(
                    {"list_id": 123456, "carseats": code}, self.response,
                )
                self.assertIsNone(item["seats"])
                self.assertIsNone(normalize_item(item)["seats"])

    def test_legacy_decoded_attributes_recover_four_to_nine_seats(self):
        for count in range(4, 10):
            with self.subTest(seats=count):
                raw = {"source": "chotot", "attributes_raw": {"carseats": f"{count} chỗ"}}
                self.assertEqual(vehicle_fields(raw)["seats"], count)
                self.assertEqual(normalize_item(raw)["seats"], count)

    def test_unknown_and_missing_decoded_seats_remain_unknown(self):
        for attributes in ({}, {"carseats": None}, {"carseats": ""}, {"carseats": "Khác"}):
            with self.subTest(attributes=attributes):
                self.assertIsNone(vehicle_fields({"attributes_raw": attributes})["seats"])
        self.assertIsNone(vehicle_fields({})["seats"])

    def test_explicit_seats_take_priority_over_legacy_attributes(self):
        for explicit, expected in ((4, 4), ("9 chỗ", 9), ("Khác", None)):
            with self.subTest(explicit=explicit):
                self.assertEqual(vehicle_fields({
                    "seats": explicit, "attributes_raw": {"carseats": "7 chỗ"},
                })["seats"], expected)

    def test_prepare_archived_raw_keeps_eligible_cars_and_preserves_input(self):
        def raw(identifier, seat_value, condition="Đã sử dụng"):
            attributes = {"condition_ad": condition}
            if seat_value is not None:
                attributes["carseats"] = seat_value
            return {
                "source": "chotot", "listing_id": identifier,
                "title": "Toyota Vios 2020", "brand": "Toyota", "model": "Vios",
                "year": 2020, "price": 500_000_000, "mileage": 60_000,
                "url": f"https://xe.chotot.com/mua-ban-oto/{identifier}.htm",
                "crawl_time": self.response.fetched_at, "attributes_raw": attributes,
            }

        records = [raw(str(100000 + count), f"{count} chỗ") for count in range(4, 10)]
        # New parser output and historical raw records must share the same policy.
        decoded = raw("200000", "5 chỗ")
        decoded["seats"] = "5 chỗ"
        records.append(decoded)
        records.extend([
            raw("300001", "5 chỗ", condition="Mới"),
            raw("300002", None),
            raw("300003", "Khác"),
            raw("300004", "3 chỗ"),
            raw("300005", "16 chỗ"),
        ])

        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            raw_dir = root / "raw"
            raw_dir.mkdir()
            source = raw_dir / "chotot_offline-seats-run.csv"
            with source.open("w", encoding="utf-8", newline="") as handle:
                writer = csv.DictWriter(handle, fieldnames=["source", "raw_json"])
                writer.writeheader()
                writer.writerows({"source": "chotot", "raw_json": json.dumps(item, ensure_ascii=False)}
                                 for item in records)
            original = source.read_bytes()

            with patch("car_data.data.git_commit", return_value=None):
                dataset = prepare_data(root, run_ids=["offline-seats-run"])

            manifest = verify_dataset(dataset)
            self.assertEqual(manifest["input_observations"], 12)
            self.assertEqual(manifest["accepted"], 7)
            self.assertEqual(manifest["excluded"], 5)
            with (dataset / "observations.csv").open(encoding="utf-8-sig", newline="") as handle:
                accepted = list(csv.DictReader(handle))
            self.assertEqual({row["listing_id"] for row in accepted},
                             {str(100000 + count) for count in range(4, 10)} | {"200000"})
            self.assertEqual({int(row["seats"]) for row in accepted}, set(range(4, 10)))
            self.assertTrue(all(row["condition"] == "used" for row in accepted))
            with (dataset / "excluded.csv").open(encoding="utf-8-sig", newline="") as handle:
                rejected = {row["listing_id"]: json.loads(row["reasons"]) for row in csv.DictReader(handle)}
            self.assertEqual(rejected, {
                "300001": ["not_used"], "300002": ["seats_unknown"],
                "300003": ["seats_unknown"], "300004": ["seats_out_of_scope"],
                "300005": ["seats_out_of_scope"],
            })
            quality = json.loads((dataset / "quality.json").read_text(encoding="utf-8"))
            self.assertEqual(quality["excluded_by_reason"], {
                "not_used": 1, "seats_unknown": 2, "seats_out_of_scope": 2,
            })
            self.assertEqual(source.read_bytes(), original)
            self.assertEqual((dataset / "inputs/raw/chotot_offline-seats-run.csv").read_bytes(), original)


if __name__ == "__main__":
    unittest.main()
