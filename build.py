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
import hashlib
import json
import shutil
from datetime import date
from html import escape
from pathlib import Path

ROOT = Path(__file__).parent
OUT = ROOT / "_site"

ARROW = '<span class="arr" aria-hidden="true">↗</span>'


def e(text) -> str:
    return escape(str(text), quote=True)


def label(num: str, text: str) -> str:
    return f'<p class="label"><span class="idx">({e(num)})</span> {e(text)}</p>'


# ---------------------------------------------------------------- pieces

def ticker(c: dict) -> str:
    items = c.get("ticker", [])
    if not items:
        return ""
    row = "".join(
        f'<span class="tk"><b>{e(t["sym"])}</b> <i class="up">▲</i> {e(t["val"])} '
        f'<span class="tk-note">{e(t.get("note", ""))}</span></span>'
        for t in items
    )
    return f'<div class="ticker" role="marquee" aria-label="Highlights"><div class="ticker-track">{row}{row}</div></div>'


def link_list(links: dict) -> str:
    rows = []
    if links.get("linkedin"):
        rows.append(("LinkedIn", links["linkedin"], True))
    if links.get("email"):
        rows.append(("Email", f"mailto:{links['email']}", False))
    if links.get("resume"):
        rows.append(("Résumé (PDF)", links["resume"], True))
    if links.get("github"):
        rows.append(("GitHub", links["github"], True))
    out = []
    for name, href, ext in rows:
        tgt = ' target="_blank" rel="noopener"' if ext else ""
        out.append(f'<li><a class="ln" href="{e(href)}"{tgt}><span>{e(name)}</span>{ARROW}</a></li>')
    return "".join(out)


def header(c: dict) -> str:
    return f"""
<header class="top">
  {ticker(c)}
  <div class="bar wrap">
    <a class="mark" href="#top" aria-label="Back to top">{e(c["initials"][0])}.{e(c["initials"][1:])}.</a>
    <nav aria-label="Sections">
      <a href="#about">About</a><a href="#experience">Experience</a><a href="#work">Work</a><a href="#skills">Skills</a><a href="#contact">Contact</a>
    </nav>
    <button class="term-btn mono" type="button" aria-haspopup="dialog" aria-label="Open terminal (shortcut: /)"><kbd>/</kbd> Terminal</button>
    <span class="clock mono" aria-label="Local time in Houston">HOU <span id="clock">--:--</span></span>
  </div>
</header>"""


def site_data(c: dict) -> str:
    """Compact JSON copy of the content, read by the in-page terminal."""
    certs = [x if isinstance(x, dict) else {"name": x} for x in c.get("certifications", [])]
    featured = [x for x in certs if x.get("featured")] or certs[:6]
    data = {
        "name": c["name"],
        "location": c.get("location", ""),
        "headline": [x.strip() for x in c["headline"].split("|") if x.strip()],
        "about": c.get("about", []),
        "currently": c.get("currently", []),
        "experience": [
            {"title": j["roles"][0]["title"], "org": j["org"], "dates": j["roles"][0]["dates"]}
            for j in c.get("experience", []) if j.get("roles")
        ],
        "projects": [{"title": p["title"], "badge": p.get("badge", ""), "description": p.get("description", "")}
                     for p in c.get("projects", [])],
        "skills": c.get("skills", []),
        "certs": {"count": len(certs), "featured": [f'{x["name"]} · {x.get("issuer", "")}' for x in featured]},
        "honors": [h["name"] if isinstance(h, dict) else h for h in c.get("honors", [])],
        "links": c.get("links", {}),
    }
    return json.dumps(data, ensure_ascii=False).replace("</", "<\\/")


def terminal() -> str:
    return """
<dialog class="term" aria-label="Portfolio terminal">
  <div class="term-head mono"><span>visitor@vivan-shah: ~</span><button class="term-close" type="button" aria-label="Close terminal">esc ×</button></div>
  <div class="term-body">
    <div class="term-out" aria-live="polite"></div>
    <form class="term-line" autocomplete="off">
      <label class="term-prompt" for="term-input">visitor@vs ~ %</label>
      <input id="term-input" class="term-input" type="text" spellcheck="false" autocapitalize="off" autocorrect="off" enterkeyhint="send">
    </form>
  </div>
</dialog>"""


