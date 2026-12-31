"""The crash map's links to the route studies (``site/route_links.py``), from made-up
maps and studies."""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

import pytest

from bike_safety_ca.actions import facts
from bike_safety_ca.site import route_links as rl
from bike_safety_ca.site import route_popups

POPUPS: dict[str, Any] = {
    "standout": [
        {"at": [37.1, -122.2], "link": "crash-map.html?view=unusual&corner=37.10000,-122.20000"},
        # A changed corner at the same place: the list's second mark there.
        {"at": [37.1, -122.2], "link": "crash-map.html?corner=37.10000,-122.20000&open=1"},
    ],
    "risky": [
        {"at": [37.1, -122.2], "link": "crash-map.html?view=risk&corner=37.10000,-122.20000"},
        {"at": [37.0, -122.123456], "link": "crash-map.html?view=risk&corner=37.00000,-122.12346"},
    ],
    "crashes": [
        {"at": [37.2, -122.3], "link": "crash-map.html?corner=37.20000,-122.30000&open=1"},
        # A crash away from an intersection: not a corner.
        {"at": [37.3, -122.4], "link": "crash-map.html?crash=A%201"},
        {"at": [37.3, -122.4], "link": "crash-map.html?corner=37.30000,-122.40000&open=1"},
    ],
}


def test_each_corner_opens_its_first_list_s_mark_on_the_route_map() -> None:
    found = rl.marks(POPUPS)
    assert list(found) == ["37.10000,-122.20000", "37.00000,-122.12346", "37.20000,-122.30000",
                           "37.30000,-122.40000"]  # fmt: skip
    assert found["37.10000,-122.20000"] == {
        "at": (37.1, -122.2),
        "mark": "S:37.1:-122.2:0",
        "layer": "unusual",
    }
    assert found["37.00000,-122.12346"]["mark"] == "R:37:-122.123456:0"  # 37, as JS writes it
    assert found["37.20000,-122.30000"]["layer"] == "crashes"
    # The crash away from an intersection still takes its turn at the place.
    assert found["37.30000,-122.40000"]["mark"] == "C:37.3:-122.4:1"


def test_the_route_map_s_starting_layers_are_read_from_its_page() -> None:
    page = (
        'LAYER_BOX={trips:"showflow",time:"showcells",crashes:"showcrashes",outline:"showoutline"};'
        '<input type="checkbox" id="showflow" checked><input type="checkbox" id="showcells">'
        '<input type="checkbox" id="showcrashes"><input id="showoutline" type="checkbox" checked>'
    )
    assert rl.start_layers(page) == ["trips", "outline"]
    assert rl.start_layers("no map here") == list(rl.START)
    corner = {"at": (37.0, -122.5), "mark": "C:37:-122.5:0", "layer": "crashes"}
    assert (
        rl.href("routes-x", corner, ["trips", "outline"])
        == "routes-x/map.html#37,-122.5,17,,C:37:-122.5:0,trips-outline-crashes"
    )
    assert rl.href("routes-x", corner, ["crashes"]).endswith(",crashes")


def _use(**people: dict[str, float]) -> facts.RouteUse:
    """Made-up finds: destination id -> people by mode, in study "A" (schools: ids
    starting "s") or "B"."""
    use = facts.RouteUse()
    for dest, modes in people.items():
        key = ("A" if dest.startswith("s") else "B", dest)
        use.destinations[key] = modes
        use.names[key] = dest
        use.kinds[key] = "school" if key[0] == "A" else "downtown"
        if key[0] == "A" and max(modes.values()) >= facts.KID_PEOPLE:
            use.schools.add(key)
    return use


def test_counts_are_rounded_no_finer_than_the_model() -> None:
    said = {n: rl.count(n) for n in (9.4, 9.6, 84, 99.6, 124, 996, 39682)}
    assert said[9.4] == ""  # under SHOWN_TRIPS before rounding
    assert said[9.6] == "up to about 10 students a school day"
    assert [said[n].split()[3] for n in (84, 99.6, 124, 996, 39682)] == [
        "84", "100", "120", "1,000", "39,700",
    ]  # fmt: skip


STUDIES = [
    {"label": "Schools & more", "folder": "routes-s", "export": "A", "start": ["trips"],
     "schools": True},
    {"label": "Downtown", "folder": "routes-d", "export": "B", "start": ["trips"],
     "schools": False},
]  # fmt: skip


def test_a_corner_links_only_the_studies_with_a_route_through_it() -> None:
    corners = rl.marks(POPUPS)
    uses = [
        # Both. Schools add up, modes do not: the mode with more. Downtown has no figure.
        _use(s1={"walk": 30, "bike": 8}, s2={"walk": 30, "bike": 40}, d1={"walk": 500}),
        _use(d1={"bike": 20}),  # downtown only
        facts.RouteUse(),  # none
        _use(s1={"walk": 2}),  # a school route, too few to count or call a school's
    ]
    lines = rl.table(STUDIES, uses, corners)
    assert set(lines) == {"37.10000,-122.20000", "37.00000,-122.12346", "37.30000,-122.40000"}
    first = lines["37.10000,-122.20000"]
    assert first == (
        f'<div class="pl rl">{rl.LEAD} <a href="routes-s/map.html#37.1,-122.2,17,,'
        'S:37.1:-122.2:0,trips-unusual" data-b="School routes here">Schools &amp; more</a> (up to about 60 students a school day) · '
        '<a href="routes-d/map.html#37.1,-122.2,17,,S:37.1:-122.2:0,trips-unusual" data-b="Downtown routes here">'
        "Downtown</a></div>"
    )
    assert "Schools" not in lines["37.00000,-122.12346"]
    assert lines["37.00000,-122.12346"].endswith(">Downtown</a></div>")
    assert lines["37.30000,-122.40000"].endswith(">Schools &amp; more</a></div>")


