import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
BRIDGE = PROJECT_ROOT / "atlas_bridge.py"


class BridgeIntegrationTests(unittest.TestCase):
    def invoke(self, request, local_app_data):
        environment = os.environ.copy()
        environment["LOCALAPPDATA"] = str(local_app_data)
        environment["PYTHONUTF8"] = "1"
        return subprocess.run(
            [sys.executable, str(BRIDGE)],
            input=json.dumps(request, ensure_ascii=False),
            text=True,
            encoding="utf-8",
            capture_output=True,
            cwd=PROJECT_ROOT,
            env=environment,
            timeout=30,
            check=False,
        )

    def test_health_reports_protocol_and_engine_versions(self):
        with tempfile.TemporaryDirectory() as folder:
            result = self.invoke({"command": "health"}, Path(folder))
            self.assertEqual(result.returncode, 0, result.stderr)
            payload = json.loads(result.stdout)
            self.assertTrue(payload["ok"])
            self.assertEqual(payload["data"]["protocol_version"], 1)
            self.assertIn("engine_version", payload["data"])
            self.assertIn("python_version", payload["data"])

    def test_scan_creates_history_and_snapshot(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder) / "sample"
            root.mkdir()
            (root / "arquivo.txt").write_text("Atlas", encoding="utf-8")
            local = Path(folder) / "local"

            result = self.invoke({"command": "scan", "root": str(root)}, local)
            self.assertEqual(result.returncode, 0, result.stderr)
            payload = json.loads(result.stdout)
            self.assertTrue(payload["ok"], payload)
            self.assertEqual(payload["data"]["scan"]["total_bytes"], 5)
            self.assertEqual(len(payload["data"]["history"]), 1)

            record = payload["data"]["history"][0]
            snapshot = Path(record["snapshot"])
            self.assertTrue(snapshot.is_file())
            self.assertTrue((local / "Atlas" / "history.json").is_file())

    def test_history_disabled_does_not_create_orphan_snapshot(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder) / "sample"
            root.mkdir()
            (root / "file.txt").write_text("x", encoding="utf-8")
            local = Path(folder) / "local"
            atlas_data = local / "Atlas"
            atlas_data.mkdir(parents=True)
            (atlas_data / "settings.json").write_text(
                json.dumps({"history_enabled": False}), encoding="utf-8"
            )

            result = self.invoke({"command": "scan", "root": str(root)}, local)
            self.assertEqual(result.returncode, 0, result.stderr)
            payload = json.loads(result.stdout)
            self.assertTrue(payload["ok"], payload)
            snapshots = list((atlas_data / "snapshots").glob("*.json.gz"))
            self.assertEqual(snapshots, [])

    def test_invalid_command_returns_structured_error(self):
        with tempfile.TemporaryDirectory() as folder:
            result = self.invoke({"command": "not-a-command"}, Path(folder))
            self.assertEqual(result.returncode, 0, result.stderr)
            payload = json.loads(result.stdout)
            self.assertFalse(payload["ok"])
            self.assertIn("error", payload)
            self.assertNotIn("Traceback", result.stdout)


if __name__ == "__main__":
    unittest.main()
