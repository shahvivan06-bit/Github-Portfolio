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
import shutil
from datetime import date
from html import escape
from pathlib import Path

ROOT = Path(__file__).parent
OUT = ROOT / "_site"

# Small inline icon set (stroke icons, inherit currentColor).
ICONS = {
    "trophy": '<path d="M8 21h8M12 17v4M7 4h10v5a5 5 0 0 1-10 0V4Z"/><path d="M17 5h3v2a3 3 0 0 1-3 3M7 5H4v2a3 3 0 0 0 3 3"/>',
    "spark": '<path d="M12 3v4M12 17v4M3 12h4M17 12h4M5.6 5.6l2.8 2.8M15.6 15.6l2.8 2.8M18.4 5.6l-2.8 2.8M8.4 15.6l-2.8 2.8"/>',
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
}


def icon(name: str, size: int = 20) -> str:
    body = ICONS.get(name, ICONS["spark"])
    return (
        f'<svg class="icon" width="{size}" height="{size}" viewBox="0 0 24 24" fill="none" '
        f'stroke="currentColor" stroke-width="1.8" stroke-linecap="round" '
        f'stroke-linejoin="round" aria-hidden="true">{body}</svg>'
    )


def e(text: str) -> str:
    return escape(str(text), quote=True)


# ---------------------------------------------------------------- sections

def contact_buttons(links: dict, primary_first: bool = True) -> str:
    btns = []
    if links.get("linkedin"):
        btns.append(f'<a class="btn btn-primary" href="{e(links["linkedin"])}" target="_blank" rel="noopener">{icon("linkedin", 18)}LinkedIn</a>')
    if links.get("email"):
        btns.append(f'<a class="btn" href="mailto:{e(links["email"])}">{icon("mail", 18)}Email me</a>')
    if links.get("resume"):
        btns.append(f'<a class="btn" href="{e(links["resume"])}" target="_blank" rel="noopener">{icon("file", 18)}Resume</a>')
    if links.get("github"):
        btns.append(f'<a class="btn btn-ghost" href="{e(links["github"])}" target="_blank" rel="noopener">{icon("github", 18)}GitHub</a>')
    return "\n".join(btns)


def hero(c: dict) -> str:
    if c.get("photo"):
        avatar = f'<img class="avatar" src="{e(c["photo"])}" alt="Photo of {e(c["name"])}">'
    else:
        avatar = f'<div class="avatar avatar-initials" aria-hidden="true">{e(c["initials"])}</div>'
    first = c["name"].split()[0]
    stats = "".join(
        f'<div class="stat"><span class="stat-value">{e(s["value"])}</span>'
        f'<span class="stat-label">{e(s["label"])}</span></div>'
        for s in c.get("stats", [])
    )
    roles_json = e(json.dumps(c.get("roles", [])))
    return f"""
<section class="hero" id="top">
  <div class="hero-bg" aria-hidden="true"><div class="blob b1"></div><div class="blob b2"></div><div class="grid"></div></div>
  <div class="container hero-inner">
    <div class="hero-text reveal">
      <p class="eyebrow">{icon("pin", 16)}{e(c.get("location", ""))}</p>
      <h1>Hi, I'm <span class="accent-text">{e(first)}</span>.</h1>
      <p class="typed" data-roles="{roles_json}"><span class="typed-text">{e((c.get("roles") or [""])[0])}</span><span class="caret" aria-hidden="true"></span></p>
      <p class="headline">{e(c["headline"])}</p>
      <div class="btn-row">{contact_buttons(c["links"])}</div>
    </div>
    <div class="hero-visual reveal">{avatar}</div>
  </div>
  <div class="container"><div class="stats reveal">{stats}</div></div>
</section>"""


def section_head(kicker: str, title: str) -> str:
    return f'<div class="section-head reveal"><p class="kicker">{e(kicker)}</p><h2>{e(title)}</h2></div>'


def about(c: dict) -> str:
    paras = "".join(f"<p>{e(p)}</p>" for p in c.get("about", []))
    edu = "".join(
        f"""<div class="edu">
          <div class="edu-icon">{icon("cap", 22)}</div>
          <div><h3>{e(x["school"])}</h3><p class="edu-degree">{e(x["degree"])}</p>
          <p class="muted">{e(x.get("detail", ""))}</p><p class="date">{e(x.get("dates", ""))}</p></div>
        </div>"""
        for x in c.get("education", [])
    )
    return f"""
<section id="about"><div class="container">
  {section_head("01 · About", "A little about me")}
  <div class="about-grid">
    <div class="about-text reveal">{paras}</div>
    <div class="card reveal">{edu}</div>
  </div>
</div></section>"""


def experience(c: dict) -> str:
    items = []
    for job in c.get("experience", []):
        roles = "".join(
            f'<div class="role"><span class="role-title">{e(r["title"])}</span>'
            f'<span class="date">{e(r["dates"])}</span></div>'
            for r in job.get("roles", [])
        )
        bullets = "".join(f"<li>{e(b)}</li>" for b in job.get("bullets", []))
        loc = f'<span class="muted small">{e(job["location"])}</span>' if job.get("location") else ""
        items.append(f"""
    <li class="tl-item reveal">
      <span class="tl-dot" aria-hidden="true"></span>
      <div class="card tl-card">
        <div class="tl-head"><h3>{e(job["org"])}</h3>{loc}</div>
        <div class="roles">{roles}</div>
        <ul class="bullets">{bullets}</ul>
      </div>
    </li>""")
    return f"""
<section id="experience"><div class="container">
  {section_head("02 · Experience", "Where I've been")}
  <ol class="timeline">{''.join(items)}</ol>
</div></section>"""


