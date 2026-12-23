"""Preview auditable target-price decisions for an existing immutable dataset.

The reviewed decisions are scoped to individual observations, not listing IDs
across time. Keyword matches are only review signals, never proof for exclusion.
This module writes a preview and does not change any dataset or model.
"""

import csv
import hashlib
import json
import os
import tempfile
from collections import Counter
from decimal import Decimal, InvalidOperation
from pathlib import Path

from car_crawler.pipelines.csv_writer import atomic_csv
from car_data.data import SAFE_ID, sha256_file, write_json


REVIEW_CATEGORIES = {
    "tin_cho_thue": "rental_listing",
    "gia_tra_truoc": "down_payment_or_debt",
    "gia_mau_thuan": "sale_price_conflict",
    "ban_hoac_thue_chua_ro": "ambiguous_sale_or_rental",
    "gia_thue_gop_chua_ro": "ambiguous_rental_or_installment",
    "khong_phai_tin_ban_xe": "not_a_car_sale",
}
SIGNALS = ("rental", "down_payment", "periodic_payment", "old_conflict_flag",
           "old_ambiguous_flag", "old_low_price_flag", "old_corrected_flag")
FIELDS = ("observation_id", "source", "listing_id", "price_vnd", "url", "crawl_time",
          "decision", "reason", "evidence", "evidence_origin", "signals")


def _read_csv(path):
    with path.open(encoding="utf-8-sig", newline="") as handle:
        rows = list(csv.DictReader(handle))
    result = {}
    for row in rows:
        key = row.get("observation_id")
        if not key or key in result:
            raise ValueError(f"Missing or duplicate observation ID in {path.name}")
        result[key] = row
    return result


def _price(value):
    try:
        result = Decimal(str(value))
        return result if result.is_finite() else None
    except (InvalidOperation, ValueError):
        return None


def assess_observation(row, candidate=None, reviewed=None):
    """Return a decision; only human-reviewed evidence or invalid price excludes.

    'retain_unverified' is not proof of correctness. Conflicting manual evidence
    remains a temporary exclusion, never an automatic correction.
    """
    price = _price(row.get("price"))
    flags = [name for name in SIGNALS if candidate and candidate.get(name) == "True"]
    decision, reason, evidence, origin = "retain_unverified", "no_reviewed_issue", "", ""
    if price is None or price <= 0:
        decision, reason = "proposed_exclude", "missing_or_nonpositive_price"
    elif reviewed:
        category = reviewed.get("category")
        if category not in REVIEW_CATEGORIES or not reviewed.get("evidence", "").strip():
            raise ValueError("Unknown review category or missing evidence")
        decision, reason = "proposed_exclude", REVIEW_CATEGORIES[category]
        evidence, origin = reviewed["evidence"], reviewed.get("origin", "")
    elif candidate:
        decision, reason = "needs_review", "unverified_price_signal"
        evidence, origin = candidate.get("evidence_keyword", ""), "automated_scan"
    return {"observation_id": row["observation_id"], "source": row["source"],
            "listing_id": row["listing_id"], "price_vnd": row.get("price", ""),
            "url": row.get("url", ""), "crawl_time": row.get("crawl_time", ""),
            "decision": decision, "reason": reason, "evidence": evidence,
            "evidence_origin": origin, "signals": "|".join(flags)}


def _check_identity(row, evidence, price_field):
    if any(row.get(key) != evidence.get(key) for key in ("observation_id", "source", "listing_id", "url")):
        raise ValueError("Review/scan observation identity mismatch")
    actual, reference = row.get("price"), evidence.get(price_field)
    actual_number, reference_number = _price(actual), _price(reference)
    if (actual_number != reference_number or
            (actual_number is None and str(actual or "") != str(reference or ""))):
        raise ValueError("Review/scan price mismatch")


