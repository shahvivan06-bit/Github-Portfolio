# Vivan Shah · Portfolio

My personal portfolio website, built with a small Python static site generator and deployed automatically to GitHub Pages.

## How it works

- **`content.json`**: all the text on the site (bio, experience, projects, skills). Edit this to update the site.
- **`build.py`**: Python script that turns `content.json` into the website (`_site/index.html`).
- **`static/`**: styling (CSS) and animations (JavaScript).
- **`.github/workflows/deploy.yml`**: every push to `main` rebuilds and publishes the site automatically.

## Updating the site

1. Open `content.json` on GitHub and click the pencil icon to edit.
2. Add or change a project, job, or skill, copying the format of the entries already there.
3. Click **Commit changes**. The site updates in about a minute.

To add a photo or a PDF (like a resume), upload it to an `assets/` folder and reference it in `content.json`, e.g. `"photo": "assets/me.jpg"` or `"resume": "assets/resume.pdf"`.

## Preview locally

```bash
python build.py --serve
```
Then open http://localhost:8000.
