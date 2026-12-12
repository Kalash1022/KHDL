"""Local crawler jobs, including a concurrent three-source batch."""

from collections import deque
from contextlib import closing
from copy import deepcopy
import csv
from dataclasses import replace
from datetime import datetime, timezone
import json
import logging
import math
from pathlib import Path
import secrets
import sqlite3
import threading

from car_crawler.config.settings import Settings
from car_crawler.core.downloader import Downloader
from car_crawler.core.engine import Engine
from car_crawler.main import make_run_id
from car_crawler.spiders import CRAWL_SOURCES, SPIDERS
from car_crawler.storage.checkpoint import Checkpoint
from car_crawler.storage.lock import workspace_lock
from car_data.data import SAFE_ID, prepare_data
from car_data.raw_snapshots import COMBINED_RAW_NAME, raw_snapshot_id


SOURCES = CRAWL_SOURCES
TERMINAL = {"completed", "stopped", "failed"}
STATS = ("pending", "inflight", "done", "failed", "skipped", "items", "rejected")


def now():
    return datetime.now(timezone.utc).isoformat()


class JobBusyError(ValueError):
    pass


class _JobLogHandler(logging.Handler):
    def __init__(self, manager, job_id):
        super().__init__()
        self.manager, self.job_id, self.worker_id = manager, job_id, threading.get_ident()

    def emit(self, record):
        if record.thread == self.worker_id:
            self.manager.log(self.job_id, record.levelname, record.getMessage())


