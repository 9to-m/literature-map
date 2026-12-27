"""Data model for a reviewed literature graph. No network or model calls."""
import json
import math
import os
from pathlib import Path
import re
import tempfile
import unicodedata
from urllib.parse import unquote, urlsplit

PAPER = {"id", "title", "authors", "label", "year", "topic", "importance", "summary", "notes", "source"}
OPTIONAL = {"url", "doi", "arxiv", "keywords", "reason"}
LINK = {"from", "to", "type", "label", "why", "evidence"}
ROOT = {"title", "topics", "papers", "links", "layout"}
ID = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,95}")
DOI = re.compile(r"10\.\d{4,9}/[^\s]+", re.I)
ARXIV = re.compile(r"(?:\d{4}\.\d{4,5}|[a-z-]+(?:\.[a-z-]+)?/\d{7})(?:v\d+)?", re.I)


def require(ok, message):
    if not ok:
        raise ValueError(message)


def unique_keys(items):
    result = {}
    for key, value in items:
        require(key not in result, f"Repeated JSON field: {key}")
        result[key] = value
    return result


def read(path):
    return json.loads(Path(path).read_text(encoding="utf-8-sig"), object_pairs_hook=unique_keys)


def write(path, text):
    """Never leave a partial file after an interrupted write."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as f:
        tmp = Path(f.name)
    try:
        tmp.write_text(text, encoding="utf-8", newline="\n")
        os.replace(tmp, path)
    finally:
        tmp.unlink(missing_ok=True)


def fields(item, mandatory, allowed, where):
    require(isinstance(item, dict), f"{where}: expected an object")
    missing, extra = mandatory - item.keys(), item.keys() - allowed
    require(not missing and not extra, f"{where}: missing {sorted(missing)}, unknown {sorted(extra)}")


def string(value, name):
    require(isinstance(value, str) and value.strip() and "\x00" not in value, f"{name}: expected nonempty text")


def strings(values, name):
    require(isinstance(values, list), f"{name}: expected a list")
    for v in values:
        string(v, name)
    require(len(set(values)) == len(values), f"{name}: duplicates")


def title_key(s):
    return " ".join(re.findall(r"\w+", unicodedata.normalize("NFKC", s).casefold()))


def identities(p):
    """Use exact normalized identifiers, including aliases from canonical URLs."""
    yield "title", title_key(p["title"]) or p["title"].casefold()
    doi, arxiv = p.get("doi", ""), p.get("arxiv", "")
    if "url" in p:
        url = p["url"]
        u = urlsplit(url)
        require(u.scheme in ("http", "https") and u.hostname and not u.username
                and not u.password and not re.search(r"[\x00-\x20\\<>]", url), f"{p['id']}: invalid URL")
        host = u.hostname.lower()
        path = unquote(u.path).lstrip("/")
        if host in ("doi.org", "dx.doi.org"):
            require(not doi or doi.lower() == path.lower(), f"{p['id']}: inconsistent DOI")
            doi = path
        if host in ("arxiv.org", "www.arxiv.org", "export.arxiv.org") and re.match(r"(abs|pdf|html)/", path):
            key = path.split("/", 1)[1].removesuffix(".pdf")
            require(not arxiv or arxiv_key(arxiv) == arxiv_key(key), f"{p['id']}: inconsistent arXiv ID")
            arxiv = key
    if doi:
        require(DOI.fullmatch(doi), f"{p['id']}: invalid DOI")
        yield "doi", doi.casefold()
        if doi.lower().startswith("10.48550/arxiv."):
            alt = doi[15:]
            require(not arxiv or arxiv_key(arxiv) == arxiv_key(alt), f"{p['id']}: inconsistent preprint DOI")
            arxiv = alt
    if arxiv:
        require(ARXIV.fullmatch(arxiv), f"{p['id']}: invalid arXiv ID")
        yield "arxiv", arxiv_key(arxiv)


def arxiv_key(v):
    return re.sub(r"v\d+$", "", v.casefold())


def link_key(e):
    a, b = e["from"], e["to"]
    return (e["type"], *sorted([a, b])) if e["type"] == "related" else (e["type"], a, b)


def validate(d):
    fields(d, ROOT - {"layout"}, ROOT, "library")
    string(d["title"], "title")
    strings(d["topics"], "topics")
    require(isinstance(d["papers"], list) and isinstance(d["links"], list), "papers and links must be lists")
    seen, ids, pairs = {}, set(), set()
    for i, p in enumerate(d["papers"]):
        fields(p, PAPER, PAPER | OPTIONAL, f"paper {i+1}")
        for k in p.keys() - {"year", "importance", "keywords"}:
            string(p[k], f"paper {i+1}.{k}")
        ident = p["id"]
        require(ID.fullmatch(ident) and ident not in ids, f"Invalid or duplicate id: {ident}")
        ids.add(ident)
        require(p["topic"] in d["topics"], f"{ident}: unknown topic")
        require(type(p["importance"]) is int and 1 <= p["importance"] <= 5, f"{ident}: importance must be 1–5")
        y = p["year"]
        require(y is None or type(y) is int and 1 <= y <= 9999, f"{ident}: expected a year or null")
        strings(p.get("keywords", []), f"{ident}.keywords")
        for key in identities(p):
            require(key not in seen, f"Duplicate {key[0]}: check {ident} against {seen.get(key)}")
            seen[key] = ident
    for i, e in enumerate(d["links"]):
        fields(e, LINK, LINK, f"link {i+1}")
        for k in e:
            string(e[k], f"link {i+1}.{k}")
        a, b = e["from"], e["to"]
        require(a in ids and b in ids and a != b, f"Invalid endpoints: {a} -> {b}")
        require(e["type"] in ("cite", "related"), f"Unknown type on {a} -> {b}")
        k = link_key(e)
        require(k not in pairs, f"Duplicate link: {k}")
        pairs.add(k)
    coords = d.get("layout", {})
    require(isinstance(coords, dict), "layout must be an object")
    for k, v in coords.items():
        require(k in ids and isinstance(v, list) and len(v) == 2 and
                all(type(x) in (int, float) and math.isfinite(x) and abs(x) < 1e7 for x in v), f"Invalid position: {k}")
    return d


def merge(old, batch, revise=False):
    """Merge a batch with stable identities. All edits are validated before saving."""
    fields(batch, set(), ROOT, "batch")
    require("layout" not in batch or old is None, "layout is only accepted on initial import")
    require(isinstance(batch.get("papers", []), list) and isinstance(batch.get("links", []), list),
            "Expected lists for papers and links")
    strings(batch.get("topics", []), "batch.topics")
    if old is not None:
        validate(old)
    else:
        old = {"title": batch.get("title", "Literature Map"), "topics": [], "papers": [], "links": [],
               "layout": batch.get("layout", {})}
    title = batch.get("title", old["title"])
    require(revise or title == old["title"], "Library title differs. Check destination or use --revise")
    result = {**old, "title": title, "topics": list(dict.fromkeys(old["topics"] + batch.get("topics", [])))}
    for name in ("papers", "links"):
        papers = name == "papers"
        key = (lambda row: row["id"]) if papers else link_key
        data = {key(row): row for row in old[name]}
        incoming = set()
        for row in batch.get(name, []):
            fields(row, {"id"} if papers else {"from", "to", "type"}, PAPER | OPTIONAL if papers else LINK, name)
            for col in (("id",) if papers else ("from", "to", "type")):
                string(row[col], col)
            k = key(row)
            require(k not in incoming, f"Duplicate batch key: {k}")
            incoming.add(k)
            before = data.get(k, {})
            after = {**before, **row}
            if before and not papers and row["type"] == "related":
                after.update({"from": before["from"], "to": before["to"]})
            require(not before or after == before or revise, f"Conflict: {k}. Review first, use --revise for intended edits")
            data[k] = after
        result[name] = list(data.values())
    return validate(result)
