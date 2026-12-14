#!/usr/bin/env python3
"""Builds the internal website (web/*.html) from the same data as build_site.py:
issues, minutes and reports. Served privately by Cloudflare Pages + Access.
Locally: ISSUES_JSON=issues.json python3 tools/build_web.py"""
import datetime as dt
import html
import json
import pathlib
import re
import shutil
import urllib.parse
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import build_site as S  # noqa: E402
import howwework as HWW  # noqa: E402

ROOT = S.ROOT
WEB = ROOT / "web"
E = html.escape
TABS = [("Home", "index.html"), ("Calendar", "calendar.html"), ("Notes", "notes.html"),
        ("Members", "members.html"),
        ("Mathematica", "mathematica.html"), ("arXivWatch", "arxivwatch.html"), ("Admin", "admin.html"),
        ("How we work", "how-we-work.html"), ("Guide", "guide.html")]
SECRETARY = "aiassitantforarnabrudra@gmail.com"
# The research logbooks (formerly "Worldvolume") are private (Arnab, 10 Dec 2026): each student's opens only for them and Arnab, on the
# "research logbook" site (repo research-logbook). This site shows counts only, from data/logbook-summary.json.
LOGBOOK = "https://research-logbook.aiassitantforarnabrudra.workers.dev"
KEYS = {"Arnab Rudra": "AR", "Aakash Kumar": "AK", "Rahul Shaw": "RS", "Biswajit Bhowmick": "BB",
        "Prachiti Prasad Athalye": "PA", "Nihit Agarwal": "NA", "Chiranjeeb Mahato": "CM"}
LOCK = ('<svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" '
        'aria-hidden="true" style="vertical-align:-1px"><rect x="5" y="11" width="14" height="10" rx="2"/><path d="M8 11V7a4 4 0 0 1 8 0v4"/></svg>')


def load_logbook():
    """Counts per student from the private site (no content): {name: {entries, open_actions, last, awaiting, ...}}."""
    f = S.ROOT / "data" / "logbook-summary.json"
    try:
        return json.loads(f.read_text(encoding="utf-8")).get("students", {})
    except (OSError, ValueError):
        return {}


def lb_line(c):
    if not c:
        return "Private research logbook"
    return (f'{c.get("entries", 0)} entries · {c.get("open_actions", 0)} open actions'
            + (f' · {c["awaiting"]} awaiting approval' if c.get("awaiting") else "")
            + (f' · {c["overdue"]} overdue' if c.get("overdue") else ""))


def lb_row(name, slug, c):
    return (f'<div class="row"><span class="dot{" done" if c and c.get("entries") else ""}"></span>'
            f'<div><div class="t"><a href="{LOGBOOK}/s/{slug}/">{LOCK} {E(name)}</a></div><div class="s">{lb_line(c)}</div></div>'
            f'<div style="text-align:right"><div class="when">{E(c.get("last") or "–") if c else "–"}</div></div></div>')


GROUP_CHAT = "https://chat.google.com/room/AAQAitXQEUs"   # Google Chat space "strings@iiserb", created by Arnab (members only)
CLS = {"🔴": "late", "🟡": "soon", "🔵": "prog", "🟣": "rev", "🟠": "chg", "🟢": "done", "⚪": ""}
FONTS = ('<link rel="preconnect" href="https://fonts.googleapis.com">'
         '<link href="https://fonts.googleapis.com/css2?family=Archivo:wdth,wght@112,800&family=Inter:wght@400;500;600&display=swap" rel="stylesheet">')
EMBED = "https://calendar.google.com/calendar/embed?src={src}&ctz=Asia%2FKolkata&mode={mode}&showTitle=0&showPrint=0&showCalendars=0"
CAL_SRC = {
    "talks": ("363c04dbbf4c733199881d4e6c0885f7e31ead7fd3c9f3cde2c6b68d7d1e187a%40group.calendar.google.com", "AGENDA"),
    "travel": ("3cf472d03f552b172e82a460930ccc85dada90c7b7e0fdf81ebda7619b912982%40group.calendar.google.com", "MONTH"),
    "tasks": ("1a7330f33f5baf6c2c8ef485b05c3db219ba8d3862b452e5c565124f93d7063b%40group.calendar.google.com", "AGENDA"),
}


def page(fname, title, head_html, body_html, script=""):
    nav = "".join(f'<a href="{f}"{" aria-current=\"page\"" if f == fname else ""}>{n}</a>' for n, f in TABS)
    full = "pointless@iiserb" if fname == "index.html" else f"{title} · pointless@iiserb"
    return f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>{E(full)}</title><meta name="robots" content="noindex, nofollow">
{FONTS}<link rel="stylesheet" href="style.css"></head>
<body>
<header class="top"><div class="wrap"><a class="brand" href="index.html">pointless@iiserb<small>internal</small></a><nav class="tabs" aria-label="Sections">{nav}</nav></div></header>
{head_html}
{body_html}
<footer><div class="wrap"><span>pointless@iiserb · IISER Bhopal · members only</span><span>Updated {dt.datetime.now(S.IST):%d %b %Y, %H:%M} IST · <a href="{GROUP_CHAT}" target="_blank" rel="noopener">💬 Group chat</a> · <a href="{S.PUBLIC_SITE}">Public site</a> · <a href="{S.GH}">Repository</a></span></div></footer>
<script>document.querySelector('.tabs [aria-current]')?.scrollIntoView({{inline:'center',block:'nearest'}})</script>
{script}
</body></html>
"""


def pagehead(title, lede, extra=""):
    return f'<section class="pagehead"><div class="wrap"><h1>{E(title)}</h1><p>{lede}</p>{extra}</div></section>'


def chip(t):
    return f'<span class="chip {CLS.get(t["st"][0], "")}">{E(t["st"][1])}</span>'


def task_row(t, who=True):
    due = S.fmt(t["due"]) if t["due"] else "–"
    sub = (E(t["who"]) + " · " if who else "") + f"#{t['n']}"
    return (f'<div class="row"><span class="dot {CLS.get(t["st"][0], "")}"></span>'
            f'<div><div class="t"><a href="{E(t["url"])}">{E(t["title"])}</a></div><div class="s">{sub}</div></div>'
            f'<div style="text-align:right"><div class="when">{due}</div>{chip(t)}</div></div>')


def build_home(lb, duties):
    tot = lambda k: sum(c.get(k, 0) for c in lb.values())
    stats = (f'<div class="stats"><div class="stat"><b>{tot("open_actions")}</b><span>open actions</span></div>'
             f'<div class="stat amb"><b>{tot("due_week")}</b><span>due this week</span></div>'
             f'<div class="stat red"><b>{tot("overdue")}</b><span>overdue</span></div>'
             f'<div class="stat vio"><b>{tot("awaiting")}</b><span>awaiting approval</span></div>'
             f'<div class="stat"><b>{tot("entries_week")}</b><span>entries this week</span></div></div>'
             f'<div class="actions"><a class="btn solid" href="{LOGBOOK}/">{LOCK} My research logbook</a>'
             f'<a class="btn" href="{GROUP_CHAT}" target="_blank" rel="noopener">💬 Group chat</a>'
             f'<a class="btn" href="guide.html">How it works</a></div>')
    head = pagehead("Group dashboard", f"Everything the group is working on, in one place. {S.fmt(S.TODAY)}.", stats)
    rows = "".join(lb_row(n, sl, lb.get(n)) for n, _, sl, _ in S.MEMBERS)
    cals = "".join(f'<a class="btn light" href="calendar.html#{c[4]}">{E(c[0])}</a>' for c in S.CALENDARS)
    body = f"""<section class="band"><div class="wrap grid2">
