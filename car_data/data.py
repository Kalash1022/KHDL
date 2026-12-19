"""Build immutable, content-addressed ML datasets from crawler raw snapshots."""

import csv
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
import hashlib
from itertools import islice
import json
import logging
from pathlib import Path
import re
import shutil
import subprocess
import tempfile

from car_crawler.core.response import Response
from car_crawler.parsers.bonbanh_parser import BonBanhParser
from car_crawler.parsers.common import ParseError, html
from car_crawler.parsers.description import response_description
from car_crawler.pipelines.description import AUDIT_FIELDS
from car_crawler.pipelines.csv_writer import atomic_csv
from car_crawler.pipelines.normalizer import SCHEMA, SCHEMA_VERSION, normalize_item
from car_crawler.pipelines.validator import validate_item
from car_crawler.pipelines.price import PRICE_AUDIT_FIELDS
from car_crawler.utils.url import normalize_url
from car_crawler.utils.quantity import quantity
from car_data.eda_cleaning import assess_mileage, add_mileage_estimates, add_reference, load_references, REFERENCE_PATH
from car_data.raw_snapshots import COMBINED_RAW_NAME, raw_snapshot_id


ML_SCHEMA_VERSION = 1
PIPELINE_VERSION = 2
LOCAL_TIMEZONE = timezone(timedelta(hours=7))
SAFE_ID = re.compile(r"[A-Za-z0-9_-]+")
EDA_FIELDS = ("mileage_original", "mileage_description", "mileage_status", "mileage_for_analysis",
              "mileage_estimated", "mileage_estimate_n", "mileage_estimate_method",
              "new_car_reference_price", "new_car_reference_date", "new_car_reference_url", "new_car_reference_trim")
ML_FIELDS = (*SCHEMA, *EDA_FIELDS, "snapshot_id", "observation_id", "group_id", "first_seen_at",
             "car_age", "mileage_per_year", "mileage_missing", "engine_capacity_status",
             "source_file", "source_row", "response_file", "quality_flags")
EXCLUDED_FIELDS = (*ML_FIELDS, "reasons", "validation_errors")
POLICY = {"condition": "used", "min_seats": 4, "max_seats": 9,
          "deduplication": "latest_eligible_observation_per_source_listing",
          "timezone": "UTC+07:00", "low_mileage_min_age": 2,
          "low_mileage_below_km": 1000, "mileage_high_annual_review_km": 100000,
          "mileage_high_young_review_km": 500000, "mileage_estimate_min_group": 10,
          "new_car_reference_max_age_days": 30, "price_low_review_vnd": 50000000}


def canonical_json(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False)


def fingerprint(value):
    return hashlib.sha256(canonical_json(value).encode("utf-8")).hexdigest()


def sha256_file(path):
    digest = hashlib.sha256()
    with Path(path).open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def write_json(path, value):
    Path(path).write_text(json.dumps(value, ensure_ascii=False, indent=2, sort_keys=True, allow_nan=False) + "\n", encoding="utf-8")


def observed_time(value):
    """Require an actual offset-aware observation; never substitute today's date."""
    if not isinstance(value, str):
        raise ValueError("crawl_time must be an offset-aware ISO 8601 timestamp")
    result = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if result.tzinfo is None or result.utcoffset() is None:
        raise ValueError("crawl_time must include a timezone offset")
    return result.astimezone(LOCAL_TIMEZONE)


def observation_features(item):
    observed = observed_time(item.get("crawl_time"))
    if not isinstance(item.get("year"), int) or isinstance(item.get("year"), bool):
        raise ValueError("year must be an integer")
    age = observed.year - item["year"]
    if age < 0:
        raise ValueError("year is after observation year")
    mileage = item.get("mileage")
    return {"car_age": age, "mileage_missing": int(mileage is None),
            "mileage_per_year": mileage / age if mileage is not None and age > 0 else None,
            "engine_capacity_status": "not_applicable" if item.get("fuel") == "electric" else
                "known" if item.get("engine_capacity_l") is not None else "missing"}


