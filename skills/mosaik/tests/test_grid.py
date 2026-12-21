"""Exercise the local review path with fictional assets and queue entries."""
import json
from pathlib import Path
import runpy
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "mosaik.py"
SOURCE = ROOT / "examples" / "grid.json"
MODULE = runpy.run_path(str(SCRIPT))


class Grid(unittest.TestCase):
    def setUp(self):
        self.data = json.loads(SOURCE.read_bytes())
        self.config = json.loads((ROOT / "config.example.json").read_bytes())

    def plan(self):
        return MODULE["plan_group"](self.data, self.config, SOURCE.parent)

    def test_visual_and_time_are_independent(self):
        self.data["tiles"].reverse()
        result = self.plan()
        self.assertEqual(result["transmission_order"], list(range(9, 0, -1)))
        self.assertEqual(result["planned_ids"], ["slot-" + str(i) for i in range(1, 10)])
        self.assertEqual(list(result["daily_counts"].values()), [3, 3, 3])
        self.assertIn("HOLD", result["reservation"])

    def test_duplicate_identity_and_content(self):
        for field in ("asset", "slot_id", "release_id", "caption"):
            self.setUp()
            a, b = self.data["tiles"][:2]
            a[field] = b[field]
            if field == "caption":
                a["caption_sha256"] = b["caption_sha256"]
            with self.assertRaisesRegex(MODULE["Hold"], "duplicate"):
                self.plan()

    def test_incomplete_or_unconfirmed_grid(self):
        self.data["tiles"].pop()
        with self.assertRaises(MODULE["Hold"]):
            self.plan()
        for key, value in (("execution_enabled", True), ("visual_verified", False)):
            self.setUp()
            self.data[key] = value
            with self.assertRaises(MODULE["Hold"]):
                self.plan()

    def test_bad_tile(self):
        for key, value in (("transmission_index", 2), ("visual_index", True), ("row", 4),
                           ("standalone_value_verified", 1), ("alt_text", " "), ("native_id", "sent"),
                           ("caption", "changed"), ("utc", "2030-05-04T10:00:00"),
                           ("utc", "2030-05-03T14:00:00Z"), ("utc", "2030-05-03T14:59:59Z"),
                           ("utc", "2030-05-03T12:00:00Z")):
            with self.subTest(key=key):
                self.setUp()
                self.data["tiles"][0][key] = value
                with self.assertRaises(MODULE["Hold"]):
                    self.plan()

    def test_limits_and_existing(self):
        self.config["daily_limit"] = 2
        with self.assertRaisesRegex(MODULE["Hold"], "cap"):
            self.plan()
        self.config["daily_limit"] = 3
        self.data["existing"] = [dict(slot_id="older", release_id="earlier",
                                     utc="2030-04-30T12:00:00Z",
                                     asset_id="b" * 64, caption_digest="a" * 64)]
        self.assertEqual(len(self.plan()["daily_counts"]), 4)
        self.data["existing"][0]["utc"] = "2030-05-01T08:00:00Z"
        with self.assertRaisesRegex(MODULE["Hold"], "daily"):
            self.plan()
        self.data["existing"][0]["utc"] = "2030-05-01T09:30:00Z"
        with self.assertRaisesRegex(MODULE["Hold"], "collision"):
            self.plan()

    def test_asset_boundary(self):
        for path in ("../outside", "/absolute", "missing", "..", "sub/file"):
            self.data["master"]["path"] = path
            with self.assertRaises(MODULE["Hold"]):
                self.plan()

    def test_intervening_post(self):
        for t in self.data["tiles"]:
            t["utc"] = t["utc"].replace("-03T", "-04T")
        self.data["existing"] = [dict(slot_id="other", release_id="other",
                                     utc="2030-05-03T12:00:00Z",
                                     asset_id="c" * 64, caption_digest="e" * 64)]
        with self.assertRaisesRegex(MODULE["Hold"], "intervening"):
            self.plan()

    def test_cli_and_drift(self):
        def run(path):
            return subprocess.run([sys.executable, "-I", "-B", str(SCRIPT), "plan", str(path),
                                   "--dry-run"], capture_output=True, timeout=15)
        first = run(SOURCE)
        self.assertEqual(first.returncode, 0)
        self.assertEqual(first.stdout, run(SOURCE).stdout)
        self.assertFalse(json.loads(first.stdout)["submitted"])
        with tempfile.TemporaryDirectory() as temp:
            copy = shutil.copytree(SOURCE.parent, Path(temp) / "work")
            path = copy / SOURCE.name
            asset = copy / "cell-1.svg"
            asset.write_bytes(b"changed")
            held = run(path)
            self.assertEqual(held.returncode, 2)
            result = json.loads(held.stdout)
            self.assertEqual(result["status"], "KEEP_COMPLETE_MASTER")
            self.assertEqual(result["native_ids"], [])
            self.assertFalse(result["submitted"])
            self.assertNotIn("planned_ids", result)
            asset.unlink()
            asset.symlink_to(SOURCE.parent / "cell-1.svg")
            self.assertEqual(run(path).returncode, 2)


if __name__ == "__main__":
    unittest.main()
