#!/usr/bin/env python3
"""Build the portfolio website from content.json.

Usage:
    python build.py            # writes the site to _site/
    python build.py --serve    # builds, then previews at http://localhost:8000

Edit content.json to change what the site says. You never need to touch this file
just to add a project, job, or skill.
"""

from __future__ import annotations

import argparse
import json
import re
import shutil
from datetime import date
from html import escape
from pathlib import Path

ROOT = Path(__file__).parent
OUT = ROOT / "_site"

# Soft pastel palette that project cards cycle through.
TINTS = ["lavender", "peach", "mint", "sky", "butter", "rose"]

# Small inline icon set (stroke icons, inherit currentColor).
ICONS = {
    "trophy": '<path d="M8 21h8M12 17v4M7 4h10v5a5 5 0 0 1-10 0V4Z"/><path d="M17 5h3v2a3 3 0 0 1-3 3M7 5H4v2a3 3 0 0 0 3 3"/>',
    "spark": '<path d="M12 3l1.9 5.6L19.5 10l-5.6 1.9L12 17.5l-1.9-5.6L4.5 10l5.6-1.4z"/><path d="M19 17l.7 2 2 .7-2 .7-.7 2-.7-2-2-.7 2-.7z"/>',
    "chart": '<path d="M3 3v18h18"/><path d="M7 15l4-4 3 3 5-6"/>',
    "code": '<path d="M8 6l-6 6 6 6M16 6l6 6-6 6M14 4l-4 16"/>',
    "briefcase": '<rect x="3" y="7" width="18" height="13" rx="2"/><path d="M9 7V5a2 2 0 0 1 2-2h2a2 2 0 0 1 2 2v2M3 13h18"/>',
    "linkedin": '<rect x="3" y="3" width="18" height="18" rx="3"/><path d="M8 10v7M8 7v.01M12 17v-4a2 2 0 0 1 4 0v4M12 10v7"/>',
    "mail": '<rect x="3" y="5" width="18" height="14" rx="2"/><path d="M3 7l9 6 9-6"/>',
    "github": '<path d="M9 19c-4 1.5-4-2-6-2.5M15 21v-3.5a3 3 0 0 0-.9-2.3c3-.3 6-1.5 6-6.5a5 5 0 0 0-1.4-3.5 4.7 4.7 0 0 0-.1-3.5s-1.1-.3-3.6 1.4a12.4 12.4 0 0 0-6.4 0C6.1 1.4 5 1.7 5 1.7a4.7 4.7 0 0 0-.1 3.5A5 5 0 0 0 3.5 8.7c0 5 3 6.2 6 6.5a3 3 0 0 0-.9 2.3V21"/>',
    "file": '<path d="M14 3H6a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V9z"/><path d="M14 3v6h6M9 14h6M9 17h4"/>',
    "arrow": '<path d="M7 17L17 7M8 7h9v9"/>',
    "award": '<circle cx="12" cy="9" r="6"/><path d="M8.5 14L7 22l5-3 5 3-1.5-8"/>',
    "cap": '<path d="M2 9l10-5 10 5-10 5z"/><path d="M6 11v5c3 2 9 2 12 0v-5"/>',
    "pin": '<path d="M12 21s-7-6.2-7-12a7 7 0 0 1 14 0c0 5.8-7 12-7 12z"/><circle cx="12" cy="9" r="2.5"/>',
    "users": '<circle cx="9" cy="8" r="3.5"/><path d="M2 20a7 7 0 0 1 14 0M16 4.5a3.5 3.5 0 0 1 0 7M18 14a6 6 0 0 1 4 6"/>',
    "palette": '<path d="M12 3a9 9 0 1 0 0 18c1.1 0 1.5-.8 1.5-1.5 0-1.5-1.5-1.5-1.5-3 0-1 .8-1.5 2-1.5h2a5 5 0 0 0 5-5C21 6 17 3 12 3z"/><circle cx="7.5" cy="11" r="1"/><circle cx="10" cy="7" r="1"/><circle cx="15" cy="7" r="1"/>',
}