<div><h2 class="sec">Research logbooks</h2><div class="card rows">{rows}</div>
<p class="muted" style="margin:8px 0 0">{LOCK} Each research logbook is private: only that student and Arnab can open it. The numbers here are counts only.</p></div>
<div><h2 class="sec">Administrative works</h2><div class="card rows">{"".join(duty_row(d) for d in duties[:6]) or '<p class="none">No duties listed yet.</p>'}</div>
<p class="muted" style="margin:8px 0 0">{(f'<a href="admin.html">All {len(duties)} duties</a> · ') if duties else ''}<a href="{admin_mail()}">Add one by email</a></p>
<h2 class="sec" style="margin-top:28px">Calendars</h2><div class="actions" style="margin-top:0">{cals}</div>
<p class="muted" style="margin-top:22px">New to the group? Read <a href="how-we-work.html">How we work</a>.</p></div>
</div></section>"""
    return page("index.html", "Home", head, body)


def action_row(t):
    due = S.fmt(t["due"]) if t["due"] else "no deadline"
    meta = f"#{t['n']}" + (f" · from {E(t['from_date'])}" if t.get("from_date") else "") + (" · report" if t.get("report") else "")
    return (f'<div class="row"><span class="dot {CLS.get(t["st"][0], "")}"></span>'
            f'<div><div class="t"><a href="{E(t["url"])}">{E(t["title"])}</a></div><div class="s">{meta}</div></div>'
            f'<div style="text-align:right"><div class="when">{E(due)}</div>{chip(t)}</div></div>')


def build_worldvolume(lb):
    head = pagehead("Research logbook", "Each student's record of meetings with Arnab and progress updates in between, filed by topic, "
                    "with the actions that came out of them. Each logbook is private: only that student and Arnab can open it.",
                    f'<div class="actions"><a class="btn solid" href="{LOGBOOK}/">{LOCK} Open the research logbook site</a>'
                    f'<a class="btn" href="guide.html">How it works</a></div>')
    rows = "".join(lb_row(n, sl, lb.get(n)) for n, _, sl, _ in S.MEMBERS)
    body = (f'<section class="band"><div class="wrap"><div class="card rows">{rows}</div>'
            f'<p class="muted" style="margin:12px 0 0">Log in with your IISER email; you get a one-time code. '
            f'On your page you can add entries and topics, switch between by date and by topic, and download both PDFs. '
            f'Opening someone else\'s page shows "access denied".</p></div></section>')
    return page("worldvolume.html", "Research logbook", head, body)


# ---------------------------------------------------------------- people
# Current members for the Members page. Students' keys are in KEYS.
PEOPLE = [
    ("Current members", [("Arnab Rudra", "rudra@iiserb.ac.in", "", "https://sites.google.com/iiserb.ac.in/rudra/home"),
                  ("Aakash Kumar", "", "", ""),
                  ("Rahul Shaw", "rahul21@iiserb.ac.in", "rahulssw", ""),
                  ("Biswajit Bhowmick", "biswajitb22@iiserb.ac.in", "BiswajitBhowmick", ""),
                  ("Prachiti Prasad Athalye", "prachiti25@iiserb.ac.in", "prachiti-athalye", ""),
                  ("Nihit Agarwal", "nihit25@iiserb.ac.in", "nihitvacuum", ""),
                  ("Chiranjeeb Mahato", "chiranjeeb24@iiserb.ac.in", "chiranjeebverse", "")]),
]
# When each person joined the group (from Arnab), and any milestone to show after it. Students are listed in joining order.
JOINED = {"Arnab Rudra": "Sep 2020", "Aakash Kumar": "Aug 2021", "Rahul Shaw": "Jan 2022",
          "Biswajit Bhowmick": "Jan 2023", "Prachiti Prasad Athalye": "Aug 2025", "Nihit Agarwal": "Jan 2026",
          "Chiranjeeb Mahato": "Aug 2026"}
MILESTONE = {"Aakash Kumar": "Thesis defended Dec 2026"}
NO_ROLE_YET = {"Prachiti Prasad Athalye", "Nihit Agarwal"}  # role not settled yet: show only the join date
ROLE = {n: r for n, _, _, r in S.MEMBERS}


def load_cal():
    p = ROOT / "data" / "calendar.json"
    try:
        import json
        d = json.loads(p.read_text())
    except Exception:
        d = {}
    return {"talks": d.get("talks", []), "away": d.get("away", []), "updated": d.get("updated", "")}


def iso(s):
    try:
        return dt.date.fromisoformat(s[:10])
    except Exception:
        return None


def away_now(cal, name):
    for a in cal["away"]:
        st, en = iso(a.get("start", "")), iso(a.get("end", ""))
        if st and en and st <= S.TODAY <= en and a.get("name") == name:
            return a
    return None


def keys_by_name(mins):
    out = {}
    for m in mins:
        if m["tex"]:
            for k, n in re.findall(r"\\person\{\s*(\w+)\s*\}\{([^}]*)\}", m["tex"].read_text(encoding="utf-8", errors="replace")):
                out.setdefault(n.strip(), k)
    return out


# ---------------------------------------------------------------- calendar
def talk_card(t):
    d = iso(t.get("date", ""))
    soon = d and 0 <= (d - S.TODAY).days < 7
    when = (d.strftime("%a ") + S.fmt(d) if d else "–") + (f", {E(t['time'])}" if t.get("time") else "")
    bits = [E(x) for x in (t.get("speaker"), t.get("venue")) if x]
    return (f'<div class="row"><span class="dot{" soon" if soon else ""}"></span>'
            f'<div><div class="t">{E(t.get("title") or "Talk")}</div><div class="s">{" · ".join(bits)}</div>'
            + (f'<div class="s">{E(t["agenda"])}</div>' if t.get("agenda") else "") +
            f'</div><div style="text-align:right"><div class="when">{when}</div>{"<span class=\"chip soon\">This week</span>" if soon else ""}</div></div>')


def away_row(a, now):
    st, en = iso(a.get("start", "")), iso(a.get("end", ""))
    back = en + dt.timedelta(days=1) if en else None
    right = (f'<div class="when">back {S.fmt(back)}</div><span class="chip late">Away now</span>' if now
             else f'<div class="when">{S.fmt(st)} – {S.fmt(en)}</div><span class="muted">in {(st - S.TODAY).days} days</span>')
    return (f'<div class="row"><span class="dot{" late" if now else ""}"></span><div><div class="t">{E(a.get("name", ""))}</div>'
            f'<div class="s">{E(a.get("where") or "Away from IISER Bhopal")}</div></div><div style="text-align:right">{right}</div></div>')


# ---------------------------------------------------------------- past leaves (Arnab, 10 Dec 2026)
# data/leaves.json keeps every trip from the Travel calendar once it has ended (the daily run appends to it;
# calendar.json only holds current and future trips). Ended trips still in calendar.json are merged in too.
ACADEMIC = re.compile(r"academic|conference|school|workshop|seminar|symposium|colloquium|lecture|talk|visit|collaborat|meeting|NSM", re.I)
KIND_LABEL = {"leave": "Leave", "academic": "Academic", "other": "Not specified"}


def leave_kind(a):
    k = (a.get("kind") or "").strip().lower()
    if k in KIND_LABEL:
        return k
    w = (a.get("where") or "").strip()
    return "academic" if ACADEMIC.search(w) else ("leave" if w else "other")


def load_past(cal):
    try:
        logged = json.loads((ROOT / "data" / "leaves.json").read_text()).get("leaves", [])
    except Exception:
        logged = []
    seen, out = set(), []
    for a in list(logged) + list(cal["away"]):
        st, en = iso(a.get("start", "")), iso(a.get("end", ""))
        k = (a.get("name"), a.get("start"), a.get("end"))
        if st and en and en < S.TODAY and k not in seen:
            seen.add(k)
            out.append(dict(a, kind=leave_kind(a)))
    return sorted(out, key=lambda a: (a["start"], a["name"]), reverse=True)


def days_in(a, year=None):
    st, en = iso(a["start"]), iso(a["end"])
    if year is not None:
        st, en = max(st, dt.date(year, 1, 1)), min(en, dt.date(year, 12, 31))
    return max(0, (en - st).days + 1)


def split_days(trips, year):
    d = {k: 0 for k in KIND_LABEL}
    for a in trips:
        d[a["kind"]] += days_in(a, year)
    return d


def split_text(d):
    return " · ".join(f"{KIND_LABEL[k]} {n}" for k, n in d.items() if n)


def past_row(a, who=True, year=None):
    st, en = iso(a["start"]), iso(a["end"])
    n, full = (days_in(a, year) if year else days_in(a)), days_in(a)
    chipcls = {"academic": "prog", "leave": "", "other": ""}[a["kind"]]
    when = S.fmt(st) if st == en else f"{S.fmt(st)} – {S.fmt(en)}"
    title = E(a.get("name", "")) if who else E(a.get("where") or "Away from IISER Bhopal")
    sub = E(a.get("where") or "Away from IISER Bhopal") if who else ""
    return (f'<div class="row"><span class="dot {chipcls}"></span><div><div class="t">{title}</div>'
            + (f'<div class="s">{sub}</div>' if sub else "") +
            f'</div><div style="text-align:right"><div class="when">{when}</div>'
            f'<span class="chip {chipcls}">{KIND_LABEL[a["kind"]]}</span> <span class="muted">{n} day{"s" if n != 1 else ""}{f" of {full}" if n != full else ""}</span></div></div>')


def past_leaves_html(past, who=None):
    """Past leaves grouped by year, newest first. who=None: everyone, with days per person; else one person's."""
    if not past:
        return '<div class="card rows"><p class="none">No past leaves recorded yet.</p></div>' if who is None else ""
    years = sorted({y for a in past for y in range(iso(a["start"]).year, iso(a["end"]).year + 1)}, reverse=True)
    blocks = []
    for i, y in enumerate(years):
        touching = [a for a in past if days_in(a, y)]
        tot = split_days(touching, y)
        head = (f'<span class="d">{y}</span> <span class="muted">· {len(touching)} trip{"s" if len(touching) != 1 else ""} · '
                f'{sum(tot.values())} days away{(" (" + split_text(tot) + ")") if who else ""}</span>')
        inner = ""
        if who is None:
            people = by_surname({a["name"] for a in touching})
            rows = []
            for p in people:
                d = split_days([a for a in touching if a["name"] == p], y)
                rows.append(f'<div class="row"><span class="dot"></span><div><div class="t">{E(p)}</div><div class="s">{E(split_text(d))}</div></div>'
                            f'<div style="text-align:right"><div class="when">{sum(d.values())} days</div></div></div>')
            inner += f'<h4 class="subh" style="font-size:14px">Days away in {y}, per person</h4><div class="card rows">{"".join(rows)}</div>'
            inner += f'<h4 class="subh" style="font-size:14px">Trips</h4>'
        inner += '<div class="card rows">' + "".join(past_row(a, who is None, y) for a in touching) + "</div>"
        blocks.append(f'<details class="mtg"{" open" if i == 0 else ""}><summary>{head}</summary>{inner}</details>')
    note = ('<p class="muted" style="margin:8px 0 0">A trip over New Year appears under both years, with its days split between them. '
            'Leave = personal leave; Academic = conferences, schools, visits and talks.</p>')
    return "".join(blocks) + note


