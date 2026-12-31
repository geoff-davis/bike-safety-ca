"""The site's layout under ``ca/`` and the forwarding of its old addresses."""

from __future__ import annotations

from pathlib import Path

import pytest
from test_site import CONFIG, _outputs

from bike_safety_ca.site import build, forwarding, layout, publishable, upload

ROOT = Path(__file__).parents[1]
CA = layout.Layout("ca", frozenset({"town", "town-east"}))


@pytest.mark.parametrize(
    ("folder", "link", "moved"),
    [
        ("", 'href="town/index.html"', 'href="ca/town/index.html"'),
        ("", '["Main St","town-east/map.html?x=1"]', '["Main St","ca/town-east/map.html?x=1"]'),
        ("how-to", 'href="../town/#top"', 'href="../ca/town/#top"'),
        ("how-to", 'href="../methods/a.html"', 'href="../methods/a.html"'),
        ("how-to", 'href="town/a.html"', 'href="town/a.html"'),  # how-to's own folder
        ("town", 'href="../"', 'href="../../"'),
        ("town", 'src="../favicon.svg"', 'src="../../favicon.svg"'),
        ("town", "url(../fonts/a.woff2)", "url(../../fonts/a.woff2)"),
        ("town", r'"<a href=\"../methods/a.html#b\">"', r'"<a href=\"../../methods/a.html#b\">"'),
        ("town/deck", 'href="../index.html"', 'href="../index.html"'),
        ("town/deck", 'href="../../style.css"', 'href="../../../style.css"'),
        ("county/a", 'href="../../town/index.html"', 'href="../../town/index.html"'),
        ("town", 'href="../region/index.html"', 'href="../region/index.html"'),
        ("town", "see ../notes for more", "see ../notes for more"),  # words, not a link
    ],
)
def test_only_links_between_a_place_and_the_rest_change(folder: str, link: str, moved: str) -> None:
    assert CA.links(link, folder) == moved


def test_the_place_folder_is_optional() -> None:
    top = layout.Layout("", frozenset({"town"}))
    assert top.at("town/index.html") == "town/index.html"
    assert top.redirects("/town/a.pdf /town/b.pdf 301\n") == "/town/a.pdf /town/b.pdf 301\n"


def test_the_place_folder_goes_home_and_old_files_are_sent_on_under_it() -> None:
    assert CA.redirects("/town/a.pdf /town/b.pdf 301\n") == (
        "/ca / 302\n/ca/ / 302\n/ca/town/a.pdf /ca/town/b.pdf 301\n"
    )


def test_a_build_is_moved_and_its_upload_copy_opens(tmp_path: Path) -> None:
    out = tmp_path / "site"
    for rel, text in {
        "index.html": '<a href="town/index.html">Town</a>',
        "404.html": f'<head>{layout.ROOT_BASE}</head><a href="town/index.html">Town</a>',
        "style.css": "a{}",
        "search.json": '{"cities":[["Town","town/index.html"]]}',
        "town/index.html": '<link href="../style.css"><a href="../index.html">bikesafetyca.org</a>',
        "town/report/index.html": '<a href="../index.html">Town</a>',
        "state/index.html": '<a href="../town/index.html">Town</a>',
    }.items():
        (out / rel).parent.mkdir(parents=True, exist_ok=True)
        (out / rel).write_text(text)
    CA.move(out)
    assert sorted(p.name for p in out.iterdir() if p.is_dir()) == ["ca"]
    town = (out / "ca/town/index.html").read_text()
    assert town == '<link href="../../style.css"><a href="../../index.html">safercorners.org</a>'
    assert 'href="ca/town/index.html"' in (out / "404.html").read_text()
    assert (out / "ca/state/index.html").read_text() == '<a href="../town/index.html">Town</a>'
    # The reports are still found, and still have no public address.
    assert publishable.private_files(out) == ["ca/town/report/index.html"]
    assert build.private_page("ca/town/report/index.html")
    assert not build.private_page("ca/town/routes-schools/report.html")
    assert "report" not in build.sitemap(out, "https://safercorners.org")
    upload.prepare(out, tmp_path / "copy")
    assert '"ca/town/"' in (tmp_path / "copy" / "search.json").read_text()
    assert 'href="../../"' in (tmp_path / "copy" / "ca/town/index.html").read_text()


@pytest.mark.parametrize("place", ["town", "deck", "county", "a/b", 3])
def test_the_place_folder_has_a_name_of_its_own(place: object) -> None:
    assert layout.problem(place, {"town"}, build.TOP_FOLDERS)


