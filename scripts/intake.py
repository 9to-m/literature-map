"""Collect local reading cues. No network, graph edits, or automatic citation claims."""
import argparse
import json
import re
import shutil
import subprocess
import sys
import unicodedata
from pathlib import Path
from urllib.parse import unquote, urlsplit

SUFFIXES = {".bib", ".txt", ".md", ".pdf"}
DOI = r"10\.\d{4,9}/[^\s<>\"{}]+"
ARXIV = r"(?:\d{4}\.\d{4,5}|[a-z][a-z.-]*/\d{7})(?:v\d+)?"
IDENT = re.compile(
    rf"(?P<doi>{DOI})|(?:arxiv:\s*|arxiv\.org/(?:abs|pdf|html)/)(?P<arxiv>{ARXIV})", re.I
)
REFS = re.compile(r"^(?:references|bibliography|literature cited|\u53c2\u8003\u6587\u732e)\s*[:\uff1a]?\s*$", re.I)


def clean_id(kind, value):
    if kind == "arxiv":
        return re.sub(r"v\d+$", "", value.lower())
    value = unquote(value).rstrip(".,;:\uff0c\u3002\uff1b]").lower()
    if value.endswith(")") and value.count("(") < value.count(")"):
        value = value[:-1]
    return value


def handle(value):
    """Only complete handles qualify, never identifiers embedded in prose."""
    match = re.fullmatch(rf"(?:doi:\s*)?({DOI})", value, re.I)
    if match:
        return {"doi": clean_id("doi", match[1])}
    match = re.fullmatch(rf"(?:arxiv:\s*)?({ARXIV})", value, re.I)
    if match:
        return {"arxiv": clean_id("arxiv", match[1])}
    if not re.fullmatch(r"https://\S+", value, re.I):
        return {}
    try:
        url = urlsplit(value)
    except ValueError:
        return {}
    if not url.hostname or url.username is not None:
        return {}
    hints = {"url": value}
    if url.hostname in {"doi.org", "dx.doi.org", "arxiv.org", "www.arxiv.org"}:
        match = IDENT.search(url.hostname + url.path)
        if match:
            k = match.lastgroup
            hints[k] = clean_id(k, match[k])
    return hints


def normal(text):
    return re.sub(r"[\W_]+", "", unicodedata.normalize("NFKC", text).casefold())


def identity_keys(fields):
    for key in ("doi", "arxiv", "url"):
        if fields.get(key):
            yield from handle(str(fields[key]).strip()).items()
    if fields.get("title"):
        title = normal(fields["title"])
        if title:
            yield "title", title


def bib_entries(text):
    """Read common literal BibTeX fields, keeping nested braces inside values."""
    starts = list(re.finditer(r"(?im)^[ \t]*@(\w+)\s*[({]", text))
    for i, entry in enumerate(starts):
        if entry[1].lower() in {"comment", "string", "preamble"}:
            continue
        stop = starts[i + 1].start() if i + 1 < len(starts) else len(text)
        key, _, body = text[entry.end():stop].partition(",")
        hints, start, depth, quoted, escaped = {}, 0, 0, False, False
        # Commas delimit fields only at top level.
        for j, c in enumerate(body):
            if escaped:
                escaped = False
            elif c == "\\":
                escaped = True
            elif c == '"' and depth == 0:
                quoted = not quoted
            elif c == "{":
                depth += 1
            elif c == "}" and depth:
                depth -= 1
            elif c in ",})" and not depth and not quoted:
                name, _, raw = body[start:j].partition("=")
                start = j + 1
                name, raw = name.strip().lower(), raw.strip()
                if raw.startswith(("{", '"')) and raw.endswith(("}", '"')):
                    raw = raw[1:-1]
                value = " ".join(raw.replace("{", "").replace("}", "").split())
                if name in ("title", "author", "year") and value:
                    hints["authors" if name == "author" else name] = value
                if name in ("doi", "arxiv", "eprint", "url"):
                    hints.update(handle(value))
                if c != ",":
                    break
        if hints:
            yield key.strip(), hints


def pdf_pages(path):
    tool = shutil.which("pdftotext")
    if tool:
        result = subprocess.run([tool, "-enc", "UTF-8", str(path.resolve()), "-"],
                                capture_output=True, timeout=90)
        if result.returncode == 0 and result.stdout.strip():
            return result.stdout.decode("utf-8", "replace").split("\f")
    try:
        from pypdf import PdfReader
    except ImportError as exc:
        raise ValueError("PDF text unavailable. Install pypdf or use Poppler pdftotext.") from exc
    try:
        return [p.extract_text() or "" for p in PdfReader(str(path)).pages]
    except Exception as exc:
        raise ValueError("PDF extraction failed. Check encryption or supply plain text.") from exc


