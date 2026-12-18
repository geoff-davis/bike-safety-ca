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


def test_a_change_within_30_m_is_the_corner_s_and_one_further_is_not() -> None:
    near = [37.5002, -122.1, "2021-05", None, "Near", "https://example.org/n"]  # about 22 m
    far = [37.5004, -122.1, "2021-05", None, "Far", "https://example.org/f"]  # about 45 m
    labels = [c["label"] for c in ch.changes(_held([], [near, far]), CORNER)]
    assert labels == ["Near"]


def test_listed_changes_join_the_map_s_once(tmp_path) -> None:
    (tmp_path / "testville_changes.yaml").write_text(
        "- city: testville\n"
        "  streets: [A St, B St]\n"
        "  at: [37.5, -122.1]\n"
        "  changes:\n"
        "    - month: 2021-05\n"
        "      cutoff: confirmed\n"
        "      kind: protected_bike_lane\n"
        "      label: A long label for the report\n"
        "      map_label: Protected bike lane\n"
        "      source: https://example.org/a\n"
    )
    listed = ch.listed_changes(tmp_path, "Testville")
    assert [e[2] for e in listed] == ["2021-05"]
    both = ch.merged([CHANGE_TOO], listed)
    assert len(ch.merged(both, listed)) == len(both)
    (tmp_path / "testville_changes.yaml").write_text(
        "- city: testville\n  streets: [A, B]\n  at: [37.5, -122.1]\n  changes: 3\n"
    )
    (tmp_path / "changes.yaml").mkdir()  # a list that cannot be read at all
    assert ch.listed_changes(tmp_path, "Testville") == []  # logged, not raised (CC-02)


def test_the_map_s_snapped_copy_of_a_listed_change_shows_once_at_the_listed_place() -> None:
    from bike_safety_ca.report import events

    for lat, shown in ((37.5002, 1), (37.50032, 0)):  # about 22 m and 36 m from the corner
        listed = [[lat, -122.1, "2021-05", None, "New signal", "https://example.org/s"]]
        event = events.Event("A / B", lat, -122.1, "2021-05", None, "New signal", "signal", "x")
        snapped = events.attach((event,), [(37.5, -122.1)])
        assert snapped and snapped[0][:2] == [37.5, -122.1]
        both = ch.merged(snapped, listed)
        assert len(both) == 1 and both[0][0] == lat
        html = ch.section(_held([_row("Jun 2016")], both), CORNER, "m")
        assert html.count("</strong> New signal") == shown  # listed once, if near enough
    # A different change near by, and one only on the map, both stay.
    other = [[37.5002, -122.1, "2021-05", None, "Crosswalk", "https://example.org/c"]]
    only_map = [37.5, -122.1, "2019-01", None, "Paint", "https://example.org/p"]
    assert len(ch.merged([only_map, *other], listed)) == 3


def test_a_map_change_without_a_place_is_skipped_and_its_neighbour_kept() -> None:
    bad = [None, -122.1, "2021-05", None, "Broken", "https://example.org/b"]
    assert ch.merged([bad, CHANGE_TOO], []) == [CHANGE_TOO]


def test_a_change_on_both_lists_shows_once_and_map_changes_keep_their_corners(tmp_path) -> None:
    entry = (
        "- city: testville\n  streets: [A St, B St]\n  at: [37.5, -122.1]\n  changes:\n"
        "    - month: 2021-05\n      cutoff: confirmed\n      kind: signal\n"
        "      label: New signal\n      map_label: New signal\n"
        "      source: https://example.org/s\n"
    )
    (tmp_path / "changes.yaml").write_text(entry)
    (tmp_path / "testville_changes.yaml").write_text(entry)
    listed = ch.listed_changes(tmp_path, "Testville")
    assert len(listed) == 2 and len(ch.merged([], listed)) == 1  # CC-04
    # Two map signals at corners 36 m apart, none listed: both stay, either order (CC-05).
    a = [37.5, -122.1, "2021-05", None, "New signal", "https://example.org/a"]
    b = [37.50032, -122.1, "2021-05", None, "New signal", "https://example.org/b"]
    assert len(ch.merged([a, b], [])) == 2 and len(ch.merged([b, a], [])) == 2
    # One listed at the first corner: only its own copy goes, in either order.
    for order in ([a, b], [b, a]):
        assert ch.merged(order, [list(a)]) == sorted([a, b], key=lambda e: str(e[0]))


def test_a_tie_in_distance_goes_to_the_copy_with_the_listed_source() -> None:
    a = [37.49968, -122.1, "2021-05", None, "New signal", "https://example.org/A"]
    b = [37.50032, -122.1, "2021-05", None, "New signal", "https://example.org/B"]
    listed = [[37.5, -122.1, "2021-05", None, "New signal", "https://example.org/A"]]
    for order in ([a, b], [b, a]):
        kept = ch.merged(order, listed)
        assert b in kept and a not in kept


def test_a_full_tie_is_decided_by_the_changes_own_fields_not_their_order() -> None:
    # Two map copies of one listed change, the same distance off on either side and with
    # the same source: whichever order the map gives them, the same one is dropped.
    url = "https://example.org/A"
    a = [37.49968, -122.1, "2021-05", None, "New signal", url]
    b = [37.50032, -122.1, "2021-05", None, "New signal", url]
    listed = [[37.5, -122.1, "2021-05", None, "New signal", url]]
    first, second = ch.merged([a, b], listed), ch.merged([b, a], listed)
    assert first == second and len(first) == 2 and listed[0] in first
    # An end month that matches the listed one wins before the fields do.
    ended = [37.50032, -122.1, "2021-05", "2021-09", "New signal", url]
    with_end = [[37.5, -122.1, "2021-05", "2021-09", "New signal", url]]
    for order in ([a, ended], [ended, a]):
        kept = ch.merged(order, with_end)
        assert a in kept and ended not in kept


def test_counts_since_stop_where_the_records_are_complete() -> None:
    rows = [_row("Jun 2016"), _row("Jun 2022"), _row("Jun 2024")]
    plain = ch.section(_held(rows, [CHANGE_TOO]), CORNER, "m.html")
    cut = ch.section(_held(rows, [CHANGE_TOO]), CORNER, "m.html", through="2023-12")
    assert "Since (3.6 years): 2 bike crashes" in plain
    assert "Since (2.6 years): 1 bike crash," in cut
    assert "Counts since run to Dec 2023: police reports for the months after it" in cut
    assert "Counts since run to" not in plain
    # What the crashes share counts since only to the cut too (CC-06).
    assert "(1 before the change, 2 since)" in plain and "(1 before the change, 1 since)" in cut
    # The span of reports still coming in begins after the cut, so it is not said too.
    assert "still coming in since then" in plain and "still coming in since then" not in cut


def test_the_complete_month_comes_from_the_changed_corners_screen(tmp_path) -> None:  # noqa: ANN001
    from types import SimpleNamespace

    from bike_safety_ca.site import corner_pages

    city = SimpleNamespace(folder=tmp_path)
    assert corner_pages.complete_to(city) is None
    (tmp_path / "rough_change.json").write_text('{"records_through": "2026-03"}')
    assert corner_pages.complete_to(city) == "2026-03"
    (tmp_path / "rough_change.json").write_text('{"records_through": "March"}')
    assert corner_pages.complete_to(city) is None
    for bad in ("2023-00", "2023-13"):
        (tmp_path / "rough_change.json").write_text(f'{{"records_through": "{bad}"}}')
        assert corner_pages.complete_to(city) is None
    (tmp_path / "rough_change.json").write_text("[1]")
    assert corner_pages.complete_to(city) is None
