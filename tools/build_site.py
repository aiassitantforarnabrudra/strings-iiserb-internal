#!/usr/bin/env python3
"""Builds the internal site of strings@iiserb: README.md (home) and the pages in
site/, from the repo's issues, minutes and reports. Run by the "Internal site"
workflow; locally: ISSUES_JSON=issues.json python3 tools/build_site.py

Issues come from the GitHub API (GITHUB_TOKEN + GITHUB_REPOSITORY), or from the
file named in ISSUES_JSON."""
import datetime as dt
import json
import os
import pathlib
import re
import urllib.parse
import urllib.request

ROOT = pathlib.Path(__file__).resolve().parent.parent
REPO = os.environ.get("GITHUB_REPOSITORY", "aiassitantforarnabrudra/strings-iiserb-internal")
GH = f"https://github.com/{REPO}"
IST = dt.timezone(dt.timedelta(hours=5, minutes=30))
TODAY = dt.datetime.now(IST).date()

# Everyone the site knows about. Add new students here (and to the Worldvolume form).
MEMBERS = [
    # name, github, folder slug, role (in joining order)
    ("Aakash Kumar", "", "aakash-kumar", "iPhD"),
    ("Rahul Shaw", "rahulssw", "rahul-shaw", "PhD"),
    ("Biswajit Bhowmick", "BiswajitBhowmick", "biswajit-bhowmick", "PhD"),
    ("Prachiti Prasad Athalye", "prachiti-athalye", "prachiti-prasad-athalye", ""),
    ("Nihit Agarwal", "nihitvacuum", "nihit-agarwal", ""),
    ("Chiranjeeb Mahato", "chiranjeebverse", "chiranjeeb-mahato", "iPhD"),
]
BY_LOGIN = {g.lower(): n for n, g, _, _ in MEMBERS if g}
TASKS = []

CALENDARS = [
    ("Talks and journal clubs", "strings@iiserbEvents",
     "Seminars, journal clubs and talks, each with time, venue, speaker and agenda. Everyone gets an email the day before and that morning.",
     "MzYzYzA0ZGJiZjRjNzMzMTk5ODgxZDRlNmMwODg1ZjdlMzFlYWQ3ZmQzYzlmM2NkZTJjNmI2OGQ3ZDFlMTg3YUBncm91cC5jYWxlbmRhci5nb29nbGUuY29t", "talks"),
    ("Who's away", "string@iiserbTravel",
     "Travel and time away from IISER Bhopal. Email your dates, destination and purpose to the secretary and they're added within a day.",
     "M2NmNDcyZDAzZjU1MmIxNzJlODJhNDYwOTMwY2NjODVkYWRhOTBjN2I3ZTBmZGY4MWViZGE3NjE5YjkxMjk4MkBncm91cC5jYWxlbmRhci5nb29nbGUuY29t", "travel"),
    ("Deadlines", "strings@iiserbTasks",
     "Every task on its due date. You're invited to your own, so they show in your calendar too.",
     "MWE3MzMwZjMzZjViYWY2YzJjOGVmNDg1YjA1YzNkYjIxOWJhOGQzODYyYjQ1MmU1YzU2NTEyNGY5M2Q3MDYzYkBncm91cC5jYWxlbmRhci5nb29nbGUuY29t", "tasks"),
]
PUBLIC_SITE = "https://aiassitantforarnabrudra.github.io/strings-iiserb"
INTERNAL_SITE = "https://strings-iiserb-internal.aiassitantforarnabrudra.workers.dev"

PAGES = [("Home", "README.md"), ("Actions", "site/tasks.md"), ("Worldvolume", "site/minutes.md"),
         ("Calendars", "site/calendars.md"), ("Notes", "site/reports.md"), ("Guide", "site/guide.md")]


# ---------------------------------------------------------------- helpers
def rel(frm, to):
    """Relative link from page `frm` to repo path `to`."""
    return os.path.relpath(ROOT / to, (ROOT / frm).parent).replace(os.sep, "/")


def head(page, title, lede):
    banner = rel(page, "site/assets/banner.svg")
    nav = " &nbsp;·&nbsp; ".join(f"<b>{n}</b>" if p == page else f'<a href="{rel(page, p)}">{n}</a>' for n, p in PAGES)
    out = [f'<img src="{banner}" alt="pointless@iiserb" width="100%">', "", f"<p align=\"center\">{nav}</p>", "",
           f"# {title}", ""]
    if lede:
        out += [lede, ""]
    return out


