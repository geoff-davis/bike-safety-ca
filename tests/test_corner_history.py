"""A corner page's crash history, from a made-up crash map's embedded values."""

import json

from bike_safety_ca.site import corner_history as ch

CORNER = {"lat": 37.5, "lon": -122.1}
CHANGE_TOO = [37.50001, -122.10002, "2021-05", None, "Protected bike lane", "https://example.org/a"]
FAR = [37.6, -122.1, "2020-01", None, "Elsewhere", "https://example.org/b"]


def _row(ym: str, sv: str = "3", **more: object) -> dict[str, object]:
    return {
        "ym": ym,
        "sv": sv,
        "si": 7,
        "lat": 0.0,
        "lon": 0.0,
        "pk": "",
        "coll": "broadside",
    } | more


def _held(rows: list[dict[str, object]], events: list[list[object]] | None = None) -> dict:
    page = (
        "<script>const DATA="
        + json.dumps(rows)
        + ';const TIMELINE={"a":"2015-01","b":"2024-12","s":[["2020-03","2021-06","covid"],'
        + '["2024-07","2024-12","ccrs"]]};const EVENTS='
        + json.dumps(events or [])
        + ';const SITES=[{"i":7,"lat":37.5,"lon":-122.1},{"i":8,"lat":37.6,"lon":-122.1}];</script>'
    )
    return ch.map_data(page)


def test_the_map_values_are_read_and_a_map_without_them_gives_none() -> None:
    held = _held([_row("Jun 2016")])
    assert sorted(held) == ["DATA", "EVENTS", "SITES", "TIMELINE"]
    assert ch.map_data("<html>no map values</html>") == {}
    assert ch.section({}, CORNER, "m.html") == ""


def test_the_corner_s_crashes_are_those_drawn_at_its_place() -> None:
    rows = [
        _row("Jun 2016"),
        _row("Jun 2017", si=8),  # another corner's site
        _row("Jun 2018", si=None, lat=37.50002, lon=-122.10003),  # its own place, near
        _row("Jun 2019", si=None, lat=37.51, lon=-122.1),
    ]
    assert [r["ym"] for r in ch.crashes(_held(rows), CORNER)] == ["Jun 2016", "Jun 2018"]


def test_the_timeline_draws_a_dot_a_crash_worst_on_top_and_the_spans() -> None:
    rows = [_row("Jun 2016", "3"), _row("Jun 2016", "2"), _row("Mar 2022", "4")]
    held = _held(rows, [CHANGE_TOO])
    svg = ch.picture(rows, held["TIMELINE"], ch.changes(held, CORNER))
    assert svg.count("<circle") == 3
    # The serious injury is in the bottom row, the visible injury above it.
    circles = [part.split('cy="')[1].split('"')[0] for part in svg.split("<circle")[1:]]
    fills = [part.split('fill="')[1].split('"')[0] for part in svg.split("<circle")[1:]]
    serious, visible = fills.index("#a3171c"), fills.index("#e07b24")
    assert float(circles[serious]) > float(circles[visible])
    assert "COVID-19" in svg and "reports still coming in" in svg
    assert 'stroke-dasharray="3 2"><title>Protected bike lane</title>' in svg
    assert "Bike crashes at this intersection by year: 2016: 2; 2022: 1" in svg
    assert ch.picture([], held["TIMELINE"], []) == ""


def test_before_and_since_count_a_year_at_a_time_without_the_change_month() -> None:
    rows = [_row("Jun 2016"), _row("May 2021"), _row("Jan 2022"), _row("Jan 2023")]
    held = _held(rows, [CHANGE_TOO])
    change = ch.changes(held, CORNER)[0]
    assert ch.before_since(rows, held["TIMELINE"], change) == (
        "Before (6.3 years of records): 1 bike crash, about 0.2 a year."
        " Since (3.6 years): 2 bike crashes, about 0.6 a year."
    )


def test_the_section_lists_the_changes_and_what_the_crashes_share() -> None:
    rows = [
        _row("Jun 2016", "2", child=True),
        _row("Jun 2017", "1", child=True),
        _row("Jun 2022", "3", lt="C"),
        _row("Jun 2023", "3", lt="D", coll="rear end"),
    ]
    html = ch.section(
        _held(rows, [CHANGE_TOO, FAR]), CORNER, "../../crash-map.html?view=risk&corner=1"
    )
    assert "<h2>Changes here</h2>" in html and "Elsewhere" not in html
    assert "<strong>May 2021:</strong> Protected bike lane" in html
    assert (
        "Counts since may be low: the city&#x27;s records show reports still coming in since then"
        in html
    )
    assert "3 of the 4 were broadside collisions (2 before the change, 1 since)." in html
    assert "2 of the 4 killed someone or seriously injured them." in html
    assert "2 of the 4 involved a child." in html
    assert "2 of the 4 happened in the dark." in html
    assert 'href="../../crash-map.html?view=risk&amp;corner=1"' in html


def test_one_crash_shares_nothing_and_a_corner_with_none_gets_no_section() -> None:
    rows = [_row("Jun 2016")]
    html = ch.section(_held(rows), CORNER, "m.html")
    assert "in common" not in html and "2016: 1" in html
    assert ch.section(_held([]), CORNER, "m.html") == ""


def test_a_map_missing_its_crashes_gives_no_history_but_an_empty_list_is_none() -> None:
    held = _held([_row("Jun 2016")], [CHANGE_TOO])
    assert ch.section({k: v for k, v in held.items() if k != "DATA"}, CORNER, "m") == ""
    assert ch.section({k: v for k, v in held.items() if k != "TIMELINE"}, CORNER, "m") == ""
    empty = ch.section(_held([], [CHANGE_TOO]), CORNER, "m")
    assert "No bike crash at this intersection is on the crash map." in empty
    assert "0 bike crashes" in empty


def test_change_numbers_that_would_touch_share_one_label() -> None:
    rows = [_row("Jun 2016")]
    same = [CHANGE_TOO, [*CHANGE_TOO[:2], "2021-05", None, "Signal", "https://example.org/c"]]
    held = _held(rows, same)
    svg = ch.picture(rows, held["TIMELINE"], ch.changes(held, CORNER))
    assert ">1,2</text>" in svg and ">1</text>" not in svg
    near = [CHANGE_TOO, [*CHANGE_TOO[:2], "2021-06", None, "Signal", "https://example.org/c"]]
    held = _held(rows, near)
    assert ">1,2</text>" in ch.picture(rows, held["TIMELINE"], ch.changes(held, CORNER))
    apart = [CHANGE_TOO, [*CHANGE_TOO[:2], "2016-01", None, "Signal", "https://example.org/c"]]
    held = _held(rows, apart)
    svg = ch.picture(rows, held["TIMELINE"], ch.changes(held, CORNER))
    assert ">1</text>" in svg and ">2</text>" in svg
    assert ch._numbers([1, 3, 4, 5, 6]) == "1,3–6"
