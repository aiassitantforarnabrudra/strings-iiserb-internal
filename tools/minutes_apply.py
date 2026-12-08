#!/usr/bin/env python3
"""Second step of a Worldvolume entry, run after the new block compiled cleanly:
- opens one GitHub issue per action ("@CM to ..."), labelled "action" (+ "report"),
  and writes its number, due date and "report" into the minutes in place of the
  placeholder;
- "Done #N" marks issue N as waiting for Arnab's approval (label "review");
- "Carried over #N" leaves a comment on issue N.
Writes a Markdown summary to SUMMARY (default /tmp/minutes_summary.md).
Without GITHUB_TOKEN (local test) it numbers actions 9001, 9002, ... and skips the API."""
import datetime as dt
import json
import os
import pathlib
import re
import sys
import urllib.request

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import build_site as S  # noqa: E402

ROOT = S.ROOT
REPO = S.REPO
TOKEN = (os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")) if os.environ.get("GITHUB_ACTIONS") == "true" else None
SOURCE = os.environ.get("SOURCE_ISSUE", "")
LOGIN = {n: g for n, g, _, _ in S.MEMBERS if g}


def api(method, path, data=None):
    req = urllib.request.Request(f"https://api.github.com/repos/{REPO}{path}", method=method,
                                 data=json.dumps(data).encode() if data is not None else None,
                                 headers={"Authorization": f"Bearer {TOKEN}", "Accept": "application/vnd.github+json",
                                          "Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req) as r:
            body = r.read()
            return json.loads(body) if body else {}
    except urllib.error.HTTPError as e:
        return {"error": e.code, "message": e.read().decode(errors="replace")[:200]}


def fmt(iso):
    d = dt.date.fromisoformat(iso)
    return f"{d.day} {d:%b} {d.year}"


def main():
    plan = json.loads(pathlib.Path(os.environ.get("PLAN", "/tmp/minutes_plan.json")).read_text())
    tex_path = ROOT / plan["file"]
    tex = tex_path.read_text(encoding="utf-8")
    people, date = plan["people"], plan["date"]
    src = f" (from #{SOURCE})" if SOURCE else ""
    lines, fake = [], 9000

    for a in plan["actions"]:
        name = people.get(a["key"], a["key"])
        body = "\n\n".join([
            f"### Assigned to\n\n{name}",
            f"### Due date\n\n{a['due'] or '_No response_'}",
            f"### What needs doing\n\n{a['text']}",
            f"### Deliverable\n\n{'Report' if a['report'] else 'None (mark it done in the next Worldvolume entry)'}",
            f"### Topic\n\n{a['topics'] or '_No response_'}",
            f"### From the Worldvolume\n\n{plan['student']}, {date}{src}: [{plan['file']}](../blob/main/{plan['file']})",
        ])
        title = "[Task] " + (a["text"] if len(a["text"]) <= 90 else a["text"][:87] + "…")
        labels = ["action"] + (["report"] if a["report"] else [])
        if TOKEN:
            res = api("POST", "/issues", {"title": title, "body": body, "labels": labels})
            if "number" not in res:
                print(f"could not open an issue for action {a['k']}: {res}", file=sys.stderr)
                sys.exit(2)
            n = res["number"]
            if LOGIN.get(name):
                api("POST", f"/issues/{n}/assignees", {"assignees": [LOGIN[name]]})
        else:
            fake += 1
            n = fake
        extra = [f"\\#{n}"] + ([f"due {fmt(a['due'])}"] if a["due"] else []) + (["report"] if a["report"] else [])
        tex = tex.replace(f"ACTIONPH{a['k']}X", "(" + ", ".join(extra) + ")")
        lines.append(f"- #{n}: {name.split()[0]}: {a['text']}" + (f" · due {fmt(a['due'])}" if a["due"] else "") +
                     (" · report" if a["report"] else ""))

    tex_path.write_text(tex, encoding="utf-8")

    done, carried, missing = [], [], []
    for r in plan["refs"]:
        if not TOKEN:
            (done if r["kind"] == "done" else carried).append(r["n"])
            continue
        iss = api("GET", f"/issues/{r['n']}")
        if "number" not in iss or iss.get("pull_request") or not iss["title"].startswith("[Task]") or iss["state"] != "open":
            missing.append(r["n"])
            continue
        if r["kind"] == "done":
            api("POST", f"/issues/{r['n']}/labels", {"labels": ["review"]})
            for l in ("in-progress", "changes-requested"):
                api("DELETE", f"/issues/{r['n']}/labels/{l}")
            api("POST", f"/issues/{r['n']}/comments",
                {"body": f"Marked done in the Worldvolume entry of {date}{src}. Waiting for Arnab's approval."})
            done.append(r["n"])
        else:
            api("POST", f"/issues/{r['n']}/comments", {"body": f"Carried over in the Worldvolume entry of {date}{src}."})
            carried.append(r["n"])

    out = []
    if lines:
        out += ["**New actions**", ""] + lines + [""]
    if done:
        out += ["**Marked done, waiting for Arnab's approval:** " + ", ".join(f"#{n}" for n in done), ""]
    if carried:
        out += ["**Carried over:** " + ", ".join(f"#{n}" for n in carried), ""]
    if missing:
        out += ["**Not found or already closed:** " + ", ".join(f"#{n}" for n in missing) +
                ". Check the numbers on the website's Worldvolume tab.", ""]
    pathlib.Path(os.environ.get("SUMMARY", "/tmp/minutes_summary.md")).write_text("\n".join(out))
    print(json.dumps({"actions": len(lines), "done": done, "carried": carried, "missing": missing}))


if __name__ == "__main__":
    main()
