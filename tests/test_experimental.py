"""The Experimental page: its words, its links and its place on the site."""

from __future__ import annotations

import re
import shutil
from pathlib import Path

import pytest
from test_site import _outputs

from bike_safety_ca.report import words
from bike_safety_ca.site import experimental, layout
from bike_safety_ca.site.build import TOP_FOLDERS, build, check, load

SOURCE = Path(__file__).parent.parent / "site" / experimental.SOURCE


@pytest.fixture(autouse=True)
def _words(tmp_path_factory: pytest.TempPathFactory, monkeypatch: pytest.MonkeyPatch) -> None:
    """The page's own words, without the maps: a test's folder does not hold them."""
    words = tmp_path_factory.mktemp("words") / experimental.SOURCE
    words.write_text(re.sub(r"    folder: .*\n", "", SOURCE.read_text(encoding="utf-8")))
    monkeypatch.setattr(f"{__name__}.WORDS", words)


WORDS = SOURCE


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
    assert f'<a class="elsewhere" id="experimental" href="{experimental.PAGE}">' in home
    assert "See where, and how you can help" in home and "Experimental maps:" not in home
    page = (out / experimental.PAGE).read_text()
    assert len(re.findall(r'class="trial"', page)) == 4
    assert '<link rel="stylesheet" href="../style.css">' in page
    words = WORDS.read_text().replace(
        "  - name: Toronto\n", "  - name: Toronto\n    link: https://example.org/toronto/\n", 1
    )
    (config.parent / experimental.SOURCE).write_text(words)
    build(load(config, tmp_path), out, thumbnails=False)
    home = (out / "index.html").read_text()
    assert "<b>Experimental maps: Toronto</b>" in home and "how you can help" not in home


def test_the_home_page_card_names_every_map_that_can_be_opened() -> None:
    words = experimental.read(WORDS)
    for entry in words["maps"]:
        entry.pop("link", None)
    assert "<b>We’re exploring other places</b>" in experimental.card(words)
    names = ("Toronto", "Toronto and Melbourne", "Toronto, Melbourne and Helsinki")
    for entry, said in zip(words["maps"], names, strict=False):
        entry["link"] = "https://example.org/map/"
        assert f"<b>Experimental maps: {said}</b>" in experimental.card(words)


def test_local_questions_are_folded_and_the_maps_come_first() -> None:
    page = experimental.body(experimental.read(WORDS), "info@example.org")
    assert page.index('id="maps"') < page.index('id="rights"') < page.index('id="candidates"')
    assert "<summary>6 questions for people who know Helsinki</summary>" in page
    assert "<details open" not in page


HEADER = '<div class="trial" role="note"><strong>Experimental map</strong></div>'


def _with_maps(tmp_path: Path, header: str = HEADER) -> Path:
    config = _outputs(tmp_path)
    (config.parent / experimental.SOURCE).write_text(
        WORDS.read_text().replace(
            "  - name: Toronto\n", "  - name: Toronto\n    folder: out/toronto\n", 1
        )
    )
    folder = tmp_path / "out" / "toronto"
    folder.mkdir()
    for name, other in (("bike", "pedestrian"), ("pedestrian", "bike")):
        (folder / experimental.MAPS[name]).write_text(
            f"<html><head><title>{name} crashes, Toronto</title></head><body>{header}"
            f'<a href="{experimental.MAPS[other]}">the other</a></body></html>'
        )
    return config


def test_a_places_two_maps_are_copied_into_the_site(tmp_path: Path) -> None:
    config, out = _with_maps(tmp_path), tmp_path / "site"
    site = load(config, tmp_path)
    build(site, out, thumbnails=False)  # its checks find every page linked
    page = (out / experimental.PAGE).read_text()
    assert '<a class="button" href="../experimental/toronto/crash-map.html">Open the' in page
    assert "None of the maps is public yet." not in page
    assert "Experimental maps: Toronto<" in (out / "index.html").read_text()
    for name in experimental.MAPS.values():
        copied = out / "experimental" / "toronto" / name
        text = copied.read_text()
        assert HEADER in text
        assert "| Safer Corners</title>" in text
        # It is not a map of the Bay Area, so nothing on it names or pictures the area.
        assert site.title not in text
        assert "TIMS" not in text and "og:image" not in text
        assert "nobody local has fully checked" in text
        assert 'href="../index.html"' in text
        assert check(out, [copied], site) == []  # each of its links opens a file
    sent = (out / "_redirects").read_text()
    assert "/experimental/toronto/ /experimental/toronto/crash-map 302\n" in sent


@pytest.mark.parametrize(
    "header",
    [
        "",
        f"<!-- {HEADER} -->",
        f"<script>const a='{HEADER}';</script>",
        f"<template><template></template>{HEADER}</template>",
        HEADER.replace("Experimental map", ""),
        HEADER.replace("Experimental map", '<script>const a="Experimental map"</script>'),
        HEADER.replace("Experimental map", "<template>Experimental map</template>"),
        HEADER.replace("Experimental map", "<!-- Experimental map -->"),
        HEADER.replace('role="note"', 'role="note" hidden'),
    ],
)
def test_a_map_without_its_header_stops_the_build(tmp_path: Path, header: str) -> None:
    config = _with_maps(tmp_path, header=header)
    with pytest.raises(ValueError, match="no experimental header"):
        build(load(config, tmp_path), tmp_path / "site", thumbnails=False)


def test_a_map_in_several_languages_stops_the_build(tmp_path: Path) -> None:
    config = _with_maps(tmp_path)
    page = f"<html><head></head><body>{HEADER}<script>1</script></body></html>"
    both = words.together({"en": page, "fi": page}, "Toronto").replace("<body>", f"<body>{HEADER}")
    (tmp_path / "out" / "toronto" / "crash-map.html").write_text(both)
    with pytest.raises(ValueError, match="several languages"):
        build(load(config, tmp_path), tmp_path / "site", thumbnails=False)


def test_a_folder_outside_the_root_stops_the_build(tmp_path: Path) -> None:
    (tmp_path / "root").mkdir()
    (tmp_path / "other").mkdir()
    (tmp_path / "other" / "crash-map.html").write_text(HEADER)
    root = tmp_path / "root"
    (root / "linked").symlink_to(tmp_path / "other")
    for folder in ("../other", str(tmp_path / "other"), str(root), "linked"):
        entry = {"name": "Toronto", "folder": folder}
        with pytest.raises(ValueError, match="is not under"):
            experimental.source(root, entry, "crash-map.html")


def test_a_map_takes_a_link_or_a_folder_not_both(tmp_path: Path) -> None:
    bad = tmp_path / "experimental.yaml"
    both = "  - name: Toronto\n    link: https://example.org/\n    folder: out/toronto\n"
    bad.write_text(WORDS.read_text().replace("  - name: Toronto\n", both, 1))
    with pytest.raises(ValueError, match="not both"):
        experimental.read(bad)


def test_only_the_maps_with_a_settled_license_are_held() -> None:
    assert [m["name"] for m in experimental.held(SOURCE)] == ["Toronto", "Melbourne"]
