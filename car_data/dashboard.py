"""Export verified, read-only dataset snapshots and serve the local dashboard."""

from collections import Counter
import csv
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import hmac
import json
import math
import re
from pathlib import Path
import statistics
import sqlite3
import tempfile
from urllib.parse import urlsplit, parse_qs

from car_crawler.pipelines.normalizer import SCHEMA
from car_crawler.pipelines.description import description_summary
from car_crawler.pipelines.price import price_summary
from car_data.data import EDA_FIELDS, ML_FIELDS, ML_SCHEMA_VERSION, SAFE_ID, fingerprint, observed_time, sha256_file


DEFAULT_OUTPUT_DIR = Path(__file__).resolve().parent.parent / "dashboard" / "dist"
INTEGER_FIELDS = {"year", "price", "mileage", "seats", "car_age", "mileage_missing", "source_row", "mileage_original", "mileage_description", "mileage_for_analysis", "mileage_estimate_n", "new_car_reference_price"}
FLOAT_FIELDS = {"engine_capacity_l", "mileage_per_year", "mileage_estimated"}
LIST_FIELDS = {"quality_flags", "reasons", "validation_errors"}
EXPORT_FIELDS = tuple(field for field in ML_FIELDS if field != "image")
RECIPE_KEYS = ("ml_schema_version", "crawler_schema_version", "pipeline_version",
               "implementation_sha256", "policy", "inputs")
COMPACT_MANIFEST_FIELDS = ("dataset_id", "accepted", "excluded", "input_observations", "snapshot_ids",
                           "policy", "ml_schema_version", "pipeline_version", "fingerprint", "artifacts")


def _available_alternative_models(result_path, dataset_id, report):
    """Only expose fixed-name models tied to the original training artifacts."""
    meta = report.get("metadata", {})
    folder = result_path.parent.parent / "alternative_models"
    available = {}
    for kind in ("ridge", "xgboost"):
        try:
            info = json.loads((folder / f"{kind}.json").read_text(encoding="utf-8"))
            path = folder / f"{kind}.joblib"
            split = result_path.with_name("split.json")
            if (info["dataset_id"] == dataset_id and info["model_kind"] == kind
                    and info["dataset_sha256"] == meta["dataset_observations_sha256"]
                    and info["split_sha256"] == meta["split_sha256"] == sha256_file(split)
                    and info["original_results_sha256"] == sha256_file(result_path)
                    and info["original_code_sha256"] == meta["code_sha256"]
                    and info["train_rows"] == meta["train"]
                    and info["model_sha256"] == sha256_file(path)):
                available[kind] = {"training_device": info["training_device"], "train_rows": info["train_rows"]}
        except (OSError, ValueError, TypeError, KeyError):
            continue
    return available


