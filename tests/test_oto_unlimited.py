"""Unlimited traversal, checkpoint migration and explicit URL budgets."""

from dataclasses import replace
from pathlib import Path
import tempfile
import threading
import unittest
from unittest.mock import patch
from urllib.parse import urlsplit

from car_crawler.config.settings import Settings
from car_crawler.core.engine import Engine
from car_crawler.core.response import Response
from car_crawler.core.scheduler import Scheduler
from car_crawler.main import arguments, run_crawlers
from car_crawler.spiders.oto import OtoSpider
from car_crawler.storage.checkpoint import Checkpoint
from car_data.dashboard_jobs import DashboardJobs


BASE = "https://oto.com.vn/mua-ban-xe"
DETAIL = Path(__file__).with_name("fixtures").joinpath("oto_detail.html").read_text(encoding="utf-8")


def detail_url(identifier):
    return BASE + f"-lexus-lx-570-ha-noi/xe-dep-aidxc{identifier}"


class FakeDownloader:
    def __init__(self, page_count=6, per_page=20, stop=None, stop_after=None):
        self.pages, self.per_page = page_count, per_page
        self.stop, self.stop_after = stop, stop_after
        self.seen = []

    def get(self, url, **kwargs):
        self.seen.append(url)
        if self.stop_after and len(self.seen) == self.stop_after:
            self.stop.set()
        path = urlsplit(url).path
        if "-aid" in path:
            identifier = path.rsplit("aidxc", 1)[1]
            text = DETAIL.replace("23441021", identifier)
        else:
            page = int(path.rsplit("/p", 1)[1]) if "/p" in path else 1
            self.assert_page(page)
            links = [detail_url(100000 + (page-1)*self.per_page + i) for i in range(self.per_page)]
            text = ''.join(f'<div class="item-car"><h3><a href="{link}">Xe</a></h3></div>' for link in links)
            text += f'<input id="hddPageIndex" value="{page}"><input id="hddMaxPageIndex" value="{self.pages}">'
        return Response(url, 200, {"Content-Type": "text/html"}, text.encode("utf-8"), fetched_at="2026-12-09T10:00:00+07:00")

    def assert_page(self, page):
        if not 1 <= page <= self.pages:
            raise AssertionError("Traversal continued beyond the declared final page")

    def close(self):
        pass


