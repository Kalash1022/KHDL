import csv
import json
import os
from pathlib import Path
import tempfile
import time

from car_crawler.pipelines.normalizer import SCHEMA


RAW_SCHEMA = (*SCHEMA, "price_raw", "mileage_raw", "posted_at_raw", "valid", "errors", "raw_json")


def atomic_csv(path, fields, rows):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = None
    try:
        with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8-sig", newline="", dir=path.parent, delete=False) as handle:
            temporary = handle.name
            writer = csv.DictWriter(handle, fieldnames=fields, extrasaction="ignore")
            writer.writeheader()
            for row in rows:
                writer.writerow({key: json.dumps(value, ensure_ascii=False) if isinstance(value, (dict, list)) else value for key, value in row.items()})
            handle.flush()
            os.fsync(handle.fileno())
        # Windows readers and antivirus scans can briefly deny replacement.
        # Keep the previous complete export intact until replacement succeeds.
        for attempt in range(8):
            try:
                os.replace(temporary, path)
                break
            except PermissionError:
                if attempt == 7:
                    raise
                time.sleep(min(0.1 * 2 ** attempt, 2))
    finally:
        if temporary and os.path.exists(temporary):
            os.unlink(temporary)


def export_snapshot(checkpoint, run_id, data_dir):
    source = checkpoint.get_run(run_id)["source"]
    filename = f"{source}_{run_id}.csv"
    raw_path = Path(data_dir) / "raw" / filename
    clean_path = Path(data_dir) / "processed" / filename

    def raw_rows():
        for raw, _ in checkpoint.iter_items(run_id):
            yield {**raw, "posted_at_raw": raw.get("posted_at"), "valid": True, "errors": "", "raw_json": raw}
        for raw, errors in checkpoint.iter_rejected(run_id):
            yield {**raw, "posted_at_raw": raw.get("posted_at"), "valid": False, "errors": errors, "raw_json": raw}

    atomic_csv(raw_path, RAW_SCHEMA, raw_rows())
    atomic_csv(clean_path, SCHEMA, (item for _, item in checkpoint.iter_items(run_id)))
    return raw_path, clean_path


def export_combined(checkpoint, output, run_id=None):
    def rows():
        runs = [checkpoint.get_run(run_id)] if run_id else checkpoint.list_runs()
        for run in runs:
            for _, item in checkpoint.iter_items(run["run_id"]):
                yield {"snapshot_id": run["run_id"], **item}
    atomic_csv(output, ("snapshot_id", *SCHEMA), rows())
    return Path(output)
