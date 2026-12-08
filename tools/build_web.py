#!/usr/bin/env python3
"""Builds the internal website (web/*.html) from the same data as build_site.py:
issues, minutes and reports. Served privately by Cloudflare Pages + Access.
Locally: ISSUES_JSON=issues.json python3 tools/build_web.py"""
import datetime as dt
import html
import pathlib
import re
import shutil
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import build_site as S  # noqa: E402

ROOT = S.ROOT
WEB = ROOT / "web"
E = html.escape
TABS = [("Home", "index.html"), ("Worldvolume", "worldvolume.html"),
        ("Calendars", "calendars.html"), ("Reports", "reports.html"), ("Guide", "guide.html")]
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
    full = "strings@iiserb internal" if fname == "index.html" else f"{title} · strings@iiserb internal"
    return f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>{E(full)}</title><meta name="robots" content="noindex, nofollow">
{FONTS}<link rel="stylesheet" href="style.css"></head>
<body>
<header class="top"><div class="wrap"><a class="brand" href="index.html">strings@iiserb<small>internal</small></a><nav class="tabs" aria-label="Sections">{nav}</nav></div></header>
{head_html}
{body_html}
<footer><div class="wrap"><span>strings@iiserb · IISER Bhopal · members only</span><span>Updated {dt.datetime.now(S.IST):%d %b %Y, %H:%M} IST · <a href="{S.PUBLIC_SITE}">Public site</a> · <a href="{S.GH}">Repository</a></span></div></footer>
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


def build_home(tasks, mins):
    open_t = [t for t in tasks if not t["closed"]]
    overdue = [t for t in open_t if t["st"][1].startswith("Overdue")]
    review = [t for t in open_t if t["st"][1] == "Awaiting approval"]
    week = [t for t in open_t if t["due"] and 0 <= (t["due"] - S.TODAY).days < 7]
    fresh = [m for m in mins if m.get("last") and (S.TODAY - m["last"]).days <= 7]
    stats = (f'<div class="stats"><div class="stat"><b>{len(open_t)}</b><span>open actions</span></div>'
             f'<div class="stat amb"><b>{len(week)}</b><span>due this week</span></div>'
             f'<div class="stat red"><b>{len(overdue)}</b><span>overdue</span></div>'
             f'<div class="stat vio"><b>{len(review)}</b><span>awaiting approval</span></div>'
             f'<div class="stat"><b>{len(fresh)}</b><span>entries this week</span></div></div>'
             f'<div class="actions"><a class="btn solid" href="{E(S.form_url("minutes.yml"))}">＋ Add a Worldvolume entry</a>'
             f'<a class="btn" href="worldvolume.html">Worldvolume</a>'
             f'<a class="btn" href="guide.html">How it works</a></div>')
    head = pagehead("Group dashboard", f"Everything the group is working on, in one place. {S.fmt(S.TODAY)}.", stats)
    attn = sorted(overdue + review, key=lambda t: t["due"] or S.TODAY)
    soon = sorted([t for t in open_t if t["due"] and 0 <= (t["due"] - S.TODAY).days <= 14], key=lambda t: t["due"])
    mrows = "".join(
        f'<div class="row"><span class="dot{" done" if m.get("last") and (S.TODAY - m["last"]).days <= 14 else ""}"></span>'
        f'<div><div class="t"><a href="worldvolume.html#{m["slug"]}">{E(m["name"])}</a></div>'
        f'<div class="s">{m["n"]} entries · {sum(1 for t in open_t if t["who"] == m["name"])} open actions</div></div>'
        f'<div style="text-align:right"><div class="when">{E(m["last_raw"] or "–")}</div>'
        f'<span class="muted">{(str((S.TODAY - m["last"]).days) + " days ago") if m.get("last") else "no entries yet"}</span></div></div>'
        for m in mins if m["tex"])
    cals = "".join(f'<a class="btn light" href="calendars.html#{c[4]}">{E(c[0])}</a>' for c in S.CALENDARS)
    body = f"""<section class="band"><div class="wrap grid2">
<div><h2 class="sec">Needs attention</h2><div class="card rows">{"".join(task_row(t) for t in attn) or '<p class="none">Nothing overdue, and nothing waiting for your approval.</p>'}</div>
<h2 class="sec" style="margin-top:28px">Coming up</h2><div class="card rows">{"".join(task_row(t) for t in soon) or '<p class="none">No deadlines in the next two weeks.</p>'}</div></div>
<div><h2 class="sec">Latest entries</h2><div class="card rows">{mrows or '<p class="none">No entries yet.</p>'}</div>
<h2 class="sec" style="margin-top:28px">Calendars</h2><div class="actions" style="margin-top:0">{cals}</div></div>
</div></section>"""
    return page("index.html", "Home", head, body)


def action_row(t):
    due = S.fmt(t["due"]) if t["due"] else "no deadline"
    meta = f"#{t['n']}" + (f" · from {E(t['from_date'])}" if t.get("from_date") else "") + (" · report" if t.get("report") else "")
    return (f'<div class="row"><span class="dot {CLS.get(t["st"][0], "")}"></span>'
            f'<div><div class="t"><a href="{E(t["url"])}">{E(t["title"])}</a></div><div class="s">{meta}</div></div>'
            f'<div style="text-align:right"><div class="when">{E(due)}</div>{chip(t)}</div></div>')