def icon(name: str, size: int = 20) -> str:
    body = ICONS.get(name, ICONS["spark"])
    return (
        f'<svg class="icon" width="{size}" height="{size}" viewBox="0 0 24 24" fill="none" '
        f'stroke="currentColor" stroke-width="1.7" stroke-linecap="round" '
        f'stroke-linejoin="round" aria-hidden="true">{body}</svg>'
    )


def e(text: str) -> str:
    return escape(str(text), quote=True)


# ---------------------------------------------------------------- sections

def contact_buttons(links: dict, dark: bool = False) -> str:
    btns = []
    if links.get("linkedin"):
        btns.append(f'<a class="btn btn-primary" href="{e(links["linkedin"])}" target="_blank" rel="noopener">{icon("linkedin", 18)}Connect on LinkedIn</a>')
    if links.get("email"):
        btns.append(f'<a class="btn" href="mailto:{e(links["email"])}">{icon("mail", 18)}Email</a>')
    if links.get("resume"):
        btns.append(f'<a class="btn" href="{e(links["resume"])}" target="_blank" rel="noopener">{icon("file", 18)}Resume</a>')
    if links.get("github"):
        btns.append(f'<a class="btn btn-plain" href="{e(links["github"])}" target="_blank" rel="noopener">{icon("github", 18)}GitHub</a>')
    return "\n".join(btns)


def hero(c: dict) -> str:
    if c.get("photo"):
        portrait = f'<img class="portrait-img" src="{e(c["photo"])}" alt="Photo of {e(c["name"])}">'
    else:
        portrait = f'<div class="portrait-initials" aria-hidden="true">{e(c["initials"])}</div>'
    line1, line2 = (c.get("tagline") or [c["name"], ""])[:2]
    roles = c.get("roles", [])
    roles_json = e(json.dumps(roles))
    # Floating chips around the portrait, pulled from the first few roles.
    chips = "".join(
        f'<span class="float-chip chip-{i}">{e(r)}</span>' for i, r in enumerate(roles[1:4])
    )
    return f"""
<section class="hero" id="top">
  <div class="hero-bg" aria-hidden="true"><div class="orb o1"></div><div class="orb o2"></div><div class="orb o3"></div></div>
  <div class="container hero-inner">
    <div class="hero-text">
      <p class="hello reveal"><span class="wave" aria-hidden="true">👋</span> Hi, I'm {e(c["name"])}</p>
      <h1 class="reveal">{e(line1)}<br><em>{e(line2)}</em></h1>
      <p class="typed reveal" data-roles="{roles_json}"><span class="typed-text">{e((roles or [""])[0])}</span><span class="caret" aria-hidden="true"></span></p>
      <p class="headline reveal">{e(c["headline"])}</p>
      <div class="btn-row reveal">{contact_buttons(c["links"])}</div>
    </div>
    <div class="hero-visual reveal">
      <div class="portrait">{portrait}</div>
      {chips}
      <span class="loc-chip">{icon("pin", 14)}{e(c.get("location", ""))}</span>
    </div>
  </div>
</section>"""


def marquee(c: dict) -> str:
    items = c.get("marquee", [])
    if not items:
        return ""
    row = "".join(f"<span>{e(x)}</span><i aria-hidden='true'>✦</i>" for x in items)
    return f"""
<div class="marquee" aria-label="Organizations: {e(', '.join(items))}">
  <div class="marquee-track" aria-hidden="true">{row}{row}</div>
</div>"""


def stats(c: dict) -> str:
    cells = []
    for s in c.get("stats", []):
        m = re.match(r"^(\D*)(\d+)(.*)$", s["value"])
        if m:
            pre, num, suf = m.groups()
            val = f'{e(pre)}<span class="count" data-to="{num}">{num}</span>{e(suf)}'
        else:
            val = e(s["value"])
        cells.append(f'<div class="stat reveal"><span class="stat-value">{val}</span><span class="stat-label">{e(s["label"])}</span></div>')
    return f'<section class="stats-section"><div class="container stats">{"".join(cells)}</div></section>'


