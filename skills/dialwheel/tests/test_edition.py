"""Portable, synthetic tests. No account or network."""
import json
from pathlib import Path
import runpy
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "dialwheel.py"
SOURCE = ROOT / "examples" / "edition.json"
MODULE = runpy.run_path(str(SCRIPT))


class Editions(unittest.TestCase):
    def setUp(self):
        self.data = json.loads(SOURCE.read_bytes())
        self.config = json.loads((ROOT / "config.example.json").read_bytes())

    def audit(self):
        return MODULE["audit"](self.data, self.config)

    def test_exact_roles_and_match(self):
        result = self.audit()
        self.assertEqual(result["tags"], ["#Druckwerkstatt", "#Linolschnitt", "#Papier", "#AtelierNord"])
        self.assertEqual(result["topics"]["subject"]["observation"], "SEEN")
        self.assertEqual(result["topics"]["context"]["observation"], "UNKNOWN")
        self.assertFalse(result["attributed_to_edition"])

    def test_canonical_unicode(self):
        self.data["registry"]["topics"]["relief"]["hashtags"]["de"] = "#Prägung"
        self.data["observed_terms"] = ["#PRA\u0308GUNG"]
        self.assertEqual(self.audit()["matched_terms"], 1)

    def test_script_marks(self):
        for tag in ("#हिन्दी", "#语义", "#語義"):
            self.data["registry"]["topics"]["relief"]["hashtags"]["de"] = tag
            self.data["observed_terms"] = [tag]
            self.assertEqual(self.audit()["matched_terms"], 1)

    def test_no_inferred_hits(self):
        for terms in ([], ["#Papiermuster"], ["Linoldruck"]):
            self.data["observed_terms"] = terms
            self.assertEqual(self.audit()["matched_terms"], 0)

    def test_invalid_fixtures(self):
        changes = [
            ("registry.revision", 3), ("candidate.proof.topic_ids", ["relief"]),
            ("candidate.locale", "it"), ("candidate.id", "another"),
            ("registry.topics.relief.hashtags.de", "#papier"),
            ("registry.topics.relief.hashtags.de", "#2_print"),
            ("registry.topics.relief.hashtags", {"en": "#Linocut"}),
            ("registry.topics.relief.hashtag", "#Sheet"),
            ("registry.articles.first-print.roles.entity", "stock"),
            ("routes.relief.href", "/en/linocut/"), ("routes.relief.href", "/de/../other/"),
            ("routes.relief.href", "/de/nord/"), ("routes.relief.label", "Changed"),
            ("observed_terms", ["#Printer", "printer"]), ("observed_terms", ["m"] * 26)]
        for field, value in changes:
            with self.subTest(field=field):
                self.setUp()
                obj = self.data
                *path, key = field.split(".")
                for name in path:
                    obj = obj[name]
                obj[key] = value
                with self.assertRaises(MODULE["Hold"]):
                    self.audit()

    def test_cli_repeat_and_duplicate_keys(self):
        def run(path):
            return subprocess.run([sys.executable, "-I", "-B", str(SCRIPT), "audit", str(path),
                                   "--dry-run"], capture_output=True, timeout=15)
        first = run(SOURCE)
        self.assertEqual(first.returncode, 0)
        self.assertEqual(first.stdout, run(SOURCE).stdout)
        output = json.loads(first.stdout)
        self.assertEqual(output["registry_updates"], 0)
        self.assertFalse(output["release_authority"])
        with tempfile.TemporaryDirectory() as d:
            bad = Path(d) / "broken.json"
            bad.write_bytes(b'{"x":1,"x":"never repeat this"}')
            held = run(bad)
            self.assertEqual(held.returncode, 2)
            self.assertEqual(json.loads(held.stdout)["reason"], "duplicate JSON key")
            self.assertNotIn(b"never repeat this", held.stdout + held.stderr)


if __name__ == "__main__":
    unittest.main()