class DashboardJobs:
    """One background task per local dashboard, never arbitrary subprocesses/URLs."""

    def __init__(self, data_dir, output_dir, *, crawl_runner=None, prepare_runner=None, exporter=None):
        self.data_dir, self.output_dir = Path(data_dir).resolve(), Path(output_dir).resolve()
        self.token = secrets.token_urlsafe(32)
        self._lock = threading.RLock()
        self._jobs = deque(maxlen=20)
        self._thread = None
        self._stop = threading.Event()
        self._raw_cache = {}
        self._crawl_runner = crawl_runner or self._crawl
        self._prepare_runner = prepare_runner or prepare_data
        if exporter is None:
            from car_data.dashboard import export_dashboard
            exporter = export_dashboard
        self._exporter = exporter

    def _checkpoint_runs(self):
        path = self.data_dir / "checkpoints" / "crawler.sqlite3"
        if not path.is_file():
            return []
        with closing(sqlite3.connect(path.as_uri() + "?mode=ro", uri=True, timeout=0.25)) as db:
            db.row_factory = sqlite3.Row
            db.execute("PRAGMA query_only=ON")
            runs = [dict(row) for row in db.execute("SELECT run_id, source, created_at, status FROM runs ORDER BY created_at DESC")]
            statuses = {}
            for row in db.execute("SELECT run_id, status, count(*) AS n FROM urls GROUP BY run_id, status"):
                statuses.setdefault(row["run_id"], {})[row["status"]] = row["n"]
            for table, field in (("items", "items"), ("rejected", "rejected")):
                for row in db.execute(f"SELECT run_id, count(*) AS n FROM {table} GROUP BY run_id"):
                    statuses.setdefault(row["run_id"], {})[field] = row["n"]
            for run in runs:
                run.update(resumable=run["source"] in SOURCES, raw_available=False,
                           stats={key: statuses.get(run["run_id"], {}).get(key, 0) for key in STATS})
            return runs

    def history(self):
        """Read-only SQLite and imported CSV history; no checkpoint is created here."""
        runs = {run["run_id"]: run for run in self._checkpoint_runs()}
        combined = None
        for path in sorted((self.data_dir / "raw").glob("*.csv")):
            if path.name == COMBINED_RAW_NAME:
                combined = path
                continue
            source = next((source for source in SOURCES if path.stem.startswith(source + "_")), None)
            if not source:
                continue
            run_id = path.stem[len(source) + 1:]
            if not SAFE_ID.fullmatch(run_id):
                continue
            if run_id in runs:
                # SQLite owns checkpoint-backed counts. Opening a CSV during
                # polling can block its atomic replacement on Windows.
                run = runs[run_id]
                run.update(raw_available=True, snapshot_file="raw/" + path.name,
                           raw_observations=run["stats"]["items"] + run["stats"]["rejected"],
                           raw_valid=run["stats"]["items"])
                continue
            stamp = (path.stat().st_mtime_ns, path.stat().st_size)
            with self._lock:
                cached = self._raw_cache.get(path.name)
            if not cached or cached[0] != stamp:
                with path.open(encoding="utf-8-sig", newline="") as handle:
                    reader = csv.DictReader(handle)
                    if not reader.fieldnames or "raw_json" not in reader.fieldnames:
                        continue
                    values = list(reader)
                cached = (stamp, {"raw_observations": len(values),
                                  "raw_valid": sum(str(row.get("valid", "")).lower() == "true" for row in values)})
                with self._lock:
                    self._raw_cache[path.name] = cached
            run = runs.setdefault(run_id, {"run_id": run_id, "source": source, "created_at": None,
                                          "status": "imported", "resumable": False,
                                          "stats": {key: 0 for key in STATS}})
            run.update(raw_available=True, snapshot_file="raw/" + path.name, **cached[1])
        if combined is not None:
            self._combined_history(combined, runs)
        return sorted(runs.values(), key=lambda run: (run["created_at"] or run["run_id"], run["run_id"]), reverse=True)

    def _combined_history(self, path, runs):
        stamp = (path.stat().st_mtime_ns, path.stat().st_size)
        with self._lock:
            cached = self._raw_cache.get(path.name)
        if not cached or cached[0] != stamp:
            counts = {}
            with path.open(encoding="utf-8-sig", newline="") as handle:
                reader = csv.DictReader(handle)
                if not reader.fieldnames or not {"raw_json", "snapshot_id"}.issubset(reader.fieldnames):
                    raise ValueError("Consolidated raw CSV is missing snapshot metadata")
                for row in reader:
                    source = row.get("source")
                    if source not in SOURCES:
                        raise ValueError("Consolidated raw CSV has an unsupported source")
                    run_id = raw_snapshot_id(path, row, source)
                    value = counts.setdefault(run_id, {"source": source, "raw_observations": 0, "raw_valid": 0})
                    if value["source"] != source:
                        raise ValueError("A snapshot cannot contain different crawl sources")
                    value["raw_observations"] += 1
                    value["raw_valid"] += str(row.get("valid", "")).lower() == "true"
            cached = (stamp, counts)
            with self._lock:
                self._raw_cache[path.name] = cached
        for run_id, values in cached[1].items():
            run = runs.setdefault(run_id, {"run_id": run_id, "source": values["source"], "created_at": None,
                                          "status": "imported", "resumable": False,
                                          "stats": {key: 0 for key in STATS}})
            # A newly exported per-run CSV is counted separately when present.
            if run.get("raw_available"):
                run["raw_observations"] += values["raw_observations"]
                run["raw_valid"] += values["raw_valid"]
                run["snapshot_files"] = [run["snapshot_file"], "raw/" + path.name]
            else:
                run.update(raw_available=True, snapshot_file="raw/" + path.name,
                           raw_observations=values["raw_observations"], raw_valid=values["raw_valid"])

    def state(self):
        warning = None
        try:
            runs = self.history()
        except (OSError, sqlite3.Error, csv.Error, ValueError) as exc:
            runs, warning = [], str(exc)
        with self._lock:
            jobs = deepcopy(list(self._jobs))
        active = next((job for job in jobs if job["status"] not in TERMINAL), None)
        for job in jobs:
            run = next((run for run in runs if run["run_id"] == job.get("run_id")), None)
            if run:
                job["progress"] = run["stats"]
        return {"available": True, "token": self.token,
                "configuration": {"sources": [*SOURCES, "all"], "unlimited_sources": [*SOURCES, "all"],
                                  "max_pages": {"min": 1, "max": None, "default": None},
                                  "delay": {"min": 0.5, "max": 60, "default": 0.5}},
                "active_job": active, "last_job": jobs[0] if jobs else None, "jobs": jobs, "runs": runs,
                "history_warning": warning}

    @staticmethod
    def _object(payload, allowed):
        if not isinstance(payload, dict) or set(payload) - allowed:
            raise ValueError("Unexpected request fields")

    def start(self, payload):
        self._object(payload, {"source", "max_pages", "delay", "resume", "retry_failed"})
        source = payload.get("source")
        pages, delay = payload.get("max_pages"), payload.get("delay", 0.5)
        if source not in (*SOURCES, "all"):
            raise ValueError("Source must be one of: " + ", ".join((*SOURCES, "all")))
        if pages is not None and (type(pages) is not int or pages < 1):
            raise ValueError("max_pages must be null or a positive integer")
        if isinstance(delay, bool) or not isinstance(delay, (int, float)) or not 0.5 <= delay <= 60 or not math.isfinite(delay):
            raise ValueError("delay must be between 0.5 and 60 seconds")
        resume, retry = payload.get("resume"), payload.get("retry_failed", False)
        if not isinstance(retry, bool):
            raise ValueError("retry_failed must be true or false")
        if resume:
            if source == 'all':
                raise ValueError('Choose an individual source to resume a specific checkpoint')
            if not isinstance(resume, str) or not SAFE_ID.fullmatch(resume):
                raise ValueError("Invalid run ID")
            saved = next((run for run in self._checkpoint_runs() if run["run_id"] == resume), None)
            if not saved or not saved["resumable"] or saved["source"] != source:
                raise ValueError("Resume requires an existing checkpoint for the selected source")
        elif resume not in (None, ""):
            raise ValueError("Invalid run ID")
        elif retry:
            raise ValueError("retry_failed requires resume")
        request = {"source": source, "max_pages": pages, "delay": float(delay), "resume": resume or None, "retry_failed": retry}
        return self._start("crawl", request, resume or make_run_id())

    def prepare(self, payload):
        self._object(payload, {"run_id"})
        run_id = payload.get("run_id")
        if run_id is not None and (not isinstance(run_id, str) or not SAFE_ID.fullmatch(run_id)):
            raise ValueError("Invalid run ID")
        raw_runs = [run for run in self.history() if run["raw_available"]]
        if not raw_runs or (run_id and not any(run["run_id"] == run_id for run in raw_runs)):
            raise ValueError("No raw CSV available for the requested preparation")
        return self._start("prepare", {"run_id": run_id}, run_id)

    def _start(self, kind, request, run_id):
        with self._lock:
            if any(job["status"] not in TERMINAL for job in self._jobs):
                raise JobBusyError("Another job is running; wait for it to finish")
            self._stop = threading.Event()
            job = {"id": secrets.token_hex(12), "type": kind, "status": "queued", "created_at": now(),
                   "started_at": None, "finished_at": None, "source": request.get("source"), "run_id": run_id,
                   "request": request, "progress": {}, "logs": [], "result": None, "error": None}
            self._jobs.appendleft(job)
            self._thread = threading.Thread(target=self._worker, args=(job, self._stop), name="dashboard-job", daemon=False)
            self._thread.start()
            return deepcopy(job)

    def log(self, job_id, level, message):
        with self._lock:
            job = next((job for job in self._jobs if job["id"] == job_id), None)
            if job:
                job["logs"].append({"time": now(), "level": level, "message": str(message)[:1000]})
                del job["logs"][:-160]

    def stop(self, payload):
        self._object(payload, {"job_id"})
        with self._lock:
            job = next((job for job in self._jobs if job["id"] == payload.get("job_id")), None)
            if not job or job["status"] in TERMINAL:
                raise JobBusyError("No matching active job to stop")
            if job["type"] != "crawl":
                raise JobBusyError("Dataset preparation must finish before starting another job")
            self._stop.set()
            job["status"] = "stopping"
            self.log(job["id"], "INFO", "Stop requested; current network request may need to finish before CSV export")
            return deepcopy(job)

    def _worker(self, job, stop_event):
        logger = logging.getLogger("car_crawler")
        handler, old_level = _JobLogHandler(self, job["id"]), logger.level
        logger.addHandler(handler)
        logger.setLevel(logging.INFO)
        final_status = "failed"
        try:
            with self._lock:
                job["started_at"] = now()
                if job["status"] != "stopping":
                    job["status"] = "running"
            self.log(job["id"], "INFO", "Starting " + job["type"])
            with workspace_lock(self.data_dir / "checkpoints" / "crawler.lock"):
                if job["type"] == "crawl":
                    result = self._crawl_runner(job, stop_event)
                    source_status = result.get("status")
                    status = "stopped" if source_status == "interrupted" else "completed"
                    if source_status in {"blocked", "unavailable", "completed_with_errors"}:
                        status = "failed"
                        job["error"] = "Crawler finished with status: " + source_status
                else:
                    folder = self._prepare_runner(self.data_dir, [job["run_id"]] if job["run_id"] else None)
                    index = self._exporter(self.data_dir, self.output_dir)
                    result, status = self._prepare_result(folder, index), "completed"
                    if result["empty_dataset"]:
                        self.log(job["id"], "WARNING", result["warning"])
            final_status = status
            with self._lock:
                job["result"] = result
            self.log(job["id"], "INFO" if status != "failed" else "ERROR", "Job " + status)
        except BaseException as exc:
            with self._lock:
                job["error"] = str(exc) or type(exc).__name__
            self.log(job["id"], "ERROR", job["error"])
        finally:
            logger.removeHandler(handler)
            handler.close()
            logger.setLevel(old_level)
            with self._lock:
                job.update(status=final_status, finished_at=now())

    def _prepare_result(self, folder, index):
        """Read the just-exported verified quality, never stale dataset quality.json."""
        dataset_id = Path(folder).name
        if not SAFE_ID.fullmatch(dataset_id):
            raise ValueError("Invalid prepared dataset ID")
        snapshot = json.loads((self.output_dir / "data" / (dataset_id + ".json")).read_text(encoding="utf-8"))
        quality = snapshot["quality"]
        if snapshot.get("id") != dataset_id or quality.get("dataset_id") != dataset_id:
            raise ValueError("Prepared dataset summary ID mismatch")
        summary = {key: quality[key] for key in ("accepted", "excluded", "input_observations", "excluded_by_reason")}
        for key in ("accepted", "excluded", "input_observations"):
            if type(summary[key]) is not int or summary[key] < 0:
                raise ValueError("Invalid prepared dataset counts")
        if summary["accepted"] + summary["excluded"] != summary["input_observations"]:
            raise ValueError("Prepared dataset counts do not match")
        reasons = summary["excluded_by_reason"]
        if not isinstance(reasons, dict) or any(not isinstance(key, str) or type(value) is not int or value < 0
                                               for key, value in reasons.items()):
            raise ValueError("Invalid prepared dataset exclusion reasons")
        empty = summary["accepted"] == 0
        return {"dataset_id": dataset_id, "index": index, **summary, "empty_dataset": empty,
                "note": f"Đã xử lý {summary['input_observations']} quan sát; giữ {summary['accepted']}, loại {summary['excluded']}.",
                "warning": "Dataset đã được tạo nhưng không có mẫu đủ điều kiện phân tích. Xem lý do loại trong phần Chất lượng dữ liệu." if empty else None}

    def _crawl(self, job, stop_event):
        request = job["request"]
        if request['source'] == 'all':
            from car_crawler.batch import crawl_parallel
            def progress(children):
                with self._lock:
                    job['children'] = children
                    job['progress'] = {key: sum(child['stats'].get(key, 0) for child in children) for key in STATS}
                self.log(job['id'], 'INFO', ' | '.join(f"{child['source']}: {child['stats'].get('items',0)} saved, {child['stats'].get('pending',0)} pending ({child['status']})" for child in children))
            return crawl_parallel(self.data_dir, delay=request['delay'], resume_latest=True,
                                  max_pages=request['max_pages'], stop_event=stop_event, on_progress=progress)
        checkpoint = Checkpoint(self.data_dir / "checkpoints" / "crawler.sqlite3")
        try:
            saved = checkpoint.get_run(job["run_id"]) if request["resume"] else None
            settings = replace(Settings.for_source(request["source"], saved["settings"] if saved else None),
                               max_pages=request["max_pages"], delay=request["delay"])
            spider = SPIDERS[request["source"]](saved["start_urls"] if saved else None)
            if saved:
                spider.prepare_resume(checkpoint, job["run_id"], saved["settings"], settings)
                checkpoint.update_settings(job["run_id"], settings.to_dict())
            else:
                checkpoint.create_run(job["run_id"], spider.name, settings.to_dict(), list(spider.start_urls))
            if request["retry_failed"]:
                checkpoint.retry_failed(job["run_id"])

            def interruptible_sleep(seconds):
                if stop_event.wait(seconds):
                    raise KeyboardInterrupt("Dashboard stop requested")

            downloader = Downloader(settings, spider.allowed_hosts, sleep=interruptible_sleep)
            downloader.limiter.sleep = interruptible_sleep
            return Engine(spider, downloader, checkpoint, job["run_id"], settings, self.data_dir,
                          stop_event=stop_event).run()
        finally:
            checkpoint.close()

    def close(self):
        with self._lock:
            thread = self._thread
            if thread and thread.is_alive() and self._jobs[0]["type"] == "crawl":
                self._stop.set()
        if thread and thread is not threading.current_thread():
            thread.join()
