"""The copy of a site build that is uploaded (``site/upload.py``)."""

from __future__ import annotations

from pathlib import Path

import pytest

from bike_safety_ca.site import build, route_popups, upload

PAGES = {
    "index.html": '<link rel="stylesheet" href="style.css"><a href="index.html#cities">a</a>'
    '<option value="oak/index.html">b</option><a href="state/ca.html">c</a>',
    "404.html": '<base href="/"><link href="style.css"><a href="index.html">a</a>',
    "state/ca.html": '<link href="../style.css"><a href="../index.html">a</a>',
    "oak/index.html": '<a href="crash-map.html?view=risk&amp;c=1#x">a</a><a href="index.html">b</a>',
    "oak/r/map.html": "<p></p>",
    "oak/crash-map.html": "<style>src:url(../fonts/public-sans-latin.woff2)</style>"
    '<a href="index.html">a</a><script>const F="crash-map.html",T={"h":"\\u003ca href=\\"r/map.html'
    '#1,2\\">"},P=[{"name":"index.html","href":"index.html"}];x.m.html=html;const G="gone.html";'
    '</script><img src="../favicon.svg">'
    '<a href="https://example.org/index.html">o</a><p>site.org/oak/crash-map.html</p>',
    "how-to/index.html": '<p title="style.css">Choose &quot;index.html&quot; or "index.html"'
    ' (../style.css).</p><a href="index.html">index.html</a><link href="../style.css">',
}


@pytest.fixture
def site(tmp_path: Path) -> Path:
    place = tmp_path / "site"
    for rel, text in PAGES.items():
        (place / rel).parent.mkdir(parents=True, exist_ok=True)
        (place / rel).write_text(text)
    (place / build.MARKER).write_text("")
    (place / "fonts").mkdir()
    (place / "fonts/public-sans-latin.woff2").write_bytes(b"font")
    (place / "favicon.svg").write_text("logo")
    (place / "style.css").write_text('src: url("fonts/public-sans-latin.woff2")')
    (place / "search.json").write_text(
        '{"cities":[["Oak","oak/index.html"]],"places":[["style.css","school","index.html",'
        '"oak/crash-map.html"]]}'
    )
    (place / "oak" / route_popups.FILE).write_text(
        '{"crash_map":"crash-map.html","risky":[{"title":"index.html",'
        '"link":"crash-map.html?corner=1,2"}]}'
    )
    (place / "oak" / route_popups.WALKING_FILE).write_text(
        '{"crash_map":"crash-map-walking.html","risky":[]}'
    )
    (place / "oak/crash-map-walking.html").write_text("walking")
    (place / "oak/corner/elm").mkdir(parents=True)
    (place / "oak/corner/elm/index.html").write_text("a corner")
    (place / "oak" / route_popups.LISTS_FILE).write_text(
        '{"format":1,"biking":{"risky":[{"title":"index.html","page":"corner/elm/index.html"},'
        '{"title":"Oak","page":null}]}}'
    )
    (place / "_headers").write_text(build.NO_INDEX)
    return place


def made(site: Path) -> Path:
    out = site.parent / "site_upload"
    upload.prepare(site, out)
    return out


def test_links_name_the_addresses_pages_are_served_at(site: Path) -> None:
    out = made(site)
    home = (out / "index.html").read_text()
    assert 'href="./#cities"' in home
    assert 'value="oak/"' in home
    assert 'href="state/ca"' in home
    assert 'href="../"' in (out / "state/ca.html").read_text()
    oak = (out / "oak/index.html").read_text()
    assert oak == '<a href="crash-map?view=risk&amp;c=1#x">a</a><a href="./">b</a>'
    crash_map = (out / "oak/crash-map.html").read_text()
    assert 'const F="crash-map"' in crash_map
    assert '\\u003ca href=\\"r/map#1,2\\"' in crash_map
    assert '"href":"./"}' in crash_map
    # A place's name is what it was, whatever it is.
    assert (out / "search.json").read_text() == (
        '{"cities":[["Oak","oak/"]],"places":[["style.css","school","index.html","oak/crash-map"]]}'
    )
    # A route map reads these against the file's own address.
    assert (out / "oak" / route_popups.FILE).read_text() == (
        '{"crash_map":"crash-map","risky":[{"title":"index.html","link":"crash-map?corner=1,2"}]}'
    )
    assert (out / "oak" / route_popups.WALKING_FILE).read_text() == (
        '{"crash_map":"crash-map-walking","risky":[]}'
    )
    assert (out / "oak" / route_popups.LISTS_FILE).read_text() == (
        '{"format":1,"biking":{"risky":[{"title":"index.html","page":"corner/elm/"},'
        '{"title":"Oak","page":null}]}}'
    )
    # The page for a missing address is served anywhere; its links start from the root.
    assert '<a href="./">' in (out / "404.html").read_text()