def preview_price_policy(data_dir, dataset_id):
    """Check provenance and write a reversible preview under analysis/ only."""
    if not SAFE_ID.fullmatch(dataset_id):
        raise ValueError("Invalid dataset ID")
    root = Path(data_dir).resolve()
    dataset = root / "datasets" / dataset_id
    scan = root / "analysis" / dataset_id / "price_review_scan"
    output = root / "analysis" / dataset_id / "price_policy_preview"
    manifest = json.loads((dataset / "manifest.json").read_text(encoding="utf-8"))
    scan_meta = json.loads((scan / "summary.json").read_text(encoding="utf-8"))
    review_meta = json.loads((scan / "manual_review_summary.json").read_text(encoding="utf-8"))
    observations = dataset / "observations.csv"
    obs_hash = sha256_file(observations)
    if (manifest["dataset_id"] != dataset_id or scan_meta["dataset_id"] != dataset_id
            or manifest["artifacts"]["observations.csv"] != obs_hash
            or scan_meta["observations_sha256"] != obs_hash):
        raise ValueError("Observation hash or dataset ID mismatch")
    candidates_path = scan / "candidates.csv"
    reviewed_path = scan / "reviewed_proposed_exclusion_subset.csv"
    if sha256_file(candidates_path) != scan_meta["candidates_sha256"]:
        raise ValueError("Candidate scan hash mismatch")
    if sha256_file(reviewed_path) != review_meta["subset_sha256"]:
        raise ValueError("Manual review hash mismatch")
    candidates, reviews, rows = map(_read_csv, (candidates_path, reviewed_path, observations))
    if len(rows) != manifest["accepted"] or len(candidates) != scan_meta["counts"]["any_candidate"]:
        raise ValueError("Dataset or candidate count mismatch")
    if len(reviews) != review_meta["reviewed_unique_subset"] or not set(reviews) <= set(rows) or not set(candidates) <= set(rows):
        raise ValueError("Review IDs or counts do not match dataset")
    for key, evidence in candidates.items():
        _check_identity(rows[key], evidence, "price_vnd")
    for key, evidence in reviews.items():
        _check_identity(rows[key], evidence, "price_vnd")
    decisions = [assess_observation(row, candidates.get(key), reviews.get(key)) for key, row in rows.items()]
    output.mkdir(parents=True, exist_ok=True)
    audit = output / "decisions.csv"
    atomic_csv(audit, FIELDS, decisions)
    counts = Counter(row["decision"] for row in decisions)
    reasons = Counter(row["reason"] for row in decisions if row["decision"] == "proposed_exclude")
    result = {"dataset_id": dataset_id, "observations_sha256": obs_hash,
              "candidates_sha256": scan_meta["candidates_sha256"], "review_sha256": review_meta["subset_sha256"],
              "decisions_sha256": sha256_file(audit), "total": len(decisions),
              "decisions": dict(sorted(counts.items())), "proposed_exclusion_reasons": dict(sorted(reasons.items())),
              "limitations": ["Preview only: no dataset, train/test split or model is modified.",
                              "Only manually reviewed observations and missing/nonpositive prices are proposed for exclusion.",
                              "Keyword matches require review; records without a signal are not verified clean.",
                              "Decisions apply only to the exact archived observations, not newer versions of listings."],
              "output_dir": str(output)}
    write_json(output / "summary.json", result)
    return result


def apply_price_policy(data_dir, dataset_id):
    """Create a new analysis CSV view; never revisit excluded source observations.

    This is not a prepared dataset: there are no recomputed features, split, model,
    dashboard entry, or copies of archived raw data. Existing outputs are immutable.
    """
    preview = preview_price_policy(data_dir, dataset_id)
    root = Path(data_dir).resolve()
    source = root / "datasets" / dataset_id / "observations.csv"
    decisions_file = root / "analysis" / dataset_id / "price_policy_preview" / "decisions.csv"
    if sha256_file(source) != preview["observations_sha256"] or sha256_file(decisions_file) != preview["decisions_sha256"]:
        raise ValueError("Input changed while creating the price policy view")
    decisions = _read_csv(decisions_file)
    code_hash = sha256_file(Path(__file__))
    identity = {"dataset_id": dataset_id, "observations_sha256": preview["observations_sha256"],
                "review_sha256": preview["review_sha256"], "candidates_sha256": preview["candidates_sha256"],
                "policy_sha256": code_hash, "policy_version": 1}
    version = hashlib.sha256(json.dumps(identity, sort_keys=True).encode("utf-8")).hexdigest()[:16]
    parent = root / "analysis" / dataset_id / "price_policy_versions"
    destination = parent / ("price-policy-v1-" + version)
    parent.mkdir(parents=True, exist_ok=True)
    if destination.exists():
        raise ValueError(f"Price policy view already exists: {destination}")
    with source.open(encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle)
        fields = reader.fieldnames
        rows = list(reader)
    if not fields or len(rows) != len(decisions) or {row["observation_id"] for row in rows} != set(decisions):
        raise ValueError("Decisions do not match source observations")
    retained, removed = [], []
    for row in rows:
        decision = decisions[row["observation_id"]]
        _check_identity(row, decision, "price_vnd")
        if decision["decision"] == "proposed_exclude":
            removed.append(decision)
        elif decision["decision"] in ("needs_review", "retain_unverified"):
            retained.append(row)
        else:
            raise ValueError("Invalid price policy decision")
    with tempfile.TemporaryDirectory(prefix=".price-policy-", dir=parent) as temp:
        tmp = Path(temp)
        filtered = tmp / "observations.csv"
        exclusions = tmp / "exclusions.csv"
        atomic_csv(filtered, fields, retained)
        atomic_csv(exclusions, FIELDS, removed)
        if sha256_file(source) != preview["observations_sha256"] or sha256_file(decisions_file) != preview["decisions_sha256"]:
            raise ValueError("Input changed while writing the price policy view")
        result = {**identity, "view_id": destination.name, "input_rows": len(rows),
                  "retained_rows": len(retained), "excluded_rows": len(removed),
                  "review_queue_retained": preview["decisions"].get("needs_review", 0),
                  "exclusion_reasons": preview["proposed_exclusion_reasons"],
                  "preview_decisions_sha256": preview["decisions_sha256"],
                  "artifacts": {"observations.csv": sha256_file(filtered), "exclusions.csv": sha256_file(exclusions)},
                  "limitations": ["This view is not a prepared dataset, split, or model.",
                                  "Undetermined keyword matches remain and require review.",
                                  "Rows are removed only from the exact input observations; no older version is substituted."],
                  "output_dir": str(destination)}
        write_json(tmp / "manifest.json", result)
        os.rename(tmp, destination)
    return result
