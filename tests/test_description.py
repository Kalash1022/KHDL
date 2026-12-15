"""Conservative extraction and reproducible archived-description recovery."""

import csv
from copy import deepcopy
import hashlib
import json
from pathlib import Path
import tempfile
import unittest

from car_crawler.core.response import Response
from car_crawler.parsers.bonbanh_parser import BonBanhParser
from car_crawler.parsers.chotot_parser import ChoTotParser
from car_crawler.parsers.common import html
from car_crawler.parsers.oto_parser import OtoParser
from car_crawler.pipelines.csv_writer import RAW_SCHEMA
from car_crawler.pipelines.description import description_claims
from car_crawler.pipelines.normalizer import normalize_item
from car_data.dashboard import export_dashboard
from car_data.data import prepare_data, verify_dataset


URL = "https://oto.com.vn/mua-ban-xe-toyota-vios-ha-noi/xe-dep-aidxc123456"
STAMP = "2026-11-30T10:00:00+07:00"


def raw(**changes):
    return {"source": "oto", "listing_id": "123456", "url": URL, "crawl_time": STAMP,
            "title": "Toyota Vios 2020", "brand": "Toyota", "model": "Vios", "year": 2020,
            "price": 500_000_000, "condition": "used", "seats": 5, **changes}


class DescriptionTests(unittest.TestCase):
    def test_explicit_mileage_units_and_vietnamese_shorthand(self):
        for text, expected in (("Odo: 3v8", 38000), ("Odo 11v", 110000), ("Xe đã đi 11 vạn km", 110000),
                               ("Odo 6,5 vạn", 65000), ("Đã chạy 60.000 km", 60000),
                               ("Số km: 60,000", 60000), ("Lướt 38 nghìn km", 38000), ("Odo: 38k", 38000)):
            with self.subTest(text=text):
                item = normalize_item(raw(description=text))
                self.assertEqual(item["mileage"], expected)
                self.assertEqual(item["_description_audit"][0]["action"], "filled")

    def test_bare_small_numbers_ranges_approximate_and_warranty_are_not_mileage(self):
        for text in ("Odo 38", "Xe mới 90%, điện thoại 0912345678", "Bảo hành 100.000 km",
                     "Bảo hành odo 100000 km", "Bảo dưỡng mỗi 5.000 km", "Odo -60000 km",
                     "Odo 60-70 nghìn km", "Odo khoảng 60.000 km", "Odo dưới 60.000 km",
                     "Động cơ 2.0L, số tự động, 5 chỗ", "Odo 3,5v2", "Odo 2 vạn 1 km", "Xe đi 100 km/ngày"):
            with self.subTest(text=text):
                self.assertIsNone(normalize_item(raw(description=text))["mileage"])

    def test_zero_used_placeholder_can_be_filled_but_positive_conflict_is_preserved(self):
        original = raw(mileage_raw="0 km", description="Odo 3v8")
        before = deepcopy(original)
        item = normalize_item(original)
        self.assertEqual(original, before)
        self.assertEqual(item["mileage"], 38000)
        self.assertEqual(item["_description_audit"][0]["reported_value"], 0)
        self.assertEqual(item["_description_audit"][0]["action"], "filled_zero")
        for value in (38, 60000):
            item = normalize_item(raw(mileage=value, description="Odo 3v8"))
            self.assertEqual(item["mileage"], value)
            self.assertEqual(item["_description_audit"][0]["action"], "conflict")
        self.assertEqual(normalize_item(raw(condition="new", mileage=0, description="Odo 3v8"))["mileage"], 0)

    def test_conflicting_claims_remain_missing_and_identical_claims_agree(self):
        item = normalize_item(raw(description="Odo 60.000 km; Xe đã đi 80.000 km"))
        self.assertIsNone(item["mileage"])
        self.assertEqual(item["_description_audit"][0]["action"], "ambiguous")
        self.assertEqual(normalize_item(raw(description="Odo 6 vạn; đã đi 60.000 km"))["mileage"], 60000)

    def test_other_missing_fields_only_use_explicit_claims(self):
        item = normalize_item(raw(seats=None, year=None,
                                  description="Sản xuất 2020, đăng ký 2021. Xe 7 chỗ, động cơ 2.000 cc, máy dầu, số tự động."))
        self.assertEqual((item["year"], item["seats"], item["engine_capacity_l"], item["fuel"], item["transmission"]),
                         (2020, 7, 2.0, "diesel", "automatic"))
        self.assertIsNone(normalize_item(raw(seats=None, description="SUV rộng rãi, 5 cửa"))["seats"])
        self.assertIsNone(normalize_item(raw(seats=None, description="Không phải 7 chỗ"))["seats"])
        self.assertIsNone(normalize_item(raw(seats=None, description="Không phải xe 7 chỗ"))["seats"])
        self.assertIsNone(normalize_item(raw(description="Máy điện, dung tích 2.0L"))["engine_capacity_l"])
        self.assertIsNone(normalize_item(raw(description="Máy xăng hybrid"))["fuel"])

    def test_each_parser_keeps_only_its_description(self):
        oto = Path(__file__).with_name("fixtures").joinpath("oto_detail.html").read_text(encoding="utf-8")
        oto = oto.replace("</body>", '<div class="description">Odo 3v8</div><aside>Odo 80.000 km</aside></body>')
        response = Response(URL, 200, {}, oto.encode(), fetched_at=STAMP)
        self.assertEqual(OtoParser().detail(html(response), response, "23441021")["description"], "Odo 3v8")
        bon = '<h1>Xe Toyota Vios 2020 - 500 triệu</h1><div class="box_car_detail"></div><div class="car_des"><div class="des_txt">Đã đi 60.000 km</div></div><aside>Odo 80.000 km</aside>'
        response = Response("https://bonbanh.com/xe-toyota-vios-123456", 200, {}, bon.encode(), fetched_at=STAMP)
        self.assertEqual(BonBanhParser().detail(html(response), response)["description"], "Đã đi 60.000 km")
        self.assertEqual(ChoTotParser().item({"list_id": 123456, "body": "Odo 6 vạn"}, response)["description"], "Odo 6 vạn")

    def test_old_raw_recovers_from_matching_archive_and_records_hashed_audit(self):
        with tempfile.TemporaryDirectory() as temporary, tempfile.TemporaryDirectory() as site:
            root = Path(temporary)
            source = root / "raw" / "oto_run1.csv"
            source.parent.mkdir(parents=True)
            with source.open("w", encoding="utf-8", newline="") as handle:
                writer = csv.DictWriter(handle, RAW_SCHEMA)
                writer.writeheader();writer.writerow({"source": "oto", "raw_json": json.dumps(raw(mileage=0))})
            before = source.read_bytes()
            archived = root / "raw" / "responses" / "oto" / "run1"
            archived.mkdir(parents=True)
            digest = hashlib.sha256(URL.encode()).hexdigest()
            body = archived / (digest + ".html")
            body.write_text('<div class="description">Odo 3v8; bảo hành 100.000 km</div>', encoding="utf-8")
            meta = archived / (digest + ".meta.json")
            meta.write_text(json.dumps({"url": URL, "status": 200, "fetched_at": STAMP, "encoding": "utf-8"}), encoding="utf-8")
            folder = prepare_data(root)
            manifest = verify_dataset(folder)
            self.assertEqual(source.read_bytes(), before)
            with (folder / "observations.csv").open(encoding="utf-8-sig", newline="") as handle:
                row = next(csv.DictReader(handle))
            self.assertEqual(row["mileage"], "38000")
            self.assertIn("description_filled_mileage", json.loads(row["quality_flags"]))
            self.assertEqual(len(manifest["inputs"]), 3)
            with (folder / "description_audit.csv").open(encoding="utf-8-sig", newline="") as handle:
                event = next(csv.DictReader(handle))
            self.assertEqual((event["reported_value"], event["description_value"], event["action"]), ("0", "38000", "filled_zero"))
            self.assertIn("Odo 3v8", event["excerpt"])
            index = export_dashboard(root, Path(site))
            self.assertEqual(index["datasets"][0]["accepted"], 1)
            (folder / "description_audit.csv").write_text("tampered", encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "description_audit"):
                verify_dataset(folder)
            with self.assertRaisesRegex(ValueError, "description_audit"):
                export_dashboard(root, Path(site))

    def test_archive_with_wrong_observation_time_is_not_used(self):
        from car_data.data import RawReader
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            folder = root / "raw" / "responses" / "oto" / "run1"
            folder.mkdir(parents=True)
            digest = hashlib.sha256(URL.encode()).hexdigest()
            (folder / (digest + ".html")).write_text('<div class="description">Odo 6 vạn</div>', encoding="utf-8")
            (folder / (digest + ".meta.json")).write_text(json.dumps({"url": URL, "status": 200, "fetched_at": "2026-11-29T10:00:00+07:00"}), encoding="utf-8")
            item = raw()
            _, flags = RawReader(root).recover_response(item, "run1")
            self.assertEqual(flags, ["archived_response_mismatch"])
            self.assertNotIn("description", item)


if __name__ == "__main__":
    unittest.main()