def build_calendar(tasks, cal, past=()):
    tabs = "".join(f'<button role="tab" id="t-{c[4]}" aria-selected="{"true" if i == 0 else "false"}" aria-controls="p-{c[4]}">{E(c[0])}</button>'
                   for i, c in enumerate(S.CALENDARS))
    head = pagehead("Calendar", "Talks, who's away, and deadlines: a summary first, the full calendar below. "
                    "Sign in to Google with an account the calendars are shared with to see every entry.",
                    f'<div class="subtabs" role="tablist" aria-label="Calendars">{tabs}</div>')
    talks = sorted([t for t in cal["talks"] if iso(t.get("date", "")) and iso(t["date"]) >= S.TODAY], key=lambda t: (t["date"], t.get("time") or ""))[:6]
    now = [a for a in cal["away"] if iso(a.get("start", "")) and iso(a.get("end", "")) and iso(a["start"]) <= S.TODAY <= iso(a["end"])]
    later = sorted([a for a in cal["away"] if iso(a.get("start", "")) and 0 < (iso(a["start"]) - S.TODAY).days <= 30], key=lambda a: a["start"])
    open_t = [t for t in tasks if not t["closed"] and t["due"]]
    dl = sorted([t for t in open_t if (t["due"] - S.TODAY).days <= 21], key=lambda t: t["due"])
    upd = f'<p class="muted" style="margin:10px 0 0">Summary updated {E(cal["updated"][:10])}. The calendar below is always live.</p>' if cal["updated"] else ""
    summary = {
        "talks": '<h3 class="sumh">Next talks</h3><div class="card rows">' + ("".join(talk_card(t) for t in talks) or '<p class="none">No talks scheduled yet.</p>') + "</div>" + upd,
        "travel": ('<div class="grid2"><div><h3 class="sumh">Away now</h3><div class="card rows">' + ("".join(away_row(a, True) for a in now) or '<p class="none">Everyone is at IISER Bhopal.</p>') +
                   '</div></div><div><h3 class="sumh">Next 30 days</h3><div class="card rows">' + ("".join(away_row(a, False) for a in later) or '<p class="none">No trips planned.</p>') + "</div></div></div>" + upd +
                   '<h3 class="sumh" id="past-leaves" style="margin-top:26px">Past leaves</h3>' + past_leaves_html(list(past))),
        "tasks": '<h3 class="sumh">Next three weeks</h3><div class="card rows">' + ("".join(task_row(t) for t in dl) or '<p class="none">No deadlines in the next three weeks.</p>') +
                 '</div><p class="muted" style="margin:10px 0 0">Actions without a deadline are in each student\'s research logbook (🔒 links on <a href="members.html">Members</a>).</p>',
    }
    panels = []
    for i, (name, calname, desc, cid, anchor) in enumerate(S.CALENDARS):
        src, mode = CAL_SRC[anchor]
        panels.append(f"""<div role="tabpanel" id="p-{anchor}" aria-labelledby="t-{anchor}"{'' if i == 0 else ' hidden'}>
<div class="calhead"><div><h2>{E(name)}</h2><p>{E(desc)}</p></div><a class="btn light" href="https://calendar.google.com/calendar/u/0?cid={cid}">Add to my Google Calendar</a></div>
{summary[anchor]}
<h3 class="sumh" style="margin-top:26px">Full calendar</h3>
<div class="frame"><iframe title="{E(name)} calendar" loading="lazy" src="{EMBED.format(src=src, mode=mode)}"></iframe></div></div>""")
    body = f'<main class="wrap" style="padding-bottom:30px">{"".join(panels)}</main>'
    script = """<script>{const tabs=[...document.querySelectorAll('[role=tab]')];
function show(id){tabs.forEach(t=>{const on=t.id==='t-'+id;t.setAttribute('aria-selected',on);document.getElementById(t.getAttribute('aria-controls')).hidden=!on});if(location.hash!=='#'+id)history.replaceState(null,'','#'+id)}
tabs.forEach(t=>t.addEventListener('click',()=>show(t.id.slice(2))));
const h=location.hash.slice(1);if(['talks','travel','tasks'].includes(h))show(h);}</script>"""
    return page("calendar.html", "Calendar", head, body, script)


