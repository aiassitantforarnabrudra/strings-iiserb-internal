#!/usr/bin/env python3
"""Turn a "Minutes" issue (or the same fields given by hand) into a meeting
block in a student's <First>Arnab-bydate.tex.

Usage:
  ISSUE_BODY="..." python3 tools/minutes_from_issue.py      # from a GitHub issue form
Prints a JSON summary on the last line: {"file": ..., "date": ..., "points": n}
Exits with status 2 and a message on stderr if the input can't be used.
"""
import datetime as dt
import json
import os
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
MINUTES = ROOT / "minutes"


def fail(msg):
    print(msg, file=sys.stderr)
    sys.exit(2)


# ---------------------------------------------------------------- issue form
def parse_form(body):
    """GitHub issue forms render as '### Label\\n\\nvalue' blocks."""
    fields, cur = {}, None
    for line in body.replace("\r\n", "\n").split("\n"):
        m = re.match(r"^###\s+(.*?)\s*$", line)
        if m:
            cur = m.group(1).strip().lower()
            fields[cur] = []
        elif cur is not None:
            fields[cur].append(line)
    out = {}
    for k, v in fields.items():
        text = "\n".join(v)
        fence = re.search(r"```[a-z]*\n(.*?)\n?```", text, re.S)
        if fence:  # the Points box is rendered as a code block: keep only its inside
            text = fence.group(1)
        else:      # drop anything after a horizontal rule (e.g. a footer added to the issue)
            text = re.split(r"\n\s*---\s*\n", "\n" + text + "\n")[0]
        text = text.strip("\n")
        out[k] = "" if text.strip() == "_No response_" else text
    return out


# ---------------------------------------------------------------- dates
MONTHS = "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split()


def norm_date(s):
    s = s.strip()
    for fmt in ("%Y-%m-%d", "%d %b %Y", "%d %B %Y", "%d/%m/%Y", "%d-%m-%Y", "%d.%m.%Y", "%b %d %Y", "%B %d %Y", "%d %b, %Y", "%B %d, %Y", "%b %d, %Y"):
        try:
            d = dt.datetime.strptime(s, fmt).date()
            return f"{d.day} {MONTHS[d.month - 1]} {d.year}"
        except ValueError:
            pass
    fail(f"I couldn't read the date '{s}'. Please write it like 30 Oct 2026.")


# ---------------------------------------------------------------- text → LaTeX
UNICODE = {
    "α": r"\alpha", "β": r"\beta", "γ": r"\gamma", "δ": r"\delta", "ε": r"\epsilon",
    "ζ": r"\zeta", "η": r"\eta", "θ": r"\theta", "ι": r"\iota", "κ": r"\kappa",
    "λ": r"\lambda", "μ": r"\mu", "ν": r"\nu", "ξ": r"\xi", "π": r"\pi", "ρ": r"\rho",
    "σ": r"\sigma", "τ": r"\tau", "υ": r"\upsilon", "φ": r"\phi", "χ": r"\chi",
    "ψ": r"\psi", "ω": r"\omega", "Γ": r"\Gamma", "Δ": r"\Delta", "Θ": r"\Theta",
    "Λ": r"\Lambda", "Ξ": r"\Xi", "Π": r"\Pi", "Σ": r"\Sigma", "Φ": r"\Phi",
    "Ψ": r"\Psi", "Ω": r"\Omega", "→": r"\to", "←": r"\leftarrow", "↔": r"\leftrightarrow",
    "⇒": r"\Rightarrow", "≤": r"\le", "≥": r"\ge", "≠": r"\neq", "≈": r"\approx",
    "∞": r"\infty", "±": r"\pm", "×": r"\times", "∂": r"\partial", "∑": r"\sum",
    "∫": r"\int", "√": r"\sqrt{}", "ℏ": r"\hbar", "∈": r"\in", "⊗": r"\otimes",
    "†": r"^\dagger", "²": r"^2", "³": r"^3", "½": r"\tfrac12",
}
TEXT_UNICODE = {"–": "--", "—": "---", "‘": "`", "’": "'", "“": "``", "”": "''", "…": r"\ldots{}", " ": " "}