def implementation_hash():
    root = Path(__file__).resolve().parent.parent
    names = ("car_data/data.py", "car_data/quality.py", "car_crawler/pipelines/vehicle.py",
             "car_crawler/pipelines/normalizer.py", "car_crawler/pipelines/validator.py",
             "car_crawler/pipelines/csv_writer.py", "car_crawler/parsers/bonbanh_parser.py",
             "car_crawler/parsers/common.py", "car_crawler/core/response.py",
             "car_crawler/utils/text.py", "car_crawler/utils/url.py")
    names += ("car_data/raw_snapshots.py", "car_crawler/parsers/description.py", "car_crawler/pipelines/description.py",
              "car_crawler/parsers/oto_parser.py", "car_crawler/parsers/chotot_parser.py",
              "car_crawler/pipelines/price.py", "car_crawler/utils/quantity.py",
              "car_data/eda_cleaning.py", "car_data/reference/new_car_specs.csv")
    # Git can change LF/CRLF on Windows without changing Python's source semantics.
    return fingerprint({name: hashlib.sha256((root / name).read_bytes().replace(b"\r\n", b"\n")).hexdigest()
                        for name in names})


def git_commit():
    try:
        return subprocess.run(["git", "rev-parse", "HEAD"], cwd=Path(__file__).resolve().parent.parent,
                              capture_output=True, text=True, check=True, timeout=5).stdout.strip()
    except (OSError, subprocess.SubprocessError):
        return None


class RawReader:
    def __init__(self, data_dir):
        self.root = Path(data_dir).resolve()
        self.inputs = {}

    def track(self, path):
        path = Path(path).resolve()
        relative = path.relative_to(self.root).as_posix()
        if relative not in self.inputs:
            self.inputs[relative] = {"path": relative, "archived_path": "inputs/" + relative,
                                     "sha256": sha256_file(path), "bytes": path.stat().st_size}
        return relative

    def recover_response(self, raw, snapshot_id):
        """Use only the same archived observation, with hashes in the manifest."""
        source = raw.get("source")
        if source not in ("bonbanh", "chotot", "oto"):
            return None, []
        need_seller = source == "bonbanh" and not raw.get("seller_type")
        if raw.get("description") and not need_seller:
            return None, []
        digest = hashlib.sha256(str(raw.get("url", "")).encode("utf-8")).hexdigest()
        folder = self.root / "raw" / "responses" / source / snapshot_id
        meta = folder / (digest + ".meta.json")
        bodies = [folder / (digest + suffix) for suffix in (".html", ".json") if (folder / (digest + suffix)).is_file()]
        if len(bodies) != 1 or not meta.is_file():
            return None, []
        body = bodies[0]
        body_relative = self.track(body)
        self.track(meta)
        try:
            metadata = json.loads(meta.read_text(encoding="utf-8"))
            if (metadata.get("status") != 200 or
                    normalize_url(metadata.get("url")) != normalize_url(raw.get("url")) or
                    observed_time(metadata.get("fetched_at")) != observed_time(raw.get("crawl_time"))):
                return body_relative, ["archived_response_mismatch"]
            response = Response(metadata["url"], 200, {"Content-Type": metadata.get("content_type", "")}, body.read_bytes(), metadata.get("encoding") or "utf-8",
                                fetched_at=metadata["fetched_at"])
            if not raw.get("description"):
                raw["description"] = response_description(response, source, raw.get("listing_id"))
            if need_seller:
                parsed = BonBanhParser().detail(html(response), response)
                if str(parsed["listing_id"]) != str(raw.get("listing_id")):
                    raw.pop("description", None)
                    return body_relative, ["archived_response_mismatch"]
                if parsed.get("seller_type"):
                    raw["seller_type"] = parsed["seller_type"]
            return body_relative, []
        except (ValueError, TypeError, KeyError, AttributeError, LookupError, ParseError):
            return body_relative, ["archived_response_unreadable"]

    def records(self, run_ids=None):
        for run_id in run_ids or ():
            if not SAFE_ID.fullmatch(run_id):
                raise ValueError("Invalid run ID")
        paths = sorted((self.root / "raw").glob("*.csv"))
        if run_ids:
            paths = [p for p in paths if p.name == COMBINED_RAW_NAME or
                     any(p.stem.endswith("_" + run_id) for run_id in run_ids)]
        if not paths:
            raise ValueError(f"No raw CSV for snapshot {run_ids[0]}" if run_ids else "No crawler raw snapshots found")
        # An empty per-run CSV still represents an existing snapshot. A combined
        # CSV represents only the snapshot IDs actually present in its rows.
        found = {run_id for run_id in run_ids or () if any(
            p.name != COMBINED_RAW_NAME and p.stem.endswith("_" + run_id) for p in paths)}
        for path in paths:
            relative = self.track(path)
            with path.open(encoding="utf-8-sig", newline="") as handle:
                reader = csv.DictReader(handle)
                if not reader.fieldnames or "raw_json" not in reader.fieldnames:
                    raise ValueError(f"{relative}: expected a crawler raw CSV with raw_json")
                for index, row in enumerate(reader, start=2):
                    raw, reasons, details = {}, [], []
                    try:
                        raw = json.loads(row["raw_json"])
                        if not isinstance(raw, dict):
                            raise ValueError("raw_json must be an object")
                    except (ValueError, TypeError) as exc:
                        raw = {key: row.get(key) or None for key in SCHEMA}
                        reasons.append("invalid_raw_json")
                        details.append(str(exc))
                    source = str(raw.get("source") or row.get("source") or "")
                    snapshot_id = raw_snapshot_id(path, row, source)
                    if run_ids and snapshot_id not in run_ids:
                        continue
                    found.add(snapshot_id)
                    raw["source"] = source
                    response_file, flags = self.recover_response(raw, snapshot_id) if not reasons else (None, [])
                    provenance = {"snapshot_id": snapshot_id, "source_file": relative, "source_row": index,
                                  "response_file": response_file, "quality_flags": flags}
                    if path.name == COMBINED_RAW_NAME and row.get("first_seen_at"):
                        first = observed_time(row["first_seen_at"])
                        if first > observed_time(raw.get("crawl_time")):
                            raise ValueError(f"{relative}:{index}: first_seen_at is after crawl_time")
                        provenance["first_seen_at"] = first.isoformat()
                    yield raw, provenance, reasons, details
        for run_id in run_ids or ():
            if run_id not in found:
                raise ValueError(f"No raw CSV for snapshot {run_id}")