def foot(page):
    return ["", "---", "",
            f"<sub>Built automatically from this repository on {dt.datetime.now(IST):%d %b %Y, %H:%M} IST. "
            f"Don't edit this page: it's regenerated. Public site: [{PUBLIC_SITE.split('//')[1]}]({PUBLIC_SITE}). "
            "Questions: aiassitantforarnabrudra@gmail.com</sub>", ""]


def fmt(d):
    return f"{d.day} {d:%b}" + (f" {d.year}" if d.year != TODAY.year else "")


def parse_date(s):
    s = (s or "").strip().strip("*_ ")
    for f in ("%Y-%m-%d", "%d %b %Y", "%d %B %Y", "%d/%m/%Y", "%d-%m-%Y", "%b %d %Y", "%B %d, %Y"):
        for cand in (s, f"{s} {TODAY.year}"):
            try:
                return dt.datetime.strptime(cand, f).date()
            except ValueError:
                pass
    return None


def form_field(body, label):
    m = re.search(r"^###\s+" + re.escape(label) + r"\s*\n+(.*?)(?=\n###\s|\Z)", body or "", re.S | re.I | re.M)
    if not m:
        return ""
    v = m.group(1).strip()
    return "" if v == "_No response_" else v


def md(s):
    return (s or "").replace("|", "\\|").replace("\n", " ").strip()


def strip_tex(s):
    s = re.sub(r"\\at\{(\w+)\}", r"@\1", s)
    s = re.sub(r"\\(?:textbf|emph|texttt|textit)\{([^{}]*)\}", r"\1", s)
    s = re.sub(r"\\keyresult(?:\[[^\]]*\])?\{([^{}]*)\}", r"Key result: \1", s)
    s = s.replace("$\\to$", "→").replace("\\to", "→").replace("$\\xi$", "ξ").replace("\\xi", "ξ")
    s = re.sub(r"\$([^$]*)\$", r"\1", s)
    s = re.sub(r"\\begin\{itemize\}|\\end\{itemize\}|\\item", " ", s)
    s = re.sub(r"\\[a-zA-Z]+\*?", "", s).replace("{", "").replace("}", "").replace("~", " ")
    s = s.replace("\\&", "&").replace("\\%", "%").replace("\\_", "_").replace("--", "–")
    return re.sub(r"\s+", " ", s).strip()


def write(path, lines):
    p = ROOT / path
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text("\n".join(lines), encoding="utf-8")


# ---------------------------------------------------------------- data: issues
def load_issues():
    if os.environ.get("ISSUES_JSON"):
        return json.loads(pathlib.Path(os.environ["ISSUES_JSON"]).read_text())
    tok = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
    out, page = [], 1
    while True:
        req = urllib.request.Request(f"https://api.github.com/repos/{REPO}/issues?state=all&per_page=100&page={page}",
                                     headers={"Authorization": f"Bearer {tok}", "Accept": "application/vnd.github+json"})
        with urllib.request.urlopen(req) as r:
            batch = json.load(r)
        out += batch
        if len(batch) < 100:
            return out
        page += 1


def tasks_from(issues):
    tasks = []
    for i in issues:
        if "pull_request" in i:
            continue
        labels = {l["name"] for l in i.get("labels", [])}
        if "minutes" in labels or not i["title"].lower().startswith("[task]"):
            continue
        if i.get("state_reason") == "not_planned":   # withdrawn or test actions
            continue
        body = i.get("body") or ""
        who = form_field(body, "Assigned to")
        if who.lower().startswith("someone else"):
            who = form_field(body, "Other assignee")
        if not who and i.get("assignees"):
            who = BY_LOGIN.get(i["assignees"][0]["login"].lower(), i["assignees"][0]["login"])
        due = parse_date(form_field(body, "Due date"))
        closed = i["state"] == "closed"
        if closed and "approved" in labels:
            st = ("🟢", "Done")
        elif closed:
            st = ("⚪", "Closed")
        elif "review" in labels:
            st = ("🟣", "Awaiting approval")
        elif "changes-requested" in labels:
            st = ("🟠", "Changes requested")
        elif due and due < TODAY:
            st = ("🔴", f"Overdue by {(TODAY - due).days} d")
        elif due and (due - TODAY).days <= 2:
            st = ("🟡", "Due today" if due == TODAY else f"Due in {(due - TODAY).days} d")
        elif "in-progress" in labels:
            st = ("🔵", "In progress")
        elif not due:
            st = ("⚪", "Open, no deadline")
        else:
            st = ("⚪", "Open")
        closed_at = dt.datetime.fromisoformat(i["closed_at"].replace("Z", "+00:00")).date() if i.get("closed_at") else None
        frm = form_field(body, "From the Worldvolume")
        tasks.append(dict(n=i["number"], title=re.sub(r"(?i)^\[task\]\s*", "", i["title"]), who=who or "Unassigned",
                          due=due, closed=closed, closed_at=closed_at, st=st, url=i["html_url"], labels=labels,
                          topic=form_field(body, "Topic"), report="report" in labels,
                          from_date=(re.search(r",\s*(\d{1,2} \w{3} \d{4})", frm) or [None, ""])[1]))
    return tasks


