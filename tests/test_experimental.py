"""The Experimental page: its words, its links and its place on the site."""

from __future__ import annotations

import re
import shutil
from pathlib import Path

import pytest
from test_site import _outputs

from bike_safety_ca.site import experimental, layout
from bike_safety_ca.site.build import TOP_FOLDERS, build, check, load

WORDS = Path(__file__).parent.parent / "site" / experimental.SOURCE


def test_a_map_is_linked_only_once_it_has_an_address() -> None:
    words = experimental.read(WORDS)
    words["maps"] = [dict(m) for m in words["maps"]]
    for entry in words["maps"]:
        entry.pop("link", None)
    page = experimental.body(words, "info@example.org")
    assert "None of the maps is public yet." in page
    assert "Open the" not in page
    words["maps"][0]["link"] = "https://ca.example.org/toronto/"
    page = experimental.body(words, "info@example.org")
    assert page.count("Open the Toronto map</a>") == page.count("Open the") == 1
    assert 'href="https://ca.example.org/toronto/"' in page
    assert "None of the maps is public yet." not in page


@pytest.mark.parametrize("name", ["Toronto", "Helsinki", "Oulu"])
def test_the_finnish_maps_are_called_private_only_while_they_are(name: str) -> None:
    words = experimental.read(WORDS)
    said = "the Finnish maps aren’t public"
    assert said in experimental.body(words, "")
    next(m for m in words["maps"] if m["name"] == name)["link"] = "https://example.org/map/"
    assert (said in experimental.body(words, "")) == (name == "Toronto")


def test_a_map_on_this_site_is_linked_as_a_page_the_checks_can_find(tmp_path: Path) -> None:
    config = _outputs(tmp_path)
    (config.parent / experimental.SOURCE).write_text(
        WORDS.read_text().replace(
            "  - name: Toronto\n", "  - name: Toronto\n    link: experimental/toronto/\n", 1
        )
    )
    site, out = load(config, tmp_path), tmp_path / "site"
    # The map's own page is not there yet, and the checks say so.
    with pytest.raises(ValueError, match="missing file: ../experimental/toronto/index.html"):
        build(site, out, thumbnails=False)
    toronto = out / "experimental" / "toronto" / "index.html"
    toronto.parent.mkdir()
    toronto.write_text("<p>map</p>")
    assert not [p for p in check(out, [out / experimental.PAGE], site) if "links" in p]


def test_the_places_cannot_be_moved_into_its_folder() -> None:
    assert experimental.PAGE.split("/")[0] in TOP_FOLDERS
    assert layout.problem("experimental", {"town"}, TOP_FOLDERS)


def test_no_private_draft_is_linked() -> None:
    assert "claude.ai" not in WORDS.read_text(encoding="utf-8")


def test_without_an_email_address_there_is_no_link_to_write() -> None:
    assert "mailto:" not in experimental.body(experimental.read(WORDS), "")


@pytest.mark.parametrize(
    "change",
    [("link: javascript:x()", "link"), ("colour: green", "wrong keys")],
)
def test_a_mistake_in_the_words_stops_the_build(tmp_path: Path, change: tuple[str, str]) -> None:
    line, said = change
    bad = tmp_path / "experimental.yaml"
    text = WORDS.read_text(encoding="utf-8")
    bad.write_text(text.replace("  - name: Toronto\n", f"  - name: Toronto\n    {line}\n", 1))
    with pytest.raises(ValueError, match=said):
        experimental.read(bad)


def test_the_home_page_leads_to_it_only_when_there_is_one(tmp_path: Path) -> None:
    config = _outputs(tmp_path)
    out = tmp_path / "site"
    build(load(config, tmp_path), out, thumbnails=False)
    assert 'id="experimental"' not in (out / "index.html").read_text()
    assert not (out / experimental.PAGE).exists()
    shutil.copy(WORDS, config.parent / experimental.SOURCE)
    build(load(config, tmp_path), out, thumbnails=False)
    # It offers maps only once one can be opened.
    home = (out / "index.html").read_text()
    assert f'<a href="{experimental.PAGE}">see where, and how you can help</a>' in home
    page = (out / experimental.PAGE).read_text()
    assert len(re.findall(r'class="trial"', page)) == 4
    assert '<link rel="stylesheet" href="../style.css">' in page
    words = WORDS.read_text().replace(
        "  - name: Toronto\n", "  - name: Toronto\n    link: https://example.org/toronto/\n", 1
    )
    (config.parent / experimental.SOURCE).write_text(words)
    build(load(config, tmp_path), out, thumbnails=False)
    home = (out / "index.html").read_text()
    assert f'<a href="{experimental.PAGE}">see our experimental maps</a>' in home


def test_local_questions_are_folded_and_the_maps_come_first() -> None:
    page = experimental.body(experimental.read(WORDS), "info@example.org")
    assert page.index('id="maps"') < page.index('id="rights"') < page.index('id="candidates"')
    assert "<summary>6 questions for people who know Helsinki</summary>" in page
    assert "<details open" not in page
