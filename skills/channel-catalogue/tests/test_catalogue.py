"""Black-box CLI checks and policy decisions on synthetic records."""
import json
from pathlib import Path
import runpy
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "catalogue.py"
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

    def test_reconciliation(self):
        result = self.check()
        self.assertEqual(result["status"], "RECONCILE")
        self.assertEqual(result["complete_editions"], 4)
        self.assertEqual(result["missing_from_feed"], ["demo-c"])
        self.assertEqual(result["repeat_rows"], 1)
        self.assertTrue(result["occurrences"][0]["repeated_item"])
        self.assertEqual(result["coverage"]["demo-b"]["de"], "incomplete")
        self.assertEqual(result["coverage"]["demo-c"]["en"], "unknown")

    def test_match_keeps_language_gaps(self):
        self.data["pages"][1][0].update(item_id="c1", video_id="demo-c")
        result = self.check()
        self.assertEqual(result["status"], "MATCH")
        self.assertEqual(result["complete_editions"], 4)

    def test_cross_owner(self):
        self.data["pages"][1][0]["owner"] = "other"
        with self.assertRaises(ValueError):
            self.check()

    def test_direct_duplicate(self):
        self.data["videos"].append(self.data["videos"][0])
        with self.assertRaises(ValueError):
            self.check()

    def test_item_conflict(self):
        self.data["pages"][1][0]["video_id"] = "demo-d"
        with self.assertRaises(ValueError):
            self.check()

    def test_script_identity(self):
        self.policy["languages"] = ["zh-Hans", "zh-Hant"]
        self.data["videos"][0]["default"] = "zh-Hans"
        self.assertEqual(self.check()["coverage"]["demo-a"],
                         {"zh-hans": "present", "zh-hant": "unknown"})

    def test_default_conflict(self):
        self.data["videos"][0]["localizations"]["en"] = {"title": "Changed", "description": ""}
        self.assertEqual(self.check()["default_conflicts"], {"demo-a": ["en"]})

    def test_second_item_same_video(self):
        self.data["pages"][1][0]["item_id"] = "a2"
        self.assertFalse(self.check()["occurrences"][0]["repeated_item"])