def latexify(text):
    """Plain text to LaTeX. $...$ is kept as written; elsewhere unicode maths is
    converted, special characters are escaped, and the house words are styled."""
    parts = re.split(r"(\$[^$]*\$)", text)
    out = []
    for i, p in enumerate(parts):
        if i % 2 == 1:  # inside $...$
            out.append("".join(f" {UNICODE[c]} " if c in UNICODE and UNICODE[c][0] == "\\" else UNICODE.get(c, c) for c in p))
            continue
        # escape LaTeX specials that students won't mean as commands
        p = p.replace("\\", "\x00")  # protect intentional backslash commands
        p = re.sub(r"(?<!\x00)([&%#_])", r"\\\1", p)
        p = p.replace("~", r"\textasciitilde{}").replace("^", r"\textasciicircum{}")
        p = p.replace("\x00", "\\")
        for k, v in TEXT_UNICODE.items():
            p = p.replace(k, v)
        # unicode maths outside $...$: wrap runs in $...$
        p = re.sub("[" + "".join(map(re.escape, UNICODE)) + "]+",
                   lambda m: "$" + "".join(UNICODE[c] + (" " if UNICODE[c][-1].isalpha() else "") for c in m.group(0)).strip() + "$", p)
        # house words
        p = re.sub(r"(?i)\bblocker\s*:", r"\\textbf{Blocker:}", p)
        p = re.sub(r"(?i)\barnab\s*:", r"\\emph{Arnab:}", p)
        p = re.sub(r"(?i)^\s*done\s*:", "Done:", p)
        p = re.sub(r"(?i)\bcarried over\s*:", "Carried over:", p)
        p = re.sub(r"@([A-Z]{1,4})\b", r"\\at{\1}", p)
        out.append(p)
    s = "".join(out)
    return re.sub(r"\s+", " ", s).strip()


ACTION = re.compile(r"@([A-Z]{1,4})\s+to\s+(.+?)(?=\s*(?:@[A-Z]{1,4}\s+to\s)|$)")
DUE = re.compile(r"(?i)[,;]?\s*\b(?:due|by)\s+(\d{4}-\d{2}-\d{2}|\d{1,2}\s+[A-Za-z]{3,9}(?:\s+\d{4})?|\d{1,2}/\d{1,2}/\d{4})")
REPORT = re.compile(r"(?i)[,;]?\s*\(?\breport\b\)?")
ACTIONS, REFS = [], []   # filled while converting; written to the plan file


def due_date(s, year):
    s = s.strip()
    for fmt in ("%Y-%m-%d", "%d %b %Y", "%d %B %Y", "%d/%m/%Y"):
        for cand in (s, f"{s} {year}"):
            try:
                return dt.datetime.strptime(cand, fmt).date()
            except ValueError:
                pass
    fail(f"I couldn't read the due date '{s}'. Write it like 'due 20 Dec' or 'due 2026-12-20'.")


def take_actions(body, tags, year):
    """Find '@KEY to ...' actions (with optional 'due <date>' and 'report') and
    '#N' references. Actions are replaced by a placeholder the apply step numbers."""
    for kind, pat in (("done", r"(?i)\bdone\b"), ("carried", r"(?i)\bcarried over\b")):
        if re.search(pat, body):
            for n in re.findall(r"#(\d+)", body):
                REFS.append({"n": int(n), "kind": kind})
            break

    def one(m):
        key, text = m.group(1), m.group(2)
        due = DUE.search(text)
        d = due_date(due.group(1), year) if due else None
        text = DUE.sub("", text)
        report = bool(REPORT.search(text))
        text = REPORT.sub("", text).strip(" ,;.")
        k = len(ACTIONS)
        ACTIONS.append({"k": k, "key": key, "text": text, "due": d.isoformat() if d else None,
                        "report": report, "topics": tags or ""})
        return f"@{key} to {text} ACTIONPH{k}X"
    return ACTION.sub(one, body)