def test_no_city_can_be_caught_by_the_rule_for_the_same_path() -> None:
    config = build.yaml.safe_load((ROOT / "site" / "cities.yaml").read_text())
    ids = {c["id"] for c in config["cities"]}
    assert config["place"] == forwarding.PLACE and config["url"] == forwarding.NEW
    assert config["contact"] == f"info@{forwarding.NEW_HOST}" and config["public"] is False
    assert layout.problem("ca", ids, build.TOP_FOLDERS) == ""
    assert "deckerville" in layout.problem("ca", {"deckerville"}, build.TOP_FOLDERS)
    assert not any(forwarding.stays(f"/{x}/") for x in {*ids, *layout.SECTIONS})


@pytest.mark.parametrize(
    ("old", "new"),
    [
        ("", ""),
        ("/", "/"),
        ("/?from=a", "/?from=a"),
        ("/sitemap.xml", "/sitemap.xml"),
        ("/robots.txt", "/robots.txt"),
        ("/methods/approach", "/methods/approach"),
        ("/how-to/maps", "/how-to/maps"),
        ("/credits/", "/credits/"),
        ("/deck/", "/deck/"),
        ("/images/share.png", "/images/share.png"),
        (
            "/oakland/crash-map?view=risk#37.8,-122.2,15",
            "/ca/oakland/crash-map?view=risk#37.8,-122.2,15",
        ),
        ("/oakland/deck/", "/ca/oakland/deck/"),
        ("/county/alameda/", "/ca/county/alameda/"),
        ("/state", "/ca/state"),
        ("/oakland/corner/a-st-b-st/", "/ca/oakland/corner/a-st-b-st/"),
    ],
)
def test_an_old_address_is_forwarded(old: str, new: str) -> None:
    assert forwarding.forward(old) == "https://safercorners.org" + new


def test_the_guide_has_the_rules_as_the_code_writes_them() -> None:
    guide = (ROOT / "docs" / "guide.md").read_text()
    for rule in forwarding.rules():
        assert f"- **{rule.name}**\n\n  ```text\n  {rule.when}\n  ```\n" in guide
        assert f"  ```text\n  {rule.to}\n  ```\n" in guide
    same, places, _ = forwarding.rules()
    for path in (*forwarding.SAME, *forwarding.SAME_STARTS):
        assert f'"{path}"' in same.when and f'"{path}"' in places.when


@pytest.mark.parametrize(
    ("old", "new"),
    [
        ("Bike Safety CA", "Safer Corners"),
        ("info@bikesafetyca.org", "info@safercorners.org"),
        ("on bikesafetyca.org.", "on safercorners.org."),
        ("<b>www.bikesafetyca.org/town/crash-map</b>", "<b>safercorners.org/ca/town/crash-map</b>"),
        ('href="https://bikesafetyca.org/methods/a"', 'href="https://safercorners.org/methods/a"'),
        ('href="https://bikesafetyca.org/town/"', 'href="https://safercorners.org/ca/town/"'),
        ("github.com/geoff-davis/bike-safety-ca", "github.com/geoff-davis/bike-safety-ca"),
        ("notbikesafetyca.org bikesafetyca.org.uk", "notbikesafetyca.org bikesafetyca.org.uk"),
    ],
)
def test_the_old_name_in_a_page_made_before_the_move(old: str, new: str) -> None:
    assert forwarding.renamed(old) == new


def test_the_links_rule_still_knows_the_old_address() -> None:
    rule = build.away("")
    assert forwarding.renamed(rule) == rule


@pytest.mark.parametrize("place", ["", "ca"])
def test_a_whole_build_with_and_without_a_place_folder(tmp_path: Path, place: str) -> None:
    """The build's own check reads every link after the move. SCM-01: a deck's addresses in
    print are words, which the move leaves, and lacked the folder."""
    config = _outputs(tmp_path)
    config.write_text(CONFIG + f"url: https://example.org\nplace: {place}\n")
    out = tmp_path / "built"
    pages = build.build(build.load(config, tmp_path), out, thumbnails=False)
    assert all(page.is_file() for page in pages)
    at = f"{place}/" if place else ""
    assert (out / f"{at}exampleton/crash-map.html").is_file()
    assert (out / f"{at}county/example/index.html").is_file() and (out / "deck").is_dir()
    deck = (out / f"{at}exampleton/deck/index.html").read_text()
    assert f">example.org/{at}exampleton/</a>" in deck
    assert ("example.org/exampleton" in deck) == (not place)
    home = (out / "index.html").read_text()
    assert f'"{at}exampleton/index.html"' in home
    canonical = f'<link rel="canonical" href="https://example.org/{at}exampleton/">'
    assert canonical in (out / f"{at}exampleton/index.html").read_text()
    assert ("/ca / 302" in (out / "_redirects").read_text()) if place else True


def test_an_address_in_words_without_its_folder_is_found() -> None:
    url = "https://example.org"
    assert CA.unplaced("<p>example.org/town/crash-map.html</p>", url) == "example.org/town/"
    assert CA.unplaced("example.org/county", url) == "example.org/county"
    assert CA.unplaced("example.org/ca/town/ example.org/town-hall example.org/deck/", url) == ""