def section_head(num: str, kicker: str, title: str, em: str = "") -> str:
    title_html = e(title) + (f" <em>{e(em)}</em>" if em else "")
    return f'<div class="section-head reveal"><p class="kicker"><span>{e(num)}</span>{e(kicker)}</p><h2>{title_html}</h2></div>'


def about(c: dict) -> str:
    paras = "".join(f"<p>{e(p)}</p>" for p in c.get("about", []))
    edu = "".join(
        f"""<div class="edu card">
          <div class="edu-icon">{icon("cap", 22)}</div>
          <p class="date">{e(x.get("dates", ""))}</p>
          <h3>{e(x["school"])}</h3><p class="edu-degree">{e(x["degree"])}</p>
          <p class="muted small">{e(x.get("detail", ""))}</p>
        </div>"""
        for x in c.get("education", [])
    )
    return f"""
<section id="about"><div class="container">
  {section_head("01", "About", "A little", "about me")}
  <div class="about-grid">
    <div class="about-text reveal">{paras}</div>
    <div class="reveal">{edu}</div>
  </div>
</div></section>"""


def experience(c: dict) -> str:
    items = []
    for job in c.get("experience", []):
        roles = job.get("roles", [])
        main, rest = roles[0], roles[1:]
        extra = "".join(
            f'<li><span>{e(r["title"])}</span><span class="date">{e(r["dates"])}</span></li>' for r in rest
        )
        bullets = "".join(f"<li>{e(b)}</li>" for b in job.get("bullets", []))
        items.append(f"""
    <li class="job reveal">
      <div class="job-date">{e(main["dates"])}</div>
      <div class="job-body">
        <h3>{e(main["title"])} <span class="at">@ {e(job["org"])}</span></h3>
        {f'<ul class="other-roles">{extra}</ul>' if extra else ''}
        <ul class="bullets">{bullets}</ul>
      </div>
    </li>""")
    return f"""
<section id="experience"><div class="container">
  {section_head("02", "Experience", "Where I've", "been")}
  <ol class="jobs">{''.join(items)}</ol>
</div></section>"""


def projects(c: dict) -> str:
    cards = []
    for i, p in enumerate(c.get("projects", [])):
        tint = p.get("color") or TINTS[i % len(TINTS)]
        tags = "".join(f"<li>{e(t)}</li>" for t in p.get("tags", []))
        links = "".join(
            f'<a class="card-link" href="{e(l["url"])}" target="_blank" rel="noopener">{e(l["label"])}{icon("arrow", 16)}</a>'
            for l in p.get("links", [])
        )
        if p.get("image"):
            visual = f'<img src="{e(p["image"])}" alt="" loading="lazy">'
        else:
            visual = f'<div class="big-icon">{icon(p.get("icon", "spark"), 44)}</div>'
        cards.append(f"""
    <article class="project reveal tint-{e(tint)}">
      <div class="project-visual">{visual}<span class="badge">{e(p.get("badge", ""))}</span></div>
      <div class="project-body">
        <h3>{e(p["title"])}</h3>
        <p>{e(p["description"])}</p>
        <ul class="tags">{tags}</ul>
        {f'<div class="card-links">{links}</div>' if links else ''}
      </div>
    </article>""")
    return f"""
<section id="projects"><div class="container">
  {section_head("03", "Projects", "Things I've", "built & led")}
  <div class="project-grid">{''.join(cards)}</div>
</div></section>"""