TAGS = re.compile(r"^\s*(T\d+(?:\s*[,/ ]\s*T\d+)*)\s*[:.\-–]?\s*(.*)$")
KEYRES = re.compile(r"(?i)^(.*?)\bkey result\s*(?:\(([^)]*)\))?\s*:\s*(.*)$")


def convert_points(lines, year=None):
    """Return (new_topics, points). Each point: (tags or None, oneoff title, latex)."""
    new_topics, points = [], []
    for raw in lines:
        line = raw.rstrip()
        if not line.strip():
            continue
        m = re.match(r"(?i)^\s*new topic\s+(T\d+)\s*[:\-]\s*([^|]+?)\s*(?:\|\s*(.*))?$", line)
        if m:
            new_topics.append((m.group(1).upper(), latexify(m.group(2)), latexify(m.group(3) or "")))
            continue
        if re.match(r"^\s*[-•]\s+", line) and points:  # sub-bullet of the previous point
            tags, title, text, subs = points[-1]
            subs.append(latexify(re.sub(r"^\s*[-•]\s+", "", line)))
            continue
        tags, title = None, None
        m = TAGS.match(line)
        if m:
            tags = ",".join(t.upper() for t in re.findall(r"T\d+", m.group(1), re.I))
            body = m.group(2)
        else:
            m2 = re.match(r"^\s*\*\s*([^:]+):\s*(.*)$", line)
            if m2:
                title, body = m2.group(1).strip(), m2.group(2)
            else:
                title, body = "General", line.strip()
        body = take_actions(body, tags, year or dt.date.today().year)
        k = KEYRES.match(body)
        if k:
            before, label, res = k.groups()
            text = (latexify(before) + " " if before.strip() else "") + \
                (f"\\keyresult[{latexify(label)}]{{{latexify(res)}}}" if label else f"\\keyresult{{{latexify(res)}}}")
        else:
            text = latexify(body)
        points.append([tags, latexify(title) if title else None, text, []])
    return new_topics, points


def topic_order(p):
    tags = p[0]
    if not tags:
        return (10**6,)
    return tuple(int(t[1:]) for t in tags.split(","))


# ---------------------------------------------------------------- file work
def slug(name):
    return re.sub(r"[^a-z]+", "-", name.lower()).strip("-")


# The template's unused first topic, and any uncommented point that uses T1.
PLACEHOLDER = re.compile(r"\\topic\{T1\}\{First topic\}(?:\s*\\begin\{about\}\{T1\}.*?\\end\{about\})?", re.S)
T1_USED = re.compile(r"(?m)^[^%\n]*\\pt\{[^}]*\bT1\b[^}]*\}")


