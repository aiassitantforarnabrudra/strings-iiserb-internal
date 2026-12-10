<img src="assets/banner.svg" alt="pointless@iiserb" width="100%">

<p align="center"><a href="../README.md">Home</a> &nbsp;·&nbsp; <a href="tasks.md">Actions</a> &nbsp;·&nbsp; <a href="minutes.md">Research logbook</a> &nbsp;·&nbsp; <a href="calendars.md">Calendars</a> &nbsp;·&nbsp; <a href="reports.md">Notes</a> &nbsp;·&nbsp; <b>Guide</b></p>

# Guide

The shared workspace of the strings group at IISER Bhopal. Notes, Mathematica packages, arXivWatch and the calendars are shared with the whole group. Each student's **research logbook** is private: only that student and Arnab can open it. Arnab's feedback on your work comes to you privately by email.

## The internal website

Everything here is also on the **[internal website](https://strings-iiserb-internal.aiassitantforarnabrudra.workers.dev)**: the dashboard, the calendars, notes, packages and arXivWatch. Only group members can open it. Enter your IISER email and type the code that's emailed to you. If your address isn't accepted, ask Arnab to add it.

## Your research logbook

Your **research logbook** (formerly "Worldvolume") is the record of your work with Arnab: every meeting, the progress updates in between, filed by topic, and the actions that come out of them. It lives on its own private site, **[research logbook](https://research-logbook.aiassitantforarnabrudra.workers.dev/)**, and opens only for you and Arnab (same IISER email login).

| Step | What happens |
| --- | --- |
| 1. Entry | After each meeting (or for an update in between), click **＋ New entry** on your logbook page: pick the type and date, then one row per point with its topic. **＋ New topic** adds a topic. |
| 2. Actions | A point starting `@KEY to …` becomes a tracked action with a number (`#21`). Add `due 20 Dec` for a deadline and `report` if a write-up is needed. Actions with a deadline go on the Deadlines calendar and you're emailed. |
| 3. Reminders | Actions with a deadline get a reminder 2 days before, and a nudge every few days when overdue. Actions without one stay open until you mark them done. |
| 4. Done | In your next entry, write `Done #21`. For a `report` action, hand in the report too (see below). |
| 5. Approval | Arnab approves it, or asks for changes. **His feedback is private:** the details come to you by email. |
| 6. Closed | When approved, the action closes on your logbook page and on the calendar. |

**Changing an entry:** use **Edit** or **Delete** on the entry. Nothing is ever lost: the original stays, crossed out and marked "replaced" or "deleted". The page has two views, **By date** and **By topic**, with the matching PDF.

**By email:** you can also email the secretary with the subject `Logbook <date>` (a meeting) or `Update <date>` (a progress update) and your points as plain lines.

Only Arnab approves and closes actions. When he assigns something outside a meeting, it appears in your logbook as a short note written by him.

## Handing in a report

1. **On GitHub:** copy `reports/_template.md` into your folder, e.g. `reports/rahul-shaw/2026-12-15-jc-slides.md`, fill it in, and add any PDFs or notebooks beside it. Mention the action number (`#21`) in the report.
2. **By email:** reply to the email about the action with the report attached. PointlessClaude files it in your folder and links it on the action.

## Notes

Notes are listed on the **Notes** page by their title, with the author on the right. Use **＋ Add a note** at the top and pick your name: it opens the upload page for your folder. The title shown is the note's first `# heading` (or `\title{}` in LaTeX); for a PDF it is the file name. Each person's notes also appear under their name on the **Members** page.

## Mathematica packages

The **Mathematica** tab lists the group's own packages, with download links, how to load each one, and its functions (from the `::usage` messages). Add one with **＋ Add a package**: upload a `.wl` or `.m` file, or a whole folder with notebooks and a README. Put `(* :Author: Your Full Name *)` in the header and it also shows on your Members card. Details are in [packages/README.md](../packages/README.md).

## Administrative works

The **Admin** tab lists group duties and who holds them, such as journal club or seminar coordination. Not everyone has one. To add, change or end a duty, email aiassitantforarnabrudra@gmail.com with a subject starting **Admin:**, e.g. `Admin: Rahul Shaw, journal club coordinator from January 2027` or `Admin: remove Rahul Shaw, journal club coordinator`. Arnab's changes appear the next morning (anyone else's are checked with him first), on the Admin tab, the home page and the person's Members card.

## Naming

- Report folders: `reports/<first-last>/`
- Files: `YYYY-MM-DD-short-title.md` (or `.pdf`, `.ipynb`, `.tex`)

## Labels

| Label | Use |
| --- | --- |
| `action` | An action from a research logbook entry (in the private logbook repository) |
| `report` | The action needs a write-up |
| `review` | Marked done, waiting for Arnab's approval |
| `changes-requested` | Arnab asked for changes (details by email) |
| `approved` | Approved by Arnab |
| `in-progress` · `blocked` | Optional, if you want to show it |
| `minutes` | A research logbook entry (closed automatically once it's added) |

## Links

- Public website: https://aiassitantforarnabrudra.github.io/strings-iiserb
- Group list: strings_iiserb@googlegroups.com
- Secretary: aiassitantforarnabrudra@gmail.com
