"""Consolidate raw observations only after a complete dataset has been verified."""

import csv
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import tempfile
import time

from car_crawler.pipelines.csv_writer import RAW_SCHEMA, atomic_csv
from car_crawler.storage.lock import workspace_lock
from car_data.data import fingerprint, observed_time, sha256_file, verify_dataset, write_json
from car_data.raw_snapshots import COMBINED_RAW_NAME, PROVENANCE_FIELDS, raw_snapshot_id


def compact_raw(data_dir, dataset_dir):
    """Keep the prepared dataset's eligible observations, otherwise the latest raw.

    Original CSVs must already be frozen in the verified dataset. The consolidated
    file is checked and published before any original CSV is removed. Responses
    and checkpoint history are preserved.
    """
    root = Path(data_dir).resolve()
    dataset = Path(dataset_dir).resolve()
    dataset.relative_to(root / "datasets")
    with workspace_lock(root / "checkpoints" / "crawler.lock"):
        return _compact_locked(root, dataset)


def _compact_locked(root, dataset):
    manifest = verify_dataset(dataset, raw_archives_only=True)
    try:
        quality = json.loads((dataset / "quality.json").read_text(encoding="utf-8"))
    except (OSError, ValueError) as error:
        raise ValueError("Dataset processing is not complete: quality report unavailable") from error
    if any(quality.get(key) != manifest[key] for key in ("dataset_id", "input_observations", "accepted", "excluded")):
        raise ValueError("Dataset quality report does not match its processed artifacts")
    if manifest.get("selected_snapshot_ids"):
        raise ValueError("Process all raw snapshots before consolidation, without --run-id")
    raw_dir = root / "raw"
    paths = sorted(raw_dir.glob("*.csv"))
    if not paths:
        raise ValueError("No raw CSV files to consolidate")
    inputs = {item["path"]: item for item in manifest["inputs"]
              if item["path"].startswith("raw/") and item["path"].endswith(".csv")}
    if set(inputs) != {path.relative_to(root).as_posix() for path in paths}:
        raise ValueError("Process all current raw CSV files before consolidation")
    for path in paths:
        if path.is_symlink() or path.resolve().parent != raw_dir.resolve():
            raise ValueError("Raw CSV must be a regular file inside the raw directory")
        item = inputs[path.relative_to(root).as_posix()]
        if (sha256_file(path) != item["sha256"] or not item.get("archived_path")
                or sha256_file(dataset / item["archived_path"]) != item["sha256"]):
            raise ValueError("Raw CSV changed or its prepared archive is unavailable")

    with (dataset / "observations.csv").open(encoding="utf-8-sig", newline="") as stream:
        accepted = {(row["source"], row["listing_id"]): (row["source_file"], int(row["source_row"]))
                    for row in csv.DictReader(stream)}
    selected, first_seen, latest = {}, {}, {}
    fields = list(RAW_SCHEMA)
    total = 0
    for path in paths:
        relative = path.relative_to(root).as_posix()
        with path.open(encoding="utf-8-sig", newline="") as stream:
            reader = csv.DictReader(stream)
            for field in reader.fieldnames or ():
                if field not in fields:
                    fields.append(field)
            for index, row in enumerate(reader, start=2):
                total += 1
                raw = json.loads(row["raw_json"])
                if not isinstance(raw, dict):
                    raise ValueError("Cannot consolidate a raw_json value that is not an object")
                source = str(raw.get("source") or row.get("source") or "").strip()
                identifier = str(raw.get("listing_id") or row.get("listing_id") or "").strip()
                if not source or not identifier:
                    raise ValueError("Cannot safely deduplicate a raw record without source and listing ID")
                snapshot = raw_snapshot_id(path, row, source)
                observed = observed_time(raw.get("crawl_time"))
                first = observed_time(row["first_seen_at"]) if row.get("first_seen_at") else observed
                if first > observed:
                    raise ValueError("First-seen time cannot be after the observation")
                key = (source, identifier)
                first_seen[key] = min(first_seen.get(key, first), first)
                identity = fingerprint([snapshot, source, identifier, relative, index])
                order = (observed, identity)
                latest[key] = max(latest.get(key, order), order)
                preferred = accepted.get(key) == (relative, index)
                rank = (preferred, *order)
                if key not in selected or rank > selected[key][0]:
                    row.update(source=source, listing_id=identifier, snapshot_id=snapshot,
                               original_source_file=row.get("original_source_file") or relative,
                               original_source_row=row.get("original_source_row") or str(index))
                    selected[key] = (rank, row)
    if len(accepted) != sum(value[0][0] for value in selected.values()):
        raise ValueError("Consolidation did not preserve every prepared observation")
    for field in PROVENANCE_FIELDS:
        if field not in fields:
            fields.append(field)
    for key, (_, row) in selected.items():
        row["first_seen_at"] = first_seen[key].isoformat()

    processed = root / "processed"
    processed.mkdir(parents=True, exist_ok=True)
    destination = raw_dir / COMBINED_RAW_NAME
    report_path = processed / "raw_consolidation.json"
    with tempfile.TemporaryDirectory(prefix=".compact-", dir=processed) as temporary:
        staged = Path(temporary) / COMBINED_RAW_NAME
        atomic_csv(staged, fields, (selected[key][1] for key in sorted(selected)))
        seen = set()
        with staged.open(encoding="utf-8-sig", newline="") as stream:
            for row in csv.DictReader(stream):
                key = (row["source"], row["listing_id"])
                if key in seen or key not in selected or row["raw_json"] != selected[key][1]["raw_json"]:
                    raise ValueError("Consolidated CSV failed its content or uniqueness check")
                if row["snapshot_id"] != selected[key][1]["snapshot_id"]:
                    raise ValueError("Consolidated CSV lost its snapshot provenance")
                seen.add(key)
        if seen != set(selected):
            raise ValueError("Consolidated CSV is missing observations")
        # Recheck every input immediately before publication/deletion.
        for path in paths:
            if sha256_file(path) != inputs[path.relative_to(root).as_posix()]["sha256"]:
                raise ValueError("Raw input changed during consolidation")
        digest = sha256_file(staged)
        report = {"status": "verified", "dataset_id": manifest["dataset_id"],
                  "created_at": datetime.now(timezone.utc).isoformat(),
                  "input_files": len(paths), "input_rows": total, "output_rows": len(selected),
                  "duplicates_removed": total - len(selected),
                  "policy": "latest_eligible_observation_else_latest_raw_per_source_listing",
                  "eligible_fallbacks": sum(value[0][0] and value[0][1:] != latest[key]
                                            for key, value in selected.items()),
                  "output": destination.relative_to(root).as_posix(), "sha256": digest,
                  "originals_archived_in": dataset.relative_to(root).as_posix() + "/inputs/raw",
                  "verification": {"dataset_artifacts": True, "raw_csv_archives": True,
                                   "html_archives_rehashed": False},
                  "deleted_files": []}
        write_json(report_path, report)
        os.replace(staged, destination)
        if sha256_file(destination) != digest:
            raise ValueError("Published raw CSV failed verification; original files have been retained")
        for path in paths:
            if path == destination:
                continue
            for attempt in range(8):
                try:
                    path.unlink()
                    break
                except PermissionError:
                    if attempt == 7:
                        raise
                    time.sleep(min(0.1 * 2 ** attempt, 2))
            report["deleted_files"].append(path.name)
        report["status"] = "completed"
        report["output_bytes"] = destination.stat().st_size
        write_json(report_path, report)
    return report
