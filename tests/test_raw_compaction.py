"""Destructive raw consolidation preserves a verified, reusable observation."""

import csv
import hashlib
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from car_crawler.pipelines.csv_writer import RAW_SCHEMA, atomic_csv
from car_data.compact import compact_raw
from car_data.dashboard_jobs import DashboardJobs
from car_data.data import prepare_data, sha256_file, verify_dataset


class RawCompactionTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.root = Path(self.temporary.name) / "data"
        (self.root / "raw").mkdir(parents=True)

    def tearDown(self):
        self.temporary.cleanup()

    def raw(self, source, identifier, stamp, **changes):
        return {"source": source, "listing_id": identifier, "title": "Toyota Vios 2020",
                "brand": "Toyota", "model": "Vios", "year": 2020, "price": 500_000_000,
                "condition": "used", "seats": 5, "description": "Toyota Vios",
                "seller_type": "dealer", "url": f"https://example.test/{source}/{identifier}",
                "crawl_time": stamp, **changes}

    def write_raw(self, source, run, rows):
        path = self.root / "raw" / f"{source}_{run}.csv"
        atomic_csv(path, RAW_SCHEMA, ({**row, "valid": True, "raw_json": row} for row in rows))
        return path

    def prepared(self):
        old = "2026-11-01T10:00:00+07:00"
        new = "2026-12-01T10:00:00+07:00"
        self.write_raw("oto", "old", [self.raw("oto", "1", old), self.raw("oto", "2", old)])
        self.write_raw("oto", "new", [self.raw("oto", "1", new, price=520_000_000),
                                       self.raw("oto", "2", new, condition="new"),
                                       self.raw("oto", "3", new, condition="new")])
        self.write_raw("bonbanh", "bonrun", [self.raw("bonbanh", "1", old)])
        return prepare_data(self.root)

    def rows(self, path):
        with path.open(encoding="utf-8-sig", newline="") as stream:
            return list(csv.DictReader(stream))

    def test_compaction_preserves_eligible_fallback_first_seen_and_prepared_archives(self):
        dataset = self.prepared()
        before = self.rows(dataset / "observations.csv")
        report = compact_raw(self.root, dataset)
        self.assertEqual((report["input_rows"], report["output_rows"], report["duplicates_removed"]), (6, 4, 2))
        self.assertEqual(report["eligible_fallbacks"], 1)
        self.assertEqual([path.name for path in (self.root / "raw").glob("*.csv")], ["all_sources.csv"])
        combined = {(row["source"], row["listing_id"]): row
                    for row in self.rows(self.root / "raw" / "all_sources.csv")}
        self.assertEqual(json.loads(combined[("oto", "1")]["raw_json"])["price"], 520_000_000)
        self.assertEqual(combined[("oto", "2")]["snapshot_id"], "old")
        self.assertIn(("bonbanh", "1"), combined)
        verify_dataset(dataset)
        after_dataset = prepare_data(self.root)
        after = self.rows(after_dataset / "observations.csv")
        comparable = lambda rows: sorted((row["source"], row["listing_id"], row["price"],
                                         row["crawl_time"], row["first_seen_at"]) for row in rows)
        self.assertEqual(comparable(before), comparable(after))
        self.assertEqual(verify_dataset(after_dataset)["input_observations"], 4)
        scoped = prepare_data(self.root, ["old"])
        self.assertNotEqual(scoped, after_dataset)
        self.assertEqual([row["listing_id"] for row in self.rows(scoped / "observations.csv")], ["2"])
        from car_data.dashboard import load_dataset
        self.assertEqual(len(load_dataset(scoped)["rows"]), 1)
        with self.assertRaisesRegex(ValueError, "Process all"):
            compact_raw(self.root, scoped)
        with self.assertRaisesRegex(ValueError, "No raw CSV for snapshot missing"):
            prepare_data(self.root, ["missing"])

    def test_changed_or_unprocessed_inputs_are_never_deleted(self):
        dataset = self.prepared()
        path = self.root / "raw" / "oto_old.csv"
        path.write_bytes(path.read_bytes() + b"\n")
        with self.assertRaisesRegex(ValueError, "changed"):
            compact_raw(self.root, dataset)
        self.assertEqual(len(list((self.root / "raw").glob("*.csv"))), 3)
        self.assertFalse((self.root / "raw" / "all_sources.csv").exists())
        self.write_raw("oto", "extra", [self.raw("oto", "4", "2026-12-02T10:00:00+07:00")])
        with self.assertRaisesRegex(ValueError, "Process all"):
            compact_raw(self.root, dataset)
        self.assertEqual(len(list((self.root / "raw").glob("*.csv"))), 4)

    def test_bad_prepared_archive_prevents_deletion(self):
        dataset = self.prepared()
        (dataset / "inputs" / "raw" / "oto_old.csv").write_text("damaged", encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "Archived input hash mismatch"):
            compact_raw(self.root, dataset)
        self.assertEqual(len(list((self.root / "raw").glob("*.csv"))), 3)

    def test_unfinished_dataset_is_not_used_to_delete_raw(self):
        dataset = self.prepared()
        (dataset / "quality.json").unlink()
        with self.assertRaisesRegex(ValueError, "processing is not complete"):
            compact_raw(self.root, dataset)
        self.assertEqual(len(list((self.root / "raw").glob("*.csv"))), 3)

    def test_failed_output_verification_retains_every_original(self):
        dataset = self.prepared()
        original_writer = atomic_csv

        def broken(path, fields, rows):
            original_writer(path, fields, [])

        with patch("car_data.compact.atomic_csv", side_effect=broken), self.assertRaisesRegex(ValueError, "missing"):
            compact_raw(self.root, dataset)
        self.assertEqual(len(list((self.root / "raw").glob("*.csv"))), 3)

    def test_dashboard_history_reads_consolidated_and_new_per_run_raw(self):
        dataset = self.prepared()
        compact_raw(self.root, dataset)
        manager = DashboardJobs(self.root, Path(self.temporary.name) / "site")
        try:
            history = manager.history()
            self.assertEqual(sum(run["raw_observations"] for run in history), 4)
            self.assertEqual({run["run_id"] for run in history}, {"old", "new", "bonrun"})
            self.assertTrue(all(run["raw_available"] for run in history))
            self.write_raw("oto", "new", [self.raw("oto", "5", "2026-12-02T10:00:00+07:00")])
            history = manager.history()
            self.assertEqual(sum(run["raw_observations"] for run in history), 5)
            new = next(run for run in history if run["run_id"] == "new")
            self.assertEqual(new["raw_observations"], 3)
            self.assertEqual(len(new["snapshot_files"]), 2)
        finally:
            manager.close()

    def test_repeated_compaction_retains_earliest_observation_time(self):
        dataset = self.prepared()
        compact_raw(self.root, dataset)
        dataset = prepare_data(self.root)
        report = compact_raw(self.root, dataset)
        self.assertEqual(report["duplicates_removed"], 0)
        row = next(row for row in self.rows(self.root / "raw" / "all_sources.csv")
                   if row["source"] == "oto" and row["listing_id"] == "1")
        self.assertEqual(row["first_seen_at"], "2026-11-01T10:00:00+07:00")

    def test_consolidated_rows_still_recover_their_original_archived_description(self):
        item = self.raw("oto", "123456", "2026-12-01T10:00:00+07:00", description=None,
                        url="https://oto.com.vn/mua-ban-xe-toyota-vios/xe-dep-aidxc123456")
        self.write_raw("oto", "archive_run", [item])
        archived = self.root / "raw/responses/oto/archive_run"
        archived.mkdir(parents=True)
        digest = hashlib.sha256(item["url"].encode()).hexdigest()
        (archived / (digest + ".html")).write_text('<div class="description">Odo 6 vạn</div>', encoding="utf-8")
        (archived / (digest + ".meta.json")).write_text(json.dumps({"url": item["url"], "status": 200,
            "fetched_at": item["crawl_time"], "encoding": "utf-8"}), encoding="utf-8")
        dataset = prepare_data(self.root)
        self.assertEqual(self.rows(dataset / "observations.csv")[0]["mileage"], "60000")
        def hash_cleanup_inputs(path):
            if Path(path).suffix in (".html", ".json"):
                raise AssertionError("CSV cleanup should not rehash retained response files")
            return sha256_file(path)
        with patch("car_data.data.sha256_file", side_effect=hash_cleanup_inputs):
            compact_raw(self.root, dataset)
        rebuilt = prepare_data(self.root)
        row = self.rows(rebuilt / "observations.csv")[0]
        self.assertEqual(row["mileage"], "60000")
        self.assertEqual(row["snapshot_id"], "archive_run")
        self.assertTrue((archived / (digest + ".html")).exists())

    def test_scoped_empty_legacy_snapshot_still_produces_an_empty_dataset(self):
        self.write_raw("oto", "empty", [])
        dataset = prepare_data(self.root, ["empty"])
        manifest = verify_dataset(dataset)
        self.assertEqual((manifest["input_observations"], manifest["accepted"], manifest["excluded"]), (0, 0, 0))
        self.assertEqual(manifest["selected_snapshot_ids"], ["empty"])


if __name__ == "__main__":
    unittest.main()