class OtoUnlimitedTests(unittest.TestCase):
    def test_oto_runs_past_100_urls_and_depth_three_then_stops_at_final_page(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            checkpoint = Checkpoint(root / "checkpoints/crawler.sqlite3")
            try:
                settings = Settings.for_source("oto")
                checkpoint.create_run("full", "oto", settings.to_dict(), [BASE])
                downloader = FakeDownloader()
                result = Engine(OtoSpider(), downloader, checkpoint, "full", settings, root).run()
                self.assertEqual(result["status"], "complete")
                self.assertEqual((result["done"], result["items"]), (126, 120))
                self.assertEqual(result.get("pending", 0), 0)
                self.assertEqual(len(downloader.seen), len(set(downloader.seen)))
                self.assertIn(BASE + "/p6", downloader.seen)
                self.assertEqual(checkpoint.get_run("full")["settings"]["max_pages"], None)
            finally:
                checkpoint.close()

    def test_no_hidden_queue_or_depth_limit_and_duplicates_are_not_added(self):
        with tempfile.TemporaryDirectory() as temporary:
            checkpoint = Checkpoint(Path(temporary) / "crawler.sqlite3")
            try:
                settings = Settings.for_source("oto")
                checkpoint.create_run("queue", "oto", settings.to_dict(), [BASE])
                scheduler = Scheduler(checkpoint, "queue", OtoSpider(), settings)
                urls = [detail_url(i) for i in range(10020)]
                self.assertEqual(scheduler.add(urls, depth=900), 10020)
                self.assertEqual(scheduler.add(urls, depth=900), 0)
                self.assertEqual(checkpoint.stats("queue")["pending"], 10020)
            finally:
                checkpoint.close()

    def test_explicit_page_budget_still_pauses_and_all_sources_are_unlimited(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            checkpoint = Checkpoint(root / "crawler.sqlite3")
            try:
                settings = replace(Settings.for_source("oto"), max_pages=3)
                checkpoint.create_run("partial", "oto", settings.to_dict(), [BASE])
                result = Engine(OtoSpider(), FakeDownloader(), checkpoint, "partial", settings, root).run()
                self.assertEqual((result["status"], result["done"]), ("paused", 3))
                self.assertGreater(result["pending"], 0)
            finally:
                checkpoint.close()
        for source in ("bonbanh", "chotot"):
            settings = Settings.for_source(source)
            self.assertEqual((settings.max_pages, settings.max_depth, settings.max_urls), (None, None, None))
            self.assertEqual(settings.delay, 0.5)

    def test_old_completed_checkpoint_rediscovers_previously_dropped_deeper_links(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            checkpoint = Checkpoint(root / "crawler.sqlite3")
            try:
                old = replace(Settings(), max_pages=1000)
                checkpoint.create_run("old", "oto", old.to_dict(), [BASE])
                first = Engine(OtoSpider(), FakeDownloader(page_count=6, per_page=1), checkpoint, "old", old, root).run()
                self.assertEqual(first["status"], "complete")
                self.assertEqual(first["items"], 3)
                settings = Settings.for_source("oto", checkpoint.get_run("old")["settings"])
                self.assertEqual(OtoSpider().prepare_resume(checkpoint, "old", old.to_dict(), settings), 4)
                checkpoint.update_settings("old", settings.to_dict())
                downloader = FakeDownloader(page_count=6, per_page=1)
                result = Engine(OtoSpider(), downloader, checkpoint, "old", settings, root).run()
                self.assertEqual((result["status"], result["items"]), ("complete", 6))
                self.assertNotIn(detail_url(100000), downloader.seen)
                self.assertIn(BASE + "/p6", downloader.seen)
                self.assertEqual(OtoSpider().prepare_resume(checkpoint, "old", settings.to_dict(), settings), 1)
            finally:
                checkpoint.close()

    def test_unlimited_crawl_can_stop_and_resume_without_losing_saved_cars(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            checkpoint = Checkpoint(root / "crawler.sqlite3")
            try:
                settings = Settings.for_source("oto")
                checkpoint.create_run("stop", "oto", settings.to_dict(), [BASE])
                event = threading.Event()
                result = Engine(OtoSpider(), FakeDownloader(stop=event, stop_after=7), checkpoint,
                                "stop", settings, root, stop_event=event).run()
                self.assertEqual(result["status"], "interrupted")
                self.assertGreater(result["items"], 0)
                self.assertGreater(result["pending"], 0)
                result = Engine(OtoSpider(), FakeDownloader(), checkpoint, "stop", settings, root).run()
                self.assertEqual((result["status"], result["items"]), ("complete", 120))
            finally:
                checkpoint.close()

    def test_cli_oto_is_unlimited_by_default_and_accepts_explicit_budget(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            checkpoint = Checkpoint(root / "crawler.sqlite3")
            try:
                for flags, expected in (([], None), (["--max-pages", "123"], 123)):
                    args = arguments().parse_args(["crawl", "--source", "oto", "--data-dir", str(root), *flags])
                    with patch("car_crawler.main.configure_logging"), patch("car_crawler.main.Downloader"), patch("car_crawler.main.Engine") as engine:
                        engine.return_value.run.return_value = {"status": "complete"}
                        run_crawlers(args, checkpoint)
                        settings = engine.call_args.args[4]
                        self.assertEqual((settings.max_pages, settings.max_depth, settings.max_urls), (expected, None, None))
            finally:
                checkpoint.close()

    def test_dashboard_accepts_no_cap_for_all_sources_and_positive_explicit_budgets(self):
        with tempfile.TemporaryDirectory() as temporary:
            manager = DashboardJobs(Path(temporary)/"data", Path(temporary)/"site")
            try:
                for payload in ({"source": "oto"}, {"source": "oto", "max_pages": None}, {"source": "oto", "max_pages": 1000},
                                {"source": "bonbanh", "max_pages": None}, {"source": "chotot", "max_pages": 101}, {"source":"all", "delay":0.5}):
                    with patch.object(manager, "_start") as start:
                        manager.start(payload)
                        self.assertEqual(start.call_args.args[1]["max_pages"], payload.get("max_pages"))
                for payload in ({"source": "oto", "max_pages": 0}, {"source": "oto", "max_pages": False},
                                {"source": "oto", "max_pages": "all"}, {"source": "bonbanh", "max_pages": -1},
                                {"source": "chotot", "delay": 0.2}):
                    with self.subTest(payload=payload), self.assertRaises(ValueError):
                        manager.start(payload)
                self.assertIn("oto", manager.state()["configuration"]["unlimited_sources"])
            finally:
                manager.close()


if __name__ == "__main__":
    unittest.main()