# ---------------------------------------------------------------- notes
def note_info(f, name, slug):
    """Title from the note itself (# heading, \title{} or front matter); the file name otherwise."""
    mm = re.match(r"(\d{4}-\d{2}-\d{2})-(.*)\.(\w+)$", f.name)
    date = dt.date.fromisoformat(mm.group(1)) if mm else None
    title = mm.group(2).replace("-", " ").capitalize() if mm else f.stem
    nums = []
    if f.suffix.lower() in (".md", ".tex", ".txt"):
        txt = f.read_text(encoding="utf-8", errors="replace")
        t = (re.search(r"^#\s+(.+)$", txt, re.M) or re.search(r"\\title\{([^}]*)\}", txt))
        if t and "<" not in t.group(1):
            title = t.group(1).strip()
        nums = sorted(set(re.findall(r"#(\d+)", txt)), key=int)[:4]
    href = f"files/{slug}/{f.name}" if f.suffix.lower() == ".pdf" else f"{S.GH}/blob/main/{f.relative_to(ROOT).as_posix()}"
    return {"title": title, "date": date, "ext": (mm.group(3) if mm else f.suffix[1:]).upper(),
            "href": href, "who": name, "slug": slug, "acts": nums}


def all_notes(reports):
    out = []
    for name, _, slug, _ in S.MEMBERS:
        out += [note_info(f, name, slug) for f in reports.get(slug, [])]
    return sorted(out, key=lambda n: (n["date"] or dt.date.min, n["title"]), reverse=True)


def note_row(n, who=True):
    acts = " · ".join(f'<a href="{E(S.GH)}/issues/{a}">#{a}</a>' for a in n["acts"])
    sub = f'<span class="tag">{E(n["ext"])}</span>' + (f" for {acts}" if acts else "")
    right = (f'<div class="who">{E(n["who"])}</div>' if who else "") + f'<div class="s">{S.fmt(n["date"]) if n["date"] else "–"}</div>'
    return (f'<div class="row note" data-t="{E(n["title"].lower())}" data-d="{n["date"] or ""}"><span class="dot prog"></span>'
            f'<div><div class="t"><a href="{E(n["href"])}">{E(n["title"])}</a></div><div class="s">{sub}</div></div>'
            f'<div style="text-align:right">{right}</div></div>')


def add_note_menu():
    items = "".join(f'<a href="{E(S.GH)}/upload/main/reports/{slug}">{E(name)}</a>' for name, _, slug, _ in S.MEMBERS)
    return (f'<details class="menu"><summary class="btn solid">＋ Add a note</summary><div class="menu-list">'
            f'<p>Whose note is it?</p>{items}</div></details>')


def build_notes(reports):
    notes = all_notes(reports)
    head = pagehead("Notes", "Everything people share: reports for actions, journal club slides, calculations, reading notes. "
                    "A note that mentions an action number (#21) is linked to that action.",
                    f'<div class="actions">{add_note_menu()}<a class="btn" href="{E(S.GH)}/blob/main/reports/_template.md">Note template</a>'
                    f'<a class="btn" href="{E(S.GH)}/tree/main/reports/_example">Example</a></div>')
    sort = ('<div class="sortbar"><span class="muted">{n} notes</span><div class="seg" role="group" aria-label="Sort notes">'
            '<button aria-pressed="true" data-k="d">Newest</button><button aria-pressed="false" data-k="t">A–Z</button></div></div>').format(n=len(notes))
    body = (f'<section class="band"><div class="wrap">{sort}<div class="card rows" id="notes">'
            f'{"".join(note_row(n) for n in notes) or "<p class=\"none\">Nothing shared yet. Use ＋ Add a note above.</p>"}</div></div></section>')
    script = """<script>{const box=document.getElementById('notes'),bs=[...document.querySelectorAll('.seg button')];
bs.forEach(b=>b.addEventListener('click',()=>{bs.forEach(x=>x.setAttribute('aria-pressed',x===b));const k=b.dataset.k;
[...box.querySelectorAll('.note')].sort((a,c)=>k==='t'?a.dataset.t.localeCompare(c.dataset.t):c.dataset.d.localeCompare(a.dataset.d)).forEach(r=>box.appendChild(r))}))}</script>"""
    return page("notes.html", "Notes", head, body, script)


# ---------------------------------------------------------------- admin
def load_admin():
    try:
        import json
        d = json.loads((ROOT / "data" / "admin.json").read_text())
    except Exception:
        d = {}
    return d.get("duties", [])


def duty_row(d, who=True):
    since = f'since {E(d["since"])}' if d.get("since") else ""
    sub = " · ".join(x for x in (E(d.get("note", "")), since) if x)
    if not who:
        sub = '<span class="tag">DUTY</span> ' + sub
    right = f'<div class="who">{E(d.get("who", ""))}</div>' if who else ""
    return (f'<div class="row"><span class="dot vio"></span><div><div class="t">{E(d.get("duty", ""))}</div>'
            f'{("<div class=\"s\">" + sub + "</div>") if sub else ""}</div><div style="text-align:right">{right}</div></div>')


def admin_mail():
    return f"mailto:{SECRETARY}?subject=" + "Admin%3A%20"


# Arnab, 12 Dec 2026: the invitation, sent by the coordinator in their own name; local hospitality only, nothing on travel.
INVITE = """Subject: Invitation to visit IISER Bhopal
Cc: rudra@iiserb.ac.in

Dear Prof. [Name],

We are happy to invite you to visit the Indian Institute of Science Education and Research Bhopal (IISERB) for scientific collaboration and interactions with the members of the strings@iiserb group, between [start date] and [end date], [year]. We would also be glad if you could give a talk, or a series of lectures, during your visit.

We will take care of your local hospitality during your stay in Bhopal.

We look forward to welcoming you to the Institute.

With best regards,
[Your name]
strings@iiserb group, Department of Physics
Indian Institute of Science Education and Research Bhopal
Bhopal Bypass Road, Bhauri, Bhopal 462 066, Madhya Pradesh, India"""

COPY_JS = """<script>document.querySelectorAll('button.copy').forEach(function(b){b.addEventListener('click',function(){
var el=document.getElementById(b.dataset.copy),t=el?el.textContent:'',old=b.textContent;
function done(){b.textContent='Copied';setTimeout(function(){b.textContent=old},1500)}
if(navigator.clipboard){navigator.clipboard.writeText(t).then(done,function(){})}else{var r=document.createRange();r.selectNodeContents(el);var s=getSelection();s.removeAllRanges();s.addRange(r);document.execCommand('copy');done()}
})})</script>"""


# Arnab, 11 Dec 2026: the group coordinator's checklist for a talk by an internal speaker.
TALK_STEPS = (
    '<div class="card checklist"><h2 class="sec">Group coordinator: organising a talk by an internal speaker</h2><ol>'
    '<li><b>Class times:</b> confirm the class times of the faculty members, so the talk does not clash with their teaching.</li>'
    '<li><b>Audience:</b> check the audience size, so the room is big enough.</li>'
    '<li><b>Room:</b> check which rooms are free at that time.</li>'
    '<li><b>Booking:</b> email the physics office, for a classroom or for discussion room 111.</li>'
    '<li><b>Announcement:</b> once everything is fixed, email the assistant with the speaker, topic, time and venue.</li>'
    f'<li><b>Contacts and reminders:</b> ask <a href="mailto:{SECRETARY}?subject=Talk%3A%20">the AI assistant</a> whom to email and when to send reminders.</li>'
    '</ol></div>'
    # Arnab, 12 Dec 2026: an external speaker needs everything above, plus the invitation and the visitor hostel.
    '<div class="card checklist"><h2 class="sec">Group coordinator: inviting an external speaker</h2><ol>'
    '<li><b>Everything above:</b> all the steps for an internal speaker.</li>'
    '<li><b>Invitation:</b> send the invitation to the speaker, in your own name, with Arnab in cc. Say that we will take care of '
    'local hospitality; say nothing about travel. Use the template below.</li>'
    '<li><b>Dates:</b> once the invitation is accepted, confirm the dates with the speaker.</li>'
    '<li><b>Visitor hostel:</b> book the visitor hostel (VH) through CAS. Filling in the form is not enough: '
    'follow it up until the booking is confirmed, so that the paper does not get stuck somewhere.</li>'
    '</ol>'
    '<h3 class="tplh">Invitation template</h3>'
    '<pre class="tpl" id="invite">' + E(INVITE) + '</pre>'
    '<button type="button" class="btn ghost copy" data-copy="invite">Copy the template</button>'
    '</div>')


