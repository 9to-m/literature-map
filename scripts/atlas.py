#!/usr/bin/env python3
"""Create, merge, inspect or render a reviewed paper graph with Python 3.10+."""
import argparse
from collections import Counter
import html
import json
from pathlib import Path
import re
import sys
from urllib.parse import quote

from library import merge, read, require, validate, write
from layout import place

ASSETS = Path(__file__).resolve().parents[1] / "assets"
MARK = "<!-- literature-map:generated -->"


def webpage(p):
    if p.get("url"):
        return p["url"]
    if p.get("arxiv"):
        return "https://arxiv.org/abs/" + p["arxiv"]
    if p.get("doi"):
        return "https://doi.org/" + quote(p["doi"], safe="/")
    return ""


def view_data(d):
    positions = place(d)
    topics = [t for t in d["topics"] if any(p["topic"] == t for p in d["papers"])]
    nodes = []
    for p in d["papers"]:
        x, y = positions[p["id"]]
        nodes.append(dict(id=p["id"], title=p["title"], by=p["authors"], label=p["label"],
                          yr=str(p["year"] or "n.d."), g=topics.index(p["topic"]),
                          x=x, y=y, r=8+5*p["importance"], importance=p["importance"],
                          summary=p["summary"], note=p["notes"], where=p["source"],
                          source=webpage(p), reason=p.get("reason", ""),
                          keywords=p.get("keywords", []), doi=p.get("doi", ""), arxiv=p.get("arxiv", "")))
    edges = [dict(a=e["from"], b=e["to"], t=e["type"], short=e["label"], txt=e["why"], ref=e["evidence"])
             for e in d["links"]]
    return dict(title=d["title"], groups=topics, nodes=nodes, edges=edges)


def render(d):
    require(d["papers"], "Library has no papers to display yet")
    page = (ASSETS/"map.html").read_text(encoding="utf-8")
    for name in ("map.css", "graph.js", "reader.js", "digest.js"):
        page = page.replace("/* " + name + " */", (ASSETS/name).read_text(encoding="utf-8"))
    payload = json.dumps(view_data(d), ensure_ascii=False, separators=(",", ":")).replace("<", r"\u003c")
    return page.replace("/* DATA */", payload)


def md_text(s):
    return re.sub(r"([\\_*#\[\]~\x60|])", r"\\\1", html.escape(s, quote=False)).replace("\n", " ")


def digest(d):
    lines = [MARK, "", "# " + md_text(d["title"]), ""]
    for topic in d["topics"]:
        items = [p for p in d["papers"] if p["topic"] == topic]
        if not items:
            continue
        lines.extend(["## " + md_text(topic), ""])
        for p in items:
            url = webpage(p)
            title = md_text(p["title"])
            lines.extend(["### " + (f"[{title}](<{url}>)" if url else title), "",
                          f"{md_text(p['authors'])} · {p['year'] or 'n.d.'}", "",
                          md_text(p["summary"]), "", "Source · " + md_text(p["source"]), ""])
    return "\n".join(lines)


def stats(d):
    counts = Counter(e["type"] for e in d["links"])
    involved = {e[k] for e in d["links"] for k in ("from", "to")}
    return (f"{len(d['papers'])} papers | {counts['cite']} citations | "
            f"{counts['related']} content links | {len(d['papers'])-len(involved)} isolated")


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    commands = cli.add_subparsers(dest="command", required=True)
    for command in ("init", "merge", "check", "render"):
        sub = commands.add_parser(command)
        sub.add_argument("library", type=Path)
        if command == "init":
            sub.add_argument("--title", default="Literature Map")
        if command == "merge":
            sub.add_argument("batch", type=Path)
            sub.add_argument("--revise", action="store_true", help="Allow reviewed changes to existing fields")
            sub.add_argument("--dry-run", action="store_true")
        if command == "render":
            sub.add_argument("-o", "--output", type=Path)
            sub.add_argument("--summaries", type=Path)
    a = cli.parse_args()
    path = a.library
    require(path.suffix.lower() == ".json", "Library must have a .json extension")
    if a.command == "init":
        require(not path.exists(), f"Already exists: {path}")
        d = merge(None, {"title": a.title})
        write(path, json.dumps(d, ensure_ascii=False, indent=2) + "\n")
    elif a.command == "merge":
        require(a.batch.resolve() != path.resolve(), "Batch and library must be different files")
        old = validate(read(path)) if path.exists() else None
        d = merge(old, read(a.batch), a.revise)
        d["layout"] = place(d)
        validate(d)
        if old:
            print("Before:", stats(old))
        if a.dry_run:
            print("Preview only")
        elif d != old:
            if old:
                prev = path.with_suffix(".json.bak")
                if prev.exists():
                    validate(read(prev))
                write(prev, path.read_text(encoding="utf-8-sig"))
            write(path, json.dumps(d, ensure_ascii=False, indent=2) + "\n")
        else:
            print("No changes")
    else:
        d = validate(read(path))
        if a.command == "render":
            out = a.output or path.with_suffix(".html")
            md = a.summaries or out.with_suffix(".md")
            require(out.suffix.lower() == ".html" and md.suffix.lower() == ".md", "Expected .html and .md paths")
            for file in (out, md):
                if file.exists():
                    with file.open(encoding="utf-8-sig") as f:
                        require(MARK in f.read(160), f"Refusing to replace unrelated file: {file}")
            page, text = render(d), digest(d)
            write(out, page)
            write(md, text)
            print(out, md, sep="\n")
    print(stats(d))


if __name__ == "__main__":
    try:
        main()
    except (ValueError, OSError, OverflowError) as exc:
        sys.exit(f"literature-map: {exc}")
