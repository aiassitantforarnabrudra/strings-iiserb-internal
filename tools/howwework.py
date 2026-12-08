# How we work: shared text for the public and internal sites. public=True drops section 8 and the secretary line.
COUNSEL = "https://sites.google.com/iiserb.ac.in/counseling-cell"
IC = "https://www.iiserb.ac.in/womenCell/about"
SECTIONS = [
    ("Respect", ["Everyone is treated with respect in meetings, on email and on GitHub. Questions are always welcome."]),
    ("Meetings", ["Come prepared: update your Worldvolume entry before the meeting, not after.",
                  "Be on time, and tell Arnab early if you can't make it.",
                  "Disagree with the physics, not the person."]),
    ("Credit and authorship", ["Author order on group papers is alphabetical, as is standard in high-energy theory.",
                               "Acknowledge help from anyone outside the author list.",
                               "Never present someone else's work, code or notes as your own. Shared notes, code and Mathematica packages stay in the group repository."]),
    ("Research integrity", ["Check your calculations, and keep notebooks and code clean enough for someone else to rerun.",
                            "Report a mistake as soon as you find it. A wrong result caught early is a good thing."]),
    ("Communication and time", ["No one is expected to reply late at night or at weekends.",
                                "Tell the secretary about travel and leave so the calendar stays right.",
                                "If you're stuck for more than a week, say so; don't wait for the next meeting."]),
    ("Using AI tools", ["AI is fine for coding, Mathematica and language help, but you are responsible for checking everything it produces.",
                        "AI output is never a source to cite.",
                        "Don't paste unpublished group results into public AI tools."]),
    ("Wellbeing and help", ["Research has hard stretches, and it's fine to struggle. Talk to Arnab, or to another faculty member if it's about him.",
                            f'IISER Bhopal also has the <a href="{COUNSEL}">Counselling Cell</a> and the <a href="{IC}">Internal Committee</a> for complaints.']),
    ("Confidentiality", ["The internal site, minutes and unpublished results stay within the group until they're on arXiv."]),
]


def cards(public, card_open='<div class="card">'):
    secs = SECTIONS[:-1] if public else SECTIONS
    out = []
    for i, (h, ps) in enumerate(secs, 1):
        body = ps[0] if len(ps) == 1 else "<ul>" + "".join(f"<li>{p}</li>" for p in ps) + "</ul>"
        if len(ps) == 1:
            body = f"<p>{body}</p>"
        out.append(f'{card_open}<p class="num">{i:02d}</p><h3>{h}</h3>{body}</div>')
    return "".join(out)


def foot(public):
    return ("Last updated December 2026." if public else
            'Last updated December 2026 · Suggestions welcome: <a href="mailto:aiassitantforarnabrudra@gmail.com?subject=How%20we%20work">email the secretary</a>.')
