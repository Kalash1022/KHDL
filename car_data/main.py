"""Standalone data preparation CLI; no model training or inference dependencies."""

import argparse
import csv
import json
from pathlib import Path
import sys

from car_data.data import SAFE_ID, prepare_data
from car_data.quality import write_quality


def main(argv=None):
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    for name in ("prepare-data", "quality", "eda"):
        command = commands.add_parser(name)
        command.add_argument("--data-dir", type=Path, default=Path("data"))
        if name == "prepare-data":
            command.add_argument("--run-id", action="append")
        else:
            command.add_argument("--dataset-id", required=True)
    dashboard = commands.add_parser("dashboard", help="Export verified datasets and open a local dashboard server")
    dashboard.add_argument("--data-dir", type=Path, default=Path("data"))
    dashboard.add_argument("--output-dir", type=Path, help="Static frontend directory (default: dashboard/dist)")
    dashboard.add_argument("--port", type=int, default=8501)
    dashboard.add_argument("--export-only", action="store_true", help="Export JSON snapshots without starting the server")
    compact = commands.add_parser("compact-raw", help="Consolidate raw CSVs after preparing and verifying all inputs")
    compact.add_argument("--data-dir", type=Path, default=Path("data"))
    compact.add_argument("--dataset-id", required=True)
    args = parser.parse_args(argv)
    try:
        if args.command == "compact-raw":
            if not SAFE_ID.fullmatch(args.dataset_id):
                raise ValueError("Invalid dataset ID")
            from car_data.compact import compact_raw
            result = compact_raw(args.data_dir, args.data_dir / "datasets" / args.dataset_id)
            print(json.dumps(result, ensure_ascii=False, indent=2))
            return 0
        if args.command == "dashboard":
            from car_data.dashboard import DEFAULT_OUTPUT_DIR, export_dashboard, prepare_dashboard_startup, serve_dashboard
            if not 1 <= args.port <= 65535:
                raise ValueError("Port must be between 1 and 65535")
            output_dir = args.output_dir or DEFAULT_OUTPUT_DIR
            if args.export_only:
                index, mode = export_dashboard(args.data_dir, output_dir), "verified_source_datasets"
            else:
                index, mode = prepare_dashboard_startup(args.data_dir, output_dir)
            print(json.dumps({"mode": mode, "output_dir": str(output_dir.resolve()), "datasets": len(index["datasets"]),
                              "default_dataset_id": index["default_dataset_id"]}, ensure_ascii=False, indent=2), flush=True)
            if not args.export_only:
                serve_dashboard(output_dir, args.port, args.data_dir)
            return 0
        if args.command == "prepare-data":
            folder = prepare_data(args.data_dir, args.run_id)
        else:
            if not SAFE_ID.fullmatch(args.dataset_id):
                raise ValueError("Invalid dataset ID")
            folder = args.data_dir.resolve() / "datasets" / args.dataset_id
        if args.command == "eda":
            from car_data.eda import explore
            print(json.dumps(explore(folder, args.data_dir / "analysis"), ensure_ascii=False, indent=2))
        else:
            report = write_quality(folder)
            print(json.dumps({"dataset_id": report["dataset_id"], "path": str(folder),
                              "input": report["input_observations"], "accepted": report["accepted"],
                              "excluded": report["excluded"], "excluded_by_reason": report["excluded_by_reason"],
                              "review_flags": report["review_flags"]}, ensure_ascii=False, indent=2))
        return 0
    except (OSError, ValueError, TypeError, KeyError, csv.Error) as error:
        print(f"Error: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
