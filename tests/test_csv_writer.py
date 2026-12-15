"""Atomic exports survive transient Windows file sharing conflicts."""
import csv
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from car_crawler.pipelines.csv_writer import atomic_csv


class AtomicCsvTests(unittest.TestCase):
    def test_transient_lock_retries_without_consuming_rows_twice(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / 'export.csv'
            path.write_text('previous complete export', encoding='utf-8')
            replace = os.replace
            calls = []

            def locked_then_replace(source, target):
                calls.append(source)
                if len(calls) < 3:
                    self.assertEqual(path.read_text(encoding='utf-8'), 'previous complete export')
                    raise PermissionError('Windows sharing violation')
                replace(source, target)

            with patch('car_crawler.pipelines.csv_writer.os.replace', side_effect=locked_then_replace), \
                    patch('car_crawler.pipelines.csv_writer.time.sleep') as sleep:
                atomic_csv(path, ['id'], ({'id': i} for i in range(3)))
            with path.open(encoding='utf-8-sig', newline='') as stream:
                self.assertEqual([row['id'] for row in csv.DictReader(stream)], ['0', '1', '2'])
            self.assertEqual(len(set(calls)), 1)
            self.assertEqual(sleep.call_count, 2)

    def test_persistent_lock_is_reported_and_keeps_previous_export(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / 'export.csv'
            path.write_text('previous complete export', encoding='utf-8')
            with patch('car_crawler.pipelines.csv_writer.os.replace', side_effect=PermissionError('locked')) as replace, \
                    patch('car_crawler.pipelines.csv_writer.time.sleep'), self.assertRaises(PermissionError):
                atomic_csv(path, ['id'], [{'id': 1}])
            self.assertEqual(replace.call_count, 8)
            self.assertEqual(path.read_text(encoding='utf-8'), 'previous complete export')
            self.assertEqual(list(Path(folder).iterdir()), [path])