def build_admin(duties):
    head = pagehead("Administrative works", "Duties people in the group hold: committees, coordination, organising. Not everyone has one. "
                    "To add, change or end a duty, email the secretary with the subject “Admin: …”.",
                    f'<div class="actions"><a class="btn solid" href="{admin_mail()}">✉ Email the secretary</a></div>')
    order = [n for g, ppl in PEOPLE for n, *_ in ppl]
    ds = sorted(duties, key=lambda d: (order.index(d["who"]) if d.get("who") in order else 99, d.get("duty", "")))
    body = (f'<section class="band"><div class="wrap"><div class="card rows">'
            f'{"".join(duty_row(d) for d in ds) or "<p class=\"none\">No duties listed yet.</p>"}</div>'
            '<p class="muted" style="margin-top:14px">Example email: <b>Admin: Rahul Shaw, journal club coordinator from January 2027</b>. '
            'To end one: <b>Admin: remove Rahul Shaw, journal club coordinator</b>. Changes from Arnab appear the next morning; others are checked with him first.</p>'
            f'{TALK_STEPS}</div></section>')
    return page("admin.html", "Administrative works", head, body, COPY_JS)


# ---------------------------------------------------------------- Mathematica packages
PKG = ROOT / "packages"
PKG_EXT = (".wl", ".m")


def git_date(path):
    import subprocess
    try:
        out = subprocess.run(["git", "log", "-1", "--format=%cs", "--", str(path)], cwd=ROOT,
                             capture_output=True, text=True, timeout=20).stdout.strip()
        return dt.date.fromisoformat(out) if out else None
    except Exception:
        return None


def read_package(main, folder=None):
    """Details from the standard package header (* :Title: … *), BeginPackage and ::usage messages."""
    txt = main.read_text(encoding="utf-8", errors="replace")
    hdr = {k.strip().lower(): re.sub(r"\s+", " ", v).strip()
           for k, v in re.findall(r"\(\*\s*:([A-Za-z ]+):\s*(.*?)\*\)", txt, re.S)}
    ctx = re.search(r'BeginPackage\[\s*"([^"]+)"', txt)
    usage = []
    for name, u in re.findall(r'(\w+)::usage\s*=\s*"((?:[^"\\]|\\.)*)"', txt):
        u = u.replace('\\"', '"').replace("\\n", " ")
        usage.append((name, re.sub(r"\s+", " ", u).strip()))
    files = sorted([f for f in (folder.iterdir() if folder else [main]) if f.is_file() and not f.name.startswith(".")],
                   key=lambda f: (f != main, f.name.lower()))
    readme = next((f for f in files if f.name.lower() == "readme.md"), None)
    pdfs = [f for f in files if f.suffix.lower() == ".pdf"]
    doc = next((f for f in pdfs if "doc" in f.stem.lower() or "manual" in f.stem.lower()), pdfs[0] if pdfs else None)
    summary = hdr.get("summary") or hdr.get("description") or ""
    if not summary and readme:
        paras = [x.strip() for x in re.split(r"\n\s*\n", re.sub(r"(?m)^#.*$", "", readme.read_text(encoding="utf-8", errors="replace"))) if x.strip()]
        summary = re.sub(r"\s+", " ", paras[0]) if paras else ""
    base = folder or main
    return {"name": hdr.get("title") or (folder.name if folder else main.stem), "main": main, "files": files,
            "author": hdr.get("authors") or hdr.get("author", ""), "summary": summary, "version": hdr.get("package version") or hdr.get("version", ""),
            "mma": hdr.get("mathematica version", ""), "context": ctx.group(1) if ctx else main.stem + "`",
            "usage": usage, "doc": doc, "updated": git_date(base), "slug": re.sub(r"[^a-z0-9]+", "-", (folder or main).stem.lower()).strip("-"),
            "rel": base.relative_to(ROOT).as_posix()}


def all_packages():
    if not PKG.exists():
        return []
    out = []
    for x in sorted(PKG.iterdir(), key=lambda f: f.name.lower()):
        if x.name.startswith((".", "_")):
            continue
        if x.is_dir():
            mains = sorted([f for f in x.iterdir() if f.suffix in PKG_EXT], key=lambda f: (f.stem.lower() != x.name.lower(), f.name))
            if mains:
                out.append(read_package(mains[0], x))
        elif x.suffix in PKG_EXT:
            out.append(read_package(x))
    return out


def pkg_href(pk, f):
    return f"pkg/{f.relative_to(PKG).as_posix()}"


def package_card(pk):
    meta = " · ".join(x for x in (
        (f"by {E(pk['author'])}" if pk["author"] else ""), (f"version {E(pk['version'])}" if pk["version"] else ""),
        (f"Mathematica {E(pk['mma'])}" if pk["mma"] else ""), (f"updated {S.fmt(pk['updated'])}" if pk["updated"] else "")) if x)
    docbtn = (f'<a class="btn solid" href="{E(pkg_href(pk, pk["doc"]))}">📄 Documentation</a>' if pk.get("doc") else "")
    files = docbtn + "".join(f'<a class="btn light" href="{E(pkg_href(pk, f))}" download>{"⬇ " if f == pk["main"] else ""}{E(f.name)}</a>' for f in pk["files"])
    fn = pk["main"].name
    load = (f'<pre class="code"><code>(* after downloading {E(fn)} next to your notebook *)\n'
            f'Get[FileNameJoin[{{NotebookDirectory[], "{E(fn)}"}}]]\n\n'
            f'(* or once for all notebooks: copy it into the folder below, then use &lt;&lt; {E(pk["context"])} *)\n'
            f'SystemOpen[FileNameJoin[{{$UserBaseDirectory, "Applications"}}]]</code></pre>')
    fns = ""
    if pk["usage"]:
        fns = (f'<details class="mtg"><summary>Functions ({len(pk["usage"])})</summary><dl class="fns">'
               + "".join(f"<dt><code>{E(n)}</code></dt><dd>{E(u)}</dd>" for n, u in pk["usage"]) + "</dl></details>")
    return (f'<div class="mcard" id="{E(pk["slug"])}"><div class="mhead"><div><h2>{E(pk["name"])}</h2><span class="muted">{meta}</span></div>'
            f'<span class="tag"><b>ctx</b>{E(pk["context"])}</span></div>'
            f'{("<p style=\"margin:8px 0 0\">" + E(pk["summary"]) + "</p>") if pk["summary"] else ""}'
            f'<div class="links">{files}<a class="btn light" href="{E(S.GH)}/tree/main/{E(pk["rel"])}">Source on GitHub</a></div>'
            f'{fns}<details class="mtg"><summary>How to load it</summary>{load}</details></div>')


# The Pointless packages (from Arnab, 9 Dec 2026): name, subject, developers.
# Packages are shown alphabetically by name, and names alphabetically by surname (Arnab's rules), whatever order they're listed in here.
# A fourth field, the arXiv id, marks a package that's already published (so it's public).
POINTLESS = [
    ("PointlessSmash", "Massive spinor helicity (SMaSH: Simplify Massive Spinor Helicity)",
     ["Aakash Kumar", "Arnab Rudra", "Rahul Shaw"], "2606.27928"),
    ("PointlessTensor", "Tensor computations", ["Rahul Shaw", "Biswajit Bhowmick", "Aakash Kumar"], ""),
    ("PointlessQMech", "Quantum mechanics", ["Biswajit Bhowmick", "Arnab Rudra", "Rahul Shaw"], ""),
    ("PointlessQFT", "Quantum field theory", ["Prachiti Prasad Athalye", "Chiranjeeb Mahato", "Arnab Rudra"], ""),
    ("PointlessSFT", "String field theory", ["Arnab Rudra", "Biswajit Bhowmick", "Rahul Shaw"], ""),
]


