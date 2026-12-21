"""Black-box CLI checks and policy decisions on synthetic records."""
import json
from pathlib import Path
import runpy
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "preflight.py"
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

    def test_review(self):
        result = self.check()
        self.assertEqual(result["status"], "REVIEW")
        self.assertFalse(result["write_authorized"])
        self.assertEqual(result["scheduled_utc"], "2030-06-01T10:00:00Z")

    def test_one_second_inside_gap(self):
        self.data["scheduled"][0]["publish_at"] = "2030-06-01T09:00:01Z"
        self.assertIn("SLOT_CONFLICT", self.check()["reasons"])
        with tempfile.TemporaryDirectory() as work:
            path = Path(work) / "queue.json"
            path.write_text(json.dumps(self.data), encoding="utf-8")
            self.assertEqual(self.cli(path, "--dry-run").returncode, 1)

    def test_caption(self):
        self.data["published"][0]["message"] = "  " + self.data["candidate"]["message"]
        self.assertIn("DUPLICATE_CAPTION", self.check()["reasons"])

    def test_stale_and_truncated(self):
        self.data.update(scheduled_complete=False, observed_at="2030-06-01T06:00:00Z")
        self.assertEqual(self.check()["reasons"],
                         ["INCOMPLETE_INVENTORY", "STALE_OR_FUTURE_OBSERVATION"])

    def test_no_retry_after_ambiguous_response(self):
        self.data["ledger"].append(dict(release_id="other", state="RESERVED",
                                       message_digest=self.check()["message_digest"],
                                       publish_at="2030-06-01T09:59:59Z"))
        self.assertEqual(self.check()["reasons"],
                         ["ALREADY_RESERVED", "RESERVED_SLOT", "UNRESOLVED_RESERVATION"])

    def test_identity_conflict(self):
        self.data["target"] = "another-desk"
        with self.assertRaises(ValueError):
            self.check()

    def test_window_and_link(self):
        self.data["candidate"].update(message="See example.org", publish_at="2030-06-01T08:14:59Z")
        self.assertIn("LINK_REVIEW", self.check()["reasons"])
        self.assertIn("OUTSIDE_WINDOW", self.check()["reasons"])

    def test_approval_is_part_of_proposal(self):
        before = self.check()["proposal_sha256"]
        self.data["candidate"]["approval_ref"] = "review-2"
        self.assertNotEqual(before, self.check()["proposal_sha256"])

    def test_format_only_caption(self):
        for message in ("\u200b", " \u2060\t", "\ufeff"):
            self.data["candidate"]["message"] = message
            with self.assertRaises(ValueError):
                self.check()
