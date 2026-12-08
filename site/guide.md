<img src="assets/banner.svg" alt="strings@iiserb internal" width="100%">

<p align="center"><a href="../README.md">Home</a> &nbsp;·&nbsp; <a href="tasks.md">Tasks</a> &nbsp;·&nbsp; <a href="minutes.md">Minutes</a> &nbsp;·&nbsp; <a href="calendars.md">Calendars</a> &nbsp;·&nbsp; <a href="reports.md">Reports</a> &nbsp;·&nbsp; <b>Guide</b></p>

# Guide

Shared workspace of the strings group at IISER Bhopal. Every task lives here as an **issue**, and every report lives in **`reports/`**. Everyone in the group can see all tasks and reports, so you can read each other's notes, summaries and calculations.

## The internal website

Everything here is also on the **[internal website](https://strings-iiserb-internal.aiassitantforarnabrudra.workers.dev)**: tasks, minutes (with the PDFs), calendars and reports. Only group members can open it. Enter your IISER email, and type the code that's emailed to you. If your address isn't accepted, ask Arnab to add it.

## How it works

| Step | What happens |
| --- | --- |
| 1. Task assigned | Arnab assigns a task. PointlessClaude opens an issue from the **Task** form, assigns it to you, puts the deadline on the strings@iiserbTasks calendar, and emails you the link. |
| 2. Working on it | Add the `in-progress` label, or drag the card to **In progress** on the Progresslog board. Post questions and updates as comments. A reminder arrives 2 days before the due date. |
| 3. Report | Submit your report in one of the three ways below. The issue gets the `review` label, and Arnab is notified. |
| 4. Review | Arnab approves it, or asks for changes. **Feedback is private:** the details come to you by email, and the issue only shows `approved` or `changes-requested`. |
| 5. Done | When approved, the issue is closed, the card moves to **Done**, and the calendar entry is ticked off. |

Only Arnab approves and closes tasks.

## Submitting a report

1. **On GitHub:** copy `reports/_template.md` into your folder, e.g. `reports/rahul-shaw/2026-12-15-jc-slides.md`, fill it in, and add any PDFs or notebooks beside it. Mention the issue number (`#12`) in the report.
2. **On the issue:** drag the PDF or file into a comment on the issue.
3. **By email:** reply to your "Task assigned" email with the report attached. PointlessClaude files it in your folder and links it on the issue.

## Meeting minutes

Every student keeps minutes of their meetings with Arnab in **`minutes/<first-last>/`**, in the group's LaTeX format. You write one date-wise file, and GitHub builds both PDFs, by date and by topic, each time you push. See [`minutes/README.md`](../minutes/README.md).

## Naming

- Folders: `reports/<first-last>/`
- Files: `YYYY-MM-DD-short-title.md` (or `.pdf`, `.ipynb`, `.tex`)

## Labels

| Label | Use |
| --- | --- |
| `reading` | Papers or notes to read and summarise |
| `calculation` | Analytic or numerical work |
| `writing` | Drafts, sections, referee reports |
| `talk` | Journal club, seminar or conference slides |
| `admin` | Bookings, forms, logistics |
| `in-progress` | Being worked on |
| `review` | Report submitted, waiting for Arnab |
| `changes-requested` | Arnab asked for changes (details by email) |
| `approved` | Approved by Arnab |
| `blocked` | Waiting on someone or something |

## Board

The **Progresslog** project has four columns: **To do → In progress → Review → Done**. New issues land in To do, and closed issues move to Done automatically. Drag your own card to In progress and Review as you go. The labels show the same status.

## Links

- Group website: https://aiassitantforarnabrudra.github.io/strings-iiserb
- Group list: strings_iiserb@googlegroups.com
- Secretary: aiassitantforarnabrudra@gmail.com
