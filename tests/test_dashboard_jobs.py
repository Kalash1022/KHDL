"""Local job/API integration using fake workers and temp data; no remote requests."""

import csv
from dataclasses import replace
from functools import partial
import http.client
from http.server import ThreadingHTTPServer
import json
import logging
from pathlib import Path
import tempfile
import threading
import time
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from car_crawler.config.settings import Settings
from car_crawler.pipelines.csv_writer import RAW_SCHEMA
from car_crawler.storage.checkpoint import Checkpoint
from car_crawler.storage.lock import workspace_lock
from car_data.dashboard import DashboardHandler
from car_data.dashboard_jobs import DashboardJobs, JobBusyError


class JobsTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.data, self.site = self.root / "data", self.root / "site"
        self.managers = []

    def tearDown(self):
        for manager in self.managers:
            manager.close()
        self.temp.cleanup()

    def manager(self, **kwargs):
        manager = DashboardJobs(self.data, self.site, **kwargs)
        self.managers.append(manager)
        return manager

    def wait_job(self, manager, timeout=4):
        deadline = time.monotonic() + timeout
        while time.monotonic() < deadline:
            state = manager.state()
            if state["last_job"] and state["active_job"] is None:
                return state["last_job"]
            time.sleep(0.01)
        self.fail("Background fixture job did not finish")

    def raw(self, run_id="imported1"):
        path = self.data / "raw" / f"bonbanh_{run_id}.csv"
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("w", encoding="utf-8", newline="") as handle:
            writer = csv.DictWriter(handle, RAW_SCHEMA)
            writer.writeheader()
            writer.writerow({"source": "bonbanh", "listing_id": "123", "valid": True, "raw_json": "{}"})
        return path

    def checkpoint(self, run_id="resumable1", settings=None):
        checkpoint = Checkpoint(self.data / "checkpoints" / "crawler.sqlite3")
        checkpoint.create_run(run_id, "bonbanh", (settings or Settings()).to_dict(), ["https://bonbanh.com/oto"])
        checkpoint.close()

    def test_validation_rejects_unsafe_inputs_without_starting(self):
        manager = self.manager()
        for payload in ({"source": "jsonld"}, {"source": "bonbanh", "max_pages": 0},
                        {"source": "bonbanh", "max_pages": True}, {"source": "bonbanh", "delay": 0.1},
                        {"source": "bonbanh", "delay": float("nan")},
                        {"source": "bonbanh", "delay": 10 ** 1000},
                        {"source": "bonbanh", "start_url": "http://127.0.0.1/"},
                        {"source": "bonbanh", "resume": "../escape"},
                        {"source": "bonbanh", "resume": "unknown"},
                        {"source": "bonbanh", "retry_failed": True}):
            with self.subTest(payload=payload), self.assertRaises(ValueError):
                manager.start(payload)
        with self.assertRaises(ValueError):
            manager.prepare({"run_id": "../../escape"})
        self.assertIsNone(manager.state()["last_job"])
        self.assertFalse((self.data / "checkpoints").exists())

    def test_history_includes_imported_raw_without_fake_checkpoint(self):
        self.raw()
        manager = self.manager()
        history = manager.history()
        self.assertEqual(history[0]["run_id"], "imported1")
        self.assertFalse(history[0]["resumable"])
        self.assertTrue(history[0]["raw_available"])
        self.assertEqual(history[0]["raw_observations"], 1)
        self.assertFalse((self.data / "checkpoints").exists())
        with self.assertRaises(ValueError):
            manager.start({"source": "bonbanh", "resume": "imported1"})

    def test_checkpoint_history_does_not_open_csv_while_exporting(self):
        self.checkpoint()
        path = self.raw('resumable1')
        checkpoint = Checkpoint(self.data / 'checkpoints/crawler.sqlite3')
        try:
            item = {'source': 'bonbanh', 'listing_id': '123'}
            checkpoint.finish_page('resumable1', 'https://bonbanh.com/oto',
                                   items=[(item, item)], rejected=[(item, ['missing price'])])
        finally:
            checkpoint.close()
        manager = self.manager()
        with patch.object(Path, 'open', side_effect=PermissionError('CSV is open in another process')):
            run = manager.history()[0]
        self.assertTrue(run['raw_available'])
        self.assertEqual((run['raw_observations'], run['raw_valid']), (2, 1))

    def test_one_job_at_a_time_stop_and_bounded_logs(self):
        started = threading.Event()
        manager = None

        def crawl(job, event):
            started.set()
            for i in range(220):
                manager.log(job["id"], "INFO", f"fixture log {i}")
            event.wait(3)
            return {"run_id": job["run_id"], "source": "bonbanh", "status": "interrupted"}

        manager = self.manager(crawl_runner=crawl)
        old_handlers = list(logging.getLogger("car_crawler").handlers)
        job = manager.start({"source": "bonbanh"})
        self.assertTrue(started.wait(2))
        self.assertTrue(job["run_id"])
        with self.assertRaises(JobBusyError):
            manager.start({"source": "chotot"})
        manager.stop({"job_id": job["id"]})
        final = self.wait_job(manager)
        self.assertEqual(final["status"], "stopped")
        self.assertLessEqual(len(final["logs"]), 160)
        self.assertEqual(logging.getLogger("car_crawler").handlers, old_handlers)

    def test_engine_stop_preserves_checkpoint_and_exports_without_network(self):
        requested = threading.Event()
        manager = self.manager()

        class FakeDownloader:
            def __init__(self, settings, allowed_hosts, sleep=None):
                self.limiter = SimpleNamespace(sleep=sleep)

            def get(self, *args, **kwargs):
                requested.set()
                manager._stop.wait(3)
                raise KeyboardInterrupt("fixture stop")

            def close(self):
                pass

        with patch("car_data.dashboard_jobs.Downloader", FakeDownloader):
            job = manager.start({"source": "bonbanh", "max_pages": 2, "delay": 2})
            self.assertTrue(requested.wait(2))
            manager.stop({"job_id": job["id"]})
            final = self.wait_job(manager)
        self.assertEqual(final["status"], "stopped")
        self.assertEqual(final["result"]["status"], "interrupted")
        self.assertTrue((self.data / "raw" / f"bonbanh_{job['run_id']}.csv").is_file())
        run = manager.history()[0]
        self.assertTrue(run["resumable"])
        self.assertEqual(run["status"], "interrupted")
        self.assertEqual(run["stats"]["inflight"], 1)

    def test_resume_preserves_other_settings_and_only_overrides_budget_delay(self):
        self.checkpoint(settings=replace(Settings(), timeout=7, max_depth=1, user_agent="FixtureAgent"))
        captured = {}

        class FakeDownloader:
            def __init__(self, settings, allowed_hosts, sleep=None):
                captured.update(settings.to_dict())
                self.limiter = SimpleNamespace(sleep=sleep)

        class FakeEngine:
            def __init__(self, *args, **kwargs):
                pass

            def run(self):
                return {"status": "paused", "run_id": "resumable1"}

        manager = self.manager()
        with patch("car_data.dashboard_jobs.Downloader", FakeDownloader), patch("car_data.dashboard_jobs.Engine", FakeEngine):
            manager.start({"source": "bonbanh", "resume": "resumable1", "max_pages": 8, "delay": 3})
            self.wait_job(manager)
        self.assertEqual((captured["max_pages"], captured["delay"]), (8, 3))
        self.assertEqual((captured["timeout"], captured["max_depth"], captured["user_agent"]), (7, None, "FixtureAgent"))

    def test_prepare_scoped_snapshot_refreshes_index_and_reports_new_dataset(self):
        self.raw()
        calls = []
        accepted = 3

        def prepare(data_dir, run_ids):
            calls.append((data_dir, run_ids))
            return data_dir / "datasets" / "new-dataset"

        def export(data_dir, output_dir):
            self.assertEqual(data_dir, self.data)
            self.assertEqual(output_dir, self.site)
            output_dir.mkdir(exist_ok=True)
            index = {"default_dataset_id": "new-dataset", "datasets": [{"id": "new-dataset"}]}
            (output_dir / "index.json").write_text(json.dumps(index), encoding="utf-8")
            (output_dir / "data").mkdir(exist_ok=True)
            quality = {"dataset_id": "new-dataset", "input_observations": 5, "accepted": accepted,
                       "excluded": 5 - accepted, "excluded_by_reason": {"seats_unknown": 5 - accepted}}
            (output_dir / "data" / "new-dataset.json").write_text(
                json.dumps({"id": "new-dataset", "quality": quality}), encoding="utf-8")
            return index

        manager = self.manager(prepare_runner=prepare, exporter=export)
        manager.prepare({"run_id": "imported1"})
        final = self.wait_job(manager)
        self.assertEqual(final["status"], "completed")
        self.assertEqual(calls, [(self.data, ["imported1"])])
        self.assertEqual(final["result"]["dataset_id"], "new-dataset")
        self.assertEqual(final["result"]["index"]["default_dataset_id"], "new-dataset")
        self.assertEqual((final["result"]["input_observations"], final["result"]["accepted"], final["result"]["excluded"]), (5, 3, 2))
        self.assertFalse(final["result"]["empty_dataset"])
        self.assertIsNone(final["result"]["warning"])
        self.assertTrue((self.site / "index.json").is_file())

        accepted = 0
        manager.prepare({"run_id": "imported1"})
        empty = self.wait_job(manager)
        self.assertEqual(empty["status"], "completed")
        self.assertEqual((empty["result"]["accepted"], empty["result"]["excluded"]), (0, 5))
        self.assertEqual(empty["result"]["excluded_by_reason"], {"seats_unknown": 5})
        self.assertTrue(empty["result"]["empty_dataset"])
        self.assertTrue(empty["result"]["warning"])
        self.assertTrue(any(line["level"] == "WARNING" for line in empty["logs"]))

    def test_external_workspace_lock_failure_and_source_outcomes_are_not_success(self):
        manager = self.manager(crawl_runner=lambda job, event: {"status": "blocked"})
        with workspace_lock(self.data / "checkpoints" / "crawler.lock"):
            manager.start({"source": "bonbanh"})
            failed = self.wait_job(manager)
        self.assertEqual(failed["status"], "failed")
        self.assertIn("Another crawler", failed["error"])
        manager.start({"source": "bonbanh"})
        failed = self.wait_job(manager)
        self.assertEqual(failed["status"], "failed")
        self.assertEqual(failed["result"]["status"], "blocked")

    def test_http_capability_origin_host_and_body_guards(self):
        manager = self.manager(crawl_runner=lambda job, event: {"status": "paused"})
        self.site.mkdir()
        handler = partial(DashboardHandler, directory=str(self.site), jobs=manager)
        with ThreadingHTTPServer(("127.0.0.1", 0), handler) as server:
            worker = threading.Thread(target=server.serve_forever, daemon=True)
            worker.start()
            port = server.server_port

            def request(method, path, payload=None, headers=None):
                connection = http.client.HTTPConnection("127.0.0.1", port, timeout=2)
                body = json.dumps(payload).encode() if payload is not None else None
                merged = {"Content-Type": "application/json", **(headers or {})}
                connection.request(method, path, body=body, headers=merged)
                response = connection.getresponse()
                result = (response.status, json.loads(response.read()))
                connection.close()
                return result

            try:
                code, state = request("GET", "/api/crawler/state")
                self.assertEqual(code, 200)
                self.assertEqual(state["token"], manager.token)
                model_dir = self.data / "analysis" / "fixture" / "modeling"
                model_dir.mkdir(parents=True)
                (model_dir / "model.joblib").write_bytes(b"fixture model")
                (model_dir / "results.json").write_text(json.dumps({"metadata": {"model_sha256": "wrong"}}), encoding="utf-8")
                self.assertEqual(request("GET", "/api/model/results?dataset_id=fixture")[0], 200)
                self.assertEqual(request("GET", "/api/model/results?dataset_id=../fixture")[0], 400)
                self.assertEqual(request("POST", "/api/model/predict", {"dataset_id": "fixture"})[0], 403)
                self.assertEqual(request("POST", "/api/model/predict", {"dataset_id": "fixture"}, {"X-Dashboard-Token": manager.token})[0], 400)
                payload = {"source": "bonbanh", "max_pages": 1, "delay": 2}
                self.assertEqual(request("POST", "/api/crawler/start", payload)[0], 403)
                auth = {"X-Dashboard-Token": manager.token}
                self.assertEqual(request("POST", "/api/crawler/start", payload, {**auth, "Origin": "https://evil.test"})[0], 403)
                self.assertEqual(request("GET", "/api/crawler/state", headers={"Host": f"evil.test:{port}"})[0], 403)
                self.assertEqual(request("POST", "/api/crawler/start", payload, {**auth, "Sec-Fetch-Site": "cross-site"})[0], 403)
                self.assertEqual(request("POST", "/api/crawler/start", {"source": "bonbanh", "junk": "x" * 5000}, auth)[0], 400)
                self.assertEqual(request("POST", "/api/crawler/start", payload, {**auth, "Origin": f"http://127.0.0.1:{port}"})[0], 202)
                self.wait_job(manager)
            finally:
                server.shutdown()
                worker.join(2)


if __name__ == "__main__":
    unittest.main()