def normalized_record(raw, provenance, reasons, details):
    try:
        observed = observed_time(raw.get("crawl_time"))
    except (ValueError, TypeError, OverflowError):
        observed = None
        reasons.append("invalid_crawl_time")
    try:
        item = normalize_item(raw)
        # normalize_item defaults to now for live crawling. Historical datasets never do.
        item["crawl_time"] = raw.get("crawl_time") or None
        errors = validate_item(item, raw, reference_year=observed.year if observed else 1886)
        if errors:
            reasons.append("invalid_record")
            details.extend(errors)
    except (ValueError, TypeError, OverflowError):
        item = {key: None for key in SCHEMA}
        for key in ("source", "listing_id", "url", "crawl_time"):
            item[key] = str(raw[key]) if raw.get(key) is not None else None
        reasons.append("normalization_error")
    item.update(provenance)
    item["quality_flags"].extend(item.get("_price_flags", []))
    if item.get("_price_requires_review"):
        reasons.append("price_needs_review")
    if item.get("price") is not None and 0 < item["price"] < POLICY["price_low_review_vnd"]:
        item["quality_flags"].append("price_low_review")
    for event in item.get("_description_audit", []):
        action = "filled" if event["action"] == "filled_zero" else event["action"]
        item["quality_flags"].append(f'description_{action}_{event["field"]}')
    supplied = raw.get("mileage") if raw.get("mileage") is not None else raw.get("mileage_raw")
    item["mileage_original"] = quantity(supplied, "mileage")
    mileage_claims = [event.get("description_value") for event in item.get("_description_audit", [])
                      if event.get("field") == "mileage" and isinstance(event.get("description_value"), int)]
    item["mileage_description"] = mileage_claims[0] if len(set(mileage_claims)) == 1 else None
    item["observation_id"] = fingerprint([item["snapshot_id"], item.get("source"), str(item.get("listing_id")),
                                           item["source_file"], item["source_row"]])
    item["group_id"] = fingerprint([item.get("source"), str(item.get("listing_id"))]) if item.get("listing_id") else None
    if item.get("condition") != "used":
        reasons.append("not_used" if item.get("condition") == "new" else "condition_unknown")
    if item.get("seats") is None:
        reasons.append("seats_unknown")
    elif not isinstance(item["seats"], int) or not 4 <= item["seats"] <= 9:
        reasons.append("seats_out_of_scope")
    if observed and isinstance(item.get("year"), int):
        if item["year"] > observed.year:
            reasons.append("year_after_observation")
        else:
            item.update(observation_features(item))
            if (item["car_age"] >= POLICY["low_mileage_min_age"] and item.get("mileage") is not None
                    and item["mileage"] < POLICY["low_mileage_below_km"]):
                item["quality_flags"].append("older_vehicle_low_mileage")
    item["mileage_status"] = assess_mileage(item)
    if item["mileage_status"] == "zero_unverified":
        item["quality_flags"].append("mileage_zero_unverified")
    if item["mileage_status"] in ("high_annual_review", "high_young_review"):
        item["quality_flags"].append("mileage_high_review")
    if item.get("engine_capacity_l") is not None and not 0.5 <= item["engine_capacity_l"] <= 8:
        item["quality_flags"].append("engine_capacity_review")
    item["mileage_for_analysis"] = item.get("mileage") if item["mileage_status"] in ("observed", "observed_young") else None
    item["reasons"] = list(dict.fromkeys(reasons))
    item["validation_errors"] = details
    return item, observed


