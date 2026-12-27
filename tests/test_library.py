"""Exercise the reviewed graph independently of the bundled examples."""
from copy import deepcopy
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from library import merge, read, validate, write


def paper(key, **changes):
    return {
        "id": key, "title": f"Study {key}", "authors": "A. Example", "label": "Example",
        "topic": "Sampling", "year": 2020, "importance": 3, "summary": "Compared two samplers.",
        "notes": "Inspect sensitivity to initialization.", "source": "Table 2",
        **changes,
    }


def link(kind="cite", a="b", b="a", **changes):
    return {
        "from": a, "to": b, "type": kind,
        "label": "Sampling baseline" if kind == "cite" else "Sampler choice",
        "why": "Reuses the method." if kind == "cite" else "Compares the same estimators on different data.",
        "evidence": "Study B, ref. 7" if kind == "cite" else "Study A §2 and Study B §3",
        **changes,
    }


def first(**changes):
    return {
        "title": "Sampling methods", "topics": ["Sampling"], "papers": [paper("a")], "links": [],
        **changes,
    }


class LibraryTests(unittest.TestCase):
    def test_increment_preserves_coordinates_notes_and_isolates(self):
        old = merge(None, first(layout={"a": [4.5, -7]}))
        snapshot = deepcopy(old)
        batch = {"topics": ["Sampling", "Other"], "papers": [paper("b"), paper("c", topic="Other")],
                 "links": [link(), link("related")]}
        result = merge(old, batch)
        self.assertEqual(old, snapshot)
        self.assertEqual(result["layout"]["a"], [4.5, -7])
        self.assertEqual(result["topics"], ["Sampling", "Other"])
        self.assertEqual(result["papers"], old["papers"] + batch["papers"])
        self.assertEqual(result["links"], batch["links"])
        self.assertEqual(merge(result, batch), result)

    def test_direction_and_parallel_edges(self):
        old = merge(None, first(papers=[paper("a"), paper("b")], links=[link(), link("related")]))
        reverse = link("related", "a", "b")
        self.assertEqual(merge(old, {"links": [reverse]}), old)
        with self.assertRaises(ValueError):
            validate({**old, "links": [link("related"), reverse]})
        # Reciprocal citations are different claims, even between the same two works.
        other = link("cite", "a", "b", evidence="Study A, rev. 2, ref. 9")
        result = merge(old, {"links": [other]})
        self.assertEqual(result["links"], [link(), link("related"), other])

    def test_explicit_revisions_only_change_specified_fields(self):
        old = first(papers=[paper("a"), paper("b")], links=[link(), link("related")])
        for batch in ({"papers": [{"id": "a", "importance": 5}]},
                      {"links": [link("related", "a", "b", why="New comparison.")]},
                      {"title": "New project"}):
            with self.subTest(batch=batch), self.assertRaises(ValueError):
                merge(old, batch)
        patch = {"papers": [{"id": "a", "importance": 5}],
                 "links": [{"from": "a", "to": "b", "type": "related", "why": "New comparison."}]}
        result = merge(old, patch, revise=True)
        self.assertEqual(result["papers"], [paper("a", importance=5), paper("b")])
        self.assertEqual(result["links"], [link(), link("related", why="New comparison.")])
        self.assertEqual(old["papers"][0], paper("a"))

    def test_aliases_require_review_even_when_ids_differ(self):
        aliases = [
            ({"doi": "10.1234/Example"}, {"url": "https://doi.org/10.1234/example?view=1"}),
            ({"doi": "10.1234/a+b"}, {"url": "https://dx.doi.org/10.1234/a%2Bb"}),
            ({"arxiv": "2001.12345v2"}, {"url": "https://arxiv.org/pdf/2001.12345v1.pdf#page=3"}),
            ({"arxiv": "quant-ph/9901001"}, {"url": "https://arxiv.org/abs/quant-ph/9901001v2"}),
            ({"arxiv": "2001.12345"}, {"doi": "10.48550/arXiv.2001.12345"}),
            ({"title": "Sampling: Ａ Test"}, {"title": "SAMPLING — a test!"}),
        ]
        for original, duplicate in aliases:
            with self.subTest(duplicate=duplicate):
                old = first(papers=[paper("a", **original)])
                validate(old)
                validate(first(papers=[paper("b", **duplicate)]))
                with self.assertRaises(ValueError):
                    merge(old, {"papers": [paper("b", **duplicate)]}, revise=True)

    def test_invalid_metadata_and_unsafe_urls(self):
        cases = [
            {"id": "../escape"}, {"summary": " "}, {"source": ""}, {"topic": "Missing"},
            {"year": True}, {"importance": 0}, {"importance": 6}, {"importance": 2.0},
            {"keywords": ["x", "x"]}, {"doi": "not-a-doi"}, {"arxiv": "123"},
            {"doi": "10.1234/a", "url": "https://doi.org/10.1234/b"},
            {"arxiv": "2001.12345", "url": "https://arxiv.org/abs/2001.00001"},
            {"doi": "10.48550/arXiv.2001.12345", "arxiv": "2001.00001"},
        ]
        for url in ("javascript:alert(1)", "file:///private.pdf", "data:text/html,hello", "//example.org",
                    "https://user:pass@example.org/", "https://example.org/\nfoo", "https://example.org/<tag>"):
            cases.append({"url": url})
        for changes in cases:
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                validate(first(papers=[paper("a", **changes)]))

    def test_bad_batches_leave_input_unchanged(self):
        old = first()
        snapshot = deepcopy(old)
        for bad in ({"from": "a"}, {"papers": [paper("b"), paper("b")]},
                    {"papers": [{"id": "b"}]}, {"papers": [paper("b", unexpected=True)]},
                    {"links": [link()]}, {"links": [link(a="a")]},
                    {"papers": [paper("b")], "links": [link("guess")]},
                    {"papers": [paper("b")], "links": [link(evidence="")]},
                    {"papers": [paper("b")], "links": [link(), link()]},
                    {"layout": {"a": [2, 3]}}):
            with self.subTest(batch=bad), self.assertRaises(ValueError):
                merge(old, bad)
            self.assertEqual(old, snapshot)

    def test_json_round_trip_and_duplicate_key_rejection(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "Map" / "library.json"
            write(path, '\ufeff{"title":"A","title":"B"}')
            with self.assertRaises(ValueError):
                read(path)
            write(path, '\ufeff{"title":"Map"}')
            self.assertEqual(read(path), {"title": "Map"})


if __name__ == "__main__":
    unittest.main()
