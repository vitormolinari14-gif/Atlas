import os
import tempfile
import threading
import unittest
from pathlib import Path

from core.scanner import scan_folder, find_duplicates


class ScannerTests(unittest.TestCase):
    def test_scans_nested_files_and_sizes(self):
        with tempfile.TemporaryDirectory() as folder:
            nested = Path(folder) / "nested"
            nested.mkdir()
            (nested / "a.txt").write_text("hello", encoding="utf-8")
            (Path(folder) / "b.bin").write_bytes(b"12345")
            result = scan_folder(folder, threading.Event())
            self.assertEqual(len(result.files), 2)
            self.assertEqual(result.total_bytes, 10)
            self.assertEqual(result.folder_count, 1)

    def test_detects_empty_folders(self):
        with tempfile.TemporaryDirectory() as folder:
            (Path(folder) / "empty").mkdir()
            result = scan_folder(folder, threading.Event())
            self.assertIn(str(Path(folder) / "empty"), result.empty_folders)

    def test_invalid_folder_raises(self):
        with tempfile.TemporaryDirectory() as folder:
            missing = os.path.join(folder, "missing")
            with self.assertRaises(NotADirectoryError):
                scan_folder(missing, threading.Event())

    def test_duplicate_hash_groups_only_identical_content(self):
        with tempfile.TemporaryDirectory() as folder:
            a = Path(folder) / "a.txt"
            b = Path(folder) / "b.txt"
            c = Path(folder) / "c.txt"
            a.write_text("same", encoding="utf-8")
            b.write_text("same", encoding="utf-8")
            c.write_text("else", encoding="utf-8")
            result = scan_folder(folder, threading.Event())
            groups = find_duplicates(result.files, threading.Event())
            self.assertEqual(len(groups), 1)
            self.assertEqual(len(groups[0]), 2)

    def test_cancelled_scan_is_marked(self):
        with tempfile.TemporaryDirectory() as folder:
            event = threading.Event()
            event.set()
            result = scan_folder(folder, event)
            self.assertTrue(result.cancelled)


if __name__ == "__main__":
    unittest.main()