def _supplemental_model_reports(result_path, dataset_id, report):
    """Load optional reports only when their provenance matches the displayed model."""
    root = result_path.parent.parent
    metadata = report.get("metadata", {})
    statuses = {"rq1": "missing", "rq2": "missing", "duplicate_review": "missing", "sensitivity": "missing"}
    result = {"supplemental_status": statuses}

    def read(path):
        def reject_constant(value):
            raise ValueError("Non-finite JSON number")
        value = json.loads(path.read_text(encoding="utf-8"), parse_constant=reject_constant)
        if not isinstance(value, dict):
            raise ValueError("Expected JSON object")
        return value

    def matches_file(path, digest):
        return bool(digest and path.is_file() and sha256_file(path) == digest)

    split_hash = metadata.get("split_sha256")
    dataset_hash = metadata.get("dataset_observations_sha256")
    split_ok = matches_file(result_path.with_name("split.json"), split_hash)
    review_csv = result_path.with_name("cross_split_72_manual_review.csv")

    rq1_path = root / "rq1_extended" / "rq1_extended.json"
    if rq1_path.is_file():
        try:
            data = read(rq1_path)
            if (data.get("dataset_id") == dataset_id and dataset_hash and data.get("dataset_sha256") == dataset_hash
                    and split_ok and data.get("original_split_sha256") == split_hash
                    and data.get("original_results_sha256") == sha256_file(result_path)):
                result["rq1_extended"] = data
                statuses["rq1"] = "available"
            else:
                statuses["rq1"] = "stale"
        except (OSError, ValueError, TypeError):
            statuses["rq1"] = "invalid"

    rq2_path = root / "rq2_extended" / "rq2_extended.json"
    if rq2_path.is_file():
        try:
            data = read(rq2_path)
            if (data.get("dataset_id") == dataset_id and dataset_hash and data.get("dataset_sha256") == dataset_hash
                    and split_ok and data.get("split_sha256") == split_hash
                    and data.get("results_sha256") == sha256_file(result_path)
                    and data.get("model_sha256") == metadata.get("model_sha256")
                    and matches_file(result_path.with_name("model.joblib"), data.get("model_sha256"))
                    and matches_file(result_path.with_name("test_predictions.csv"), data.get("predictions_sha256"))):
                result["rq2_extended"] = data
                statuses["rq2"] = "available"
            else:
                statuses["rq2"] = "stale"
        except (OSError, ValueError, TypeError):
            statuses["rq2"] = "invalid"

    review_path = result_path.with_name("cross_split_72_manual_review_summary.json")
    if review_path.is_file():
        try:
            data = read(review_path)
            if (data.get("dataset_id") == dataset_id and split_ok and data.get("split_sha256") == split_hash
                    and matches_file(review_csv, data.get("review_csv_sha256"))):
                result["duplicate_review"] = data
                statuses["duplicate_review"] = "available"
            else:
                statuses["duplicate_review"] = "stale"
        except (OSError, ValueError, TypeError):
            statuses["duplicate_review"] = "invalid"

    folder = root / "duplicate_group_sensitivity"
    if folder.is_dir():
        runs = sorted((p for p in folder.iterdir() if p.is_dir() and not p.is_symlink()
                       and re.fullmatch(r"\d{8}T\d{6}_\d{6}Z", p.name)), reverse=True)
        for run in runs:
            candidate = run / "results.json"
            if not candidate.is_file():
                continue
            try:
                data = read(candidate)
                meta = data["metadata"]
                valid = (meta.get("dataset_id") == dataset_id and dataset_hash
                         and meta.get("dataset_observations_sha256") == dataset_hash
                         and split_ok and meta.get("old_split_sha256") == split_hash
                         and matches_file(review_csv, meta.get("review_sha256"))
                         and matches_file(run / "split.json", meta.get("new_split_sha256"))
                         and data["old_results"]["test"] == report["rq2"]["test_selected"]
                         and data["old_results"]["selected_model"] == report["rq2"]["selected_model"]
                         and isinstance(data["fixed_test_sensitivity"], dict)
                         and isinstance(data["new_split_rq2"], dict))
                if valid:
                    data["run_id"] = run.name
                    result["sensitivity"] = data
                    statuses["sensitivity"] = "available"
                    break
                statuses["sensitivity"] = "stale"
            except (OSError, ValueError, TypeError, KeyError, AttributeError):
                statuses["sensitivity"] = "invalid"
    return result


def typed_value(field, value):
    """Preserve zero, missing values, IDs, and JSON arrays without imputation."""
    if field in LIST_FIELDS:
        parsed = json.loads(value) if value not in (None, "") else []
        if not isinstance(parsed, list) or any(not isinstance(item, str) for item in parsed):
            raise ValueError(f"Expected a JSON string array in {field}")
        return parsed
    if value in (None, ""):
        return None
    if field in INTEGER_FIELDS:
        return int(value)
    if field in FLOAT_FIELDS:
        number = float(value)
        if not math.isfinite(number):
            raise ValueError(f"Non-finite number in {field}")
        return number
    return value


def _read_typed_rows(path, excluded=False):
    fields = (*ML_FIELDS, "reasons", "validation_errors") if excluded else ML_FIELDS
    with Path(path).open(encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle)
        if not reader.fieldnames or not (set(fields) - set(EDA_FIELDS)).issubset(reader.fieldnames):
            raise ValueError(f"Missing dataset columns in {path.name}")
        return [{field: typed_value(field, row.get(field)) for field in fields} for row in reader]


