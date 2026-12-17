import shutil
from datetime import date
from xml.etree import ElementTree

import pytest
from bs4 import BeautifulSoup

from stephanietrotter_com.build import build

REAL = "https://www.stephanielavontrotter.com"
TEST_COPY = "https://cabalist.github.io/stephanielavontrotter.com"
TODAY = date(2026, 12, 16)

# These addresses are linked from other people's sites, so they have to keep working.
ADDRESSES = {
    "index", "about", "works", "upcoming",
    "a-new-voice", "albums-and-improvisations", "attempt", "conversation-with-a-room", "end-of-the-world",
    "grosso-cazzo", "noise-concerns", "sight-shadow", "trottertrotter", "waiting-to-be-moved",
}  # fmt: skip

SHOWS = """
2026-11-14 | 8pm • workshop 10
2027-02-06 to 2027-02-07 | Word Virus Books
2027-01-23 | 7:30pm • [Byrd](https://example.com/byrd) • Leaven Community
"""


@pytest.fixture(scope="session")
def make_site(tmp_path_factory):
    """Build the site, reusing the photos from the first build because they take the longest."""
    first = None

    def make(site_url=TEST_COPY, today=TODAY, shows=SHOWS):
        nonlocal first
        folder = tmp_path_factory.mktemp("site")
        if first:
            shutil.copytree(first / "photos", folder / "photos")
        (folder.parent / "shows.txt").write_text(shows, encoding="utf-8")
        build(site_url, today, folder, shows_file=folder.parent / "shows.txt")
        first = first or folder
        return folder

    return make


@pytest.fixture(scope="session")
def site(make_site):
    return make_site()


@pytest.fixture(scope="session")
def pages(site):
    return {file.stem: read(file) for file in site.glob("*.html")}


def read(file):
    return BeautifulSoup(file.read_text(encoding="utf-8"), "html.parser")


def addresses(page):
    """Every address a page links to or loads."""
    for tag in page.find_all(True):
        for attribute in ("href", "src"):
            if tag.get(attribute):
                yield tag[attribute]
        for size in tag.get("srcset", "").split(","):
            if size.strip():
                yield size.split()[0]


def texts(page, selector):
    return [" ".join(tag.get_text().split()) for tag in page.select(selector)]


def test_the_old_addresses_still_work(pages):
    assert pages.keys() >= ADDRESSES
    assert pages["home"].select_one("meta[http-equiv=refresh]")["content"] == "0; url=./"


def test_every_link_and_file_exists(site, pages):
    for name, page in pages.items():
        for address in addresses(page):
            if address.startswith(("https://", "http://", "mailto:")):
                continue
            target = site / ("index.html" if address == "./" else address)
            assert target.is_file() or target.with_name(target.name + ".html").is_file(), f"{name} points to {address}"


def test_the_site_works_from_a_subfolder(site, pages):
    for name, page in pages.items():
        assert not [address for address in addresses(page) if address.startswith("/")], name
    assert "url(/" not in (site / "static/style.css").read_text(encoding="utf-8")


def test_nothing_comes_from_the_old_site(site):
    for file in [*site.glob("*.html"), *site.glob("static/*.*")]:
        if file.suffix in {".html", ".css", ".js"}:
            text = file.read_text(encoding="utf-8").lower()
            assert not [old for old in ("editmysite", "squarecdn", "squareup", "weebly", "/uploads/") if old in text], file.name


def test_every_page_has_a_title_of_its_own_and_one_main_heading(pages):
    titles = [page.title.get_text() for page in pages.values()]
    assert len(titles) == len(set(titles))
    for name in ADDRESSES:
        assert len(pages[name].find_all("h1")) == 1, name


def test_every_photo_and_player_is_described(pages):
    for name, page in pages.items():
        assert not [photo["src"] for photo in page.find_all("img") if "alt" not in photo.attrs], name
        assert not [player["src"] for player in page.find_all("iframe") if not player.get("title")], name


def test_links_to_other_sites_open_in_a_new_tab(pages):
    for name, page in pages.items():
        for link in page.select("a[href^=http]"):
            assert (link.get("target"), link.get("rel")) == ("_blank", ["noopener"]), f"{name}: {link}"


def test_search_engines_are_always_sent_to_the_real_site(site, pages):
    """Even from a test copy, so nothing has to be switched on when the site goes live."""
    assert pages["about"].select_one("link[rel=canonical]")["href"] == f"{REAL}/about"
    assert pages["index"].select_one("link[rel=canonical]")["href"] == f"{REAL}/"
    assert f"Sitemap: {REAL}/sitemap.xml" in (site / "robots.txt").read_text(encoding="utf-8")

    listed = ElementTree.parse(site / "sitemap.xml").iter("{http://www.sitemaps.org/schemas/sitemap/0.9}loc")
    assert {entry.text for entry in listed} >= {f"{REAL}/{'' if name == 'index' else name}" for name in ADDRESSES}
    for name in ADDRESSES:
        assert not pages[name].select("meta[name=robots]"), name


def test_the_missing_page_works_at_any_address(make_site, pages):
    assert pages["404"].select_one("base")["href"] == f"{TEST_COPY}/"
    # GitHub reports http until the real site has its certificate.
    real = make_site(site_url="http://www.stephanielavontrotter.com/")
    assert read(real / "404.html").select_one("base")["href"] == f"{REAL}/"


def test_shows_are_listed_under_upcoming_and_past(pages):
    page = pages["upcoming"]
    assert texts(page, "#upcoming-shows li") == ["Saturday, January 23rd • 7:30pm • Byrd • Leaven Community", "February 6th–7th • Word Virus Books"]
    assert texts(page, "#past-shows li") == ["November 14th, 2026 • workshop 10"]
    assert page.select_one("#no-shows").has_attr("hidden")


def test_each_upcoming_show_carries_what_it_needs_to_move_to_past(pages):
    first, second = pages["upcoming"].select("#upcoming-shows li")
    assert (first["data-last-day"], first["data-past-date"]) == ("2027-01-23", "January 23rd, 2027")
    assert (second["data-last-day"], second["data-past-date"]) == ("2027-02-07", "February 6th–7th, 2027")
    assert first.select_one(".when").get_text() == "Saturday, January 23rd • 7:30pm"


def test_when_nothing_is_planned_the_page_says_so(make_site):
    page = read(make_site(today=date(2027, 3, 1)) / "upcoming.html")
    assert texts(page, "#upcoming-shows li") == []
    assert texts(page, "#past-shows li")[0] == "February 6th–7th, 2027 • Word Virus Books"
    assert not page.select_one("#no-shows").has_attr("hidden")