def document(pages, pdf, titles, known):
    lines = []
    for page, content in enumerate(pages, 1):
        for n, text in enumerate(content.splitlines(), 1):
            if text.strip():
                lines.append((f"p. {page}" if pdf else f"L{n}", text.strip().lstrip("# ")))
    if not lines:
        raise ValueError("No text found. For scans, supply OCR text.")
    snippets, refs, hints = [], [], {}
    in_refs, front = False, True
    seen, roles = set(), set()
    for i, (at, text) in enumerate(lines):
        heading = re.sub(r"^(?:[0-9.]+|[IVX]+)\s+", "", text, flags=re.I)
        if REFS.match(heading):
            in_refs = True
        role = None
        if in_refs:
            role = "references"
        elif re.match(r"^(abstract\b|\u6458\u8981|\u6458\s+\u8981)", heading, re.I):
            role = "abstract"
        elif re.match(r"^(conclusions?\b|discussion\b|\u603b\u7ed3|\u7ed3\u8bba)", heading, re.I):
            role = "conclusion"
        elif i == 0:
            role = "opening"
        if role and role not in roles:
            snippets.append({"role": role, "at": at,
                             "text": " ".join(line for _, line in lines[i:i+10])[:300]})
            roles.add(role)
        # Keep tentative header metadata separate from body and bibliography.
        if i >= 8 or (pdf and at != "p. 1") or role in {"references", "abstract", "conclusion"} or re.match(
                r"^(introduction\b|\u5f15\u8a00|\u7eea\u8bba)", heading, re.I):
            front = False
        if front:
            ids = handle(text)
            if ids and ("doi" in ids or "arxiv" in ids):
                for field, value in ids.items():
                    hints.setdefault(field, value)
            elif i == 0 and 4 <= len(text) <= 240 and not IDENT.search(text):
                hints["title"] = text
        if not in_refs:
            continue
        markers = [(m.lastgroup, clean_id(m.lastgroup, m[m.lastgroup])) for m in IDENT.finditer(text)]
        here = normal(text)
        window = normal(" ".join(line for _, line in lines[i:i+3]))
        markers.extend(("title", t) for t in titles if t[:6] in here and t in window)
        for key in markers:
            if key not in seen:
                refs.append({"at": at, key[0]: key[1], "library_ids": known.get(key, [])})
                seen.add(key)
    return {"identity_hints": hints, "snippets": snippets, "references_to_check": refs}


def collect(inputs, papers):
    known = {}
    for p in papers:
        for key in set(identity_keys(p)):
            known.setdefault(key, []).append(p["id"])
    titles = sorted(t for k, t in known if k == "title" and len(t) >= 12)
    report = {"candidates": [], "issues": []}

    def add(source, identity_hints, **extra):
        ids = sorted({pid for key in identity_keys(identity_hints) for pid in known.get(key, [])})
        report["candidates"].append({"source": source, "identity_hints": identity_hints,
                                     "possible_duplicates": ids, **extra})

    def read_file(path, source):
        try:
            suffix = path.suffix.lower()
            if suffix not in SUFFIXES:
                raise ValueError("Unsupported input. Use PDF, BibTeX, Markdown or plain text.")
            if suffix == ".bib":
                entries = list(bib_entries(path.read_text(encoding="utf-8-sig")))
                if not entries:
                    raise ValueError("No literal BibTeX entries found.")
                for key, fields in entries:
                    add(source, fields, bibkey=key)
            else:
                pdf = suffix == ".pdf"
                pages = pdf_pages(path) if pdf else [path.read_text(encoding="utf-8-sig")]
                add(source, **document(pages, pdf, titles, known))
        except (OSError, ValueError, subprocess.TimeoutExpired) as exc:
            report["issues"].append({"source": source, "issue": str(exc)})

    for arg in inputs:
        fields = handle(arg.strip())
        if fields:
            add(arg, fields)
            continue
        path = Path(arg)
        if path.is_dir():
            files = sorted(p for p in path.rglob("*") if p.suffix.lower() in SUFFIXES
                           and p.is_file() and not p.is_symlink())
            if not files:
                report["issues"].append({"source": path.name, "issue": "No supported files."})
            for f in files:
                read_file(f, f.relative_to(path).as_posix())
        else:
            read_file(path, path.name)
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("inputs", nargs="+", metavar="PATH_OR_HANDLE")
    parser.add_argument("--library", type=Path, help="Read an existing library to suggest matches.")
    parser.add_argument("--output", type=Path, help="Create a new review JSON file (default stdout).")
    args = parser.parse_args()
    try:
        papers = json.loads(args.library.read_text(encoding="utf-8-sig"))["papers"] if args.library else []
        if not isinstance(papers, list) or not all(isinstance(p, dict) and isinstance(p.get("id"), str)
                                                   for p in papers):
            raise ValueError("Expected library.papers to be a list of objects with string IDs.")
        data = json.dumps(collect(args.inputs, papers), ensure_ascii=False, indent=2) + "\n"
        if args.output:
            with args.output.open("x", encoding="utf-8") as stream:
                stream.write(data)
        else:
            sys.stdout.reconfigure(encoding="utf-8")
            sys.stdout.write(data)
    except (KeyError, OSError, TypeError, ValueError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