def _verify_artifacts(folder):
    """Check the recipe and the two served CSVs once, without rehashing archives.

    This is deliberately narrower than verify_dataset: the dashboard does not read
    archived crawler inputs. It never claims to revalidate those archived inputs.
    """
    manifest = json.loads((folder / "manifest.json").read_text(encoding="utf-8"))
    if manifest.get("ml_schema_version") != ML_SCHEMA_VERSION:
        raise ValueError("Unsupported ML dataset schema version")
    keys = (*RECIPE_KEYS, "selected_snapshot_ids") if "selected_snapshot_ids" in manifest else RECIPE_KEYS
    digest = fingerprint({key: manifest[key] for key in keys})
    dataset_id = manifest.get("dataset_id")
    if (manifest.get("fingerprint") != digest or dataset_id != "used-cars-v1-" + digest[:16]
            or folder.name != dataset_id):
        raise ValueError("Dataset manifest fingerprint mismatch")
    for name in ("observations.csv", "excluded.csv"):
        expected = manifest.get("artifacts", {}).get(name)
        if not expected or sha256_file(folder / name) != expected:
            raise ValueError(f"Dataset artifact hash mismatch: {name}")
    for name in ("description_audit.csv", "price_audit.csv", "new_car_specs.csv"):
        if name in manifest.get("artifacts", {}):
            if sha256_file(folder / name) != manifest["artifacts"][name]:
                raise ValueError(f"Dataset artifact hash mismatch: {name}")
    return manifest


def _counts(rows, field):
    return dict(sorted(Counter(str(row[field]) if row.get(field) not in (None, "") else "unknown"
                               for row in rows).items()))


def _missingness(rows):
    return {field: {"count": sum(row.get(field) in (None, "") for row in rows),
                    "fraction": sum(row.get(field) in (None, "") for row in rows) / len(rows) if rows else None}
            for field in SCHEMA}


def _quality(manifest, rows, excluded):
    summaries = {}
    for field in ("price", "mileage", "year", "car_age", "engine_capacity_l", "seats"):
        effective = "mileage_for_analysis" if field == "mileage" and rows and any(row.get("mileage_status") for row in rows) else field
        values = [row[effective] for row in rows if row.get(effective) is not None]
        summaries[field] = ({"count": len(values), "min": min(values), "max": max(values),
                             "mean": statistics.mean(values), "median": statistics.median(values)}
                            if values else {"count": 0})
    observed = [observed_time(row["crawl_time"]) for row in rows]
    return {"dataset_id": manifest["dataset_id"], "input_observations": len(rows) + len(excluded),
            "inputs_archived": all(source.get("archived_path") for source in manifest["inputs"]),
            "accepted": len(rows), "excluded": len(excluded), "policy": manifest["policy"],
            "distinct_listings": len({(row["source"], row["listing_id"]) for row in rows}),
            "distinct_groups": len({row["group_id"] for row in rows}),
            "excluded_by_reason": dict(sorted(Counter(reason for row in excluded for reason in row["reasons"]).items())),
            "review_flags": dict(sorted(Counter(flag for row in rows for flag in row["quality_flags"] if not flag.startswith(("description_filled_", "price_corrected_"))).items())),
            "description_recovery": description_summary(rows),
            "mileage_review": {"status": _counts(rows, "mileage_status"),
                               "estimated": sum(row.get("mileage_estimated") is not None for row in rows)},
            "price_checks": price_summary(rows + excluded),
            "missingness": _missingness(rows), "input_missingness": _missingness(rows + excluded),
            "coverage": {field: _counts(rows, field) for field in
                         ("source", "brand", "model", "year", "location", "body_type", "seats", "fuel", "seller_type")},
            "numeric_summary": summaries,
            "observation_time": {"min": min(observed).isoformat() if observed else None,
                                 "max": max(observed).isoformat() if observed else None},
            "verification": {"manifest_fingerprint": True, "dataset_artifacts": True,
                             "archived_inputs_rehashed": False},
            "limitations": ["Prices are listing asking prices, not transaction prices.",
                            "No model has been trained or evaluated.",
                            "Groups identify source/listing IDs; cross-listing vehicle matching is not implemented.",
                            "The sample does not establish complete market coverage or a causal relationship.",
                            "Electric engine capacity is not applicable; a missing CSV cell is not an engine size of zero."]}