def hero(c: dict) -> str:
    first, _, last = c["name"].partition(" ")
    photo = ""
    if c.get("photo"):
        photo = f'<figure class="photo"><img src="{e(c["photo"])}" alt="Portrait of {e(c["name"])}"></figure>'
    parts = [x.strip() for x in c["headline"].split("|") if x.strip()]
    lede = e(parts[0]) + (f'<span class="dim">{" · ".join(e(x) for x in parts[1:])}</span>' if len(parts) > 1 else "")
    currently = "".join(f"<li>{e(x)}</li>" for x in c.get("currently", []))
    return f"""
<section class="hero wrap" id="top">
  <canvas class="hero-canvas" aria-hidden="true"></canvas>
  <div class="hero-meta mono">
    <span>Portfolio / {date.today().year}</span>
    <span>{e(c.get("location", ""))}</span>
    <span class="status"><i></i>Open to connect</span>
  </div>
  <h1 class="name" aria-label="{e(c["name"])}">
    <span class="line"><span>{e(first)}</span></span>
    <span class="line indent"><span>{e(last)}<em class="dot">.</em></span></span>
  </h1>
  <div class="hero-grid">
    <p class="lede">{lede}</p>
    <div class="col">
      <p class="mono k">Currently</p>
      <ul class="plain">{currently}</ul>
    </div>
    <div class="col">
      <p class="mono k">Find me</p>
      <ul class="plain links">{link_list(c["links"])}</ul>
    </div>
    {photo}
  </div>
</section>"""


def figures(c: dict) -> str:
    if not c.get("stats"):
        return ""
    cells = "".join(
        f'<div class="fig"><span class="fig-n">{e(s["value"])}</span><span class="fig-l mono">{e(s["label"])}</span></div>'
        for s in c.get("stats", [])
    )
    return f"""
<section class="figures wrap" aria-label="Key figures">
  <p class="mono k">Key figures</p>
  <div class="fig-row">{cells}</div>
</section>"""


def about(c: dict) -> str:
    paras = c.get("about", [])
    lead = f'<p class="big">{e(paras[0])}</p>' if paras else ""
    rest = "".join(f"<p>{e(p)}</p>" for p in paras[1:])
    edu = "".join(
        f"""<div class="edu">
          <p class="mono k">Education · {e(x.get("dates", ""))}</p>
          <h3>{e(x["school"])}</h3>
          <p class="hl">{e(x["degree"])}</p>
          <p class="dim">{e(x.get("detail", ""))}</p>
        </div>"""
        for x in c.get("education", [])
    )
    return f"""
<section class="sec wrap" id="about">
  <div class="sec-side">{label("01", "About")}</div>
  <div class="sec-main">
    {lead}
    <div class="two">
      <div class="dim">{rest}</div>
      {edu}
    </div>
  </div>
</section>"""


def experience(c: dict) -> str:
    rows = []
    for i, job in enumerate(c.get("experience", [])):
        roles = job.get("roles", [])
        main = roles[0]
        extra = "".join(
            f'<li><span>{e(r["title"])}</span><span class="mono dim">{e(r["dates"])}</span></li>' for r in roles[1:]
        )
        bullets = "".join(f"<li>{e(b)}</li>" for b in job.get("bullets", []))
        loc = f'<span class="mono dim">{e(job["location"])}</span>' if job.get("location") else ""
        rows.append(f"""
    <details class="row"{' open' if i == 0 else ''}>
      <summary>
        <span class="mono dim r-date">{e(main["dates"])}</span>
        <span class="r-role">{e(main["title"])}</span>
        <span class="r-org">{e(job["org"])}</span>
        <span class="r-tog" aria-hidden="true"></span>
      </summary>
      <div class="r-body">
        {f'<ul class="sub">{extra}</ul>' if extra else ''}
        <ul class="bul">{bullets}</ul>
        {loc}
      </div>
    </details>""")
    return f"""
<section class="sec wrap" id="experience">
  <div class="sec-side">{label("02", "Experience")}<p class="mono dim hint">Click a row to expand</p></div>
  <div class="sec-main">
    <div class="ledger-head mono dim"><span>Period</span><span>Role</span><span>Organization</span><span></span></div>
    {''.join(rows)}
  </div>
</section>"""


