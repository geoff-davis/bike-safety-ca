"""The line "Know of a change here, built or planned? Tell us." (``site.change_tips``)."""

from __future__ import annotations

import dataclasses
import html
import json
import re
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

import pytest
from test_site import _kept_town

from bike_safety_ca.site import advocate_report, build, change_tips

TO = "info@example.org"
PLACE = "O'Hara St / 1st Ave & Elm, Madeup"


def _mail(said: str) -> tuple[str, str, str]:
    """Whom the line's email is to, its subject and its body."""
    found = re.search(r'href="(mailto:[^"]*)"', said)
    assert found
    parts = urlsplit(html.unescape(found[1]))
    query = parse_qs(parts.query)
    return parts.path, query["subject"][0], query["body"][0]


def test_a_name_with_an_apostrophe_a_slash_and_an_ampersand_arrives_whole() -> None:
    said = change_tips.line(TO, PLACE, "https://example.org/a/b.html", "../")
    to, subject, body = _mail(said)
    assert to == TO and subject == f"Street change: {PLACE}"
    assert body.startswith(f"{PLACE}\r\nhttps://example.org/a/b.html\r\n")
    assert all(q in body for q in ("1. What", "2. When", "3. Is there"))
    assert len(html.unescape(said)) < 1200  # some phones' mail apps cut a long link
    # The link says where, for someone who hears it alone; the address is there to read.
    assert f'aria-label="{html.escape(f"Tell us about a change at {PLACE}, by email")}"' in said
    assert f"</a> at {TO}." in said and 'href="../how-to/street-data.html#tell-us"' in said


@pytest.mark.parametrize("contact", ["", "Ask the city"])
def test_a_site_with_no_email_address_has_no_line(contact: str, tmp_path: Path) -> None:
    assert change_tips.line(contact, PLACE, "x", "../") == ""
    page = tmp_path / "crash-map.html"
    page.write_text("<body>function cornerCard(</body>")
    assert not change_tips.add(page, contact, "Madeup", "../")
    assert page.read_text() == "<body>function cornerCard(</body>"


def test_the_crash_map_is_given_the_line_once_and_a_name_cannot_end_its_script(
    tmp_path: Path,
) -> None:
    page = tmp_path / "crash-map.html"
    page.write_text("<body>function cornerCard(</body></html>")
    assert change_tips.add(page, TO, "</script>Madeup", "../")
    text = page.read_text()
    assert text.count("</script>") == 1 and text.endswith("</script></body></html>")
    assert "@media print{.tell{display:none}}" in text
    # Each map says which of the two it is.
    assert '"biking": "biking map"' in text and '"walking": "walking map"' in text


def test_no_line_on_paper() -> None:
    style = (Path(build.__file__).parent / "style.css").read_text()
    assert "@media print { .tell { display: none; } }" in style


def test_the_rules_are_on_the_page_the_line_leads_to() -> None:
    page = (Path(__file__).parents[1] / "site" / "street-data.md").read_text()
    rules = page[page.index("## Tell us") :]
    for said in ("Nothing is added automatically", "source", "four years", "publish who sent it"):
        assert said in rules


def test_a_page_without_the_guide_to_lead_to_has_no_link_to_it() -> None:
    said = change_tips.line(TO, PLACE, "x", None)
    assert said.endswith(f"at {TO}.</p>") and "how-to" not in said


@pytest.mark.parametrize("guide", [True, False])
def test_a_built_site_asks_on_its_city_corner_and_kept_pages_and_its_map(
    tmp_path: Path, guide: bool
) -> None:
    # The build itself refuses a link to a missing page, so a site without the guide builds.
    config = _kept_town(tmp_path, "exampleton/corner/pine-street-main-street\n")
    config.write_text(config.read_text() + f"contact: {TO}\nurl: https://example.org\n")
    if guide:
        (tmp_path / "how-to.md").write_text("# Finding your way\n\nStart.\n")
        (tmp_path / "street-data.md").write_text("# Street data\n\n## Tell us\n\nWords.\n")
    drawn = tmp_path / "out" / "exampleton" / "exampleton-crash-map.html"
    drawn.write_text("<html><body>map<!--function cornerCard(--></body></html>")
    loaded = build.load(config, tmp_path)
    out = tmp_path / "site"
    build.build(loaded, out, thumbnails=False)
    listed, kept = "elm-street-main-street", "pine-street-main-street"
    for page, place, up in (
        ("exampleton", "Exampleton", "../"),
        (f"exampleton/corner/{listed}", "Elm Street / Main Street, Exampleton", "../../../"),
        (f"exampleton/corner/{kept}", "Pine Street / Main Street, Exampleton", "../../../"),
    ):
        said = (out / page / "index.html").read_text()
        corner = "/corner/" in page
        if corner:  # its own box, and a short link to it near the top
            lines = re.findall(r'<section class="tell update".*?</section>', said)
            assert said.count(f'href="#{change_tips.UPDATE_AT}"') == 1
            assert said.index("#send-an-update") < said.index("<h2>") < said.index(lines[0])
            assert TO in re.sub(r"<[^>]+>", "", lines[0])  # for a reader with no mail app
        else:
            assert said.count(change_tips.ASK) == 1, page
            lines = re.findall(r'<p class="tell">.*?</p>', said)
        assert len(lines) == 1, page
        to, subject, body = _mail(lines[0])
        assert to == TO
        assert subject == f"{'Corner update' if corner else 'Street change'}: {place}"
        assert body.startswith(f"{place}\r\nhttps://example.org/{page}/")
        assert (f'href="{up}{change_tips.RULES_AT}"' in lines[0]) is guide
    # Every corner page has it, each naming its own corner, city and address.
    pages = list((out / "exampleton" / "corner").glob("*/index.html"))
    assert len(pages) >= 2
    for made in pages:
        said = made.read_text()
        name = html.unescape(re.findall(r"<h1>(.*?)</h1>", said)[0])
        box = re.findall(r'<section class="tell update".*?</section>', said)
        assert len(box) == 1, made
        _, subject, body = _mail(box[0])
        assert subject == f"Corner update: {name}, Exampleton"
        assert f"/exampleton/corner/{made.parent.name}/" in body
    crash_map = (out / "exampleton" / "crash-map.html").read_text()
    assert crash_map.count(json.dumps(change_tips.ASK)) == 1
    assert (f'"rules": "../{change_tips.RULES_AT}"' in crash_map) is guide