def _safe_row(row, excluded=False):
    fields = (*EXPORT_FIELDS, "reasons", "validation_errors") if excluded else EXPORT_FIELDS
    result = {field: row[field] for field in fields}
    if result.get("url"):
        try:
            url = urlsplit(result["url"])
            if url.scheme not in ("https", "http") or not url.netloc or url.username or url.password:
                result["url"] = None
        except ValueError:
            result["url"] = None
    return result


def load_dataset(folder):
    """Read and validate a dataset; never write or alter the source files."""
    folder = Path(folder).resolve()
    manifest = _verify_artifacts(folder)
    rows = _read_typed_rows(folder / "observations.csv")
    excluded = _read_typed_rows(folder / "excluded.csv", excluded=True)
    if (len(rows) != manifest["accepted"] or len(excluded) != manifest["excluded"]
            or len(rows) + len(excluded) != manifest["input_observations"]):
        raise ValueError("Dataset row counts do not match manifest")
    quality = _quality(manifest, rows, excluded)
    return {"schema_version": 1, "id": manifest["dataset_id"],
            "manifest": {field: manifest[field] for field in COMPACT_MANIFEST_FIELDS},
            "quality": quality, "rows": [_safe_row(row) for row in rows],
            "excluded_rows": [_safe_row(row, excluded=True) for row in excluded]}


def _summary(dataset):
    quality, manifest = dataset["quality"], dataset["manifest"]
    return {"id": dataset["id"], "accepted": quality["accepted"],
            "input_observations": quality["input_observations"], "excluded": quality["excluded"],
            "mileage_screening": "mileage_high_annual_review_km" in manifest.get("policy", {}),
            "snapshot_count": len(manifest["snapshot_ids"]), "snapshot_ids": manifest["snapshot_ids"],
            "observation_time": quality["observation_time"], "sources": list(quality["coverage"]["source"]),
            "brand_count": len([key for key in quality["coverage"]["brand"] if key != "unknown"]),
            "location_count": len([key for key in quality["coverage"]["location"] if key != "unknown"]),
            "median_price": quality["numeric_summary"]["price"].get("median"),
            "median_age": quality["numeric_summary"]["car_age"].get("median")}


def _write_atomic_json(path, value):
    text = json.dumps(value, ensure_ascii=False, separators=(",", ":"), allow_nan=False) + "\n"
    with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=path.parent,
                                     prefix=".dashboard-", suffix=".tmp", delete=False) as handle:
        temporary = Path(handle.name)
        handle.write(text)
    try:
        temporary.replace(path)
    finally:
        temporary.unlink(missing_ok=True)


def _dashboard_roots(data_dir, output_dir):
    data_root, output_root = Path(data_dir).resolve(), Path(output_dir).resolve()
    if output_root.is_relative_to(data_root) or data_root.is_relative_to(output_root):
        raise ValueError("Dashboard output must be separate from the source data directory and its ancestors")
    return data_root, output_root


def _dataset_folders(data_root):
    dataset_root = data_root / "datasets"
    if not dataset_root.is_dir():
        if dataset_root.exists():
            raise ValueError("Expected a dataset directory")
        return []
    folders = sorted(folder for folder in dataset_root.iterdir()
                     if folder.is_dir() and not folder.name.startswith(".")
                     and (folder / "manifest.json").exists())
    if any(not SAFE_ID.fullmatch(folder.name) for folder in folders):
        raise ValueError("Invalid source dataset ID")
    return folders


def export_dashboard(data_dir=Path("data"), output_dir=DEFAULT_OUTPUT_DIR):
    """Export all complete dataset versions; no raw CSV/HTML or contacts are copied."""
    data_root, output_root = _dashboard_roots(data_dir, output_dir)
    folders = _dataset_folders(data_root)
    if not folders:
        raise ValueError("No complete datasets found; run prepare-data first")
    # Validate every dataset before changing any previously exported file.
    datasets = [load_dataset(folder) for folder in folders]
    summaries = [_summary(dataset) for dataset in datasets]
    summaries.sort(key=lambda item: (item["observation_time"]["max"] or "", item["snapshot_count"], item["mileage_screening"],
                                     item["input_observations"], item["id"]), reverse=True)
    index = {"schema_version": 1, "default_dataset_id": summaries[0]["id"], "datasets": summaries}
    destination = output_root / "data"
    destination.mkdir(parents=True, exist_ok=True)
    for dataset in datasets:
        _write_atomic_json(destination / (dataset["id"] + ".json"), dataset)
    _write_atomic_json(destination / "index.json", index)
    return index


