"""Concurrent source workers sharing one workspace lock and separate connections."""

from concurrent.futures import ThreadPoolExecutor, wait
from dataclasses import replace
import json
import logging
from pathlib import Path
import threading

from car_crawler.config.settings import Settings
from car_crawler.core.downloader import Downloader
from car_crawler.core.engine import Engine
from car_crawler.spiders import CRAWL_SOURCES, SPIDERS
from car_crawler.storage.checkpoint import Checkpoint


class ThreadFilter(logging.Filter):
    def __init__(self):
        super().__init__()
        self.identifier = threading.get_ident()

    def filter(self, record):
        return record.thread == self.identifier


def crawl_parallel(data_dir, *, delay=0.5, resume_latest=False, max_pages=None,
                   stop_event=None, on_progress=None, settings_overrides=None):
    """Caller holds workspace_lock throughout; workers each own a SQLite connection."""
    from car_crawler.main import make_run_id
    root = Path(data_dir)
    stop = stop_event if stop_event is not None else threading.Event()
    root.joinpath('logs').mkdir(parents=True, exist_ok=True)
    checkpoint = Checkpoint(root / 'checkpoints/crawler.sqlite3')
    jobs = []
    try:
        runs = checkpoint.list_runs()
        for source in CRAWL_SOURCES:
            previous = next((row for row in runs if row['source'] == source), None) if resume_latest else None
            saved = checkpoint.get_run(previous['run_id']) if previous else None
            settings = replace(Settings.for_source(source, saved['settings'] if saved else None),
                               delay=delay, max_pages=max_pages)
            if settings_overrides:
                settings = replace(settings, **settings_overrides)
            spider = SPIDERS[source](saved['start_urls'] if saved else None)
            run_id = previous['run_id'] if previous else make_run_id()
            if saved:
                spider.prepare_resume(checkpoint, run_id, saved['settings'], settings)
                checkpoint.update_settings(run_id, settings.to_dict())
            else:
                checkpoint.create_run(run_id, source, settings.to_dict(), list(spider.start_urls))
            jobs.append((source, run_id, settings, spider))
    finally:
        checkpoint.close()

    def worker(job):
        source, run_id, settings, spider = job
        handler = logging.FileHandler(root/'logs'/f'{source}_{run_id}.log', encoding='utf-8')
        handler.addFilter(ThreadFilter())
        handler.setFormatter(logging.Formatter('%(asctime)s [%(levelname)s] %(message)s'))
        logger = logging.getLogger('car_crawler')
        logger.addHandler(handler)
        db = None
        try:
            db = Checkpoint(root/'checkpoints/crawler.sqlite3')
            downloader = Downloader(settings, spider.allowed_hosts, sleep=lambda seconds: stop.wait(seconds))
            downloader.limiter.sleep = lambda seconds: stop.wait(seconds)
            return Engine(spider, downloader, db, run_id, settings, root, stop_event=stop).run()
        except Exception as exc:
            logger.exception('SOURCE FAILED source=%s run=%s', source, run_id)
            if db:
                db.set_run_status(run_id, 'interrupted')
            return {'source': source, 'run_id': run_id, 'status': 'failed', 'error': str(exc)}
        finally:
            if db:
                db.close()
            logger.removeHandler(handler)
            handler.close()

    status_path = root/'checkpoints/parallel-progress.json'
    def publish(futures):
        from contextlib import closing
        import sqlite3
        children = []
        with closing(sqlite3.connect((root/'checkpoints/crawler.sqlite3').resolve().as_uri()+'?mode=ro', uri=True, timeout=3)) as db:
            for source, run_id, *_ in jobs:
                states = dict(db.execute('SELECT status,count(*) FROM urls WHERE run_id=? GROUP BY status', (run_id,)))
                states['items'] = db.execute('SELECT count(*) FROM items WHERE run_id=?', (run_id,)).fetchone()[0]
                states['rejected'] = db.execute('SELECT count(*) FROM rejected WHERE run_id=?', (run_id,)).fetchone()[0]
                run_status = db.execute('SELECT status FROM runs WHERE run_id=?', (run_id,)).fetchone()[0]
                children.append({'source':source, 'run_id':run_id, 'status':run_status, 'stats':states})
        state = {'running': not all(f.done() for f in futures), 'delay':delay, 'sources':children}
        temporary = status_path.with_suffix('.json.tmp')
        temporary.write_text(json.dumps(state, ensure_ascii=False, indent=2), encoding='utf-8')
        temporary.replace(status_path)
        if on_progress:
            on_progress(children)

    with ThreadPoolExecutor(max_workers=len(jobs), thread_name_prefix='crawl') as executor:
        futures = [executor.submit(worker, job) for job in jobs]
        try:
            while True:
                publish(futures)
                if all(f.done() for f in futures):
                    break
                wait(futures, timeout=5)
        except KeyboardInterrupt:
            stop.set()
            wait(futures)
            publish(futures)
        results = [f.result() for f in futures]
    status = 'complete'
    if any(r['status'] == 'interrupted' for r in results):
        status = 'interrupted'
    elif any(r['status'] not in ('complete', 'paused') for r in results):
        status = 'completed_with_errors'
    elif any(r['status'] == 'paused' for r in results):
        status = 'paused'
    return {'status':status, 'sources':results}