def deck(p: dict) -> str:
    """Swipeable slide viewer for a project's pitch deck."""
    d = p.get("deck") or {}
    slides = d.get("slides", [])
    if not slides:
        return ""
    n = len(slides)
    figs = "".join(
        f'<figure class="deck-slide" role="group" aria-roledescription="slide" aria-label="{k} of {n}: {e(s.get("title", ""))}">'
        f'<img src="{e(s["src"])}" alt="{e(p["title"])} deck, slide {k}: {e(s.get("title", ""))}" width="1600" height="900"'
        f' loading="lazy" draggable="false"></figure>'
        for k, s in enumerate(slides, start=1)
    )
    titles = e(json.dumps([s.get("title", "") for s in slides]))
    pdf = (
        f'<a class="ln deck-pdf" href="{e(d["pdf"])}" target="_blank" rel="noopener"><span>Download PDF</span>{ARROW}</a>'
        if d.get("pdf") else ""
    )
    # Collapsed by default: slides only load once the visitor opens the deck.
    return f"""
        <details class="cs deck-wrap"><summary class="mono"><span class="t-open">View the slides ({n})</span><span class="t-close">Hide the slides</span></summary>
        <div class="deck" role="region" aria-roledescription="carousel" aria-label="{e(p["title"])} pitch deck" data-titles="{titles}" tabindex="0">
          <div class="deck-stage"><div class="deck-track">{figs}</div></div>
          <div class="deck-bar mono">
            <button class="deck-btn deck-prev" type="button" aria-label="Previous slide">&larr;</button>
            <span class="deck-count" aria-live="polite"><b>01</b> / {n:02d} <span class="deck-title">{e(slides[0].get("title", ""))}</span></span>
            <span class="deck-progress" aria-hidden="true"><i style="width:{100 / n:.2f}%"></i></span>
            <button class="deck-btn deck-next" type="button" aria-label="Next slide">&rarr;</button>
            <button class="deck-btn deck-full" type="button" aria-label="View full screen">&#x26F6;</button>
          </div>
          {pdf}
        </div>
        </details>"""


def work(c: dict) -> str:
    items = []
    for i, p in enumerate(c.get("projects", []), start=1):
        tags = " / ".join(e(t) for t in p.get("tags", []))
        link_items = list(p.get("links", []))
        links = "".join(
            f'<a class="ln" href="{e(l["url"])}" target="_blank" rel="noopener"><span>{e(l["label"])}</span>{ARROW}</a>'
            for l in link_items
        )
        img = (
            f'<figure class="case-fig"><img src="{e(p["image"])}" alt="{e(p.get("image_alt", p["title"]))}" loading="lazy"></figure>'
            if p.get("image") else ""
        )
        bullets = "".join(f"<li>{e(b)}</li>" for b in p.get("bullets", []))
        bullets = f'<ul class="bul case-bul">{bullets}</ul>' if bullets else ""

        # Optional expandable case study: challenge, solution features, highlights.
        feats = "".join(
            f'<li><b>{e(f["name"])}</b><span>{e(f["text"])}</span></li>' for f in p.get("features", [])
        )
        blocks = []
        if p.get("challenge"):
            blocks.append(f'<div class="cs-block"><p class="mono k">The challenge</p><p>{e(p["challenge"])}</p></div>')
        if feats:
            blocks.append(f'<div class="cs-block"><p class="mono k">The solution</p><ul class="feats">{feats}</ul></div>')
        if blocks:
            if bullets:
                blocks.append(f'<div class="cs-block wide"><p class="mono k">Highlights</p>{bullets}</div>')
            body = (
                '<details class="cs"><summary class="mono"><span class="t-open">Read the case study</span>'
                f'<span class="t-close">Close case study</span></summary><div class="cs-body">{"".join(blocks)}</div></details>'
            )
        else:
            body = bullets
        items.append(f"""
    <article class="case">
      <span class="case-n mono">{i:02d}</span>
      <div class="case-main">
        <p class="mono badge">{e(p.get("badge", ""))}</p>
        <h3>{e(p["title"])}</h3>
        <div class="case-intro{' has-img' if img else ''}"><p class="case-desc">{e(p["description"])}</p>{img}</div>
        {f'<div class="case-links">{links}</div>' if links else ''}
        <div class="case-toggles">{deck(p)}{body}</div>
        <p class="mono tags">{tags}</p>
      </div>
    </article>""")
    return f"""
<section class="sec wrap" id="work">
  <div class="sec-side">{label("03", "Selected work")}<p class="mono dim hint">{len(items):02d} case files</p></div>
  <div class="sec-main cases">{''.join(items)}</div>
</section>"""


def certifications(c: dict) -> str:
    certs = [x if isinstance(x, dict) else {"name": x} for x in c.get("certifications", [])]
    if not certs:
        return ""

    def meta(x, with_issuer=True):
        parts = [x.get("issuer", "")] if with_issuer else []
        parts.append(x.get("date", ""))
        return " · ".join(p for p in parts if p)

    featured = [x for x in certs if x.get("featured")] or certs[:6]
    feat = "".join(
        f'<li><span class="cert-name">{e(x["name"])}</span><span class="mono dim">{e(meta(x))}</span></li>'
        for x in featured
    )
    # Full list grouped by issuer, in the order issuers first appear.
    groups: dict[str, list] = {}
    for x in certs:
        groups.setdefault(x.get("issuer") or "Other", []).append(x)
    all_html = "".join(
        f'<div class="cert-group"><p class="mono k">{e(issuer)} <span>({len(items)})</span></p><ul>'
        + "".join(
            f'<li><span>{e(x["name"])}</span><span class="mono dim">{e(meta(x, with_issuer=False))}</span></li>'
            for x in items
        )
        + "</ul></div>"
        for issuer, items in groups.items()
    )
    n = len(certs)
    toggle = (
        f'<details class="cs certs-all"><summary class="mono"><span class="t-open">Show all {n} certifications</span>'
        f'<span class="t-close">Show fewer</span></summary><div class="cert-groups">{all_html}</div></details>'
        if n > len(featured) else ""
    )
    return f"""
    <div class="certs">
      <p class="mono k">Certifications <span class="count">{n}</span></p>
      <ul class="cert-feat">{feat}</ul>
      {toggle}
    </div>"""


