"""Oto.com.vn HTML and crawl-to-dataset regressions without network access."""

import csv
from dataclasses import replace
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from car_crawler.config.settings import Settings
from car_crawler.core.engine import Engine
from car_crawler.core.response import Response
from car_crawler.main import arguments, run_crawlers
from car_crawler.parsers.common import ParseError
from car_crawler.pipelines.normalizer import normalize_item
from car_crawler.pipelines.validator import validate_item
from car_crawler.spiders import CRAWL_SOURCES
from car_crawler.spiders.oto import OtoSpider
from car_crawler.storage.checkpoint import Checkpoint
from car_data.dashboard import export_dashboard
from car_data.dashboard_jobs import DashboardJobs
from car_data.data import prepare_data, verify_dataset


DETAIL = Path(__file__).with_name("fixtures").joinpath("oto_detail.html").read_text(encoding="utf-8")
BASE = "https://oto.com.vn/mua-ban-xe"
URL = BASE + "-lexus-lx-570-phu-tho/xe-dep-aidxc23441021"


def response(url=URL, text=DETAIL):
    return Response(url, 200, {"Content-Type": "text/html; charset=utf-8"}, text.encode("utf-8"),
                    fetched_at="2026-11-30T10:00:00+07:00")


def listing(urls=(URL,), page=1, last=2):
    cards = "".join(f'<div class="item-car"><h3><a href="{url}">Xe</a></h3>'
                    f'<div class="photo"><a href="{url}">Ảnh</a></div></div>' for url in urls)
    return (cards + f'<input id="hddPageIndex" value="{page}"><input id="hddMaxPageIndex" value="{last}">'
            '<a href="/mua-ban-xe-toyota">Bộ lọc</a><a href="https://other.test/xe">Ngoài nguồn</a>')


