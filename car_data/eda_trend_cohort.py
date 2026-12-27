"""Build a compact, verified membership map for the report's EDA train cohort."""

from __future__ import annotations

import argparse
import base64
import csv
import hashlib
import json
from pathlib import Path
import tempfile

from car_data.data import sha256_file


DATASET_ID = "used-cars-v1-cefc90b244c173b6"
SPLIT_ID = "20261220T151559_563401Z"
POLICY_ID = "price-policy-v1-29aa9dcabe7fe87e"


def _ids(path):
    with path.open(encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle)
        if not reader.fieldnames or "observation_id" not in reader.fieldnames:
            raise ValueError(f"Missing observation_id in {path}")
        ids = [row["observation_id"] for row in reader]
    if any(not item for item in ids) or len(ids) != len(set(ids)):
        raise ValueError(f"Missing or duplicate IDs in {path}")
    return ids


def build_cohort(data_dir, output):
    data_dir, output = Path(data_dir).resolve(), Path(output).resolve()
    dataset_dir = data_dir / "datasets" / DATASET_ID
    analysis = data_dir / "analysis" / DATASET_ID
    split_dir = analysis / "duplicate_group_sensitivity" / SPLIT_ID
    policy_dir = analysis / "price_policy_versions" / POLICY_ID
    source = dataset_dir / "observations.csv"
    split_path = split_dir / "split.json"
    view_path = policy_dir / "observations.csv"
    excluded_path = policy_dir / "exclusions.csv"
    manifest = json.loads((dataset_dir / "manifest.json").read_text(encoding="utf-8"))
    split_metadata = json.loads((split_dir / "results.json").read_text(encoding="utf-8"))["metadata"]
    split = json.loads(split_path.read_text(encoding="utf-8"))
    policy = json.loads((policy_dir / "manifest.json").read_text(encoding="utf-8"))
    source_hash = sha256_file(source)
    if (manifest["dataset_id"] != DATASET_ID or split["dataset_id"] != DATASET_ID
            or split_metadata["dataset_id"] != DATASET_ID or policy["dataset_id"] != DATASET_ID
            or source_hash != manifest["artifacts"]["observations.csv"]
            or source_hash != policy["observations_sha256"]
            or source_hash != split_metadata["dataset_observations_sha256"]
            or sha256_file(split_path) != split_metadata["new_split_sha256"]
            or sha256_file(view_path) != policy["artifacts"]["observations.csv"]
            or sha256_file(excluded_path) != policy["artifacts"]["exclusions.csv"]):
        raise ValueError("Dataset, split or price-policy hashes do not match")
    source_ids, view_ids, excluded_ids = _ids(source), set(_ids(view_path)), set(_ids(excluded_path))
    source_set, train, test = set(source_ids), set(split["train"]), set(split["test"])
    if (len(source_ids) != manifest["accepted"] or len(view_ids) != policy["retained_rows"]
            or len(excluded_ids) != policy["excluded_rows"] or view_ids & excluded_ids
            or view_ids | excluded_ids != source_set or train & test or train | test != source_set
            or len(train) != len(split["train"]) or len(test) != len(split["test"])):
        raise ValueError("Dataset, price exclusions and saved split do not form matching partitions")
    selected = train & view_ids
    bits = bytearray((len(source_ids) + 7) // 8)
    for index, observation_id in enumerate(source_ids):
        if observation_id in selected:
            bits[index // 8] |= 1 << (index % 8)
    result = {
        "schema_version": 1, "dataset_id": DATASET_ID, "dataset_sha256": source_hash,
        "split_id": SPLIT_ID, "split_sha256": split_metadata["new_split_sha256"],
        "policy_id": POLICY_ID, "view_sha256": policy["artifacts"]["observations.csv"],
        "row_order_sha256": hashlib.sha256("\n".join(source_ids).encode("utf-8")).hexdigest(),
        "source_rows": len(source_ids), "reviewed_rows": len(view_ids),
        "excluded_rows": len(excluded_ids), "train_rows": len(selected),
        "membership_sha256": hashlib.sha256(bits).hexdigest(),
        "membership_bits_base64": base64.b64encode(bits).decode("ascii"),
    }
    output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile("w", encoding="utf-8", dir=output.parent, delete=False) as handle:
        temporary = Path(handle.name)
        json.dump(result, handle, ensure_ascii=False, separators=(",", ":"))
        handle.write("\n")
    try:
        temporary.replace(output)
    finally:
        temporary.unlink(missing_ok=True)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data-dir", type=Path, default=Path("data"))
    parser.add_argument("--output", type=Path, default=Path("dashboard/dist/data") / f"eda-train-{DATASET_ID}.json")
    args = parser.parse_args()
    result = build_cohort(args.data_dir, args.output)
    print(f"Verified {result['train_rows']} train rows in {args.output}")


if __name__ == "__main__":
    main()