def main():
    body = os.environ.get("ISSUE_BODY", "")
    if not body.strip():
        fail("The issue is empty.")
    f = parse_form(body)
    student = f.get("student", "").strip()
    if not student:
        fail("Please choose the student.")
    folder = MINUTES / slug(student)
    files = sorted(folder.glob("*-bydate.tex"))
    if not files:
        fail(f"There's no minutes file for {student} yet (expected minutes/{slug(student)}/<First>Arnab-bydate.tex).")
    tex_path = files[0]
    tex = tex_path.read_text(encoding="utf-8")

    persons = re.findall(r"\\person\{\s*([^}]+?)\s*\}\{\s*([^}]+?)\s*\}", tex)
    keys = {k: n for k, n in persons}
    skey = next((k for k, n in persons if k != "AR"), None)
    if not skey:
        fail(f"{tex_path.name} has no \\person line for the student.")

    date = norm_date(f.get("date", "") or f.get("meeting date", ""))
    kind = "update" if "update" in f.get("type", "").lower() else "meeting"   # "Meeting with Arnab" / "Progress update"
    who = f.get("written by", "The student").lower()
    author = {"the student": skey, "the student and arnab": f"{skey},AR", "arnab": "AR"}.get(who, skey)
    cancelled = "[x]" in f.get("cancelled?", "").lower()
    lines = f.get("points", "").split("\n")

    if kind == "update" and cancelled:
        fail("Only meetings can be cancelled. Untick 'Cancelled', or choose 'Meeting with Arnab'.")
    if kind == "meeting" and author != "AR" and re.search(r"\\begin\{meeting\}\{\s*" + re.escape(date) + r"\s*\}", tex) or \
       re.search(r"\\cancelled\{\s*" + re.escape(date) + r"\s*\}", tex):
        fail(f"{tex_path.name} already has a meeting on {date}. Edit that block in the file instead, or check the date.")

    block = []
    if cancelled:
        reason = latexify(" ".join(l.strip() for l in lines if l.strip()))
        block.append(f"\\cancelled{{{date}}}" + (f"[{reason}]" if reason else ""))
        npoints = 0
    else:
        new_topics, points = convert_points(lines, int(date.split()[-1]))
        if not points and not new_topics:
            fail("There are no points. Write one point per line, starting with its topic, e.g. T1 Done: ...")
        declared = set(re.findall(r"\\topic\{\s*(T\d+)\s*\}", tex))
        # The template's placeholder "T1 First topic" (Arnab, 10 Dec 2026): while no point uses it,
        # "New topic T1: ..." replaces it in place, so a student's first real topic is T1.
        ph = PLACEHOLDER.search(tex)
        if ph and not T1_USED.search(tex):
            declared.discard("T1")
        else:
            ph = None
        for tag, name, about in new_topics:
            if tag in declared:
                fail(f"{tag} already exists in {tex_path.name}. Pick a new number for the new topic.")
            decl = f"\\topic{{{tag}}}{{{name}}}" + (f"\n\\begin{{about}}{{{tag}}}\n  {about}\n\\end{{about}}" if about else "")
            if tag == "T1" and ph:
                tex = tex[:ph.start()] + decl + tex[ph.end():]   # stays in the "topics" section of the file
                ph = None
            else:
                block.append(decl)
            declared.add(tag)
        used = {t for p in points if p[0] for t in p[0].split(",")}
        if ph and "T1" in used:
            fail("T1 is still the template's placeholder, \"First topic\". Name it first by adding a line like "
                 "'New topic T1: Name | background' to this entry.")
        unknown = sorted(used - declared)
        if unknown:
            fail("These topics aren't declared yet: " + ", ".join(unknown) +
                 ". Add a line like 'New topic " + unknown[0] + ": Name | background', or fix the tag.")
        used_people = set(re.findall(r"\\at\{([A-Z]+)\}", " ".join(p[2] + " ".join(p[3]) for p in points)))
        stray = sorted(used_people - set(keys))
        if stray:
            fail("Unknown person key: @" + ", @".join(stray) + ". Known keys: " +
                 ", ".join(f"@{k} ({n})" for k, n in persons) + ".")
        points.sort(key=topic_order)  # the package wants points in topic order
        block.append(f"\\begin{{{kind}}}{{{date}}}[{author}]")
        for tags, title, text, subs in points:
            head = f"\\pt{{{tags}}}" if tags else f"\\pt*{{{title}}}"
            item = f"  {head} {text}"
            if subs:
                item += "\n  \\begin{itemize}\n" + "".join(f"    \\item {s}\n" for s in subs) + "  \\end{itemize}"
            block.append(item)
        block.append(f"\\end{{{kind}}}")
        npoints = len(points)

    stamp = f"% added from the Minutes form on {dt.date.today():%d %b %Y}"
    insert = "\n" + stamp + "\n" + "\n".join(block) + "\n"
    idx = tex.rfind("\\end{document}")
    if idx < 0:
        fail(f"{tex_path.name} has no \\end{{document}}.")
    tex = tex[:idx].rstrip("\n") + "\n" + insert + "\n" + tex[idx:]
    tex_path.write_text(tex, encoding="utf-8")
    plan = {"file": str(tex_path.relative_to(ROOT)), "date": date, "kind": kind, "points": npoints, "cancelled": cancelled,
            "student": student, "people": keys, "author": author, "actions": ACTIONS, "refs": REFS}
    pathlib.Path(os.environ.get("PLAN", "/tmp/minutes_plan.json")).write_text(json.dumps(plan, indent=1))
    print(json.dumps({k: plan[k] for k in ("file", "date", "kind", "points", "cancelled")}))


if __name__ == "__main__":
    main()