class OtoTests(unittest.TestCase):
    def setUp(self):
        self.spider = OtoSpider()

    def test_scope_limits_detail_and_pagination_to_source(self):
        for url in (BASE, BASE + "/p2", URL, URL.replace("aidxc", "aid")):
            self.assertTrue(self.spider.allowed(url), url)
        for url in ("https://other.test/mua-ban-xe", "https://oto.com.vn.evil.test/mua-ban-xe",
                    "https://oto.com.vn/tin-tuc", BASE + "/p0", URL + "/extra"):
            self.assertFalse(self.spider.allowed(url), url)

    def test_listing_deduplicates_and_only_queues_next_page(self):
        result = self.spider.parse(response(BASE, listing((URL, URL))))
        self.assertEqual(result.urls, [URL, BASE + "/p2"])
        self.assertEqual(self.spider.parse(response(BASE + "/p2", listing(page=2, last=3))).urls,
                         [URL, BASE + "/p3"])
        for page, last in ((2, 2), (1, 3)):
            self.assertEqual(self.spider.parse(response(BASE + "/p2", listing(page=page, last=last))).urls, [URL])

    def test_detail_normalizes_explicit_vehicle_fields(self):
        raw = self.spider.parse(response()).items[0]
        item = normalize_item(raw)
        expected = {"source": "oto", "listing_id": "23441021", "brand": "Lexus", "model": "LX 570",
                    "year": 2016, "price": 4_450_000_000, "mileage": 120_000, "condition": "used",
                    "seats": 8, "fuel": "gasoline", "transmission": "automatic", "origin": "imported",
                    "body_type": "suv", "posted_at": "2026-11-30", "trim": "Super Sport"}
        self.assertEqual({key: item[key] for key in expected}, expected)
        self.assertEqual(validate_item(item, raw), [])
        self.assertEqual(raw["attributes_raw"]["km da di"], "120.000 km")

    def test_contact_and_masked_prices_do_not_use_hidden_finance_price(self):
        for price in ("Liên hệ", "4 tỉ xxx triệu", ""):
            raw = self.spider.parse(response(text=DETAIL.replace("4 tỉ 450 triệu", price))).items[0]
            item = normalize_item(raw)
            self.assertIsNone(item["price"])
            self.assertIn("price must be > 0 VND", validate_item(item, raw))

    def test_missing_seats_not_inferred_from_doors_or_title_and_zero_mileage_preserved(self):
        text = DETAIL.replace('<input type="hidden" id="numberOfSeat" value="8">',
                              '<input type="hidden" id="numberOfDoor" value="5">')
        text = text.replace("Lexus LX 570 Super Sport 2016</h1>", "Lexus LX 570 8 chỗ 2016</h1>")
        text = text.replace("120.000 km", "0 km")
        item = normalize_item(self.spider.parse(response(text=text)).items[0])
        self.assertIsNone(item["seats"])
        self.assertEqual(item["mileage"], 0)
        item = normalize_item(self.spider.parse(response(text=text.replace("0 km", ""))).items[0])
        self.assertIsNone(item["mileage"])

    def test_changed_or_mismatched_detail_fails_instead_of_empty_success(self):
        for text in ("<h1>Tin không tồn tại</h1>", DETAIL.replace('value="23441021"', 'value="99999999"')):
            with self.assertRaises(ParseError):
                self.spider.parse(response(text=text))
        with self.assertRaises(ParseError):
            self.spider.parse(response(BASE, "<h1>Unexpected page</h1>"))
        self.assertEqual(self.spider.parse(response(BASE, "<h1>Mua bán xe</h1>Có 0 tin bán xe")).urls, [])

    def test_empty_used_search_with_new_car_suggestions_is_finished(self):
        text = ('<h1>Mua b\u00e1n xe Jaecoo c\u0169</h1><p>C\u00f3 0 tin b\u00e1n xe</p>'
                '<input id="hddMaxPageIndex" value="0">'
                '<div class="item-car"><h3><a href="/mua-ban-xe-jaecoo-j5-hcm/xe-aidxm23447450">'
                'Xe m\u1edbi g\u1ee3i \u00fd</a></h3></div>')
        result = self.spider.parse(response(BASE + '-jaecoo', text))
        self.assertEqual((result.urls, result.items), ([], []))
        with self.assertRaises(ParseError):
            self.spider.parse(response(BASE + '-jaecoo', text.replace('C\u00f3 0 tin b\u00e1n xe', 'C\u00f3 10 tin b\u00e1n xe')))

    def test_cli_all_includes_oto_and_dashboard_accepts_it(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            checkpoint = Checkpoint(root / "checkpoints" / "crawler.sqlite3")
            try:
                args = arguments().parse_args(["crawl", "--source", "all", "--data-dir", str(root)])
                with patch("car_crawler.main.configure_logging"), patch("car_crawler.main.Downloader"), patch("car_crawler.main.Engine") as engine:
                    engine.return_value.run.return_value = {"status": "complete"}
                    self.assertEqual(run_crawlers(args, checkpoint), 0)
                    self.assertEqual([call.args[0].name for call in engine.call_args_list], list(CRAWL_SOURCES))
                    self.assertIn("oto", [run["source"] for run in checkpoint.list_runs()])
            finally:
                checkpoint.close()
            manager = DashboardJobs(root, root / "site")
            try:
                self.assertIn("oto", manager.state()["configuration"]["sources"])
                self.assertTrue(next(run for run in manager.history() if run["source"] == "oto")["resumable"])
                with patch.object(manager, "_start", return_value={"queued": True}) as start:
                    manager.start({"source": "oto", "max_pages": 5, "delay": 2})
                    self.assertEqual(start.call_args.args[1]["source"], "oto")
            finally:
                manager.close()

    def test_engine_exports_raw_then_prepare_filters_and_dashboard_reads_dataset(self):
        # Only the used, explicitly seated, priced vehicle is eligible, but all
        # four records must survive the crawler's raw export for auditing.
        urls = [URL.replace("23441021", str(23441021 + i)) for i in range(4)]
        pages = {BASE: response(BASE, listing(urls, last=1))}
        for i, url in enumerate(urls):
            text = DETAIL.replace("23441021", str(23441021 + i))
            if i == 1:
                text = text.replace("Xe cũ", "Xe mới")
            if i == 2:
                text = text.replace('id="numberOfSeat" value="8"', 'id="numberOfSeat" value=""')
            if i == 3:
                text = text.replace("4 tỉ 450 triệu", "Liên hệ")
            pages[url] = response(url, text)

        class FakeDownloader:
            def get(self, url, **kwargs):
                return pages[url]

            def close(self):
                pass

        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            data = root / "data"
            settings = replace(Settings(), max_pages=5, delay=2)
            checkpoint = Checkpoint(data / "checkpoints" / "crawler.sqlite3")
            try:
                checkpoint.create_run("oto_fixture", "oto", settings.to_dict(), [BASE])
                summary = Engine(self.spider, FakeDownloader(), checkpoint, "oto_fixture", settings, data).run()
                self.assertEqual((summary["done"], summary.get("failed", 0), summary["items"], summary["rejected"]), (5, 0, 3, 1))
            finally:
                checkpoint.close()
            raw = data / "raw" / "oto_oto_fixture.csv"
            with raw.open(encoding="utf-8-sig", newline="") as handle:
                self.assertEqual(len(list(csv.DictReader(handle))), 4)
            dataset = prepare_data(data, run_ids=["oto_fixture"])
            verify_dataset(dataset)
            quality = json.loads((dataset / "quality.json").read_text(encoding="utf-8"))
            self.assertEqual((quality["accepted"], quality["excluded"]), (1, 3))
            index = export_dashboard(data, root / "site")
            packaged = json.loads((root / "site" / "data" / f'{index["default_dataset_id"]}.json').read_text(encoding="utf-8"))
            self.assertEqual(packaged["rows"][0]["source"], "oto")
            self.assertEqual(packaged["rows"][0]["seats"], 8)


if __name__ == "__main__":
    unittest.main()
