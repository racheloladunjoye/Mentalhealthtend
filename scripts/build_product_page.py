"""Build the static product page for GitHub Pages (docs/index.html).

It reuses the app's own illustrations from app/templates/_art.html, so the page
always matches the product. Re-run after changing the art or the page source:

    .venv/bin/python -m scripts.build_product_page [--demo-url https://tend-xxxx.onrender.com]
"""
import argparse
import html
from pathlib import Path

from jinja2 import Environment, FileSystemLoader

ROOT = Path(__file__).resolve().parent.parent
SOURCE = ROOT / "scripts" / "product_page.html"
OUT = ROOT / "docs" / "index.html"
REPO = "https://github.com/racheloladunjoye/Mentalhealthtend"

CHECK = ('<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" '
         'stroke-linejoin="round" aria-hidden="true"><path d="M5 12.5l4.5 4.5L19 7.5"/></svg>')
PROMISES = [
    "Journal entries, notes and conversations are encrypted before they're stored.",
    "We never sell your data, and never use your entries to train AI.",
    "No ad trackers, no third-party analytics.",
    "Download or permanently delete everything, any time.",
    "Only the five scores from the personality questionnaire are kept, never your answers.",
]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--demo-url", default="")
    args = ap.parse_args()

    env = Environment(loader=FileSystemLoader(ROOT / "app" / "templates"))
    art = env.get_template("_art.html").module.art

    if args.demo_url:
        url = html.escape(args.demo_url, quote=True)
        hero_cta = f'<a class="btn btn-primary" href="{url}">Try the live demo</a>'
        nav_cta = f'<a class="btn btn-primary btn-sm" href="{url}">Try the demo</a>'
    else:
        hero_cta = f'<a class="btn btn-primary" href="{REPO}/blob/main/docs/PRD.md">Read the product plan</a>'
        nav_cta = f'<a class="btn btn-primary btn-sm" href="{REPO}">View on GitHub</a>'

    page = SOURCE.read_text()
    fills = {
        "{{NAV_CTA}}": nav_cta, "{{HERO_CTA}}": hero_cta,
        "{{ART_HERO}}": str(art("hero")), "{{ART_MORNING}}": str(art("morning")),
        "{{ART_MINDFUL}}": str(art("Mindfulness")), "{{ART_SELFTALK}}": str(art("Self-talk")),
        "{{ART_BREATHING}}": str(art("Breathing")), "{{ART_GROUNDING}}": str(art("Grounding")),
        "{{ART_SLEEP}}": str(art("Sleep")), "{{ART_CONSTELLATION}}": str(art("constellation")),
        "{{CHECKS}}": "\n            ".join(f"<li>{CHECK}<span>{html.escape(p)}</span></li>" for p in PROMISES),
    }
    for key, value in fills.items():
        page = page.replace(key, value)
    assert "{{" not in page, "unfilled placeholder"
    OUT.write_text(page)
    (OUT.parent / ".nojekyll").write_text("")  # serve files as-is, no Jekyll processing
    print(f"wrote {OUT.relative_to(ROOT)} ({len(page) // 1024} KB)")


if __name__ == "__main__":
    main()