def projects(c: dict) -> str:
    cards = []
    for p in c.get("projects", []):
        tags = "".join(f"<li>{e(t)}</li>" for t in p.get("tags", []))
        links = "".join(
            f'<a class="card-link" href="{e(l["url"])}" target="_blank" rel="noopener">{e(l["label"])}{icon("arrow", 16)}</a>'
            for l in p.get("links", [])
        )
        cards.append(f"""
    <article class="card project reveal">
      <div class="project-top"><div class="project-icon">{icon(p.get("icon", "spark"), 22)}</div>
      <span class="badge">{e(p.get("badge", ""))}</span></div>
      <h3>{e(p["title"])}</h3>
      <p>{e(p["description"])}</p>
      <ul class="tags">{tags}</ul>
      {f'<div class="card-links">{links}</div>' if links else ''}
    </article>""")
    return f"""
<section id="projects"><div class="container">
  {section_head("03 · Projects", "Things I've built & led")}
  <div class="project-grid">{''.join(cards)}</div>
</div></section>"""


def skills(c: dict) -> str:
    groups = "".join(
        f'<div class="card skill-group reveal"><h3>{e(g["group"])}</h3>'
        f'<ul class="chips">{"".join(f"<li>{e(i)}</li>" for i in g["items"])}</ul></div>'
        for g in c.get("skills", [])
    )
    certs = "".join(f"<li>{icon('award', 18)}<span>{e(x)}</span></li>" for x in c.get("certifications", []))
    honors = "".join(f"<li>{icon('trophy', 18)}<span>{e(x)}</span></li>" for x in c.get("honors", []))
    return f"""
<section id="skills"><div class="container">
  {section_head("04 · Skills", "What I bring")}
  <div class="skill-grid">{groups}</div>
  <div class="two-col">
    <div class="card reveal"><h3 class="list-title">Certifications</h3><ul class="icon-list">{certs}</ul></div>
    <div class="card reveal"><h3 class="list-title">Honors & Awards</h3><ul class="icon-list">{honors}</ul></div>
  </div>
</div></section>"""


def contact(c: dict) -> str:
    return f"""
<section id="contact"><div class="container">
  <div class="cta card reveal">
    <p class="kicker">05 · Contact</p>
    <h2>Let's connect.</h2>
    <p class="muted">I'm always open to connecting with students, professionals, and leaders across finance, technology, business, and creative spaces.</p>
    <div class="btn-row center">{contact_buttons(c["links"])}</div>
  </div>
</div></section>"""


def page(c: dict) -> str:
    name = e(c["name"])
    desc = e(c["headline"])
    favicon = (
        "data:image/svg+xml,"
        "%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 64 64'%3E"
        "%3Crect width='64' height='64' rx='14' fill='%23c8102e'/%3E"
        f"%3Ctext x='50%25' y='54%25' dominant-baseline='middle' text-anchor='middle' "
        f"font-family='Arial,sans-serif' font-weight='700' font-size='28' fill='white'%3E{e(c['initials'])}%3C/text%3E%3C/svg%3E"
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
<link rel="icon" href="{favicon}">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600&family=Space+Grotesk:wght@500;600;700&display=swap" rel="stylesheet">
<link rel="stylesheet" href="static/style.css">
<script>try{{var t=localStorage.getItem('theme');if(t)document.documentElement.dataset.theme=t;}}catch(_){{}}</script>
</head>
<body>
<header class="nav">
  <div class="container nav-inner">
    <a class="logo" href="#top" aria-label="Back to top">{e(c["initials"])}<span>.</span></a>
    <nav aria-label="Sections">
      <a href="#about">About</a><a href="#experience">Experience</a><a href="#projects">Projects</a><a href="#skills">Skills</a><a href="#contact">Contact</a>
    </nav>
    <button class="theme-toggle" type="button" aria-label="Toggle light/dark mode">
      <svg class="sun" width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round"><circle cx="12" cy="12" r="4"/><path d="M12 2v2M12 20v2M4.9 4.9l1.4 1.4M17.7 17.7l1.4 1.4M2 12h2M20 12h2M4.9 19.1l1.4-1.4M17.7 6.3l1.4-1.4"/></svg>
      <svg class="moon" width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M21 12.8A9 9 0 1 1 11.2 3a7 7 0 0 0 9.8 9.8z"/></svg>
    </button>
  </div>
</header>
<main>
{hero(c)}
{about(c)}
{experience(c)}
{projects(c)}
{skills(c)}
{contact(c)}
</main>
<footer><div class="container footer-inner">
  <span>© {date.today().year} {name}</span>
  <span class="muted">Built with Python · Hosted on GitHub Pages</span>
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