def _reject_json_constant(value):
    raise ValueError(f"Non-finite JSON value: {value}")


def _bundle_object(path):
    value = json.loads(path.read_text(encoding="utf-8"), parse_constant=_reject_json_constant)
    if not isinstance(value, dict):
        raise ValueError(f"Expected a JSON object in packaged snapshot: {path.name}")
    return value


def _validate_bundle_row(row, excluded=False):
    fields = {*EXPORT_FIELDS, "reasons", "validation_errors"} if excluded else set(EXPORT_FIELDS)
    if not isinstance(row, dict) or not (fields - set(EDA_FIELDS)).issubset(row) or not set(row).issubset(fields):
        raise ValueError("Packaged snapshot has missing or unexpected row fields")
    for field, value in row.items():
        if field in LIST_FIELDS:
            if not isinstance(value, list) or any(not isinstance(item, str) for item in value):
                raise ValueError(f"Invalid packaged array: {field}")
        elif value is not None:
            if field in INTEGER_FIELDS:
                if type(value) is not int:
                    raise ValueError(f"Invalid packaged integer: {field}")
            elif field in FLOAT_FIELDS:
                if type(value) not in (float, int) or not math.isfinite(value):
                    raise ValueError(f"Invalid packaged number: {field}")
            elif not isinstance(value, str):
                raise ValueError(f"Invalid packaged text: {field}")


def load_packaged_index(output_dir=DEFAULT_OUTPUT_DIR):
    """Validate the bundled snapshot format, without claiming fresh CSV verification.

    These JSONs were produced by a previous verified export. Without source CSVs,
    startup checks structure and consistency only; it never fabricates sources or
    rewrites the packaged files.
    """
    output_root = Path(output_dir).resolve()
    snapshots = (output_root / "data").resolve()
    snapshots.relative_to(output_root)
    index_path = (snapshots / "index.json").resolve()
    if index_path.parent != snapshots:
        raise ValueError("Packaged index must stay within dashboard/data")
    index = _bundle_object(index_path)
    if type(index.get("schema_version")) is not int or index["schema_version"] != 1:
        raise ValueError("Unsupported packaged dashboard schema")
    summaries, seen = index.get("datasets"), set()
    if not isinstance(summaries, list) or not summaries:
        raise ValueError("Packaged dashboard must contain at least one dataset")
    for summary in summaries:
        dataset_id = summary.get("id") if isinstance(summary, dict) else None
        if not isinstance(dataset_id, str) or not SAFE_ID.fullmatch(dataset_id) or dataset_id in seen:
            raise ValueError("Invalid or duplicate packaged dataset ID")
        seen.add(dataset_id)
        path = (snapshots / (dataset_id + ".json")).resolve()
        if path.parent != snapshots:
            raise ValueError("Packaged snapshot must stay within dashboard/data")
        dataset = _bundle_object(path)
        if type(dataset.get("schema_version")) is not int or dataset["schema_version"] != 1 or dataset.get("id") != dataset_id:
            raise ValueError("Packaged snapshot schema or ID mismatch")
        manifest, quality = dataset.get("manifest"), dataset.get("quality")
        rows, excluded = dataset.get("rows"), dataset.get("excluded_rows")
        if (not isinstance(manifest, dict) or not isinstance(quality, dict)
                or not isinstance(rows, list) or not isinstance(excluded, list)
                or manifest.get("dataset_id") != dataset_id or quality.get("dataset_id") != dataset_id
                or manifest.get("ml_schema_version") != ML_SCHEMA_VERSION
                or not isinstance(manifest.get("policy"), dict)):
            raise ValueError("Invalid packaged snapshot structure")
        for key, expected in (("accepted", len(rows)), ("excluded", len(excluded)), ("input_observations", len(rows) + len(excluded))):
            if any(type(container.get(key)) is not int or container[key] != expected for container in (manifest, quality, summary)):
                raise ValueError("Packaged snapshot row counts do not match")
        ids = manifest.get("snapshot_ids")
        if not isinstance(ids, list) or any(not isinstance(item, str) or not SAFE_ID.fullmatch(item) for item in ids):
            raise ValueError("Invalid packaged crawl snapshot IDs")
        for row in rows:
            _validate_bundle_row(row)
        for row in excluded:
            _validate_bundle_row(row, excluded=True)
        try:
            expected_summary = _summary(dataset)
        except (KeyError, TypeError, AttributeError) as exc:
            raise ValueError("Invalid packaged snapshot summary") from exc
        if summary != expected_summary:
            raise ValueError("Packaged snapshot and index summaries do not match")
    if index.get("default_dataset_id") not in seen:
        raise ValueError("Packaged default dataset ID is not listed")
    return index