def by_surname(names):
    """Alphabetical by surname, then first name."""
    return sorted(names, key=lambda n: (n.split()[-1].lower(), n.lower()))


# Guidelines for adding a package (Arnab, 9 Dec 2026). Same text in packages/README.md.
PKG_RULES = (
    '<div class="pkrules"><h2>Guidelines for adding a package</h2><ol>'
    '<li><b>Tests:</b> include a test file that runs cleanly in a fresh kernel.</li>'
    '<li><b>Documentation:</b> a LaTeX file, with its PDF: what the package does, how to load it, worked examples. '
    'Give every function a <code>::usage</code> message.</li>'
    '<li><b>Header:</b> title, authors (alphabetical by surname), version and Mathematica version at the top of the <code>.wl</code> file.</li>'
    '<li><b>Dependencies:</b> list any other packages it needs.</li>'
    '<li><b>Changes:</b> raise the version number and note what changed with each update.</li>'
    '<li><b>Keep it clean:</b> no unpublished data, large output files or personal paths.</li>'
    '</ol></div>')


def build_mathematica(pkgs):
    head = pagehead("Mathematica: the Pointless packages",
                    "The group is building towards a complete set of Mathematica packages for computations in theoretical physics, "
                    "together called the <b>Pointless packages</b>. They are free for group members to use until they are made public.",
                    PKG_RULES +
                    f'<div class="actions"><a class="btn solid" href="{E(S.GH)}/upload/main/packages">＋ Add a package</a>'
                    f'<a class="btn" href="{E(S.GH)}/blob/main/packages/README.md">How to add one</a></div>')
    by_name = {p["name"].lower(): p for p in pkgs}
    cards = []
    for name, subject, devs, arxiv in sorted(POINTLESS, key=lambda x: x[0].lower()):  # packages alphabetical too
        pk = by_name.get(name.lower())
        status = (f'<a class="chip done" href="#{E(pk["slug"])}">Files below</a>' if pk else '<span class="chip">Files not uploaded yet</span>')
        if arxiv:
            status = (f'<a class="chip rev" href="https://arxiv.org/abs/{E(arxiv)}">Published: arXiv:{E(arxiv)}</a> ' +
                      (status if pk else ""))
        cards.append(f'<div class="card"><h3 style="margin:0">{E(name)}</h3><p class="muted" style="margin:2px 0 10px">{E(subject)}</p>'
                     f'<p style="margin:0 0 12px"><span class="muted">Developed by</span><br>{"<br>".join(E(d) for d in by_surname(devs))}</p>{status}</div>')
    others = "".join(package_card(p) for p in sorted(pkgs, key=lambda p: p["name"].lower()))
    body = (f'<section class="band"><div class="wrap"><h2 class="sec" style="margin-top:0">Current packages</h2>'
            f'<div class="cols">{"".join(cards)}</div>'
            + (f'<h2 class="sec" style="margin-top:34px">Downloads and documentation</h2>{others}' if others else
               '<p class="muted" style="margin-top:18px">Downloads and documentation appear here once a package is uploaded with ＋ Add a package.</p>')
            + '</div></section>')
    return page("mathematica.html", "Mathematica", head, body)



# ---------------------------------------------------------------- arXivWatch
# Papers members recommend, from data/arxivwatch.json (written by tools/arxivwatch_add.py from the form).
# Three ways in: the Add box (worker/index.js, /api/arxivwatch), email to the secretary (daily run), or the GitHub form.
ARXIV_FORM = f"{S.GH}/issues/new?template=arxivwatch.yml"
ARXIV_NAMES = ["Nihit Agarwal", "Prachiti Prasad Athalye", "Biswajit Bhowmick", "Aakash Kumar",
               "Chiranjeeb Mahato", "Arnab Rudra", "Rahul Shaw"]   # sorted by surname; same list in worker/index.js


def load_arxiv():
    f = ROOT / "data" / "arxivwatch.json"
    try:
        papers = json.loads(f.read_text(encoding="utf-8")).get("papers", [])
    except (OSError, ValueError):
        papers = []
    # newest first; on the same day, the most recent nomination first, and papers nominated together
    # stay in the order the nominator gave them
    order = sorted(enumerate(papers), key=lambda ip: (ip[1].get("added", ""), ip[1].get("issue") or 0, -ip[0]), reverse=True)
    return [p for _, p in order]


def nice_date(iso_s):
    try:
        d = dt.date.fromisoformat(iso_s)
        return f"{d.day} {d:%b %Y}"
    except (TypeError, ValueError):
        return iso_s or ""


def authors_short(a, n=6):
    return ", ".join(a) if len(a) <= n else ", ".join(a[:n]) + " et al."


def arxiv_files(papers):
    """The whole list as BibTeX (for papers) and plain text (to share)."""
    bib, txt = [], [f"arXivWatch: papers recommended in pointless@iiserb ({len(papers)}), newest first", ""]
    for k, p in enumerate(papers, 1):
        year = (p.get("published") or "")[:4]
        note = f"Nominated by {p.get('by', '')} on {nice_date(p.get('added'))}" + (f": {p['why']}" if p.get("why") else "")
        esc = lambda t: t.replace("{", "").replace("}", "")
        bib.append("@article{" + p["id"].replace("/", ":") + ",\n"
                   f"  title         = {{{{{esc(p['title'])}}}}},\n"
                   f"  author        = {{{esc(' and '.join(p.get('authors', [])))}}},\n"
                   f"  year          = {{{year}}},\n"
                   f"  eprint        = {{{p['id']}}},\n"
                   f"  archivePrefix = {{arXiv}},\n"
                   f"  primaryClass  = {{{p.get('category', '')}}},\n"
                   f"  note          = {{{esc(note)}}}\n}}\n")
        txt += [f"{k}. {p['title']}", f"   {authors_short(p.get('authors', []), 8)}",
                f"   https://arxiv.org/abs/{p['id']}", f"   {note}"]
        if p.get("summary"):
            txt.append(f"   In short: {p['summary']}")
        if p.get("volunteers"):
            txt.append(f"   Presenting: {' and '.join(p['volunteers'])}")
        txt.append("")
    (WEB / "arxivwatch.bib").write_text("\n".join(bib), encoding="utf-8")
    (WEB / "arxivwatch.txt").write_text("\n".join(txt), encoding="utf-8")