# ---------------------------------------------------------------- data: minutes
def minutes_info():
    out = []
    for name, _, slug, _ in MEMBERS:
        folder = ROOT / "minutes" / slug
        texs = sorted(folder.glob("*-bydate.tex")) if folder.exists() else []
        if not texs:
            out.append(dict(name=name, slug=slug, tex=None))
            continue
        tex = texs[0].read_text(encoding="utf-8", errors="replace")
        body = re.sub(r"(?m)^\s*%.*$", "", tex)
        entries = list(re.finditer(r"\\begin\{(meeting|update)\}\{([^}]*)\}(?:\[[^\]]*\])?(.*?)\\end\{\1\}", body, re.S))
        meetings = [e for e in entries if e.group(1) == "meeting"]
        cancelled = re.findall(r"\\cancelled\{([^}]*)\}", body)
        dates = [parse_date(m.group(2)) for m in entries]
        last = entries[-1] if entries else None
        people = dict(re.findall(r"\\person\{\s*(\w+)\s*\}\{([^}]*)\}", body))
        actions, keyres = [], []
        if last:
            for pt in re.split(r"\\pt\*?", last.group(3))[1:]:
                t = re.sub(r"^\{[^}]*\}", "", pt.strip())
                for k, a in re.findall(r"\\at\{(\w+)\}\s*to\s+(.*?)(?=\\at\{|\\pt|$)", t, re.S):
                    who = people.get(k, k).split()[0]
                    actions.append(f"{who}: " + strip_tex(a).rstrip(". "))
                for k in re.findall(r"\\keyresult(?:\[([^\]]*)\])?", t):
                    keyres.append(strip_tex(k) or "Key result")
        topics = re.findall(r"\\topic\{\s*(T\d+)\s*\}\{([^}]*)\}", body)
        stem = texs[0].name[:-len("-bydate.tex")]
        out.append(dict(name=name, slug=slug, tex=texs[0], stem=stem, n=len(entries), n_meet=len(meetings),
                        n_upd=len(entries) - len(meetings), cancelled=len(cancelled),
                        last=dates[-1] if dates else None, last_raw=last.group(2) if last else "",
                        last_kind=last.group(1) if last else "",
                        actions=actions, keyres=keyres, topics=topics))
    return out


def entry_url(name, tasks):
    """The Worldvolume form, prefilled with the student and their open actions."""
    lines = [f"{(t['topic'] + ' ') if re.match(r'^T\d', t['topic'] or '') else ''}Carried over #{t['n']}: {t['title']}"
             for t in sorted(tasks, key=lambda t: t["n"]) if t["who"] == name and not t["closed"] and t["st"][1] != "Awaiting approval"]
    fields = {"student": name, "title": f"[Worldvolume] {name.split()[0]} "}
    if lines:
        fields["points"] = "\n".join(lines) + "\n"
    return form_url("minutes.yml", **fields)


def form_url(template, **fields):
    q = {"template": template, **fields}
    return f"{GH}/issues/new?" + urllib.parse.urlencode(q)


