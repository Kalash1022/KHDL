"""Read-only dashboard export checks; run with python -m unittest discover -s tests."""

from contextlib import redirect_stderr, redirect_stdout
import csv
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from car_data.dashboard import export_dashboard, load_dataset, load_packaged_index, typed_value
from car_data.data import EXCLUDED_FIELDS, ML_FIELDS, ML_SCHEMA_VERSION, POLICY, fingerprint, sha256_file
from car_data.main import main


class DashboardTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.root = Path(self.temporary.name)
        self.data = self.root / "source"
        self.output = self.root / "site"

    def tearDown(self):
        self.temporary.cleanup()

    def make_dataset(self, snapshot="run1", observed="2026-11-12T01:00:00+07:00"):
        recipe = {"ml_schema_version": ML_SCHEMA_VERSION, "crawler_schema_version": 2,
                  "pipeline_version": 2, "implementation_sha256": "test-source-hash",
                  "policy": POLICY,
                  "inputs": [{"path": f"raw/bonbanh_{snapshot}.csv", "archived_path": "inputs/not-read.csv",
                              "sha256": "test-input-hash", "bytes": 10}]}
        digest = fingerprint(recipe)
        dataset_id = "used-cars-v1-" + digest[:16]
        folder = self.data / "datasets" / dataset_id
        folder.mkdir(parents=True)
        row = {field: "" for field in ML_FIELDS}
        row.update(source="bonbanh", listing_id="000123", title="Xe Toyota 2020", brand="Toyota", model="Vios",
                   year="2020", price="600000000", mileage="0", fuel="electric", seats="5", car_age="6",
                   condition="used", engine_capacity_status="not_applicable", mileage_per_year="0.0",
                   mileage_missing="0", crawl_time=observed, first_seen_at=observed,
                   snapshot_id=snapshot, group_id="group1", observation_id="obs1", source_row="2",
                   source_file=f"raw/bonbanh_{snapshot}.csv", location="Hà Nội", image="https://example.test/image.jpg",
                   url="https://example.test/car/123", quality_flags='["older_vehicle_low_mileage"]')
        excluded = {**row, "listing_id": "000124", "observation_id": "obs2", "mileage": "", "mileage_missing": "1",
                    "mileage_per_year": "", "quality_flags": "[]", "reasons": '["duplicate_listing"]',
                    "validation_errors": "[]"}
        for name, fields, values in (("observations.csv", ML_FIELDS, [row]),
                                     ("excluded.csv", EXCLUDED_FIELDS, [excluded])):
            with (folder / name).open("w", encoding="utf-8", newline="") as handle:
                writer = csv.DictWriter(handle, fields)
                writer.writeheader()
                writer.writerows(values)
        manifest = {**recipe, "dataset_id": dataset_id, "fingerprint": digest,
                    "accepted": 1, "excluded": 1, "input_observations": 2, "snapshot_ids": [snapshot],
                    "artifacts": {name: sha256_file(folder / name) for name in ("observations.csv", "excluded.csv")}}
        (folder / "manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
        # Dashboard quality must be computed from verified CSVs, never trust this file.
        (folder / "quality.json").write_text('{"accepted":9999}', encoding="utf-8")
        return folder

    def test_types_nulls_zero_flags_and_allowlist(self):
        folder = self.make_dataset()
        before = {path.name: path.read_bytes() for path in folder.iterdir()}
        payload = load_dataset(folder)
        row, excluded = payload["rows"][0], payload["excluded_rows"][0]
        self.assertEqual(row["listing_id"], "000123")
        self.assertIsInstance(row["price"], int)
        self.assertEqual(row["mileage"], 0)
        self.assertEqual(row["mileage_missing"], 0)
        self.assertIsNone(row["engine_capacity_l"])
        self.assertEqual(row["engine_capacity_status"], "not_applicable")
        self.assertEqual(row["quality_flags"], ["older_vehicle_low_mileage"])
        self.assertIsNone(excluded["mileage"])
        self.assertEqual(excluded["mileage_missing"], 1)
        self.assertEqual(excluded["reasons"], ["duplicate_listing"])
        self.assertNotIn("image", row)
        self.assertNotIn("inputs", payload["manifest"])
        self.assertEqual(payload["quality"]["accepted"], 1)
        self.assertEqual(payload["quality"]["missingness"]["mileage"]["count"], 0)
        self.assertFalse(payload["quality"]["verification"]["archived_inputs_rehashed"])
        self.assertEqual(before, {path.name: path.read_bytes() for path in folder.iterdir()})

    def test_tampered_csv_rejected_before_export(self):
        folder = self.make_dataset()
        with (folder / "observations.csv").open("a", encoding="utf-8") as handle:
            handle.write("tampered\n")
        with self.assertRaisesRegex(ValueError, "artifact hash mismatch"):
            export_dashboard(self.data, self.output)
        self.assertFalse(self.output.exists())

    def test_tampered_recipe_rejected(self):
        folder = self.make_dataset()
        path = folder / "manifest.json"
        manifest = json.loads(path.read_text(encoding="utf-8"))
        manifest["policy"] = {**manifest["policy"], "max_seats": 99}
        path.write_text(json.dumps(manifest), encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "fingerprint mismatch"):
            load_dataset(folder)

    def test_index_enumerates_versions_and_uses_latest_observation(self):
        older = self.make_dataset()
        newer = self.make_dataset("run2", "2026-11-23T01:00:00+07:00")
        (self.data / "datasets" / ".building-incomplete").mkdir()
        index = export_dashboard(self.data, self.output)
        self.assertEqual(index["default_dataset_id"], newer.name)
        self.assertEqual([item["id"] for item in index["datasets"]], [newer.name, older.name])
        self.assertEqual(index["datasets"][0]["snapshot_count"], 1)
        self.assertEqual(index["datasets"][0]["median_price"], 600000000)
        self.assertEqual(json.loads((self.output / "data" / "index.json").read_text(encoding="utf-8")), index)
        self.assertTrue((self.output / "data" / (newer.name + ".json")).is_file())

    def test_cli_export_only_and_output_safety(self):
        self.make_dataset()
        with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
            result = main(["dashboard", "--data-dir", str(self.data), "--output-dir", str(self.output), "--export-only"])
            invalid_port = main(["dashboard", "--port", "0", "--export-only"])
        self.assertEqual(result, 0)
        self.assertEqual(invalid_port, 1)
        for forbidden in (self.data, self.data / "inside", self.root):
            with self.subTest(output=forbidden), self.assertRaisesRegex(ValueError, "separate"):
                export_dashboard(self.data, forbidden)

    def test_invalid_json_arrays_and_nonfinite_numbers_are_rejected(self):
        for invalid in ('{"x":1}', '[1]', 'null'):
            with self.subTest(value=invalid), self.assertRaises(ValueError):
                typed_value("quality_flags", invalid)
        for invalid in ("NaN", "Infinity", "-Infinity"):
            with self.subTest(value=invalid), self.assertRaises(ValueError):
                typed_value("engine_capacity_l", invalid)

    def test_source_free_clone_serves_valid_packaged_snapshots_without_writes(self):
        self.make_dataset()
        export_dashboard(self.data, self.output)
        fresh_data = self.root / "fresh-clone-data"
        before = {path.name: path.read_bytes() for path in (self.output / "data").iterdir()}
        stdout = io.StringIO()
        with patch("car_data.dashboard.serve_dashboard") as serve, redirect_stdout(stdout), redirect_stderr(io.StringIO()):
            result = main(["dashboard", "--data-dir", str(fresh_data), "--output-dir", str(self.output), "--port", "8502"])
        self.assertEqual(result, 0)
        self.assertEqual(json.loads(stdout.getvalue())["mode"], "packaged_snapshot")
        serve.assert_called_once_with(self.output, 8502, fresh_data)
        self.assertFalse(fresh_data.exists())
        self.assertEqual(before, {path.name: path.read_bytes() for path in (self.output / "data").iterdir()})
        with patch("car_data.dashboard.serve_dashboard") as serve, redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
            result = main(["dashboard", "--data-dir", str(fresh_data), "--output-dir", str(self.output), "--export-only"])
        self.assertEqual(result, 1)
        serve.assert_not_called()

    def test_tampered_source_never_falls_back_to_valid_packaged_snapshots(self):
        folder = self.make_dataset()
        export_dashboard(self.data, self.output)
        with (folder / "observations.csv").open("a", encoding="utf-8") as handle:
            handle.write("tampered\n")
        stderr = io.StringIO()
        with patch("car_data.dashboard.serve_dashboard") as serve, redirect_stdout(io.StringIO()), redirect_stderr(stderr):
            result = main(["dashboard", "--data-dir", str(self.data), "--output-dir", str(self.output)])
        self.assertEqual(result, 1)
        self.assertIn("artifact hash mismatch", stderr.getvalue())
        serve.assert_not_called()

    def test_packaged_index_rejects_unsafe_ids_schema_default_missing_file_and_bad_counts(self):
        folder = self.make_dataset()
        original = export_dashboard(self.data, self.output)
        path = self.output / "data" / "index.json"
        bad = []
        bad.append({**original, "schema_version": 99})
        bad.append({**original, "default_dataset_id": "not-listed"})
        bad.append({**original, "datasets": [{**original["datasets"][0], "id": "../outside"}]})
        bad.append({**original, "datasets": [{**original["datasets"][0], "id": "missing-snapshot"}]})
        bad.append({**original, "datasets": [{**original["datasets"][0], "accepted": 999}]})
        for index in bad:
            with self.subTest(index=index):
                path.write_text(json.dumps(index), encoding="utf-8")
                with self.assertRaises((ValueError, OSError)):
                    load_packaged_index(self.output)
        path.write_text(json.dumps(original), encoding="utf-8")
        snapshot = self.output / "data" / (folder.name + ".json")
        payload = json.loads(snapshot.read_text(encoding="utf-8"))
        payload["rows"][0]["email"] = "must-not-be-packaged@example.test"
        snapshot.write_text(json.dumps(payload), encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "unexpected row fields"):
            load_packaged_index(self.output)


if __name__ == "__main__":
    unittest.main()