def prepare_dashboard_startup(data_dir=Path("data"), output_dir=DEFAULT_OUTPUT_DIR):
    """Prefer source datasets; only a source-free clone may use bundled snapshots."""
    data_root, output_root = _dashboard_roots(data_dir, output_dir)
    if _dataset_folders(data_root):
        return export_dashboard(data_root, output_root), "verified_source_datasets"
    return load_packaged_index(output_root), "packaged_snapshot"


class DashboardHandler(SimpleHTTPRequestHandler):
    def __init__(self, *args, jobs=None, **kwargs):
        self.jobs = jobs
        super().__init__(*args, **kwargs)

    def _json(self, code, value):
        body = json.dumps(value, ensure_ascii=False, allow_nan=False).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _local_origin(self):
        hosts = self.headers.get_all("Host", [])
        if len(hosts) != 1:
            return False
        try:
            host = urlsplit("//" + hosts[0])
            if (host.hostname not in {"127.0.0.1", "localhost"} or host.port != self.server.server_port
                    or host.username or host.password or host.path or host.query or host.fragment):
                return False
            origin = self.headers.get("Origin")
            if origin:
                parsed = urlsplit(origin)
                if (parsed.scheme != "http" or parsed.hostname != host.hostname or parsed.port != host.port
                        or parsed.username or parsed.password or parsed.path or parsed.query or parsed.fragment):
                    return False
            return self.headers.get("Sec-Fetch-Site", "same-origin") in {"same-origin", "none"}
        except ValueError:
            return False

    def do_GET(self):
        if not urlsplit(self.path).path.startswith("/api/"):
            return super().do_GET()
        if not self._local_origin():
            return self._json(403, {"error": "API requires the same local origin"})
        path = urlsplit(self.path).path
        if path == "/api/model/results" and self.jobs is not None:
            dataset_id = parse_qs(urlsplit(self.path).query).get("dataset_id", [""])[0]
            if not SAFE_ID.fullmatch(dataset_id):
                return self._json(400, {"error": "Invalid dataset ID"})
            result = self.jobs.data_dir / "analysis" / dataset_id / "modeling" / "results.json"
            if not result.is_file():
                return self._json(404, {"error": "Dataset này chưa có kết quả mô hình."})
            try:
                report = json.loads(result.read_text(encoding="utf-8"))
                review = result.with_name("review_metrics.json")
                if review.is_file():
                    report["review"] = json.loads(review.read_text(encoding="utf-8"))
                report.update(_supplemental_model_reports(result, dataset_id, report))
                report["available_alternative_models"] = _available_alternative_models(result, dataset_id, report)
                return self._json(200, report)
            except (OSError, ValueError) as exc:
                return self._json(400, {"error": str(exc)})
        if path != "/api/crawler/state" or self.jobs is None:
            return self._json(404, {"error": "Unknown API endpoint"})
        return self._json(200, self.jobs.state())

    def do_POST(self):
        if not self._local_origin():
            return self._json(403, {"error": "API requires the same local origin"})
        if self.jobs is None or not hmac.compare_digest(self.headers.get("X-Dashboard-Token", "").encode("utf-8"), self.jobs.token.encode("utf-8")):
            return self._json(403, {"error": "Missing or invalid dashboard token"})
        from car_data.dashboard_jobs import JobBusyError
        try:
            endpoints = {"/api/crawler/start": self.jobs.start, "/api/crawler/stop": self.jobs.stop,
                         "/api/crawler/prepare": self.jobs.prepare}
            path = urlsplit(self.path).path
            action = endpoints.get(path)
            if action is None and path != "/api/model/predict":
                return self._json(404, {"error": "Unknown API endpoint"})
            if self.headers.get("Transfer-Encoding"):
                raise ValueError("Chunked request bodies are not supported")
            if len(self.headers.get_all("Content-Length", [])) != 1:
                raise ValueError("Expected exactly one Content-Length header")
            length = int(self.headers.get("Content-Length", "-1"))
            if length < 0 or length > 4096:
                raise ValueError("Request body must be between 0 and 4096 bytes")
            if self.headers.get("Content-Type", "").split(";", 1)[0].strip().lower() != "application/json":
                raise ValueError("Expected application/json")
            self.connection.settimeout(5)
            payload = json.loads(self.rfile.read(length).decode("utf-8"))
            if path == "/api/model/predict":
                dataset_id = payload.get("dataset_id", "")
                if not isinstance(dataset_id, str) or not SAFE_ID.fullmatch(dataset_id):
                    raise ValueError("Invalid dataset ID")
                model_path = self.jobs.data_dir / "analysis" / dataset_id / "modeling" / "model.joblib"
                if not model_path.is_file():
                    raise ValueError("Dataset này chưa có mô hình.")
                result_path = model_path.with_name("results.json")
                if not result_path.is_file():
                    raise ValueError("Kết quả huấn luyện chưa hoàn tất.")
                result = json.loads(result_path.read_text(encoding="utf-8"))
                if result.get("metadata", {}).get("model_sha256") != sha256_file(model_path):
                    raise ValueError("Mô hình không khớp với kết quả huấn luyện.")
                model_kind = payload.get("model_kind", "selected")
                if model_kind != "selected":
                    if not isinstance(model_kind, str) or model_kind not in ("ridge", "xgboost"):
                        raise ValueError("Mô hình không hợp lệ.")
                    if model_kind not in _available_alternative_models(result_path, dataset_id, result):
                        raise ValueError("Mô hình chưa sẵn sàng hoặc không khớp với dataset.")
                    model_path = result_path.parent.parent / "alternative_models" / f"{model_kind}.joblib"
                from car_data.modeling import predict_vehicle
                return self._json(200, predict_vehicle(model_path, payload))
            job = action(payload)
            return self._json(200 if action == self.jobs.stop else 202, {"job": job})
        except JobBusyError as exc:
            return self._json(409, {"error": str(exc)})
        except (OSError, ValueError, TypeError, KeyError, sqlite3.Error) as exc:
            return self._json(400, {"error": str(exc)})

    def do_OPTIONS(self):
        return self._json(403, {"error": "Cross-origin API access is disabled"})

    def list_directory(self, path):
        self.send_error(404, "Directory listing is disabled")
        return None

    def end_headers(self):
        self.send_header("Cache-Control", "no-cache")
        self.send_header("X-Content-Type-Options", "nosniff")
        super().end_headers()


def serve_dashboard(output_dir=DEFAULT_OUTPUT_DIR, port=8501, data_dir=Path("data")):
    output_root = Path(output_dir).resolve()
    if not (output_root / "index.html").is_file():
        raise ValueError(f"Dashboard frontend is missing: {output_root / 'index.html'}")
    if not 1 <= port <= 65535:
        raise ValueError("Port must be between 1 and 65535")
    from car_data.dashboard_jobs import DashboardJobs
    jobs = DashboardJobs(data_dir, output_root)
    handler = partial(DashboardHandler, directory=str(output_root), jobs=jobs)
    try:
        with ThreadingHTTPServer(("127.0.0.1", port), handler) as server:
            print(f"Dashboard: http://127.0.0.1:{port}/  (Ctrl+C to stop)", flush=True)
            try:
                server.serve_forever()
            except KeyboardInterrupt:
                print("\nStopping dashboard; waiting for active job to save its progress...", flush=True)
    finally:
        jobs.close()