def skills(c: dict) -> str:
    groups = "".join(
        f'<div class="skill-group reveal"><h3>{e(g["group"])}</h3>'
        f'<ul class="chips">{"".join(f"<li>{e(i)}</li>" for i in g["items"])}</ul></div>'
        for g in c.get("skills", [])
    )
    certs = "".join(f"<li>{icon('award', 18)}<span>{e(x)}</span></li>" for x in c.get("certifications", []))
    honors = "".join(f"<li>{icon('trophy', 18)}<span>{e(x)}</span></li>" for x in c.get("honors", []))
    return f"""
<section id="skills"><div class="container">
  {section_head("04", "Skills", "What I", "bring")}
  <div class="skill-grid">{groups}</div>
  <div class="two-col">
    <div class="card reveal"><h3 class="list-title">Certifications</h3><ul class="icon-list">{certs}</ul></div>
    <div class="card reveal"><h3 class="list-title">Honors &amp; Awards</h3><ul class="icon-list">{honors}</ul></div>
  </div>
</div></section>"""


def contact(c: dict) -> str:
    return f"""
<section id="contact"><div class="container">
  <div class="cta reveal">
    <div class="cta-orb" aria-hidden="true"></div>
    <p class="kicker"><span>05</span>Contact</p>
    <h2>Let's build something <em>together.</em></h2>
    <p>I'm always open to connecting with students, professionals, and leaders across finance, technology, business, and creative spaces.</p>
    <div class="btn-row center">{contact_buttons(c["links"])}</div>
  </div>
</div></section>"""


def page(c: dict) -> str:
    name = e(c["name"])
    desc = e(c["headline"])
    favicon = (
        "data:image/svg+xml,"
        "%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 64 64'%3E"
        "%3Crect width='64' height='64' rx='16' fill='%2314131a'/%3E"
        "%3Ctext x='50%25' y='56%25' dominant-baseline='middle' text-anchor='middle' "
        f"font-family='Georgia,serif' font-style='italic' font-size='30' fill='white'%3E{e(c['initials'])}%3C/text%3E%3C/svg%3E"
    )
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{name} · Portfolio</title>
<meta name="description" content="{desc}">
<meta property="og:title" content="{name} · Portfolio">
<meta property="og:description" content="{desc}">
<meta property="og:type" content="website">
<meta name="theme-color" content="#faf8f4">
<link rel="icon" href="{favicon}">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Instrument+Serif:ital@0;1&family=Plus+Jakarta+Sans:wght@400;500;600;700&display=swap" rel="stylesheet">
<link rel="stylesheet" href="static/style.css">
</head>
<body>
<div class="progress" aria-hidden="true"></div>
<header class="nav">
  <div class="nav-inner">
    <a class="logo" href="#top" aria-label="Back to top"><em>{e(c["initials"])}</em></a>
    <nav aria-label="Sections">
      <a href="#about">About</a><a href="#experience">Experience</a><a href="#projects">Projects</a><a href="#skills">Skills</a>
    </nav>
    <a class="nav-cta" href="#contact">Let's talk</a>
  </div>
</header>
<main>
{hero(c)}
{marquee(c)}
{stats(c)}
{about(c)}
{experience(c)}
{projects(c)}
{skills(c)}
{contact(c)}
</main>
<footer><div class="container footer-inner">
  <span>© {date.today().year} {name}</span>
  <span class="muted">Designed &amp; built with Python · Hosted on GitHub Pages</span>
</div></footer>
<script src="static/script.js"></script>
</body>
</html>
"""


def build() -> None:
    content = json.loads((ROOT / "content.json").read_text(encoding="utf-8"))
    if OUT.exists():
        shutil.rmtree(OUT)
    OUT.mkdir()
    (OUT / "index.html").write_text(page(content), encoding="utf-8")
    shutil.copytree(ROOT / "static", OUT / "static")
    if (ROOT / "assets").exists():
        shutil.copytree(ROOT / "assets", OUT / "assets")
    (OUT / ".nojekyll").touch()
    print(f"Built site -> {OUT / 'index.html'}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--serve", action="store_true", help="preview locally at http://localhost:8000")
    args = parser.parse_args()
    build()
    if args.serve:
        import functools
        import http.server

        handler = functools.partial(http.server.SimpleHTTPRequestHandler, directory=str(OUT))
        print("Previewing at http://localhost:8000  (Ctrl+C to stop)")
        http.server.ThreadingHTTPServer(("", 8000), handler).serve_forever()
