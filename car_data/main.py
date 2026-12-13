"""Run the local vehicle data dashboard."""

import argparse
import json
from pathlib import Path
import sys


def main(argv=None):
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    dashboard = commands.add_parser("dashboard", help="Export datasets and open a local dashboard server")
    dashboard.add_argument("--data-dir", type=Path, default=Path("data"))
    dashboard.add_argument("--output-dir", type=Path)
    dashboard.add_argument("--port", type=int, default=8501)
    dashboard.add_argument("--export-only", action="store_true")
    eda = commands.add_parser("eda", help="Export descriptive statistics and plots for a verified dataset")
    eda.add_argument("--data-dir", type=Path, default=Path("data"))
    eda.add_argument("--dataset-id", required=True)
    args = parser.parse_args(argv)
    try:
        if args.command == "eda":
            from car_data.data import SAFE_ID
            from car_data.eda import explore

            if not SAFE_ID.fullmatch(args.dataset_id):
                raise ValueError("Invalid dataset ID")
            folder = args.data_dir.resolve() / "datasets" / args.dataset_id
            print(json.dumps(explore(folder, args.data_dir / "analysis"), ensure_ascii=False, indent=2))
            return 0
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
    except (OSError, ValueError, TypeError, KeyError) as error:
        print(f"Error: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
