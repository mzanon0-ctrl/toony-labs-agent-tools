"""Black-box CLI checks and policy decisions on synthetic records."""
import json
from pathlib import Path
import runpy
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "clock.py"
POLICY = ROOT / "config.example.json"
INPUT = ROOT / "examples" / "input.json"
MODULE = runpy.run_path(str(SCRIPT))


class Qualification(unittest.TestCase):
    def setUp(self):
        self.policy = json.loads(POLICY.read_bytes())
        self.data = json.loads(INPUT.read_bytes())

    def check(self):
        return MODULE["evaluate"](self.policy, self.data)

    def cli(self, path, *args):
        return subprocess.run([sys.executable, "-I", "-B", str(SCRIPT), "--config",
                               str(POLICY), *args, str(path)], cwd=path.parent,
                              timeout=15, capture_output=True, check=False)

    def test_isolated_cli(self):
        a = self.cli(INPUT, "--dry-run")
        b = self.cli(INPUT, "--dry-run")
        self.assertEqual(a.returncode, 0)
        self.assertEqual(a.stdout, b.stdout)
        self.assertTrue(json.loads(a.stdout)["dry_run"])
        self.assertEqual(self.cli(INPUT).returncode, 2)

    def test_ambiguous_json_does_not_echo(self):
        with tempfile.TemporaryDirectory() as work:
            path = Path(work) / "input.json"
            path.write_bytes(b'{"label":"private-note","label":"value"}')
            res = self.cli(path, "--dry-run")
            self.assertEqual(res.returncode, 2)
            self.assertNotIn(b"private-note", res.stderr + res.stdout)
            self.assertEqual(json.loads(res.stderr)["error"], "INVALID_INPUT")

    def test_unknown_field(self):
        self.data["extra"] = True
        with self.assertRaises(ValueError):
            self.check()

    def test_dst_elapsed(self):
        result = self.check()
        self.assertEqual(result["slots"], 2)
        self.assertEqual(result["status"], "CLEAR")
        self.assertEqual(result["minimum_gap_minutes"], 60)

    def test_repeated_or_skipped_local_minute(self):
        for stamp in ("2025-03-30T02:30", "2025-10-26T02:30"):
            self.data["slots"][1]["local"] = stamp
            result = self.check()
            self.assertEqual(result["status"], "HOLD")
            self.assertEqual(result["issues"][0]["reason"], "UNRESOLVED_LOCAL_TIME")

    def test_order_and_capacity(self):
        prior = self.check()
        self.data["slots"].reverse()
        self.assertEqual(prior, self.check())
        self.policy["day_cap"] = 1
        self.assertEqual(self.check()["issues"][0]["reason"], "DAY_FULL")

    def test_overnight(self):
        self.data["slots"][0]["local"] = "2025-03-29T23:59"
        self.data["slots"][1]["local"] = "2025-03-30T00:01"
        self.policy["day_cap"] = 1
        self.assertEqual(self.check()["issues"], [{"channel": "demo-desk", "slot": "late", "reason": "RESERVED_HOUR"}])

    def test_same_asset_one_channel(self):
        self.data["slots"][0]["asset_id"] = "demo-art"
        self.assertEqual(self.check()["issues"][0]["reason"], "DUPLICATE_ASSET_ID")
        self.data["slots"][0]["channel"] = "other"
        self.assertEqual(self.check()["status"], "CLEAR")

    def test_bad_limit(self):
        self.policy["day_cap"] = True
        with self.assertRaises(ValueError):
            self.check()

    def test_conflicts_include_channel(self):
        other = dict(self.data["slots"][0], channel="second", local="2025-03-30T02:25")
        self.data["slots"].append(other)
        self.assertEqual(self.check()["issues"], [
            dict(channel="second", slot="early", reason="UNRESOLVED_LOCAL_TIME")])