def build_arxivwatch(papers):
    head = pagehead("arXivWatch", "Papers that group members recommend reading, newest first. Anyone in the group can add one.",
                    '<div class="actions"><a class="btn solid" href="#add">＋ Add a paper</a>'
                    '<a class="btn" href="arxivwatch.bib" download>⬇ Download list (.bib)</a>'
                    '<a class="btn" href="arxivwatch.txt" download>⬇ Download list (.txt)</a></div>')
    names = "".join(f'<option>{E(n)}</option>' for n in ARXIV_NAMES)
    box = f"""<div class="card" id="add" style="margin-bottom:26px;scroll-margin-top:130px">
<h3 style="margin:0 0 4px">Add a paper</h3>
<p class="muted" style="margin:0 0 14px">Paste the arXiv number, or an arXiv or INSPIRE link. The title and authors are filled in from arXiv, with today's date.</p>
<form id="axform" class="axform">
<label><span>arXiv number, or arXiv or INSPIRE link</span><input name="paper" required placeholder="2606.27928" autocomplete="off"></label>
<label><span>Your name</span><select name="who" required><option value="">Choose…</option>{names}</select></label>
<label class="wide"><span>Why read it? <span class="muted" style="font-weight:400">(optional)</span></span><input name="why" maxlength="600" placeholder="One line for the group"></label>
<button class="btn solid" type="submit">Add paper</button>
</form>
<p id="axmsg" class="axmsg" role="status" aria-live="polite"></p>
<p class="muted" style="margin:12px 0 0">Other ways: email <a href="mailto:{SECRETARY}?subject=arXiv%20">the secretary</a> with <code>arXiv</code> in the subject and the arXiv numbers or INSPIRE links in the body (added the next morning), or use the <a href="{E(ARXIV_FORM)}">form on GitHub</a>.</p>
</div>"""
    rows = []
    for p in papers:
        aid = E(p["id"])
        why = f'<p style="margin:6px 0 0"><span class="muted">Nominated by</span> <b>{E(p.get("by", ""))}</b>' + \
              (f': {E(p["why"])}' if p.get("why") else "") + "</p>"
        # the secretary's 1-2 line summary from the abstract (Arnab, 14 Dec 2026), and who volunteered to present it
        if p.get("summary"):
            why += (f'<p style="margin:8px 0 0"><span class="muted">In short</span> {E(p["summary"])} '
                    f'<span class="muted" style="font-size:12px">(summary by PointlessClaude)</span></p>')
        vols = [v for v in p.get("volunteers", []) if v]
        if vols:
            why += f'<p style="margin:8px 0 0"><span class="chip done">Presenting: {E(" and ".join(vols))}</span></p>'
        else:
            subj = urllib.parse.quote(f"Volunteer to present {p['id']}")
            why += (f'<p style="margin:8px 0 0"><a class="muted" href="mailto:{SECRETARY}?subject={subj}">'
                    f'🙋 Would you like to present this paper?</a></p>')
        rows.append(f'<div class="card" style="margin-bottom:14px"><div style="display:flex;justify-content:space-between;gap:12px;flex-wrap:wrap;align-items:baseline">'
                    f'<h3 style="margin:0;font-size:18px"><a href="https://arxiv.org/abs/{aid}">{E(p["title"])}</a></h3>'
                    f'<span class="chip">{E(nice_date(p.get("added")))}</span></div>'
                    f'<p class="muted" style="margin:4px 0 0">{E(authors_short(p.get("authors", [])))}</p>'
                    f'<p class="muted" style="margin:2px 0 0">arXiv:{aid}{(" · " + E(p["category"])) if p.get("category") else ""}'
                    f' · <a href="https://arxiv.org/pdf/{aid}">PDF</a></p>{why}</div>')
    listing = "".join(rows) or '<div class="card"><p class="none">No papers yet. Be the first: use the Add box above.</p></div>'
    count = f'<h2 class="sec" style="margin-top:0">The list <span class="muted" style="font-size:15px;font-weight:400">· {len(papers)} paper{"s" if len(papers) != 1 else ""}</span></h2>'
    script = """<script>
(function(){
  var f=document.getElementById('axform'), m=document.getElementById('axmsg'), KEY='axwho';
  try{var saved=localStorage.getItem(KEY); if(saved) f.who.value=saved;}catch(e){}
  function say(t,cls){m.textContent=t; m.className='axmsg '+(cls||'');}
  f.addEventListener('submit',function(ev){
    ev.preventDefault();
    var b=f.querySelector('button'); b.disabled=true; say('Adding…');
    try{localStorage.setItem(KEY,f.who.value);}catch(e){}
    fetch('/api/arxivwatch',{method:'POST',headers:{'Content-Type':'application/json'},
      body:JSON.stringify({paper:f.paper.value,who:f.who.value,why:f.why.value})})
    .then(function(r){return r.json().catch(function(){return {ok:false,error:'The Add box is not switched on yet.'};});})
    .then(function(d){
      if(d.ok){ say('Added '+d.ids.map(function(i){return 'arXiv:'+i;}).join(', ')+'. It will appear in the list in a minute or two (refresh the page).','ok');
        f.paper.value=''; f.why.value=''; }
      else if(d.error==='not-set-up'){ say('The Add box is not switched on yet. Please email the secretary or use the form on GitHub for now.','err'); }
      else { say(d.error||'Something went wrong. Please email the secretary instead.','err'); }
    })
    .catch(function(){ say('Could not reach the site. Please try again, or email the secretary.','err'); })
    .finally(function(){ b.disabled=false; });
  });
})();
</script>"""
    body = f'<section class="band"><div class="wrap">{box}{count}{listing}</div></section>'
    return page("arxivwatch.html", "arXivWatch", head, body, script)


# ---------------------------------------------------------------- minutes on the Members page
KATEX = ('<link rel="stylesheet" href="https://cdn.jsdelivr.net/npm/katex@0.16.11/dist/katex.min.css">'
         '<script defer src="https://cdn.jsdelivr.net/npm/katex@0.16.11/dist/katex.min.js"></script>'
         '<script defer src="https://cdn.jsdelivr.net/npm/katex@0.16.11/dist/contrib/auto-render.min.js" '
         'onload="renderMathInElement(document.body,{delimiters:[{left:\'$\',right:\'$\',display:false}],throwOnError:false})"></script>')


def tex_html(t):
    """A minutes point as HTML: bold/emph/tt kept, @KEY highlighted, maths left for KaTeX."""
    out = []
    for i, part in enumerate(re.split(r"(\$[^$]*\$)", t)):
        if i % 2:
            out.append(E(part))
            continue
        x = E(part)
        x = re.sub(r"\\at\{(\w+)\}", r'<b class="at">@\1</b>', x)
        for _ in range(2):
            x = re.sub(r"\\textbf\{([^{}]*)\}", r"<b>\1</b>", x)
            x = re.sub(r"\\(?:emph|textit)\{([^{}]*)\}", r"<em>\1</em>", x)
            x = re.sub(r"\\texttt\{([^{}]*)\}", r"<code>\1</code>", x)
            x = re.sub(r"\\keyresult(?:\[[^\]]*\])?\{([^{}]*)\}", r'<span class="kr">Key result: \1</span>', x)
        x = re.sub(r"\\(?:begin|end)\{itemize\}", "", x).replace("\\item", "<br>– ")
        x = x.replace("\\&", "&amp;").replace("\\%", "%").replace("\\_", "_").replace("~", " ").replace("--", "–")
        x = re.sub(r"\\[a-zA-Z]+\*?", "", x).replace("{", "").replace("}", "")
        out.append(x)
    return re.sub(r"\s+", " ", "".join(out)).strip()


def meetings_of(m):
    """[(date, author, cancelled_reason or None, [(topics, html)], "meeting" or "update")] in file order."""
    body = re.sub(r"(?m)(?<!\\)%.*$", "", m["tex"].read_text(encoding="utf-8", errors="replace"))
    out = []
    for g in re.finditer(r"\\begin\{(meeting|update)\}\{([^}]*)\}(?:\[([^\]]*)\])?(.*?)\\end\{\1\}|\\cancelled\{([^}]*)\}(?:\[([^\]]*)\])?", body, re.S):
        if g.group(5):
            out.append((g.group(5), "", g.group(6) or "", [], "meeting"))
            continue
        pts = []
        for pt in re.split(r"\\pt\*?(?=\s*\{)", g.group(4))[1:]:
            mm = re.match(r"\s*\{([^}]*)\}(.*)", pt, re.S)
            if mm:
                pts.append(([x.strip() for x in mm.group(1).split(",")], tex_html(mm.group(2))))
        out.append((g.group(2), g.group(3) or "", None, pts, g.group(1)))
    return out


def minutes_block(m):
    names = dict(m["topics"])
    ms = meetings_of(m)
    if not ms:
        return ""
    items = []
    for i, (date, by, canc, pts, kind) in enumerate(reversed(ms)):
        if canc is not None:
            items.append(f'<div class="mtg cancel"><span class="d">{E(date)}</span> <span class="muted">cancelled{(": " + E(canc)) if canc else ""}</span></div>')
            continue
        lis = "".join(f'<li><span class="tps">{"".join(f"<span class=tp title=\"{E(S.strip_tex(names.get(t, t)))}\">{E(t)}</span>" for t in ts)}</span><span class="tx">{h}</span></li>' for ts, h in pts)
        items.append(f'<details class="mtg"{" open" if i == 0 else ""}><summary><span class="d">{E(date)} · {"Update" if kind == "update" else "Meeting"}</span> '
                     f'<span class="muted">· {len(pts)} point{"s" if len(pts) != 1 else ""}{" · written by " + E(by) if by else ""}</span></summary><ul class="pts">{lis}</ul></details>')
    legend = " ".join(f'<span class="tag"><b>{E(t)}</b>{E(S.strip_tex(n))}</span>' for t, n in m["topics"])
    return f'<h3 class="subh">Minutes</h3><div class="topics" style="margin:0 0 8px">{legend}</div>{"".join(items)}'


