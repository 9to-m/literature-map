"""End-to-end tests use the two public batches exactly as shipped."""
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

ROOT = Path(__file__).resolve().parents[1]
CLI = ROOT / "scripts" / "atlas.py"
EX = ROOT / "examples"


class CliTests(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.base = Path(tmp.name)
        self.lib = self.base / "My papers" / "library.json"

    def cli(self, command, *args, ok=True):
        run = subprocess.run([sys.executable, "-B", str(CLI), command, str(self.lib), *args],
                             cwd=self.base, capture_output=True)
        self.assertEqual(run.returncode == 0, ok, (run.stdout, run.stderr))

    def test_reproduce_demo(self):
        self.cli("merge", EX / "first.json", "--dry-run")
        self.assertFalse(self.lib.exists())
        self.cli("merge", EX / "first.json")
        first = self.lib.read_bytes()
        self.cli("merge", EX / "addition.json")
        self.cli("check")
        d = json.loads(self.lib.read_bytes())
        self.assertEqual((len(d["papers"]), len(d["links"])), (11, 24))
        self.assertEqual({k: d["layout"][k] for k in json.loads(first)["layout"]}, json.loads(first)["layout"])
        self.cli("merge", EX / "addition.json")
        self.assertEqual(json.loads(self.lib.read_bytes()), d)
        self.assertEqual(self.lib.with_suffix(".json.bak").read_bytes(), first)
        self.cli("render")
        for ext in [".html", ".md"]:
            self.assertEqual(self.lib.with_suffix(ext).read_text(encoding="utf-8"),
                             (EX / ("demo" + ext)).read_text(encoding="utf-8"))

    def test_safe_edits_and_html(self):
        self.cli("init", "--title", "Experiment")
        self.cli("init", ok=False)
        self.cli("merge", EX / "first.json", ok=False)
        self.cli("merge", EX / "first.json", "--revise")
        before = self.lib.read_bytes()
        update = {"papers": [{"id": "carleo2017", "summary": '</script><img src="bad" onerror="alert(1)">'}]}
        patch = self.base / "patch.json"
        patch.write_text(json.dumps(update), encoding="utf-8")
        self.cli("merge", patch, ok=False)
        self.assertEqual(self.lib.read_bytes(), before)
        self.cli("merge", patch, "--revise")
        self.cli("render")
        page = self.lib.with_suffix(".html").read_text(encoding="utf-8")
        self.assertNotIn("</script><img", page)
        self.assertIn(r"\u003c/script>", page)
        self.assertNotIn("<img", self.lib.with_suffix(".md").read_text(encoding="utf-8"))
        self.lib.with_suffix(".md").write_text("keep", encoding="utf-8")
        self.cli("render", ok=False)
        self.assertEqual(self.lib.with_suffix(".md").read_text(encoding="utf-8"), "keep")
