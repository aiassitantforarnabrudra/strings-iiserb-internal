# How we work: text for the internal site's How we work page (internal only since Dec 2026; removed from the public site).
COUNSEL = "https://sites.google.com/iiserb.ac.in/counseling-cell"
IC = "https://www.iiserb.ac.in/womenCell/about"
SECRETARY = "aiassitantforarnabrudra@gmail.com"
SECTIONS = [
    ("Respect", ["<strong>Everyone is treated with respect</strong> in meetings, on email and on GitHub. Questions are always welcome."]),
    ("Research integrity", ["<strong>Check your calculations,</strong> and keep notebooks and code in the group repository, clean enough for someone else to rerun.",
                            "<strong>Report a mistake as soon as you find it.</strong> A wrong result caught early is a good thing."]),
    ("Meetings", ["<strong>Always come prepared to present at the blackboard,</strong> even if you're stuck: then present where you're stuck.",
                  "<strong>Be on time,</strong> and let everyone know early if you can't make it.",
                  "<strong>Disagree boldly about the physics,</strong> but never let it become personal.",
                  "<strong>Update your minutes right after the meeting:</strong> record what was decided and the new actions."]),
    ("Seminars and group talks", ["<strong>Members are strongly encouraged to attend all talks and seminars.</strong>"]),
    ("Credit and authorship", ["<strong>Author order is alphabetical</strong> on group papers, as is standard in high-energy theory.",
                               "<strong>Acknowledge help</strong> from anyone outside the author list.",
                               "<strong>Never present someone else's work, code or notes as your own.</strong>",
                               "<strong>Credit the group's tools:</strong> if you use a member's Mathematica package or notes, say so."]),
    ("Communication and time", ["<strong>No one is expected to reply outside working hours.</strong>",
                                "<strong>Keep regular office hours,</strong> so others know when they can find you.",
                                "<strong>If you're stuck for more than a week, say so;</strong> don't wait for the next meeting.",
                                "<strong>Feedback on your work comes privately</strong> by email from Arnab, never on GitHub."]),
    ("Travel and leave", ["<strong>You're free to take leave, and the group is free to carry on.</strong> Work and meetings continue while someone is away, so nobody's progress is put on hold, and you can catch up when you're back.",
                          "<strong>Discuss travel and leave with Arnab in advance,</strong> before you book anything.",
                          "<strong>Follow the institute's leave rules</strong> and apply through the usual channel.",
                          "<strong>Once it's agreed, email {SEC}</strong> the dates, place and purpose, so it shows under \"Who's away\" on the calendar.",
                          "<strong>Plan around group meetings:</strong> if you'll miss one, say so early."]),
    ("Using AI tools", ["<strong>AI is fine for coding, Mathematica and language help,</strong> but you are responsible for checking everything it produces.",
                        "<strong>AI output is never a source to cite.</strong>",
                        "<strong>Don't share unpublished group results with public AI tools</strong> without the consent of all your collaborators."]),
    ("Wellbeing and help", ["<strong>Research has hard stretches, and it's fine to struggle.</strong> Talk to Arnab about it.",
                            "<strong>If you have a complaint about a group member,</strong> you may talk to Arnab first.",
                            "<strong>If you have a complaint about Arnab,</strong> consult the Head of Department (HOD) or the DPGC for direction and advice.",
                            f'<strong>For counselling,</strong> IISER Bhopal has the <a href="{COUNSEL}">Counselling Cell</a>. '
                            f'<strong>For harassment complaints,</strong> it has the <a href="{IC}">Internal Committee</a>.']),
    ("Confidentiality", ["<strong>Unpublished results stay within the group</strong> until they're on arXiv.",
                         "<strong>The internal site and minutes always stay internal.</strong>"]),
]


def _slug(h):
    import re
    return re.sub(r"[^a-z]+", "-", h.lower()).strip("-")


def charter(public=False):
    """Internal layout: an "On this page" list beside one numbered row per section."""
    secs = SECTIONS[:-1] if public else SECTIONS
    sec = "the secretary" if public else f'<a href="mailto:{SECRETARY}?subject=Travel%20or%20leave">the secretary</a>'
    toc = '<nav class="toc" aria-label="On this page"><b>On this page</b>' + "".join(
        f'<a href="#{_slug(h)}"><span>{i:02d}</span>{h}</a>' for i, (h, _) in enumerate(secs, 1)) + "</nav>"
    rows = []
    for i, (h, ps) in enumerate(secs, 1):
        ps = [p.replace("{SEC}", sec) for p in ps]
        body = f"<p>{ps[0]}</p>" if len(ps) == 1 else "<ul>" + "".join(f"<li>{p}</li>" for p in ps) + "</ul>"
        rows.append(f'<div class="item" id="{_slug(h)}"><div class="n">{i:02d}</div><div><h3>{h}</h3>{body}</div></div>')
    return f'<div class="hwwgrid">{toc}<div class="charter">{"".join(rows)}</div></div>'


def foot(public):
    return ("Last updated December 2026." if public else
            f'Last updated December 2026 · Suggestions welcome: <a href="mailto:{SECRETARY}?subject=How%20we%20work">email the secretary</a>.')
