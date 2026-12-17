import argparse
from dataclasses import replace
from datetime import datetime, timedelta, timezone
import json
from pathlib import Path
import re
import sqlite3
import sys
import uuid

from car_crawler.config.settings import Settings
from car_crawler.core.downloader import Downloader
from car_crawler.core.engine import Engine
from car_crawler.pipelines.csv_writer import export_combined, export_snapshot
from car_crawler.spiders import CRAWL_SOURCES, SPIDERS
from car_crawler.storage.checkpoint import Checkpoint
from car_crawler.storage.lock import workspace_lock
from car_crawler.utils.logger import configure_logging


def make_run_id():
    # Bangkok UTC+7 has no DST; no Windows tzdata dependency required.
    timestamp = datetime.now(timezone(timedelta(hours=7))).strftime("%Y%m%d_%H%M%S_%f")
    return timestamp + "_" + uuid.uuid4().hex[:6]


def arguments():
    parser = argparse.ArgumentParser(description="Custom multi-source car crawler")
    commands = parser.add_subparsers(dest="command", required=True)
    crawl = commands.add_parser("crawl", help="Start a new snapshot or resume one")
    crawl.add_argument("--source", choices=(*SPIDERS, "all"))
    crawl.add_argument("--start-url", action="append", help="Repeat to use multiple seed URLs")
    crawl.add_argument("--resume", metavar="SNAPSHOT_ID")
    crawl.add_argument("--retry-failed", action="store_true", help="Requeue failed URLs when resuming")
    crawl.add_argument("--parallel", action="store_true", help="Run all three sources concurrently")
    crawl.add_argument("--resume-latest", action="store_true", help="Continue each source's latest checkpoint in parallel mode")
    crawl.add_argument("--data-dir", type=Path, default=Path("data"))
    for flag, kind in (("max-pages", int), ("max-depth", int), ("max-urls", int), ("max-bytes", int),
                       ("delay", float), ("timeout", float), ("retries", int), ("backoff", float), ("export-every", int)):
        help_text = "Optional cap; supported car sources default to unlimited" if flag in ("max-pages", "max-depth", "max-urls") else None
        crawl.add_argument("--" + flag, type=kind, default=None, help=help_text)
    crawl.add_argument("--user-agent", default=None)
    crawl.add_argument("--verbose", action="store_true")
    listing = commands.add_parser("runs", help="List persisted snapshots and statistics")
    listing.add_argument("--data-dir", type=Path, default=Path("data"))
    exporting = commands.add_parser("export", help="Regenerate snapshot CSV or combine historical snapshots")
    exporting.add_argument("--data-dir", type=Path, default=Path("data"))
    exporting.add_argument("--run-id")
    exporting.add_argument("--output", type=Path, help="Default: data/processed/cars_clean.csv")
    return parser


def run_crawlers(args, checkpoint):
    if args.parallel:
        if args.source != 'all' or args.resume or args.start_url or args.retry_failed:
            raise ValueError('--parallel requires --source all without --resume/--start-url/--retry-failed')
        if args.max_depth is not None or args.max_urls is not None:
            raise ValueError('Parallel mode traverses without depth/queue caps')
        from car_crawler.batch import crawl_parallel
        configure_logging(verbose=args.verbose)
        summary = crawl_parallel(args.data_dir, delay=args.delay if args.delay is not None else 0.5,
                                 resume_latest=args.resume_latest, max_pages=args.max_pages,
                                 settings_overrides={name: getattr(args, name) for name in Settings().to_dict()
                                                     if getattr(args, name, None) is not None})
        print(json.dumps(summary, ensure_ascii=False))
        return 0 if summary['status'] in ('complete', 'paused') else 130 if summary['status'] == 'interrupted' else 2
    if args.resume_latest:
        raise ValueError('--resume-latest requires --parallel --source all')
    if args.resume:
        if args.start_url or args.source == "all":
            raise ValueError("--resume cannot be combined with --start-url or --source all")
        if not re.fullmatch(r"[A-Za-z0-9_-]+", args.resume):
            raise ValueError("Invalid snapshot ID")
        saved = checkpoint.get_run(args.resume)
        if args.source and saved["source"] != args.source:
            raise ValueError("Snapshot source differs from --source")
        names = [saved["source"]]
    else:
        if not args.source:
            raise ValueError("Specify --source " + ", ".join((*SPIDERS, "all")))
        if args.retry_failed:
            raise ValueError("--retry-failed requires --resume")
        if args.source == "all" and args.start_url:
            raise ValueError("Custom --start-url requires a single source")
        names = list(CRAWL_SOURCES) if args.source == "all" else [args.source]
    overrides = {name: getattr(args, name) for name in Settings().to_dict() if getattr(args, name, None) is not None}
    summaries = []
    for source in names:
        settings = replace(Settings.for_source(source, saved["settings"] if args.resume else None), **overrides)
        spider = SPIDERS[source](saved["start_urls"] if args.resume else args.start_url)
        run_id = args.resume or make_run_id()
        configure_logging(args.data_dir / "logs" / f"{source}_{run_id}.log", args.verbose)
        if not args.resume:
            checkpoint.create_run(run_id, source, settings.to_dict(), list(spider.start_urls))
        else:
            spider.prepare_resume(checkpoint, run_id, saved["settings"], settings)
            checkpoint.update_settings(run_id, settings.to_dict())
        if args.retry_failed:
            checkpoint.retry_failed(run_id)
        downloader = Downloader(settings, spider.allowed_hosts)
        summary = Engine(spider, downloader, checkpoint, run_id, settings, args.data_dir).run()
        summaries.append(summary)
        print(json.dumps(summary, ensure_ascii=False))
        if summary["status"] == "interrupted":
            break
    if any(result["status"] == "interrupted" for result in summaries):
        return 130
    return 2 if any(result["status"] == "blocked" or result.get("failed", 0) for result in summaries) else 0


def main(argv=None):
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    if hasattr(sys.stderr, "reconfigure"):
        sys.stderr.reconfigure(encoding="utf-8")
    parser = arguments()
    args = parser.parse_args(argv)
    checkpoint = None
    try:
        with workspace_lock(args.data_dir / "checkpoints" / "crawler.lock"):
            checkpoint = Checkpoint(args.data_dir / "checkpoints" / "crawler.sqlite3")
            if args.command == "crawl":
                return run_crawlers(args, checkpoint)
            if args.command == "runs":
                for run in checkpoint.list_runs():
                    print(json.dumps({**run, **checkpoint.stats(run["run_id"])}, ensure_ascii=False))
                return 0
            if args.run_id:
                checkpoint.get_run(args.run_id)
                export_snapshot(checkpoint, args.run_id, args.data_dir)
            output = export_combined(checkpoint, args.output or args.data_dir / "processed" / "cars_clean.csv", args.run_id)
            print(f"CSV exported: {output}")
            return 0
    except (ValueError, OSError, sqlite3.Error) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1
    finally:
        if checkpoint:
            checkpoint.close()


if __name__ == "__main__":
    raise SystemExit(main())
