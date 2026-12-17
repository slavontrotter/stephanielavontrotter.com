"""Builds the finished site from pages/, photos/, static/ and shows.txt."""

import re
import shutil
from datetime import date, datetime
from pathlib import Path
from urllib.parse import urlsplit
from zoneinfo import ZoneInfo

from jinja2 import Environment, FileSystemLoader, StrictUndefined

from .photos import PhotoLibrary
from .shows import read_shows, split_shows

ROOT = Path(__file__).resolve().parents[2]
REAL_SITE = "https://www.stephanielavontrotter.com"
NOT_IN_SITEMAP = {"404", "home"}
OUTSIDE_LINK = re.compile(r'<a (?=[^>]*href="https?://)')


def portland_today() -> date:
    return datetime.now(ZoneInfo("America/Los_Angeles")).date()


def build(site_url: str, today: date, output: Path, shows_file: Path) -> None:
    """Write the whole site into output."""
    # GitHub reports http until the site has its certificate, but the real address is always https.
    if urlsplit(site_url).hostname == urlsplit(REAL_SITE).hostname:
        site_url = REAL_SITE

    upcoming, past = split_shows(read_shows(shows_file.read_text(encoding="utf-8"), today), today)
    templates = Environment(loader=FileSystemLoader(ROOT / "pages"), autoescape=True, undefined=StrictUndefined, trim_blocks=True, lstrip_blocks=True)
    templates.globals["photo_sizes"] = PhotoLibrary(ROOT / "photos", output).get

    pages = sorted(file.stem for file in (ROOT / "pages").glob("[!_]*.html"))
    written = {}
    for page in pages:
        html = templates.get_template(f"{page}.html").render(
            page=page, site_url=site_url.rstrip("/"), real_site=REAL_SITE, today=today, upcoming=upcoming, past=past
        )
        written[f"{page}.html"] = OUTSIDE_LINK.sub('<a target="_blank" rel="noopener" ', html)
    written["sitemap.xml"] = _sitemap(f"{REAL_SITE}/{'' if page == 'index' else page}" for page in pages if page not in NOT_IN_SITEMAP)
    written["robots.txt"] = f"User-agent: *\nAllow: /\n\nSitemap: {REAL_SITE}/sitemap.xml\n"

    output.mkdir(parents=True, exist_ok=True)
    for name, text in written.items():
        (output / name).write_text(text, encoding="utf-8")
    shutil.copytree(ROOT / "static", output / "static", dirs_exist_ok=True)


def _sitemap(addresses) -> str:
    entries = "".join(f"  <url><loc>{address}</loc></url>\n" for address in addresses)
    return f'<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n{entries}</urlset>\n'
