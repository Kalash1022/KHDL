"""Snapshot metadata shared by individual and consolidated crawler CSVs."""

import re


COMBINED_RAW_NAME = "all_sources.csv"
PROVENANCE_FIELDS = ("snapshot_id", "original_source_file", "original_source_row", "first_seen_at")


def raw_snapshot_id(path, row, source):
    if path.name == COMBINED_RAW_NAME:
        snapshot = row.get("snapshot_id") or ""
    else:
        prefix = str(source) + "_"
        snapshot = path.stem[len(prefix):] if source and path.stem.startswith(prefix) else ""
    if not re.fullmatch(r"[A-Za-z0-9_-]+", snapshot):
        raise ValueError(f"{path.name}: cannot identify snapshot from source and metadata")
    return snapshot