def test_what_is_no_link_to_a_page_of_the_site_is_left(site: Path) -> None:
    text = (made(site) / "oak/crash-map.html").read_text()
    for kept in (
        "x.m.html=html",
        'G="gone.html"',
        '"https://example.org/index.html"',
        "site.org/oak/crash-map.html",
    ):
        assert kept in text
    assert '{"name":"index.html",' in text


def test_words_that_name_a_file_are_left(site: Path) -> None:
    out = made(site)
    (style,) = out.glob("style.*.css")
    assert (out / "how-to/index.html").read_text() == (
        '<p title="style.css">Choose &quot;index.html&quot; or "index.html" (../style.css).</p>'
        f'<a href="./">index.html</a><link href="../{style.name}">'
    )


def test_shared_files_are_kept_under_a_name_made_from_their_contents(site: Path) -> None:
    out = made(site)
    (style,) = out.glob("style.*.css")
    (font,) = out.glob("fonts/public-sans-latin.*.woff2")
    (logo,) = out.glob("favicon.*.svg")
    assert f'href="{style.name}"' in (out / "index.html").read_text()
    assert f'href="{style.name}"' in (out / "404.html").read_text()
    assert f'href="../{style.name}"' in (out / "state/ca.html").read_text()
    assert f'url("fonts/{font.name}")' in style.read_text()
    crash_map = (out / "oak/crash-map.html").read_text()
    assert f"url(../fonts/{font.name})" in crash_map
    assert f'src="../{logo.name}"' in crash_map
    # The plain names stay, for a page opened before the upload.
    assert (out / "style.css").is_file()
    headers = (out / "_headers").read_text()
    assert headers.startswith(build.NO_INDEX)
    for path in (style, font, logo):
        assert f"/{path.relative_to(out).as_posix()}\n  {upload.KEEP}\n" in headers
    assert "/style.css\n" not in headers


def test_a_changed_font_renames_the_style_sheet_that_names_it(site: Path) -> None:
    (before,) = (path.name for path in made(site).glob("style.*.css"))
    (site / "fonts/public-sans-latin.woff2").write_bytes(b"another font")
    (after,) = (path.name for path in made(site).glob("style.*.css"))
    assert before != after


def test_the_build_is_left_as_it_was(site: Path) -> None:
    before = {p: p.read_bytes() for p in site.rglob("*") if p.is_file()}
    made(site)
    assert {p: p.read_bytes() for p in site.rglob("*") if p.is_file()} == before


def test_a_folder_it_did_not_make_is_refused(site: Path, tmp_path: Path) -> None:
    other = tmp_path / "other"
    other.mkdir()
    (other / "mine.txt").write_text("mine")
    with pytest.raises(ValueError, match="did not make"):
        upload.prepare(site, other)
    with pytest.raises(ValueError, match="neither inside the other"):
        upload.prepare(site, site / "upload")
    with pytest.raises(SystemExit, match="not a site build"):
        upload.main([str(tmp_path / "none"), str(tmp_path / "out")])


def test_every_list_of_the_search_box_is_read() -> None:
    empty = build.Site(title="", intro="", state_reports=(), counties={}, cities=())
    assert set(upload.SEARCH_ADDRESSES) == set(build.search_index(empty, Path()))


def test_the_files_kept_are_files_the_build_writes() -> None:
    written = {
        "style.css",
        build.SEARCH_SCRIPT,
        build.HOME_SCRIPT,
        build.PICK_SCRIPT,
        build.CITY_SCRIPT,
        *build.ICONS,
        *build.FONTS,
        *(f"leaflet/{name}" for name in build.LEAFLET),
    }
    assert set(upload.KEPT) <= written