def verify_dataset(folder, *, raw_archives_only=False):
    """Verify artifacts and archives; CSV cleanup can limit its archive recheck.

    Normal preparation and quality checks rehash every input. Raw consolidation
    rechecks the CSV backups it will rely on while retaining response archives.
    """
    folder = Path(folder)
    manifest = json.loads((folder / "manifest.json").read_text(encoding="utf-8"))
    if manifest.get("ml_schema_version") != ML_SCHEMA_VERSION:
        raise ValueError("Unsupported ML dataset schema version")
    recipe_keys = ("ml_schema_version", "crawler_schema_version", "pipeline_version",
                   "implementation_sha256", "policy", "inputs")
    if "selected_snapshot_ids" in manifest:
        recipe_keys += ("selected_snapshot_ids",)
    digest = fingerprint({key: manifest[key] for key in recipe_keys})
    if manifest.get("fingerprint") != digest or manifest.get("dataset_id") != "used-cars-v1-" + digest[:16]:
        raise ValueError("Dataset manifest fingerprint mismatch")
    for name in ("observations.csv", "excluded.csv"):
        expected = manifest.get("artifacts", {}).get(name)
        if not expected or sha256_file(folder / name) != expected:
            raise ValueError(f"Dataset artifact hash mismatch: {name}")
    for name in ("description_audit.csv", "price_audit.csv", "new_car_specs.csv"):
        if name in manifest.get("artifacts", {}):
            if sha256_file(folder / name) != manifest["artifacts"][name]:
                raise ValueError(f"Dataset artifact hash mismatch: {name}")
    resolved_folder = folder.resolve()
    def archived_inputs():
        for source in manifest["inputs"]:
            if raw_archives_only and not (source["path"].startswith("raw/") and source["path"].endswith(".csv")):
                continue
            if source.get("archived_path"):
                yield source

    def check_archive(source):
        archive = (resolved_folder / source["archived_path"]).resolve()
        archive.relative_to(resolved_folder)
        if sha256_file(archive) != source["sha256"]:
            raise ValueError(f"Archived input hash mismatch: {source['path']}")

    # Limit outstanding work so large crawls do not allocate a future per input.
    sources = iter(archived_inputs())
    with ThreadPoolExecutor(max_workers=8) as pool:
        while batch := list(islice(sources, 256)):
            list(pool.map(check_archive, batch))
    return manifest