def build_worldvolume(tasks, mins):
    legend = " ".join(f'<span class="chip {c}">{l}</span>' for c, l in
                      [("late", "Overdue"), ("soon", "Due soon"), ("rev", "Awaiting approval"), ("chg", "Changes requested"), ("done", "Done")])
    head = pagehead("Worldvolume", "Each student's record of meetings with Arnab: the minutes, and every action that came out of them. "
                    "Actions open with @KEY in an entry, close with Done #N, and finish when Arnab approves.",
                    f'<div class="actions"><a class="btn solid" href="{E(S.form_url("minutes.yml"))}">＋ Add an entry</a>'
                    f'<a class="btn" href="guide.html">How it works</a></div>')
    cards = []
    names = [m["name"] for m in mins]
    for m in mins:
        mine = [t for t in tasks if t["who"] == m["name"]]
        op = sorted([t for t in mine if not t["closed"] and t["st"][1] != "Awaiting approval"], key=lambda t: (t["due"] or dt.date.max, t["n"]))
        wait = [t for t in mine if not t["closed"] and t["st"][1] == "Awaiting approval"]
        done = sorted([t for t in mine if t["closed"]], key=lambda t: t["closed_at"] or dt.date.min, reverse=True)
        add = S.entry_url(m["name"], tasks)
        if not m["tex"]:
            cards.append(f'<div class="mcard" id="{m["slug"]}"><div class="mhead"><h2>{E(m["name"])}</h2></div><p class="none">No Worldvolume file yet.</p></div>')
            continue
        base = f'pdf/{m["slug"]}/{m["stem"]}'
        age = f' · {(S.TODAY - m["last"]).days} days ago' if m.get("last") else ""
        topics = "".join(f'<span class="tag"><b>{E(t)}</b>{E(S.strip_tex(n))}</span>' for t, n in m["topics"])
        keys = "".join(f'<div class="key"><b>Key result</b>{E(k)}</div>' for k in m["keyres"])
        acts = ""
        if op or wait or done:
            acts += f'<h3 style="font-size:17px;margin-top:16px">Actions · {len(op)} open{" · " + str(len(wait)) + " awaiting approval" if wait else ""}</h3>'
            acts += '<div class="rows">' + "".join(action_row(t) for t in wait + op) + "</div>"
            if done:
                acts += f'<details><summary>Done ({len(done)})</summary><div class="rows">{"".join(action_row(t) for t in done)}</div></details>'
        elif m["actions"]:
            acts = ("<h3 style=\"font-size:17px;margin-top:14px\">Actions from " + E(m["last_raw"]) +
                    " <span class=\"muted\">(before tracking started)</span></h3><ul class=\"todo\">" +
                    "".join(f"<li>{E(a)}</li>" for a in m["actions"]) + "</ul>")
        else:
            acts = '<p class="muted" style="margin-top:12px">No actions yet.</p>'
        preview = (f'<details><summary>Show the date-wise PDF here</summary><iframe class="pdf" loading="lazy" '
                   f'title="Worldvolume of {E(m["name"])}" src="{base}-bydate.pdf"></iframe></details>') if m["n"] else ""
        cards.append(f"""<div class="mcard" id="{m['slug']}"><div class="mhead"><h2>{E(m['name'])}</h2>
<span class="muted">{m['n']} entries{' (' + str(m['cancelled']) + ' cancelled)' if m['cancelled'] else ''} · last {E(m['last_raw'] or '–')}{age}</span></div>
<div class="links"><a class="btn light" href="{E(add)}"><b>＋ Add entry</b></a><a class="btn light" href="{base}-bydate.pdf">Date-wise PDF</a><a class="btn light" href="{base}-bytopic.pdf">Topic-wise PDF</a>
<a class="btn light" href="{E(S.GH)}/blob/main/minutes/{m['slug']}/{m['stem']}-bydate.tex">Source</a></div>
{('<div class="topics">' + topics + '</div>') if topics else ''}{keys}{acts}{preview}</div>""")
    others = sorted({t["who"] for t in tasks if not t["closed"]} - set(names))
    for who in others:
        mine = sorted([t for t in tasks if t["who"] == who and not t["closed"]], key=lambda t: (t["due"] or dt.date.max, t["n"]))
        cards.append(f'<div class="mcard"><div class="mhead"><h2>{E(who)}</h2><span class="muted">{len(mine)} open actions</span></div>'
                     f'<div class="rows">{"".join(action_row(t) for t in mine)}</div></div>')
    body = f'<section class="band"><div class="wrap"><p class="muted" style="margin:0 0 16px">{legend}</p>{"".join(cards)}</div></section>'
    return page("worldvolume.html", "Worldvolume", head, body)