def skills(c: dict) -> str:
    rows = "".join(
        f'<div class="sk"><p class="mono k">{e(g["group"])}</p><p class="sk-items">{" <i>/</i> ".join(e(x) for x in g["items"])}</p></div>'
        for g in c.get("skills", [])
    )

    def entry(x, sub_key):
        # Accept plain strings or {"name": ..., "<sub_key>": ...} objects.
        if isinstance(x, str):
            return f"<li><span>{e(x)}</span></li>"
        sub = f'<span class="mono dim">{e(x[sub_key])}</span>' if x.get(sub_key) else ""
        return f'<li><span class="entry"><span>{e(x["name"])}</span>{sub}</span></li>'

    honors = "".join(entry(x, "detail") for x in c.get("honors", []))
    return f"""
<section class="sec wrap" id="skills">
  <div class="sec-side">{label("04", "Skills & recognition")}</div>
  <div class="sec-main">
    <div class="sk-table">{rows}</div>
    {certifications(c)}
    <div class="honors"><p class="mono k">Honors &amp; awards</p><ol class="num cols">{honors}</ol></div>
  </div>
</section>"""


def contact(c: dict) -> str:
    email = c["links"].get("email", "")
    return f"""
<section class="contact wrap" id="contact">
  {label("05", "Contact")}
  <a class="mega" href="mailto:{e(email)}">Let's talk<span class="arr">↗</span></a>
  <div class="contact-row">
    <p class="dim">Always open to connecting with students, professionals, and leaders across finance, technology, business, and creative spaces.</p>
    <ul class="plain links inline">{link_list(c["links"])}</ul>
  </div>
</section>"""


def asset_version() -> str:
    """Short hash of the CSS/JS so browsers fetch fresh copies after every change."""
    h = hashlib.sha1()
    for f in sorted((ROOT / "static").iterdir()):
        h.update(f.read_bytes())
    return h.hexdigest()[:10]


def page(c: dict) -> str:
    v = asset_version()
    name = e(c["name"])
    desc = e(c["headline"])
    site = c.get("site_url", "").rstrip("/")
    og_image = (
        f'<meta property="og:image" content="{e(site)}/assets/og-image.png">\n'
        '<meta property="og:image:width" content="1200">\n<meta property="og:image:height" content="630">\n'
        f'<meta property="og:url" content="{e(site)}/">\n<meta name="twitter:card" content="summary_large_image">\n'
    ) if site else ""
    favicon = (
        "data:image/svg+xml,"
        "%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 64 64'%3E"
        "%3Crect width='64' height='64' fill='%230e0e0c'/%3E"
        "%3Crect x='40' y='40' width='10' height='10' fill='%23ff5a1f'/%3E"
        "%3Ctext x='12' y='50' font-family='Arial,sans-serif' font-weight='800' font-size='38' fill='%23ece7db'%3EV%3C/text%3E%3C/svg%3E"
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
{og_image}<meta name="theme-color" content="#0e0e0c">
<link rel="icon" href="{favicon}">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Bricolage+Grotesque:opsz,wght@12..96,400;12..96,500;12..96,700;12..96,800&family=IBM+Plex+Mono:wght@400;500&family=IBM+Plex+Sans:wght@400;500&display=swap" rel="stylesheet">
<link rel="stylesheet" href="static/style.css?v={v}">
</head>
<body>
{header(c)}
<main>
{hero(c)}
{figures(c)}
{about(c)}
{experience(c)}
{work(c)}
{skills(c)}
{contact(c)}
</main>
<footer class="wrap foot mono">
  <span>© {date.today().year} {name}</span>
  <span>Built from scratch in Python · Hosted on GitHub Pages</span>
  <a href="#top">Back to top ↑</a>
</footer>
{terminal()}
<script id="site-data" type="application/json">{site_data(c)}</script>
<script src="static/script.js?v={v}"></script>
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