# ---------------------------------------------------------------- pages
def page_home(tasks, mins, reports):
    P = "README.md"
    open_t = [t for t in tasks if not t["closed"]]
    overdue = [t for t in open_t if t["st"][1].startswith("Overdue")]
    review = [t for t in open_t if t["st"][1] == "Awaiting approval"]
    week = [t for t in open_t if t["due"] and 0 <= (t["due"] - TODAY).days < 7]
    fresh = [m for m in mins if m.get("last") and (TODAY - m["last"]).days <= 7]
    L = head(P, "Group dashboard", f"Everything the group is working on, in one place. Updated {fmt(TODAY)}. "
             f"**Open the [internal website]({INTERNAL_SITE})** for the nicer view (sign in with your IISER email).")
    L += ["<table><tr>",
          f'<td align="center"><h2>{len(open_t)}</h2>open tasks</td>',
          f'<td align="center"><h2>{len(week)}</h2>due this week</td>',
          f'<td align="center"><h2>{len(overdue)}</h2>overdue</td>',
          f'<td align="center"><h2>{len(review)}</h2>awaiting approval</td>',
          f'<td align="center"><h2>{len(fresh)}</h2>entries this week</td>',
          "</tr></table>", ""]
    L += ["## Quick actions", "",
          f"[**＋ Add a Worldvolume entry**]({form_url('minutes.yml')}) &nbsp;·&nbsp; "
          f"[Report template](reports/_template.md) &nbsp;·&nbsp; "
          f"[How it works](site/guide.md)", ""]
    attn = sorted(overdue + review, key=lambda t: t["due"] or TODAY)
    L += ["## Needs attention", ""]
    if attn:
        L += ["| | Task | Who | Due | |", "|---|---|---|---|---|"]
        L += [f"| {t['st'][0]} | {md(t['title'])} | {md(t['who'])} | {fmt(t['due']) if t['due'] else '–'} | [#{t['n']}]({t['url']}) |" for t in attn]
    else:
        L += ["Nothing overdue, and no reports waiting for review."]
    L += ["", "## Coming up", ""]
    soon = sorted([t for t in open_t if t["due"] and 0 <= (t["due"] - TODAY).days <= 14], key=lambda t: t["due"])
    if soon:
        L += ["| | Task | Who | Due |", "|---|---|---|---|"]
        L += [f"| {t['st'][0]} | [{md(t['title'])}]({t['url']}) | {md(t['who'])} | {fmt(t['due'])} |" for t in soon]
    else:
        L += ["No deadlines in the next two weeks."]
    L += ["", "## Latest Worldvolume entries", "", "| Student | Last entry | Entries | Open actions | |", "|---|---|---|---|---|"]
    for m in mins:
        if not m["tex"]:
            continue
        age = f" ({(TODAY - m['last']).days} d ago)" if m.get("last") else ""
        pdf = f"minutes/{m['slug']}/{m['stem']}-bydate.pdf"
        L += [f"| {m['name']} | {m['last_raw'] or '–'}{age} | {m['n']} | {len(m['actions'])} | [PDF]({pdf}) |"]
    L += ["", "## Calendars", "", " &nbsp;·&nbsp; ".join(f"[{c[0]}](site/calendars.md#{c[4]})" for c in CALENDARS), ""]
    return P, L + foot(P)


def page_tasks(tasks):
    P = "site/tasks.md"
    L = head(P, "Tasks", "Open tasks per person, nearest deadline first. Click a task to open its issue.")
    L += ["Actions come from the Worldvolume entries: `@CM to …` in an entry opens one. "
          "🔴 overdue · 🟡 due within 2 days · 🔵 in progress · 🟣 in review · 🟠 changes requested · ⚪ to do · 🟢 done", ""]
    people = [n for n, *_ in MEMBERS] + sorted({t["who"] for t in tasks} - {n for n, *_ in MEMBERS})
    any_task = False
    for p in people:
        mine = [t for t in tasks if t["who"] == p]
        if not mine:
            continue
        any_task = True
        op = sorted([t for t in mine if not t["closed"]], key=lambda t: (t["due"] or dt.date.max))
        done = sorted([t for t in mine if t["closed"]], key=lambda t: t["closed_at"] or dt.date.min, reverse=True)
        L += [f"## {p}", "", f"{len(op)} open · {len(done)} done", ""]
        if op:
            L += ["| | Task | Due | Status |", "|---|---|---|---|"]
            L += [f"| {t['st'][0]} | [{md(t['title'])}]({t['url']}) | {fmt(t['due']) if t['due'] else '–'} | {t['st'][1]} |" for t in op]
        if done:
            L += ["", "<details><summary>Done</summary>", "", "| Task | Closed |", "|---|---|"]
            L += [f"| [{md(t['title'])}]({t['url']}) | {fmt(t['closed_at']) if t['closed_at'] else '–'} |" for t in done]
            L += ["", "</details>"]
        L += [""]
    if not any_task:
        L += ["No tasks yet. When Arnab assigns one, it appears here, on the Deadlines calendar and in your inbox.", ""]
    return P, L + foot(P)