# ---------------------------------------------------------------- members
def build_members(lb, cal, reports, duties, pkgs=(), past=()):
    keys = KEYS
    slugs = {n: sl for n, _, sl, _ in S.MEMBERS}
    notes = all_notes(reports)
    head = pagehead("Members", "Who's in the group, how to reach them, and what each person has put on the site. "
                    "The key (@CM) is what to use for them in research logbook entries.")
    sections = []
    for group, people in PEOPLE:
        cards = []
        for name, email, gh, web in people:
            a = away_now(cal, name)
            key = keys.get(name) or ("AR" if name == "Arnab Rudra" else "")
            contact = []
            if email:
                contact.append(f'<a href="mailto:{E(email)}">{E(email)}</a>')
            if gh:
                contact.append(f'GitHub <a href="https://github.com/{E(gh)}">{E(gh)}</a>')
            if web:
                contact.append(f'<a href="{E(web)}">Homepage</a>')
            badges = (f'<span class="tag"><b>@</b>{E(key)}</span>' if key else "") + \
                     (f' <span class="chip late">Away until {S.fmt(iso(a["end"]))}</span>' if a else "")
            role = "Faculty" if name == "Arnab Rudra" else (ROLE.get(name) or "")
            if name in NO_ROLE_YET:
                role = ""
            parts = []
            if name in slugs:
                c = lb.get(name)
                parts.append(f'<div class="row"><span class="dot{" done" if c and c.get("entries") else ""}"></span><div><div class="t">'
                             f'<a href="{LOGBOOK}/s/{slugs[name]}/">{LOCK} Open research logbook</a></div><div class="s">{lb_line(c)}</div></div>'
                             f'<div style="text-align:right"><div class="s">{("last " + E(c["last"])) if c and c.get("last") else ""}</div></div></div>')
            parts += [note_row(n, who=False) for n in notes if n["who"] == name]
            parts += [duty_row(d, who=False) for d in duties if d.get("who") == name]
            parts += [(f'<div class="row"><span class="dot soon"></span><div><div class="t"><a href="mathematica.html#{E(pk["slug"])}">{E(pk["name"])}</a></div>'
                       f'<div class="s"><span class="tag">WL</span> Mathematica package{(" · " + E(pk["summary"][:90])) if pk["summary"] else ""}</div></div>'
                       f'<div style="text-align:right"><div class="s">{S.fmt(pk["updated"]) if pk["updated"] else ""}</div></div></div>')
                      for pk in pkgs if name.split()[-1].lower() in pk["author"].lower() and name.split()[0].lower() in pk["author"].lower()]
            contrib = (f'<div class="rows contrib">{"".join(parts)}</div>' if parts else "")
            mine = [a for a in past if a.get("name") == name]
            if mine:
                contrib += ('<h3 class="subh">Past leaves <a class="muted" style="font-weight:400" href="calendar.html#travel">(all members)</a></h3>'
                            + past_leaves_html(mine, who=name))
            cards.append(f'<div class="mcard" id="{E(slugs.get(name, ""))}"><div class="mhead"><div><h2>{E(name)}</h2>'
                         f'<span class="muted">{" · ".join(E(x) for x in [role, ("Joined " + JOINED[name]) if name in JOINED else "", MILESTONE.get(name, "")] if x)}</span></div><div class="topics" style="margin:0">{badges}</div></div>'
                         f'<p class="contact">{" · ".join(contact) or "<span class=muted>No contact details yet.</span>"}</p>{contrib}</div>')
        sections.append(f'<h2 class="sec" style="margin-top:10px">{E(group)}</h2>{"".join(cards)}')
    body = f'<section class="band"><div class="wrap">{"".join(sections)}</div></section>'
    return page("members.html", "Members", head, body, KATEX)


def build_howwework():
    head = pagehead("How we work", "A few things we agree on, so everyone knows what to expect.")
    body = (f'<section class="band"><div class="wrap">{HWW.charter()}'
            f'<p class="muted" style="margin-top:22px">{HWW.foot(False)}</p></div></section>')
    return page("how-we-work.html", "How we work", head, body)


def build_guide():
    import markdown
    g = (ROOT / "site/guide.md").read_text(encoding="utf-8")
    g = re.sub(r"(?s)^<img src=.*?\n# Guide[ \t]*\n", "", g)
    g = re.sub(r"(?s)\n---\n\n<sub>Built automatically.*$", "", g)
    g = re.sub(r"\]\((\.\./)?((?:minutes|reports|packages)/[^)]*)\)", lambda m: f"]({S.GH}/blob/main/{m.group(2)})", g)
    content = markdown.markdown(g, extensions=["tables", "fenced_code"])
    content = content.replace("<table>", '<div class="scroll"><table>').replace("</table>", "</table></div>")
    head = pagehead("Guide", "How tasks, reports and minutes work in the group.")
    return page("guide.html", "Guide", head, f'<section class="band"><div class="wrap prose">{content}</div></section>')


def copy_files(mins, reps):
    """The website is served from web/ only, so the PDFs it links to are copied in."""
    shutil.rmtree(WEB / "pkg", ignore_errors=True)
    if PKG.exists():
        shutil.copytree(PKG, WEB / "pkg", ignore=shutil.ignore_patterns(".*", "_*"))
    for sub in ("pdf", "files"):
        shutil.rmtree(WEB / sub, ignore_errors=True)
    for m in mins:
        if m["tex"]:
            for f in m["tex"].parent.glob("*.pdf"):
                (WEB / "pdf" / m["slug"]).mkdir(parents=True, exist_ok=True)
                shutil.copy2(f, WEB / "pdf" / m["slug"] / f.name)
    for slug, files in reps.items():
        for f in files:
            if f.suffix.lower() == ".pdf":
                (WEB / "files" / slug).mkdir(parents=True, exist_ok=True)
                shutil.copy2(f, WEB / "files" / slug / f.name)


def main():
    tasks = S.tasks_from(S.load_issues())
    reps = S.reports_index()
    WEB.mkdir(exist_ok=True)
    copy_files([], reps)
    shutil.rmtree(WEB / "pdf", ignore_errors=True)   # the logbook PDFs now live on the private site only
    for old in ("tasks.html", "minutes.html", "calendars.html", "reports.html"):   # renamed or merged
        (WEB / old).unlink(missing_ok=True)
    cal = load_cal()
    past = load_past(cal)
    duties = load_admin()
    pkgs = all_packages()
    papers = load_arxiv()
    arxiv_files(papers)
    lb = load_logbook()
    out = {"worldvolume.html": build_worldvolume(lb),
           "calendar.html": build_calendar(tasks, cal, past), "notes.html": build_notes(reps), "members.html": build_members(lb, cal, reps, duties, pkgs, past),
           "mathematica.html": build_mathematica(pkgs), "arxivwatch.html": build_arxivwatch(papers),
           "admin.html": build_admin(duties), "how-we-work.html": build_howwework(), "index.html": build_home(lb, duties),
           "guide.html": build_guide()}
    for name, text in out.items():
        (WEB / name).write_text(text, encoding="utf-8")
    (ROOT / "_redirects").write_text("/ /web/ 302\n/index.html /web/ 302\n")
    print("web: built", ", ".join(out))


if __name__ == "__main__":
    main()
