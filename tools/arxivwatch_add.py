#!/usr/bin/env python3
"""Adds papers from an arXivWatch form (an issue labelled "arxivwatch") to data/arxivwatch.json.

Reads ISSUE_BODY and ISSUE (the issue number); fetches each paper's title, authors and category
from the arXiv API; writes a summary for the issue comment to SUMMARY (default /tmp/arxiv_summary.md).
Exits 1 with a one-line message on stderr if the form can't be used.
For local tests without network: ARXIV_META_JSON='{"2606.27928": {"title": ..., "authors": [...], "category": ..., "published": "2026-06-26"}}'"""
import datetime as dt
import json
import os
import pathlib
import re
import sys
import time
import urllib.request
import xml.etree.ElementTree as ET

ROOT = pathlib.Path(__file__).resolve().parent.parent
DATA = ROOT / "data" / "arxivwatch.json"
IST = dt.timezone(dt.timedelta(hours=5, minutes=30))
MEMBERS = ["Nihit Agarwal", "Prachiti Prasad Athalye", "Biswajit Bhowmick", "Aakash Kumar",
           "Chiranjeeb Mahato", "Arnab Rudra", "Rahul Shaw"]
NEW_ID = r"\d{4}\.\d{4,5}"
OLD_ID = r"[a-z][a-z\-]+(?:\.[A-Z]{2})?/\d{7}"
ATOM = {"a": "http://www.w3.org/2005/Atom", "arxiv": "http://arxiv.org/schemas/atom"}


def fail(msg):
    print(msg, file=sys.stderr)
    sys.exit(1)


def sections(body):
    """'### Heading' -> text, as GitHub issue forms write them."""
    out, cur = {}, None
    for line in body.replace("\r", "").split("\n"):
        m = re.match(r"^###\s+(.*)$", line)
        if m:
            cur = m.group(1).strip().lower()
            out[cur] = []
        elif cur:
            out[cur].append(line)
    return {k: "\n".join(v).strip() for k, v in out.items()}


def clean(s):
    s = re.sub(r"(?im)^.*generated (by|with) claude code.*$", "", s or "")   # added by the API proxy
    s = s.strip()
    return "" if s == "_No response_" else s


def ids_in(text):
    found = []
    for m in re.finditer(rf"({NEW_ID}|{OLD_ID})(v\d+)?", text):
        i = m.group(1)
        if i not in found:
            found.append(i)
    return found


def fetch(ids):
    fake = os.environ.get("ARXIV_META_JSON")
    if fake:
        meta = json.loads(fake)
        return {i: meta[i] for i in ids if i in meta}
    url = "https://export.arxiv.org/api/query?max_results=50&id_list=" + ",".join(ids)
    for attempt in range(3):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "strings-iiserb arXivWatch (aiassitantforarnabrudra@gmail.com)"})
            xml = urllib.request.urlopen(req, timeout=30).read()
            break
        except Exception as e:   # arXiv asks for patience; retry a couple of times
            if attempt == 2:
                fail(f"Couldn't reach arXiv to look the paper up ({e}). Try again later by editing this issue.")
            time.sleep(5)
    out = {}
    for entry in ET.fromstring(xml).findall("a:entry", ATOM):
        eid = (entry.findtext("a:id", "", ATOM) or "").rsplit("/abs/", 1)[-1]
        base = re.sub(r"v\d+$", "", eid)
        title = " ".join((entry.findtext("a:title", "", ATOM) or "").split())
        if not base or not title or title.lower() == "error":
            continue
        cat = entry.find("arxiv:primary_category", ATOM)
        out[base] = {"title": title,
                     "authors": [" ".join((a.findtext("a:name", "", ATOM) or "").split()) for a in entry.findall("a:author", ATOM)],
                     "category": cat.get("term") if cat is not None else "",
                     "published": (entry.findtext("a:published", "", ATOM) or "")[:10]}
    return out


def main():
    f = sections(os.environ.get("ISSUE_BODY", ""))
    issue = os.environ.get("ISSUE", "")
    ids = ids_in(clean(f.get("arxiv paper", "")))
    who = clean(f.get("nominated by", ""))
    why = " ".join(clean(f.get("why read it?", "")).split())
    if not ids:
        fail("I couldn't find an arXiv number in the form. Write it like 2606.27928 or paste the arxiv.org link.")
    if who not in MEMBERS:
        fail(f"Please pick your name under 'Nominated by' (got '{who or 'nothing'}').")
    data = json.loads(DATA.read_text(encoding="utf-8")) if DATA.exists() else {"papers": []}
    have = {p["id"]: p for p in data.get("papers", [])}
    new = [i for i in ids if i not in have]
    meta = fetch(new) if new else {}
    missing = [i for i in new if i not in meta]
    if missing:
        fail(f"arXiv doesn't know {', '.join(missing)}. Check the number and edit this issue.")
    today = dt.datetime.now(IST).date().isoformat()
    lines = []
    for i in ids:
        if i in have:
            p = have[i]
            lines.append(f"- arXiv:{i} is already on the list (added {p['added']} by {p['by']}).")
            continue
        m = meta[i]
        data.setdefault("papers", []).append({"id": i, "title": m["title"], "authors": m["authors"],
                                              "category": m.get("category", ""), "published": m.get("published", ""),
                                              "added": today, "by": who, "why": why, "issue": int(issue) if issue.isdigit() else None})
        lines.append(f"- Added [arXiv:{i}](https://arxiv.org/abs/{i}): {m['title']}")
    DATA.parent.mkdir(exist_ok=True)
    DATA.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    summary = "\n".join(lines) + "\n\nIt's on the arXivWatch tab of the internal website once the site rebuilds (a minute or two)."
    pathlib.Path(os.environ.get("SUMMARY", "/tmp/arxiv_summary.md")).write_text(summary, encoding="utf-8")
    print(json.dumps({"added": [i for i in ids if i in new], "already": [i for i in ids if i not in new]}))


if __name__ == "__main__":
    main()