def build_calendars():
    tabs = "".join(f'<button role="tab" id="t-{c[4]}" aria-selected="{"true" if i == 0 else "false"}" aria-controls="p-{c[4]}">{E(c[0])}</button>'
                   for i, c in enumerate(S.CALENDARS))
    head = pagehead("Calendars", "Talks, who's away, and deadlines. Sign in to Google with the account the calendars are shared with to see every entry.",
                    f'<div class="subtabs" role="tablist" aria-label="Calendars">{tabs}</div>')
    panels = []
    for i, (name, cal, desc, cid, anchor) in enumerate(S.CALENDARS):
        src, mode = CAL_SRC[anchor]
        panels.append(f"""<div role="tabpanel" id="p-{anchor}" aria-labelledby="t-{anchor}"{'' if i == 0 else ' hidden'}>
<div class="calhead"><div><h2>{E(name)}</h2><p>{E(desc)}</p></div><a class="btn light" href="https://calendar.google.com/calendar/u/0?cid={cid}">Add to my Google Calendar</a></div>
<div class="frame"><iframe title="{E(name)} calendar" loading="lazy" src="{EMBED.format(src=src, mode=mode)}"></iframe></div></div>""")
    body = f'<main class="wrap" style="padding-bottom:30px">{"".join(panels)}</main>'
    script = """<script>{const tabs=[...document.querySelectorAll('[role=tab]')];
function show(id){tabs.forEach(t=>{const on=t.id==='t-'+id;t.setAttribute('aria-selected',on);document.getElementById(t.getAttribute('aria-controls')).hidden=!on});if(location.hash!=='#'+id)history.replaceState(null,'','#'+id)}
tabs.forEach(t=>t.addEventListener('click',()=>show(t.id.slice(2))));
const h=location.hash.slice(1);if(['talks','travel','tasks'].includes(h))show(h);}</script>"""
    return page("calendars.html", "Calendars", head, body, script)


def build_reports(reports):
    head = pagehead("Reports", "Everything handed in for a task, newest first.",
                    f'<div class="actions"><a class="btn" href="{E(S.GH)}/blob/main/reports/_template.md">Report template</a>'
                    f'<a class="btn" href="{E(S.GH)}/tree/main/reports/_example">Example report</a></div>')
    blocks = []
    for name, _, slug, _ in S.MEMBERS:
        files = reports.get(slug, [])
        if not files:
            continue
        rows = []
        for f in files:
            mm = re.match(r"(\d{4}-\d{2}-\d{2})-(.*)\.(\w+)$", f.name)
            date = S.fmt(dt.date.fromisoformat(mm.group(1))) if mm else "–"
            title = mm.group(2).replace("-", " ").capitalize() if mm else f.name
            ext = mm.group(3).upper() if mm else ""
            href = f"files/{slug}/{f.name}" if f.suffix.lower() == ".pdf" else f"{S.GH}/blob/main/{f.relative_to(ROOT).as_posix()}"
            rows.append(f'<div class="row"><span class="tag">{E(ext)}</span><div class="t"><a href="{E(href)}">{E(title)}</a></div><div class="when">{date}</div></div>')
        blocks.append(f'<h2 class="sec" style="margin-top:8px">{E(name)}</h2><div class="card rows" style="margin-bottom:24px">{"".join(rows)}</div>')
    body = f'<section class="band"><div class="wrap">{"".join(blocks) or "<p class=\"none\">No reports yet. They appear here as soon as someone hands one in.</p>"}</div></section>'
    return page("reports.html", "Reports", head, body)


def build_guide():
    import markdown
    g = (ROOT / "site/guide.md").read_text(encoding="utf-8")
    g = re.sub(r"(?s)^<img src=.*?\n# Guide[ \t]*\n", "", g)
    g = re.sub(r"(?s)\n---\n\n<sub>Built automatically.*$", "", g)
    g = re.sub(r"\]\((\.\./)?((?:minutes|reports)/[^)]*)\)", lambda m: f"]({S.GH}/blob/main/{m.group(2)})", g)
    content = markdown.markdown(g, extensions=["tables", "fenced_code"])
    content = content.replace("<table>", '<div class="scroll"><table>').replace("</table>", "</table></div>")
    head = pagehead("Guide", "How tasks, reports and minutes work in the group.")
    return page("guide.html", "Guide", head, f'<section class="band"><div class="wrap prose">{content}</div></section>')


def copy_files(mins, reps):
    """The website is served from web/ only, so the PDFs it links to are copied in."""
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
    mins = S.minutes_info()
    reps = S.reports_index()
    WEB.mkdir(exist_ok=True)
    copy_files(mins, reps)
    for old in ("tasks.html", "minutes.html"):   # merged into worldvolume.html
        (WEB / old).unlink(missing_ok=True)
    out = {"index.html": build_home(tasks, mins), "worldvolume.html": build_worldvolume(tasks, mins),
           "calendars.html": build_calendars(), "reports.html": build_reports(reps), "guide.html": build_guide()}
    for name, text in out.items():
        (WEB / name).write_text(text, encoding="utf-8")
    (ROOT / "_redirects").write_text("/ /web/ 302\n/index.html /web/ 302\n")
    print("web: built", ", ".join(out))


if __name__ == "__main__":
    main()
