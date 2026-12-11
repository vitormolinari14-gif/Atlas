import gzip
import json
import tempfile
import unittest
from pathlib import Path

from core.snapshots import save_snapshot, load_snapshot, compare_snapshots
from core.treemap import layout_treemap


class SnapshotTests(unittest.TestCase):
    def test_snapshot_roundtrip_and_file_changes(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder) / "source"
            root.mkdir()
            old = [{"path": str(root / "same.txt"), "size": 10, "modified": "2026-01-01"},
                   {"path": str(root / "removed.txt"), "size": 4, "modified": "2026-01-01"}]
            new = [{"path": str(root / "same.txt"), "size": 12, "modified": "2026-02-01"},
                   {"path": str(root / "added.txt"), "size": 8, "modified": "2026-02-01"}]
            first = save_snapshot(old, str(root), Path(folder) / "first.gz")
            second = save_snapshot(new, str(root), Path(folder) / "second.gz")
            self.assertEqual(len(load_snapshot(first)["files"]), 2)
            changes = compare_snapshots(first, second)
            self.assertEqual({row["status"] for row in changes},
                             {"Adicionado", "Removido", "Alterado"})

    def test_snapshot_rejects_invalid_structure(self):
        with tempfile.TemporaryDirectory() as folder:
            bad = Path(folder) / "bad.gz"
            with gzip.open(bad, "wt", encoding="utf-8") as stream:
                json.dump({"wrong": []}, stream)
            with self.assertRaises(ValueError):
                load_snapshot(bad)


class TreemapTests(unittest.TestCase):
    def test_tiles_cover_area_without_overlap_and_are_proportional(self):
        items = [{"name": "large", "size": 75}, {"name": "small", "size": 25}]
        rects = layout_treemap(items, 0, 0, 100, 100)
        self.assertEqual(len(rects), 2)
        areas = [w*h for _, _, _, w, h in rects]
        self.assertAlmostEqual(sum(areas), 10000, places=4)
        self.assertAlmostEqual(max(areas) / min(areas), 3, places=4)

    def test_empty_and_zero_sized_items(self):
        self.assertEqual(layout_treemap([], 0, 0, 100, 100), [])
        self.assertEqual(layout_treemap([{"size": 0}], 0, 0, 100, 100), [])


if __name__ == "__main__":
    unittest.main()
