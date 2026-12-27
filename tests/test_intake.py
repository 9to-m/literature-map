"""Exercise the read-only intake CLI from an unrelated working directory."""
import importlib.util
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "intake.py"


class IntakeTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.library = self.root / "library.json"
        self.library.write_text(json.dumps({"papers": [
            {"id": "old", "arxiv": "2401.01234", "title": "Networks Over Time"},
            {"id": "other", "doi": "10.1234/Example"},
        ], "links": []}), encoding="utf-8")

    def cli(self, *args, ok=True):
        result = subprocess.run([sys.executable, str(SCRIPT), "--library", str(self.library), *args],
                                cwd=self.root, capture_output=True)
        if ok:
            self.assertEqual(result.returncode, 0, result.stderr)
            return json.loads(result.stdout) if result.stdout else None
        self.assertNotEqual(result.returncode, 0)

    def test_handles_and_versions(self):
        report = self.cli("arXiv:2401.01234v3", "https://arxiv.org/pdf/2401.01234v1.pdf",
                          "https://doi.org/10.1234/example", "doi:10.1234/EXAMPLE",
                          "https://example.invalid/10.1234/example", "cond-mat/9901234v1")
        self.assertEqual(report["issues"], [])
        rows = report["candidates"]
        self.assertEqual([r["possible_duplicates"] for r in rows],
                         [["old"], ["old"], ["other"], ["other"], [], []])
        self.assertEqual(rows[-1]["identity_hints"]["arxiv"], "cond-mat/9901234")

    def test_bibliography_and_unicode(self):
        bib = self.root / "Bibliography.bib"
        bib.write_text(
            '@article{key, title = {Networks {Over} Time}, author="Wu, A. and Xu, B.", year=2023}\n'
            '@misc{next,\n title={Map of α phases},\n doi={10.1234/example}\n}\n'
            '@misc{preprint, eprint={2401.01234v3}}', encoding="utf-8-sig")
        a, b, c = self.cli(bib.name)["candidates"]
        self.assertEqual(a["identity_hints"]["authors"], "Wu, A. and Xu, B.")
        self.assertEqual(a["possible_duplicates"], ["old"])
        self.assertEqual(b["identity_hints"]["title"], "Map of α phases")
        self.assertEqual(b["possible_duplicates"], ["other"])
        self.assertEqual(c["possible_duplicates"], ["old"])

    def test_document_references_are_not_own_metadata(self):
        folder = self.root / "Papers" / "First"
        folder.mkdir(parents=True)
        text = ("# Model boundaries\nDOI: 10.1234/new\n## Abstract\narXiv:2401.01234\n"
                "## Conclusion\nA small gain.\n## References\n"
                "[1] Networks over\ntime, 2019.\n[2] doi:10.1234/Example.\n")
        (folder / "Model.md").write_text(text, encoding="utf-8")
        (folder / "second.txt").write_text("   ", encoding="utf-8")
        report = self.cli("Papers")
        self.assertEqual(len(report["issues"]), 1)
        self.assertEqual(len(report["candidates"]), 1)
        candidate = report["candidates"][0]
        self.assertEqual(candidate["source"], "First/Model.md")
        self.assertEqual(candidate["identity_hints"], {"title": "Model boundaries", "doi": "10.1234/new"})
        self.assertEqual(candidate["possible_duplicates"], [])
        refs = candidate["references_to_check"]
        self.assertEqual([(r["at"], r["library_ids"]) for r in refs],
                         [("L8", ["old"]), ("L10", ["other"])])
        self.assertEqual([s["at"] for s in candidate["snippets"]], ["L1", "L3", "L5", "L7"])
        self.assertNotIn("links", report)

    def test_output_cannot_truncate_inputs(self):
        original = self.library.read_bytes()
        self.cli("2401.01234", "--output", self.library, ok=False)
        self.assertEqual(self.library.read_bytes(), original)
        output = self.root / "review.json"
        self.cli("2401.01234", "--output", output)
        self.assertEqual(json.loads(output.read_text(encoding="utf-8"))["candidates"][0]
                         ["possible_duplicates"], ["old"])

    def test_failed_pdf_does_not_lose_other_inputs(self):
        broken = self.root / "broken.pdf"
        broken.write_bytes(b"This is not a PDF.")
        report = self.cli(broken, "2401.01234")
        self.assertEqual(len(report["candidates"]), 1)
        self.assertEqual(report["issues"][0]["source"], broken.name)

    @unittest.skipUnless(shutil.which("pdftotext") or importlib.util.find_spec("pypdf"),
                         "PDF reader not installed")
    def test_pdf_page_locator(self):
        # A minimal single-page PDF with a text layer, built without PDF dependencies.
        content = b"BT /F 12 Tf 60 720 Td (Methods in practice) Tj ET\n"
        objects = [
            b"<< /Type /Catalog /Pages 2 0 R >>",
            b"<< /Type /Pages /Count 1 /Kids [3 0 R] >>",
            b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Contents 4 0 R "
            b"/Resources << /Font << /F 5 0 R >> >> >>",
            b"<< /Length %d >>\nstream\n" % len(content) + content + b"endstream",
            b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
        ]
        pdf = b"%PDF-1.4\n"
        xref = b"xref\n0 6\n0000000000 65535 f \n"
        for n, obj in enumerate(objects, 1):
            xref += b"%010d 00000 n \n" % len(pdf)
            pdf += b"%d 0 obj\n" % n + obj + b"\nendobj\n"
        pdf += xref + b"trailer\n<< /Size 6 /Root 1 0 R >>\nstartxref\n%d\n%%%%EOF\n" % len(pdf)
        path = self.root / "Sample.pdf"
        path.write_bytes(pdf)
        data = self.cli(path)
        self.assertEqual(data["issues"], [])
        opening = data["candidates"][0]["snippets"][0]
        self.assertEqual((opening["at"], opening["text"]), ("p. 1", "Methods in practice"))


if __name__ == "__main__":
    unittest.main()