def test_a_city_page_says_there_is_no_change_list_only_where_there_is_none(tmp_path: Path) -> None:
    site = build.load(_kept_town(tmp_path, ""), tmp_path)
    site = dataclasses.replace(site, contact=TO, repo=tmp_path)
    streets = tmp_path / "config" / "streets"
    streets.mkdir(parents=True, exist_ok=True)
    (streets / "one.yaml").write_text("[]\n")
    (streets / "change_files.yaml").write_text("exampleton: [one.yaml]\n")
    said = {c.id: build._tell(site, c) for c in site.cities}
    assert change_tips.NO_LIST not in said["exampleton"] and change_tips.ASK in said["exampleton"]
    assert said["plainville"].startswith(f'<p class="tell">{change_tips.NO_LIST} {change_tips.ASK}')


def test_the_step_before_a_meeting_is_true_of_the_city(tmp_path: Path) -> None:
    site = build.load(_kept_town(tmp_path, ""), tmp_path)
    site = dataclasses.replace(site, contact=TO, repo=tmp_path, url="https://example.org")
    streets = tmp_path / "config" / "streets"
    streets.mkdir(parents=True, exist_ok=True)
    (streets / "one.yaml").write_text("[]\n")
    (streets / "change_files.yaml").write_text("exampleton: [one.yaml]\n")
    more = "so your check matters even more here."
    for city in site.cities:
        page = build.city_page(site, city, False)
        step = page[page.index('<h2 id="meeting">') :]
        step = step[: step.index("<h3")]
        years = build.ranked_years(city) or build.glance(city).years
        since = f"go back to {years[0]}" if years else "cover several years"
        assert f"Crash records {since}, so a place on these lists" in step
        # Said once on the page: the crash map's part has told a city with no list of it.
        assert more not in step
        assert page.count(change_tips.NO_LIST) == (city.id == "plainville")
        assert "is planned, tell us, and ask the city" in step
        assert step.count("mailto:") == 1 and 'class="tell act"' in step
        to, subject, body = _mail(step)
        assert (to, subject) == (TO, f"Street change: {city.name}")
        assert body.startswith(f"{city.name}\r\nhttps://example.org/{city.id}/")
        # No address: the step stays, and asks for nothing that cannot be sent.
        alone = dataclasses.replace(site, contact="")
        step = build.check_changes(alone, city, "on these lists")
        assert "is planned, ask the city" in step and "tell us" not in step
        assert change_tips.REPORT not in build.city_page(alone, city, False)


def test_the_steps_first_year_is_the_ranked_lists(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    site = build.load(_kept_town(tmp_path, ""), tmp_path)
    monkeypatch.setattr(build, "ranked_years", lambda _: (2017, 2026))
    assert "go back to 2017," in build.check_changes(site, site.cities[0], "on these lists")
    assert "cover several years, so" in change_tips.check(None, True, TO, "on these lists")


def test_the_guide_begins_an_email_that_asks_which_intersection() -> None:
    raw = (Path(__file__).parent.parent / "site" / "how-to.md").read_text()
    made = change_tips.guide(raw, TO)
    link = re.findall(rf"\[{change_tips.REPORT}\]\((mailto:[^)]*)\)", made)
    assert len(link) == 1
    to, subject, body = _mail(f'<a href="{link[0]}">')
    assert (to, subject) == (TO, "Street change")
    assert body.startswith("Intersection and city:\r\n\r\n1. ")
    assert body.partition("1. ")[2] == change_tips.BODY.partition("1. ")[2].replace("\n", "\r\n")
    assert f"**{change_tips.UPDATE}**" in made
    without = change_tips.guide(raw, "")
    assert change_tips.REPORT not in without and change_tips.UPDATE not in without
    assert "local walking or biking group.\n- **Print a map.**" in without


def test_the_residents_report_starts_with_the_same_step() -> None:
    words = change_tips.check(2015, True, TO, "in this report")
    step = advocate_report.check(words, TO, "Exampleton", "https://example.org/x/", "../../")
    assert "<strong>Before you go, check what's changed.</strong> Crash records go back" in step
    printed = re.sub(r'<p class="tell.*?</p>', "", step)
    assert (
        f"To tell us, write to {TO} and name the intersection." in printed
        and "mailto:" not in printed
    )
    assert _mail(step)[1] == "Street change: Exampleton"
    assert f'href="../../{change_tips.RULES_AT}"' in step
    bare = change_tips.check(2015, True, "", "in this report")
    assert advocate_report.check(bare, "", "X", "x", None).endswith("when it's due.</li>")