def test_the_table_cannot_close_its_script() -> None:
    made = rl.block({"1,2": '<div class="pl rl"><a href="x">A</script>B</a></div>'})
    tables = re.findall(r'<script type="application/json" id="route-links">(.*?)</script>', made)
    assert len(tables) == 1
    assert json.loads(tables[0]) == {"1,2": '<div class="pl rl"><a href="x">A</script>B</a></div>'}
    assert made.count("<script") == 2 and made.endswith("</script>")


def _page(tmp_path: Path) -> Path:
    page = tmp_path / "crash-map.html"
    drawn = "".join(d for d, _ in rl.TAGS)
    page.write_text(f"<html><body><script>const map=1;{drawn}</script></body></html>")
    (tmp_path / route_popups.FILE).write_text(json.dumps(POPUPS))
    return page


def test_the_build_adds_the_links_before_the_body_ends(tmp_path: Path) -> None:
    page = _page(tmp_path)
    before = (tmp_path / route_popups.FILE).read_text()
    asked: list[Any] = []

    def route_use(studies: list[Any], points: list[Any]) -> list[facts.RouteUse]:
        asked.append((studies, points))
        return [_use(s1={"bike": 12}) for _ in points]

    studies = [{**STUDIES[0], "study": {"study": "S"}}]
    assert rl.add(page, studies, route_use) == 4
    assert asked == [([{"study": "S"}], [(37.1, -122.2), (37.0, -122.123456), (37.2, -122.3),
                                         (37.3, -122.4)])]  # fmt: skip
    text = page.read_text()
    assert text.index('id="route-links"') > text.index("const map=1")
    assert text.endswith("</script></body></html>")
    assert "(up to about 12 students a school day)" in text
    # The marks drawn over a corner carry its key.
    assert all(text.count(tagged) == 1 for _, tagged in rl.TAGS)
    assert ".rk=at(u.lat,u.lon);" in text and text.count(".rk=at(k.lat,k.lon);") == 2
    # The route maps' pop-up file is not changed: their pop-ups never show the line.
    assert (tmp_path / route_popups.FILE).read_text() == before


def test_nothing_is_added_without_a_study_or_a_route(tmp_path: Path) -> None:
    page = _page(tmp_path)
    before = page.read_text()
    assert rl.add(page, []) == 0
    studies = [{**STUDIES[0], "study": {"study": "S"}}]
    assert rl.add(page, studies, lambda s, p: [facts.RouteUse() for _ in p]) == 0
    assert page.read_text() == before
    (tmp_path / route_popups.FILE).unlink()
    assert rl.add(page, studies, lambda s, p: []) == 0
    assert page.read_text() == before


def test_a_crash_map_drawn_otherwise_stops_the_build(tmp_path: Path) -> None:
    page = _page(tmp_path)
    page.write_text(page.read_text().replace(rl.TAGS[1][0], ".bindPopup(()=>riskPop(k)).addTo(L);"))
    before = page.read_text()
    studies = [{**STUDIES[0], "study": {"study": "S"}}]
    with pytest.raises(ValueError, match="does not draw its corner marks"):
        rl.add(page, studies, lambda s, p: [_use(s1={"bike": 12}) for _ in p])
    assert page.read_text() == before


def test_a_priority_place_opens_its_route_map_in_its_own_mode():
    crossing = {"mode": "walk", "tag": "C2", "at": [37.5, -122.25]}
    stretch = {"mode": "bike", "tag": "S1", "at": [37.5, -122.25]}
    layers = "trips-time-outline-risk"
    assert rl.place_href("r", crossing) == f"r/map.html#walking,37.5,-122.25,17,walk-,,{layers}"
    assert rl.place_href("r", stretch) == f"r/map.html#biking,37.5,-122.25,15,bike-,,{layers}"
    assert rl.place_href("r", {"mode": "walk", "tag": "C2"}) == ""
    assert rl.place_href("r", {"mode": "car", "at": [37.5, -122.25]}) == ""


def test_tagging_a_ring_leaves_the_tick_its_ring() -> None:
    # A tick opens the ring kept for its corner. The build makes the line that draws the ring end in
    # a property's value, so the ring must be named before it: named by it, it would be that value.
    source = (Path(rl.__file__).parents[1] / "report" / "movement_map.html").read_text()
    line, tagged = rl.TAGS[0]
    assert f"ring{line}ringAt.set(c.key,ring);" in source
    assert f"ring{tagged}ringAt.set(c.key,ring);" in source.replace(line, tagged)