def page_minutes(mins):
    P = "site/minutes.md"
    L = head(P, "Worldvolume", "Each student's record of meetings with Arnab and progress updates in between: date-wise and topic-wise PDFs, and a button to add the next entry (it fills in your open actions).")
    for m in mins:
        L += [f"## {m['name']}", ""]
        if not m["tex"]:
            L += ["No minutes file yet. See the [guide](../minutes/README.md#new-student).", ""]
            continue
        base = f"../minutes/{m['slug']}/{m['stem']}"
        add = entry_url(m["name"], TASKS)
        L += [f"[**Date-wise PDF**]({base}-bydate.pdf) &nbsp;·&nbsp; [**Topic-wise PDF**]({base}-bytopic.pdf) &nbsp;·&nbsp; "
              f"[Source]({base}-bydate.tex) &nbsp;·&nbsp; [**＋ Add entry**]({add})", ""]
        age = f", {(TODAY - m['last']).days} days ago" if m.get("last") else ""
        L += [f"**{m['n']}** entries ({m['n_meet']} meetings, {m['n_upd']} updates)" + (f", {m['cancelled']} cancelled" if m["cancelled"] else "") +
              f" · last on **{m['last_raw'] or '–'}**{age}", ""]
        if m["topics"]:
            L += ["Topics: " + " · ".join(f"`{t}` {strip_tex(n)}" for t, n in m["topics"]), ""]
        if m["keyres"]:
            L += ["Key results in the last entry: " + "; ".join(m["keyres"]), ""]
        if m["actions"]:
            L += [f"**Actions from {m['last_raw']}:**", ""] + [f"- [ ] {md(a)}" for a in m["actions"]] + [""]
    return P, L + foot(P)


def page_calendars():
    P = "site/calendars.md"
    L = head(P, "Calendars", "Three shared Google Calendars. Add them to your own calendar once and they stay up to date. "
             f"To see all three in one place, open the [Calendar tab of the internal website]({INTERNAL_SITE}/web/calendar.html).")
    for name, cal, desc, cid, anchor in CALENDARS:
        L += [f'<a id="{anchor}"></a>', "", f"## {name}", "", f"`{cal}`. {desc}", "",
              f"[**Add to my Google Calendar**](https://calendar.google.com/calendar/u/0?cid={cid}) &nbsp;·&nbsp; "
              f"[View]({INTERNAL_SITE}/web/calendar.html#{anchor})", ""]
    L += ["If a link asks you to request access, click **Request access**. Arnab approves it.", ""]
    return P, L + foot(P)


def page_reports(reports):
    P = "site/reports.md"
    L = head(P, "Notes", "Everything people share (reports for actions, slides, calculations, reading notes), newest first. Start one from the "
             "[report template](../reports/_template.md), or reply to your task email with the file attached.")
    any_r = False
    for name, _, slug, _ in MEMBERS:
        files = reports.get(slug, [])
        if not files:
            continue
        any_r = True
        L += [f"## {name}", "", "| Date | Report |", "|---|---|"]
        for f in files:
            m = re.match(r"(\d{4}-\d{2}-\d{2})-(.*)\.(\w+)$", f.name)
            date = fmt(dt.date.fromisoformat(m.group(1))) if m else "–"
            title = (m.group(2).replace("-", " ").capitalize() + f" ({m.group(3)})") if m else f.name
            L += [f"| {date} | [{md(title)}](../{f.relative_to(ROOT).as_posix()}) |"]
        L += [""]
    if not any_r:
        L += ["No reports yet."]
    ex = ROOT / "reports" / "_example"
    if ex.exists():
        L += ["", "See an [example of a finished report](../reports/_example/) for the expected level of detail.", ""]
    return P, L + foot(P)


def reports_index():
    out = {}
    for _, _, slug, _ in MEMBERS:
        d = ROOT / "reports" / slug
        if d.exists():
            out[slug] = sorted([f for f in d.iterdir() if f.is_file() and not f.name.startswith(".")],
                               key=lambda f: f.name, reverse=True)
    return out


def main():
    global TASKS
    tasks = tasks_from(load_issues())
    TASKS = tasks
    mins = minutes_info()
    reps = reports_index()
    for P, L in (page_home(tasks, mins, reps), page_tasks(tasks), page_minutes(mins), page_calendars(), page_reports(reps)):
        write(P, L)
    # the guide is hand-written: only refresh its header and nav
    g = ROOT / "site/guide.md"
    if g.exists():
        txt = g.read_text(encoding="utf-8")
        txt = re.sub(r"(?s)^<img src=.*?\n# Guide[ \t]*\n", "", txt)
        txt = re.sub(r"(?m)^# strings@iiserb: internal \(tasks and reports\)\s*\n", "", txt, count=1)
        hdr = head("site/guide.md", "Guide", "")
        g.write_text("\n".join(hdr) + "\n" + txt.lstrip(), encoding="utf-8")
    print(f"built: {len(tasks)} tasks, {sum(1 for m in mins if m['tex'])} minutes files, {sum(map(len, reps.values()))} reports")


if __name__ == "__main__":
    main()