def prepare_data(data_dir=Path("data"), run_ids=None):
    logger = logging.getLogger(__name__)
    reader = RawReader(data_dir)
    observations, first_seen = [], {}
    for raw, provenance, reasons, details in reader.records(run_ids):
        item, observed = normalized_record(raw, provenance, reasons, details)
        observations.append((item, observed))
        if len(observations) % 5000 == 0:
            logger.info("Prepared %s raw observations", len(observations))
        if observed and item["group_id"]:
            key = item["group_id"]
            first = observed_time(item["first_seen_at"]) if item.get("first_seen_at") else observed
            first_seen[key] = min(first_seen.get(key, first), first, observed)
    # Pick the latest eligible observation without treating similar cars as duplicates.
    selected = {}
    for item, observed in sorted(observations, key=lambda pair: (
            pair[1] or datetime.min.replace(tzinfo=LOCAL_TIMEZONE), pair[0]["observation_id"]), reverse=True):
        if item["group_id"] in first_seen:
            item["first_seen_at"] = first_seen[item["group_id"]].isoformat()
        if not item["reasons"]:
            if item["group_id"] in selected:
                item["reasons"].append("duplicate_listing")
            else:
                selected[item["group_id"]] = item
    accepted = sorted(selected.values(), key=lambda item: (item["source"], item["listing_id"]))
    excluded = sorted((item for item, _ in observations if item["reasons"]), key=lambda item: item["observation_id"])
    add_mileage_estimates(accepted)
    references = load_references()
    for item in accepted:
        add_reference(item, references)
    sources = sorted(reader.inputs.values(), key=lambda item: item["path"])
    logger.info("Normalized %s observations; checking %s inputs", len(observations), len(sources))
    # Refuse to publish a dataset assembled while a crawler rewrote its raw exports.
    for source in sources:
        if sha256_file(reader.root / source["path"]) != source["sha256"]:
            raise ValueError(f"Input changed during preparation: {source['path']}; retry after crawling finishes")
    recipe = {"ml_schema_version": ML_SCHEMA_VERSION, "crawler_schema_version": SCHEMA_VERSION,
              "pipeline_version": PIPELINE_VERSION, "implementation_sha256": implementation_hash(),
              "policy": POLICY, "inputs": sources}
    if run_ids:
        recipe["selected_snapshot_ids"] = sorted(set(run_ids))
    digest = fingerprint(recipe)
    dataset_id = "used-cars-v1-" + digest[:16]
    output_root = reader.root / "datasets"
    output_root.mkdir(parents=True, exist_ok=True)
    destination = output_root / dataset_id
    if destination.exists():
        manifest = verify_dataset(destination)
        if manifest.get("fingerprint") != digest:
            raise ValueError("Dataset ID collision")
        return destination
    with tempfile.TemporaryDirectory(prefix=".building-", dir=output_root) as temporary:
        staging = Path(temporary)
        # Crawler exports can grow on resume. Freeze exactly the inputs used by this version.
        for archive_index, source in enumerate(sources, start=1):
            archive = staging / source["archived_path"]
            archive.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(reader.root / source["path"], archive)
            if sha256_file(archive) != source["sha256"]:
                raise ValueError(f"Input changed while archiving: {source['path']}; retry after crawling finishes")
            if archive_index % 2000 == 0:
                logger.info("Archived and verified %s/%s inputs", archive_index, len(sources))
        atomic_csv(staging / "observations.csv", ML_FIELDS, accepted)
        atomic_csv(staging / "excluded.csv", EXCLUDED_FIELDS, excluded)
        audit = ({"observation_id": item["observation_id"], "source": item.get("source"),
                  "listing_id": item.get("listing_id"), "source_file": item.get("source_file"),
                  "response_file": item.get("response_file"), **event}
                 for item, _ in observations for event in item.get("_description_audit", []))
        atomic_csv(staging / "description_audit.csv", AUDIT_FIELDS, audit)
        price_audit = ({"observation_id": item["observation_id"], "source": item.get("source"),
                        "listing_id": item.get("listing_id"), "source_file": item.get("source_file"),
                        "response_file": item.get("response_file"), **event}
                       for item, _ in observations for event in item.get("_price_audit", []))
        atomic_csv(staging / "price_audit.csv", PRICE_AUDIT_FIELDS, price_audit)
        shutil.copyfile(REFERENCE_PATH, staging / "new_car_specs.csv")
        manifest = {**recipe, "dataset_id": dataset_id, "fingerprint": digest, "git_commit": git_commit(),
                    "input_observations": len(observations), "accepted": len(accepted), "excluded": len(excluded),
                    "snapshot_ids": sorted({item["snapshot_id"] for item, _ in observations}),
                    "artifacts": {name: sha256_file(staging / name) for name in ("observations.csv", "excluded.csv", "description_audit.csv", "price_audit.csv", "new_car_specs.csv")}}
        write_json(staging / "manifest.json", manifest)
        logger.info("Verifying completed dataset: %s accepted, %s excluded", len(accepted), len(excluded))
        from car_data.quality import write_quality
        write_quality(staging)
        staging.rename(destination)
    return destination
