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
    for name in ("prepare-data", "quality", "eda", "rq1", "rq2"):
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
    model = commands.add_parser("model-analysis", help="Train and evaluate asking-price research models")
    model.add_argument("--data-dir", type=Path, default=Path("data"))
    model.add_argument("--dataset-id", required=True)
    model.add_argument("--device", choices=("cpu", "cuda"), default="cpu")
    sensitivity = commands.add_parser("duplicate-sensitivity", help="Retrain and compare reviewed duplicate-aware splits")
    sensitivity.add_argument("--data-dir", type=Path, default=Path("data"))
    sensitivity.add_argument("--dataset-id", required=True)
    sensitivity.add_argument("--device", choices=("cpu", "cuda"), default="cpu")
    review = commands.add_parser("model-review", help="Run temporal and price-sensitivity checks")
    review.add_argument("--data-dir", type=Path, default=Path("data"))
    review.add_argument("--dataset-id", required=True)
    rq1_review = commands.add_parser("rq1-review", help="Extend the RQ1 association and shape analysis")
    rq1_review.add_argument("--data-dir", type=Path, default=Path("data"))
    rq1_review.add_argument("--dataset-id", required=True)
    rq2_review = commands.add_parser("rq2-review", help="Analyze saved prediction errors without retraining")
    rq2_review.add_argument("--data-dir", type=Path, default=Path("data"))
    rq2_review.add_argument("--dataset-id", required=True)
    alternatives = commands.add_parser("fit-alternatives", help="Fit Ridge and XGBoost on the original training split")
    alternatives.add_argument("--data-dir", type=Path, default=Path("data"))
    alternatives.add_argument("--dataset-id", required=True)
    alternatives.add_argument("--device", choices=("cpu", "cuda"), default="cpu")
    price_policy = commands.add_parser("price-policy-preview", help="Preview reviewed price decisions without changing a dataset")
    price_policy.add_argument("--data-dir", type=Path, default=Path("data"))
    price_policy.add_argument("--dataset-id", required=True)
    price_apply = commands.add_parser("price-policy-apply", help="Create an immutable filtered CSV from reviewed price decisions")
    price_apply.add_argument("--data-dir", type=Path, default=Path("data"))
    price_apply.add_argument("--dataset-id", required=True)
    compact = commands.add_parser("compact-raw", help="Consolidate raw CSVs after preparing and verifying all inputs")
    compact.add_argument("--data-dir", type=Path, default=Path("data"))
    compact.add_argument("--dataset-id", required=True)
    args = parser.parse_args(argv)
    try:
        if args.command in ("rq1", "rq2"):
            if not SAFE_ID.fullmatch(args.dataset_id):
                raise ValueError("Invalid dataset ID")
            result_path = args.data_dir.resolve() / "analysis" / args.dataset_id / "modeling" / "results.json"
            result = json.loads(result_path.read_text(encoding="utf-8"))
            print(json.dumps(result[args.command], ensure_ascii=False, indent=2), flush=True)
            return 0
        if args.command == "model-review":
            from car_data.model_review import run_review
            print(json.dumps(run_review(args.data_dir, args.dataset_id), ensure_ascii=False, indent=2), flush=True)
            return 0
        if args.command == "rq1-review":
            from car_data.rq1_extended import run_rq1_review
            path, result = run_rq1_review(args.data_dir, args.dataset_id)
            print(json.dumps({"output_dir": str(path), "results": result}, ensure_ascii=False, indent=2), flush=True)
            return 0
        if args.command == "rq2-review":
            from car_data.rq2_review import run_rq2_review
            path, result = run_rq2_review(args.data_dir, args.dataset_id)
            print(json.dumps({"output_dir": str(path), "results": result}, ensure_ascii=False, indent=2), flush=True)
            return 0
        if args.command == "fit-alternatives":
            from car_data.alternative_models import fit_alternatives
            print(json.dumps(fit_alternatives(args.data_dir, args.dataset_id, args.device), ensure_ascii=False, indent=2), flush=True)
            return 0
        if args.command == "price-policy-preview":
            from car_data.price_policy import preview_price_policy
            print(json.dumps(preview_price_policy(args.data_dir, args.dataset_id), ensure_ascii=False, indent=2), flush=True)
            return 0
        if args.command == "price-policy-apply":
            from car_data.price_policy import apply_price_policy
            print(json.dumps(apply_price_policy(args.data_dir, args.dataset_id), ensure_ascii=False, indent=2), flush=True)
            return 0
        if args.command == "model-analysis":
            from car_data.modeling import run_analysis
            report = run_analysis(args.data_dir, args.dataset_id, device=args.device)
            print(json.dumps(report, ensure_ascii=False, indent=2), flush=True)
            return 0
        if args.command == "duplicate-sensitivity":
            from car_data.duplicate_sensitivity import run_sensitivity
            path, result = run_sensitivity(args.data_dir, args.dataset_id, device=args.device)
            print(json.dumps({"output_dir": str(path), "results": result}, ensure_ascii=False, indent=2), flush=True)
            return 0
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
