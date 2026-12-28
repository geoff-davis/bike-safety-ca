from __future__ import annotations

import itertools
import json
import re
import shutil
import subprocess
from dataclasses import replace
from pathlib import Path
from typing import Any

import geopandas as gpd
import merged_records
import pandas as pd
import pytest
import yaml
from shapely.geometry import LineString, Point, box

from bike_safety_ca import config as settings
from bike_safety_ca.checks import change_files
from bike_safety_ca.crashes import california
from bike_safety_ca.network import names
from bike_safety_ca.report import codes, diagram, movement, summary, walking
from bike_safety_ca.report import crashes as crash_table
from bike_safety_ca.report.crashes import cyclists, describe
from bike_safety_ca.report.places import CALIFORNIA
from crash_corners import ADULT, CAR, CHILD

CONFIG = settings.load(Path("config/los_altos.yaml"))
CRS = 26910
ORIGIN = (580_000.0, 4_137_000.0)  # somewhere in UTM zone 10N


def _at(x: float, y: float) -> tuple[float, float]:
    return (ORIGIN[0] + x, ORIGIN[1] + y)


STREETS = gpd.GeoDataFrame(
    {
        "highway": ["secondary", "residential", "footway"],
        "name": ["Main Street", "Oak Avenue", None],
    },
    geometry=[
        LineString([_at(-300, -30), _at(300, 30)]),  # runs a little north of east
        LineString([_at(0, -300), _at(0, 300)]),
        LineString([_at(-300, 280), _at(300, -280)]),  # a path cutting across
    ],
    crs=CRS,
)

# Made-up crashes: (id, year, group, date, hour, city, cause code, collision type, x, y)
_ROWS = [
    ("a", 2019, CHILD, "2019-03-05", 8, "Los Altos", "05", "D", 100, 10),
    ("b", 2021, ADULT, "2021-07-10", 18, "Elsewhere", "09", "B", 0, 150),
    ("c", 2021, CAR, "2021-01-12", None, "Los Altos", "03", "C", -100, -10),
]
CRASHES = gpd.GeoDataFrame(
    {
        "merged_id": [r[0] for r in _ROWS],
        "year": [r[1] for r in _ROWS],
        "group": [r[2] for r in _ROWS],
        "PRIMARY_RD": ["MAIN ST", "OAK AV", "MAIN ST"],
        "SECONDARY_RD": ["OAK AV", None, None],
    },
    geometry=[Point(_at(r[8], r[9])) for r in _ROWS],
    crs=CRS,
)
DETAIL = pd.DataFrame(
    {
        "merged_id": [r[0] for r in _ROWS],
        "CASE_ID": ["a", "b", "c"],
        "ccrs_collision_id": [None, None, None],
        "collision_date": [r[3] for r in _ROWS],
        "collision_hour": pd.array([r[4] for r in _ROWS], dtype="Int64"),
        "CITY": [r[5] for r in _ROWS],
        "PCF_VIOL_CATEGORY": [r[6] for r in _ROWS],
        "TYPE_OF_COLLISION": [r[7] for r in _ROWS],
    }
)
# (crash, number, party type, at fault, age, direction, movement, vehicle type)
_PARTIES = [
    ("a", 1, "4", "Y", "12", "W", "B", "L"),
    ("a", 2, "1", "N", "40", "E", "D", "A"),
    ("b", 1, "4", "N", "30", "N", "B", "L"),
    ("b", 2, "3", "N", "998", "-", "-", "A"),
    ("c", 1, "1", "Y", "50", "E", "B", "A"),
]
PARTIES = pd.DataFrame(
    _PARTIES,
    columns=[
        "CASE_ID",
        "PARTY_NUMBER",
        "PARTY_TYPE",
        "AT_FAULT",
        "PARTY_AGE",
        "DIR_OF_TRAVEL",
        "MOVE_PRE_ACC",
        "STWD_VEHICLE_TYPE",
    ],  # fmt: skip
).assign(ccrs_collision_id=None, source="tims")


@pytest.fixture(scope="module")
def crashes() -> gpd.GeoDataFrame:
    return describe(CRASHES, DETAIL, CONFIG)


def test_describe_adds_cause_commute_and_city(crashes: gpd.GeoDataFrame) -> None:
    by_id = crashes.set_index("merged_id")
    assert by_id.cause.tolist() == ["Wrong side of road", codes.CAUSES["09"], "Unsafe speed"]
    assert by_id.commute.tolist() == [True, False, False]  # a term-time weekday at 8 am
    assert by_id.in_city.tolist() == [True, False, True]


def test_summary_tables_are_totals(crashes: gpd.GeoDataFrame) -> None:
    found = summary.tables(crashes, PARTIES, CONFIG.child_max_age)
    years = found["crashes_by_year"]
    assert years.loc["All years"].to_dict() == {
        CHILD: 1,
        ADULT: 1,
        "Cyclist, age not recorded": 0,
        CAR: 1,
        "Other": 0,
    }
    assert found["cyclist_crashes_by_cause"]["All cyclists"].sum() == 2
    hours = found["cyclist_crashes_by_hour"]
    assert hours.loc["6-9 am", CHILD] == 1 and hours.loc["School-commute hours", CHILD] == 1
    ages = found["cyclists_by_age"]
    assert list(ages.loc["11-13"]) == [1, 1] and list(ages.loc["25-44"]) == [1, 0]


def test_arrows_turn_to_the_street_and_ignore_paths() -> None:
    near = movement.Bearings(STREETS).near(Point(_at(100, 10)))
    assert sorted(round(b, 1) for b in near) == [84.3, 264.3]  # Main Street only
    assert movement.snap(90.0, near) == (pytest.approx(84.3, abs=0.05), True)
    assert movement.snap(0.0, near) == (0.0, False)  # no street runs north here


def test_streets_are_as_wide_as_their_lanes() -> None:
    roads = gpd.GeoDataFrame(
        {
            "highway": ["primary", "residential", "service"],
            "name": ["Wide Road", "Quiet Lane", None],
            "lanes": ["6", None, "1"],
        },
        geometry=[LineString([_at(0, 0), _at(100, 0)])] * 3,
        crs=CRS,
    )
    assert movement.half_widths(roads).round(2).tolist() == [11.9, 5.8, 2.15]


def test_a_corner_knows_the_width_of_each_street() -> None:
    legs = movement.Bearings(STREETS).legs(Point(_at(0, 0)))
    assert [[round(b), h] for b, h in legs] == [[0, 5.8], [84, 8.6], [180, 5.8], [264, 8.6]]


def test_a_street_ending_at_a_corner_leaves_it_one_way() -> None:
    tee = gpd.GeoDataFrame(
        {"highway": ["residential", "residential"], "name": ["Cross Street", "Stem Way"]},
        geometry=[
            LineString([_at(-200, 0), _at(200, 0)]),
            LineString([_at(0, 0), _at(30, 200)]),  # leaves north-north-east only
        ],
        crs=CRS,
    )
    legs = movement.Bearings(tee).legs(Point(_at(0, 0)))
    assert [b for b, _ in legs] == [8.5, 90.0, 270.0]


def test_a_street_that_bends_past_a_corner_takes_the_way_it_goes() -> None:
    bent = gpd.GeoDataFrame(
        {"highway": ["residential", "residential"], "name": ["Cross Street", "Bent Way"]},
        geometry=[
            LineString([_at(-200, 0), _at(200, 0)]),
            LineString([_at(0, 0), _at(0, 5), _at(100, 105)]),  # north for 5 m, then north-east
        ],
        crs=CRS,
    )
    legs = movement.Bearings(bent).legs(Point(_at(0, 0)))
    assert 35 < legs[0][0] < 45 and [b for b, _ in legs[1:]] == [90.0, 270.0]


def test_a_street_mapped_in_short_pieces_still_leaves_the_corner() -> None:
    north = [LineString([_at(0, y), _at(0, y + 8)]) for y in range(0, 40, 8)]  # 8 m pieces to 40 m
    pieces = gpd.GeoDataFrame(
        {"highway": "residential", "name": ["Cross Street"] * 2 + ["Long Way"] * 6},
        geometry=[
            LineString([_at(-200, 0), _at(0, 0)]),
            LineString([_at(0, 0), _at(200, 0)]),
            *north,
            LineString([_at(0, 40), _at(0, 300)]),
        ],
        crs=CRS,
    )
    legs = movement.Bearings(pieces).legs(Point(_at(0, 0)))
    assert legs == [[0.0, 5.8], [90.0, 5.8], [270.0, 5.8]]


def test_unnamed_ways_and_closed_streets_have_their_legs() -> None:
    ways = gpd.GeoDataFrame(
        {"highway": ["residential"] * 3, "name": ["Cross Street", pd.NA, "Loop Court"]},
        geometry=[
            LineString([_at(-200, 0), _at(200, 0)]),
            LineString([_at(0, -200), _at(0, 0)]),  # unnamed, south only
            LineString(
                [_at(0, 0), _at(0, 100), _at(100, 100), _at(100, 0.5), _at(0, 0)]
            ),  # seam here
        ],
        crs=CRS,
    )
    legs = movement.Bearings(ways).legs(Point(_at(0, 0)))
    assert {round(b) for b, _ in legs} == {0, 90, 180, 270}  # north and east from the loop


def test_party_kinds() -> None:
    pairs = [("4", "-"), ("1", "C"), ("1", "-"), ("2", "-")]
    parties = pd.DataFrame(pairs, columns=["PARTY_TYPE", "STWD_VEHICLE_TYPE"])
    assert california._kinds(parties).tolist() == [
        codes.BICYCLE,
        codes.MOTORCYCLE,
        codes.CAR,
        codes.PEDESTRIAN,
    ]


def test_crash_rows_and_wrong_side_pattern(crashes: gpd.GeoDataFrame) -> None:
    rows = merged_records.crash_rows(crashes, PARTIES, STREETS, CONFIG.child_max_age)
    assert len(rows) == 2  # the motor-vehicle-only crash is not on the map
    first, second = rows
    assert first["child"] and first["la"] and first["com"] and first["wc"]
    # A crash outside the outline is marked only when ``report map`` says so.
    assert not any(row["eg"] for row in rows)
    marked = merged_records.crash_rows(
        crashes.assign(at_edge=True), PARTIES, STREETS, CONFIG.child_max_age
    )
    assert len(marked) == 2 and all(row["eg"] is True for row in marked)
    # Streets are named as the map names them, where it has one name for the street.
    assert first["st"] == "Main Street / Oak Avenue" and first["ym"] == "Mar 2019"
    assert first["cs"] == ["Main Street"] and not first["wu"]
    bike, car = first["p"]
    assert (bike["k"], bike["a"], bike["f"], bike["b"]) == ("bicycle", "18 or under", True, 264.3)
    assert first["ws"] == "car turning right met an oncoming cyclist"
    assert second["p"][1]["m"] == "O" and second["p"][1]["b"] is None  # parked car
    assert second["ws"] == "" and not second["wc"]
    # How the movements fit is stored for the page and the tables: the parked car has no direction.
    assert second["fit"] == "fits"
    assert first["p"][0]["wr"] and "wr" not in first["p"][1]  # the code moves the cyclist only
    assert first["fit"] == diagram.fit(first["p"], first.get("w") or [], True, False)


def test_the_timelines_take_the_city_s_change_lists(
    crashes: gpd.GeoDataFrame, tmp_path: Path
) -> None:
    """A city's street change lists reach its map with no setting in its config, each change
    once, and the page keeps the record the site's build checks them by."""

    def item(at: list[float], month: str, label: str, city: str = "los-altos") -> dict[str, Any]:
        change = {"month": month, "cutoff": "confirmed", "kind": "signal", "map_label": label}
        change |= {"label": f"{label}.", "source": "https://example.org/n"}
        return {"city": city, "streets": ["A", "B"], "at": at, "changes": [change]}

    here, there = [37.38, -122.11], [37.39, -122.12]  # there: a corner no list names
    lists = [tmp_path / "one.yaml", tmp_path / "two.yaml"]
    twice = item(here, "2021-05", "New signal")
    near = item([37.38032, -122.11], "2022-01", "Down the road")  # about 36 m away
    other = item(here, "2020-01", "Elsewhere", "port")
    lists[0].write_text(yaml.safe_dump([twice, near, other]))
    lists[1].write_text(
        yaml.safe_dump([twice, item(here, "2019-03", "Bike lane"), item(there, "2020-02", "Far")])
    )
    ranked = [{"lat": here[0], "lon": here[1], "n": "A / B", "c": 1}]
    for config in (CONFIG, replace(CONFIG, timeline_events=lists[1])):
        out = merged_records.build(
            crashes,
            PARTIES,
            STREETS,
            config,
            tmp_path / "map.html",
            ranked=ranked,
            change_lists=lists,
        )
        text = out.read_text()
        events = json.JSONDecoder().raw_decode(text, text.index("const EVENTS=") + 13)[0]
        assert [(e[:2], e[2], e[4]) for e in events] == [
            (here, "2019-03", "Bike lane"),
            (here, "2021-05", "New signal"),
        ]
        assert change_files.map_problem(text, "los-altos", lists) is None
        assert change_files.map_problem(text, "los-altos", lists[:1]) is not None


def test_page_is_filled_and_carries_the_credits(crashes: gpd.GeoDataFrame, tmp_path: Path) -> None:
    out = merged_records.build(crashes, PARTIES, STREETS, CONFIG, tmp_path / "map.html")
    html = out.read_text()
    # The site's build reads the page's count of the city's bike crashes, to compare
    # it with the city's summary; this keeps that reading in step with the page.
    from bike_safety_ca.site import build as site

    rows = merged_records.crash_rows(crashes, PARTIES, STREETS, CONFIG.child_max_age)
    inside = sum(1 for row in rows if row["la"])
    assert 0 < inside < len(rows) and site.map_count(html) == inside
    assert "/*" not in html.replace("/*!", "")
    assert '<div class="warn">' not in html  # real records get no banner
    assert CALIFORNIA.credit in html
    assert '<option value="la">Los Altos</option>' in html and "Main Street" in html


def _inline(html: str, name: str) -> object:
    """One of the page's inline data values, ``const NAME=...`` or ``,NAME=...``."""
    start = html.index(f"{name}=", html.index("const DATA=") if name == "DATA" else 0)
    return json.JSONDecoder().raw_decode(html, start + len(name) + 1)[0]


def _decode(lines: list[list[int]]) -> list[list[tuple[float, float]]]:
    """Street lines as the page's ``streetLines`` reads them."""
    y = x = 0
    out = []
    for numbers in lines:
        points = []
        for dy, dx in zip(numbers[0::2], numbers[1::2], strict=True):
            y, x = y + dy, x + dx
            points.append((y / movement.STEP, x / movement.STEP))
        out.append(points)
    return out


# Two made-up street lines; in the first, the third point rounds onto the second.
TWO_LINES = [
    (
        [37.386762, 37.386591, 37.386588, 37.38648],
        [-122.047031, -122.046842, -122.046838, -122.04666],
    ),
    ([37.38650, 37.38700], [-122.04670, -122.04600]),
]


def test_street_lines_are_steps_to_the_metre_carried_from_line_to_line() -> None:
    encoded = movement.encode_lines(TWO_LINES)
    # The second line starts from where the first ended: (2, -4) from it.
    assert encoded == [[3738676, -12204703, -17, 19, -11, 18], [2, -4, 50, 70]]
    assert _decode(encoded) == [
        [(37.38676, -122.04703), (37.38659, -122.04684), (37.38648, -122.04666)],
        [(37.3865, -122.0467), (37.387, -122.046)],
    ]
    # Steps sum back without drift, however long the line.
    long_lat = [37.0 + i * 0.0000137 for i in range(2000)]
    long_lon = [-122.0 - i * 0.0000071 for i in range(2000)]
    last = _decode(movement.encode_lines([(long_lat, long_lon)] * 2))[1][-1]
    assert last == (round(long_lat[-1], 5), round(long_lon[-1], 5))


@pytest.mark.skipif(shutil.which("node") is None, reason="needs Node.js to run the page's code")
def test_the_page_reads_street_lines_back_as_python_does() -> None:
    template = (Path(movement.__file__).parent / "movement_map.html").read_text()
    reader = re.search(r"const streetLines=.*?;\n", template)
    assert reader is not None
    encoded = movement.encode_lines(TWO_LINES)
    script = f"{reader.group(0)}console.log(JSON.stringify(streetLines({json.dumps(encoded)})));"
    shown = subprocess.run(["node", "-e", script], capture_output=True, text=True, check=True)
    assert [[tuple(p) for p in line] for line in json.loads(shown.stdout)] == _decode(encoded)


@pytest.mark.skipif(shutil.which("node") is None, reason="needs Node.js to run the page's code")
def test_a_corner_s_changes_say_where_they_are_known_from() -> None:
    """The list under a timeline names public records where a change has a linked source, as
    the corner's page does (``site.corner_history``); a change with none has no link."""
    page = (Path(movement.__file__).parent / "movement_map.html").read_text()
    template = movement.for_place(page, CALIFORNIA)
    start = re.search(r"function timeline\(.*?if\(!T\)[^\n]*\n", template, re.S)
    assert start is not None
    sourced = [37.0, -122.0, "2021-05", None, "Bike lane", "https://example.org/n"]
    unsourced = [*sourced[:5], ""]

    def said(events: list[list[object]]) -> str:
        call = f"console.log(timeline([],null,null,null,{json.dumps(events)}))"
        script = f"const esc=s=>s;{start.group(0)}}}{call}"
        return subprocess.run(
            ["node", "-e", script], capture_output=True, text=True, check=True
        ).stdout

    both, none = said([sourced, unsourced]), said([unsourced])
    assert "Changes here, from public records and local knowledge (the map" in both
    assert both.count(">source</a>)") == 1
    assert "Changes here, from local knowledge (the map" in none and "source</a>" not in none


def test_streets_meeting_end_to_end_are_drawn_as_one_line() -> None:
    ways = gpd.GeoDataFrame(
        {"highway": ["residential"] * 3, "name": ["Elm Street"] * 3},
        geometry=[
            LineString([_at(0, 0), _at(100, 0)]),
            LineString([_at(100, 0), _at(200, 0)]),  # carries on from the first
            LineString([_at(0, 50), _at(100, 50)]),  # apart from both
        ],
        crs=CRS,
    )
    lines, _ = movement.basemap(ways, tuple(float(v) for v in ways.total_bounds))  # type: ignore[arg-type]
    assert len(lines["L"]) == 2 and not any(lines[key] for key in "MTSP")


def test_the_records_last_month_counts_the_crashes_beyond_the_view(
    crashes: gpd.GeoDataFrame, tmp_path: Path
) -> None:
    # The map said "records to October" where the city's page, reading the area's
    # download, said November: the map now reads its month before keeping to the view.
    view = box(*_at(-200, -60), *_at(200, 60))  # holds crash a, not crash b at (0, 150)
    inside = crashes.geometry.within(view)
    dated = crashes.assign(
        collision_date=pd.to_datetime(
            pd.Series("2026-10-04", index=crashes.index).where(inside, "2026-11-20")
        )
    )
    kept = merged_records.build(dated, PARTIES, STREETS, CONFIG, tmp_path / "b.html", view=view)
    assert "records to November 2026" in kept.read_text()
    assert "records to October 2026" not in kept.read_text()
    # MR-01: a crash outside the area, kept only for its corner inside (at_edge), is not
    # in the area's summary, so its later month is not the records' end either.
    edged = dated.assign(at_edge=~inside)
    page = merged_records.build(edged, PARTIES, STREETS, CONFIG, tmp_path / "c.html", view=view)
    assert "records to October 2026" in page.read_text()


def test_the_map_gives_the_city_s_own_count_of_what_it_shows(
    crashes: gpd.GeoDataFrame, tmp_path: Path
) -> None:
    # The city's page reads its fatal and serious crashes from the map, and its total from the
    # summary: crashes recorded in the city and placed inside the outline, where the map
    # shows them. Los Altos's total had one placed miles beyond its map.
    def count(which: gpd.GeoDataFrame, **kw: Any) -> object:
        page = merged_records.build(which, PARTIES, STREETS, CONFIG, tmp_path / "m.html", **kw)
        return _inline(page.read_text(), "TOWN")

    view = box(*_at(-200, -60), *_at(200, 60))  # holds crash a, not crash b at (0, 150)
    ours = crashes.assign(in_city=True)
    whole = count(ours)
    assert isinstance(whole, dict) and sum(whole.values()) == 2
    near = count(ours, view=view)
    # The summary, where the page's total is from, takes the same crashes.
    town = movement.city_crashes(merged_records.tables(ours, PARTIES)[0], view)
    assert near == movement.in_town(cyclists(town))
    assert isinstance(near, dict) and sum(near.values()) == 1
    # One kept only for its corner inside the outline is in no summary.
    edged = ours.assign(at_edge=~ours.geometry.within(view))
    one = count(edged)
    assert isinstance(one, dict) and sum(one.values()) == 1
    # Nor is one recorded in another city.
    assert count(ours.assign(in_city=False)) == {}


def test_a_view_keeps_the_map_to_the_streets_and_crashes_inside_it(
    crashes: gpd.GeoDataFrame, tmp_path: Path
) -> None:
    view = box(*_at(-200, -60), *_at(200, 60))  # holds crash a, not crash b at (0, 150)
    whole = merged_records.build(crashes, PARTIES, STREETS, CONFIG, tmp_path / "a.html").read_text()
    kept = merged_records.build(
        crashes, PARTIES, STREETS, CONFIG, tmp_path / "b.html", view=view, view_label="near town"
    ).read_text()
    assert len(_inline(whole, "DATA")) == 2 and len(_inline(kept, "DATA")) == 1  # type: ignore[arg-type]
    assert '<option value="all">near town</option>' in kept
    assert '<option value="all">whole area</option>' in whole
    west, south, east, north = gpd.GeoSeries([view], crs=CRS).to_crs(4326).total_bounds
    lines = _inline(kept, "STREETS")
    points = [p for key in "MTLSP" for line in _decode(lines[key]) for p in line]  # type: ignore[index]
    assert points and all(
        south - 1e-4 <= lat <= north + 1e-4 and west - 1e-4 <= lon <= east + 1e-4
        for lat, lon in points
    )
    # Every street that crosses the view is still drawn, cut at its edge.
    assert {key for key in "MTLSP" if lines[key]} == {  # type: ignore[index]
        key
        for key in "MTLSP"
        if _inline(whole, "STREETS")[key]  # type: ignore[index]
    }


def test_the_summer_break_comes_from_the_config() -> None:
    from dataclasses import replace

    from bike_safety_ca.report.crashes import school_commute

    whole_year = replace(CONFIG, summer_break=((1, 1), (12, 31)))
    assert describe(CRASHES, DETAIL, CONFIG).commute.any()
    assert not describe(CRASHES, DETAIL, whole_year).commute.any()

    days = pd.Series(pd.to_datetime(["2024-06-07", "2024-06-10", "2024-08-14", "2024-08-15"]))
    hour = pd.Series([8.0] * 4)  # a Friday, Monday, Wednesday and Thursday at 8 am
    assert school_commute(days, hour).tolist() == [True, False, False, True]
    late = ((6, 20), (8, 31))
    assert school_commute(days, hour, late).tolist() == [True, True, False, False]


def test_an_arrow_with_no_street_that_way_is_marked() -> None:
    party = pd.Series(
        {
            "PARTY_TYPE": "1",
            "STWD_VEHICLE_TYPE": "A",
            "DIR_OF_TRAVEL": "N",
            "MOVE_PRE_ACC": "B",
            "PARTY_AGE": 40,
            "AT_FAULT": "N",
        }
    )
    assert merged_records.party_entry(party, [2.0, 182.0], 18)["s"] is True
    assert merged_records.party_entry(party, [90.0, 270.0], 18)["s"] is False


def test_text_from_a_record_cannot_close_the_maps_script_block(
    crashes: gpd.GeoDataFrame, tmp_path: Path
) -> None:
    nasty = "</script><script>example()</script><!--"
    streets = STREETS.assign(name=[nasty] * len(STREETS))
    crashes = crashes.assign(PRIMARY_RD=nasty)
    html = merged_records.build(
        crashes, PARTIES, streets, CONFIG, tmp_path / "map.html"
    ).read_text()
    assert (
        "example()" in html
        and "<script>example()" not in html
        and "<!--" not in html.split("const DATA=")[1].split("\n")[0]
    )


def test_a_template_mark_in_a_record_is_left_as_text(
    crashes: gpd.GeoDataFrame, tmp_path: Path
) -> None:
    mark = "Elm /*DARK*/ /*CITY*/ Street"
    streets = STREETS.assign(name=[mark] * len(STREETS))
    html = merged_records.build(
        crashes, PARTIES, streets, CONFIG, tmp_path / "map.html"
    ).read_text()
    assert mark in html and 'const DARK=["C","D","E"];' in html


def test_the_page_knows_which_patterns_have_no_other_party(
    crashes: gpd.GeoDataFrame, tmp_path: Path
) -> None:
    html = merged_records.build(
        crashes, PARTIES, STREETS, CONFIG, tmp_path / "map.html"
    ).read_text()
    assert f'const SOLO="{movement.NO_OTHER}";' in html
    assert movement.pattern([_entry(codes.BICYCLE, "N", "B")]).endswith(movement.NO_OTHER)


def test_an_offline_map_carries_its_own_map_library(
    crashes: gpd.GeoDataFrame, tmp_path: Path
) -> None:
    online = merged_records.build(
        crashes, PARTIES, STREETS, CONFIG, tmp_path / "a.html"
    ).read_text()
    offline = merged_records.build(
        crashes, PARTIES, STREETS, CONFIG, tmp_path / "b.html", offline=True
    ).read_text()
    assert movement.LEAFLET_JS in online and movement.LEAFLET_CSS in online
    assert "https://cdnjs" not in offline and "https://unpkg" not in offline
    assert "Leaflet 1.9.4" in offline and ".leaflet-container" in offline
    # The rest of the page is the same.
    assert offline.split("const DATA=")[1] == online.split("const DATA=")[1]


def test_a_city_with_no_cyclist_crashes_still_gets_a_map(
    crashes: gpd.GeoDataFrame, tmp_path: Path
) -> None:
    cars = crashes[crashes.group.eq(CAR)]
    html = merged_records.build(cars, PARTIES, STREETS, CONFIG, tmp_path / "map.html").read_text()
    assert "const DATA=[];" in html and "Main Street" in html


def _entry(kind: str, direction: str, move: str) -> dict[str, object]:
    return {"k": kind, "d": direction, "m": move}


def test_the_pattern_names_the_cyclist_and_how_the_other_party_came() -> None:
    bike, car = codes.BICYCLE, codes.CAR
    hook = [_entry(bike, "N", "B"), _entry(car, "N", "D")]
    assert movement.pattern(hook) == (
        "cyclist going straight; car or truck right turn, same direction"
    )
    cross = [_entry(bike, "N", "B"), _entry(car, "E", "B")]
    assert movement.pattern(cross).endswith("from the cyclist's left")
    assert movement.pattern([_entry(bike, "N", "B"), _entry(car, "W", "B")]).endswith(
        "from the cyclist's right"
    )
    assert movement.pattern([_entry(bike, "S", "B"), _entry(car, "N", "E")]).endswith(
        "left turn, opposite direction"
    )
    unknown = [_entry(bike, "", "B"), _entry(car, "E", "B")]
    assert movement.pattern(unknown) == (
        "cyclist, direction not stated, going straight; car or truck going straight,"
        " direction not stated"
    )
    assert movement.pattern([_entry(bike, "E", "B")]).endswith("; no other party")
    assert movement.pattern([_entry(car, "E", "B")]) == ""  # no cyclist
    two = [_entry(bike, "E", "B"), _entry(car, "E", "B"), _entry(car, "W", "E")]
    assert movement.pattern(two).endswith("; 2 other parties")


def _network() -> gpd.GeoDataFrame:
    """Main Street (east-west) and Oak Avenue (north-south) crossing at the origin."""
    coords = {
        "Main Street": [_at(-300, 0), _at(0, 0), _at(300, 0)],
        "Oak Avenue": [_at(0, -300), _at(0, 0), _at(0, 300)],
    }
    node_of: dict[tuple[float, float], int] = {}
    records = []
    for osm_id, (name, line) in enumerate(coords.items(), 1):
        ids = [node_of.setdefault(xy, len(node_of) + 1) for xy in line]
        records.append(
            {
                "osm_id": osm_id,
                "highway": "secondary" if name == "Main Street" else "residential",
                "name": name,
                "lanes": None,
                "node_ids": json.dumps(ids),
                "geometry": LineString(line),
            }
        )
    return gpd.GeoDataFrame(records, crs=CRS)


def _placed_crashes() -> gpd.GeoDataFrame:
    """A bike crash at the corner and one mid-block, with severity and light."""
    rows = gpd.GeoDataFrame(
        {
            "merged_id": ["a", "b"],
            "year": [2022, 2023],
            "group": [ADULT, CHILD],
            "PRIMARY_RD": ["MAIN ST", "MAIN ST"],
            "SECONDARY_RD": ["OAK AV", None],
            "INTERSECTION": ["Y", "N"],
            "DISTANCE": ["0", "500"],
            "COLLISION_SEVERITY": ["2", "4"],
        },
        geometry=[Point(_at(6, 4)), Point(_at(180, 2))],
        crs=CRS,
    )
    detail = DETAIL.iloc[:2].assign(merged_id=["a", "b"], LIGHTING=["C", "A"])
    return describe(rows, detail, CONFIG)


def test_crashes_are_placed_at_their_intersection_and_mid_block_ones_are_not(
    tmp_path: Path,
) -> None:
    ways, crashes = _network(), _placed_crashes()
    area = box(*_at(-1000, -1000), *_at(1000, 1000))
    at, sites = merged_records.place(crashes, ways, area)
    assert list(at.index) == ["a"] and len(sites) == 1
    assert sites[0]["n"] == "Main Street / Oak Avenue" and sites[0]["i"] == at["a"]
    rows = merged_records.crash_rows(crashes, PARTIES, ways, CONFIG.child_max_age, at)
    corner, mid = rows
    assert corner["si"] == at["a"] and mid["si"] is None
    assert (corner["sv"], corner["lt"], mid["sv"], mid["lt"]) == ("2", "C", "4", "A")
    assert (
        corner["pk"].startswith("cyclist going straight; car or truck right turn")
        and corner["pd"] == "westbound"
    )
    assert {round(b) for b, _ in sites[0]["w"]} == {0, 90, 180, 270}
    assert "w" not in corner and mid["w"]  # a corner's streets are on its site entry
    # Parties at a corner turn to the corner's streets, not to those near the reported point.
    skewed = {at["a"]: [[10.0, 5.8], [100.0, 8.6], [190.0, 5.8], [280.0, 8.6]]}
    turned = merged_records.crash_rows(crashes, PARTIES, ways, CONFIG.child_max_age, at, skewed)
    assert {p["b"] for p in turned[0]["p"] if p["b"] is not None} <= {10.0, 100.0, 190.0, 280.0}
    assert [p["b"] for p in turned[1]["p"]] == [p["b"] for p in mid["p"]]
    # A fit is stored only where the diagram's streets are known: not for a corner given without them.
    assert "fit" not in corner and "fit" in mid and "fit" in turned[0]
    html = merged_records.build(crashes, PARTIES, ways, CONFIG, tmp_path / "map.html", area=area)
    page = html.read_text()
    assert '"n":"Main Street / Oak Avenue"' in page.split("const SITES=")[1].split(";")[0]
    assert 'id="print"' in page and "Transportation Injury Mapping System (TIMS)" in page


def test_rows_without_severity_or_light_leave_them_blank(crashes: gpd.GeoDataFrame) -> None:
    rows = merged_records.crash_rows(crashes, PARTIES, STREETS, CONFIG.child_max_age)
    assert all(r["sv"] == "" and r["lt"] == "" and r["si"] is None for r in rows)


def test_the_pattern_is_relative_and_the_approach_is_kept_apart() -> None:
    bike, car = codes.BICYCLE, codes.CAR
    north = [_entry(bike, "N", "B"), _entry(car, "N", "D")]
    south = [_entry(bike, "S", "B"), _entry(car, "S", "D")]
    assert movement.pattern(north) == movement.pattern(south)
    assert movement.approach(north) == "northbound"
    assert movement.approach(south) == "southbound"
    assert movement.approach([_entry(bike, "", "B")]) == ""


def test_corridor_groups_the_ways_a_street_is_written() -> None:
    assert names.corridor("FOOTHILL EXPY") == names.corridor("Foothill Expressway")
    assert names.corridor("N SAN ANTONIO RD") == "San Antonio"
    assert names.corridor("RT 82") == names.corridor("El Camino Real") == "El Camino Real"
    assert names.corridor("Distel Drive") != names.corridor("Distel Circle")
    assert names.corridor("NORTH") == "North"
    assert names.corridor("nan") == names.corridor("") == ""
    assert names.corridor("W El Camino Real") == "El Camino Real"
    assert names.corridor("EL CAMINO DEL MAR") == "El Camino Del Mar"
    assert names.corridor("ST FRANCIS DR") == names.corridor("Saint Francis Drive")
    assert names.corridor("ST FRANCIS DR") != names.corridor("FRANCIS DR")
    assert names.corridor("STEVENS CREEK BL") == "Stevens Creek"
    assert names.corridor("1ST ST") == "1st"
    assert names.corridor("W 22ND AVE") == "22nd"
    assert names.corridor("Distel Cir") == names.corridor("DISTEL CIRCLE")
    # A street named by a compass word alone keeps it, with its type written out.
    assert names.corridor("South Street") == names.corridor("SOUTH ST") == "South Street"
    assert names.corridor("N Street") == names.corridor("N ST") == "N Street"
    assert names.corridor("North Avenue") == "North Avenue"
    assert names.corridor("WEST LN") == names.corridor("West Lane") == "West Lane"
    assert names.corridor("N Main St") == names.corridor("Main Street") == "Main"


def _party(kind: str, move: str, bearing: float | None) -> dict:
    return {"k": kind, "m": move, "b": bearing}


@pytest.mark.parametrize(
    ("parties", "coded", "expected"),
    [
        ([("bicycle", "B", 0), ("car or truck", "D", 0)], False, "fits"),  # right hook
        ([("bicycle", "B", 180), ("car or truck", "D", 270)], False, "against"),
        ([("bicycle", "B", 180), ("car or truck", "D", 270)], True, "fits"),
        ([("bicycle", "B", 90), ("car or truck", "A", 180)], False, "nomeet"),
        ([("bicycle", "B", 0), ("car or truck", "L", 0)], False, "fits"),  # pulls out from the kerb
        ([("bicycle", "B", 90)], False, "fits"),
        ([("bicycle", "B", None), ("car or truck", "B", 0)], False, None),
    ],
)
def test_how_movements_fit(parties: list, coded: bool, expected: str | None) -> None:
    made = [_party(*p) for p in parties]
    if coded:  # the cyclist is coded as riding on the wrong side
        made[0]["wr"] = True
    assert diagram.fit(made, [], False, not coded) == expected


def _fault(cyclist: str, driver: str, move: str = "B") -> pd.DataFrame:
    """The made-up parties with crash "a" (cause: wrong side of road) refaulted."""
    parties = PARTIES.copy()
    first = parties.CASE_ID.eq("a")
    parties.loc[first & parties.PARTY_NUMBER.eq(1), ["AT_FAULT", "MOVE_PRE_ACC"]] = [cyclist, move]
    parties.loc[first & parties.PARTY_NUMBER.eq(2), "AT_FAULT"] = driver
    return parties


@pytest.mark.parametrize(
    ("cyclist", "driver", "move", "riding", "unclear"),
    [
        ("Y", "N", "B", True, False),  # the cyclist is the party at fault for the wrong side
        ("N", "Y", "B", False, True),  # the driver is: not the cyclist's wrong-side riding
        ("N", "N", "B", False, True),  # nobody is marked at fault
        ("N", "Y", "Q", True, False),  # the cyclist's own movement is "traveling wrong way"
    ],
)
def test_a_wrong_side_cause_counts_against_the_cyclist_only_when_at_fault(
    crashes: gpd.GeoDataFrame, cyclist: str, driver: str, move: str, riding: bool, unclear: bool
) -> None:
    parties = _fault(cyclist, driver, move)
    first = merged_records.crash_rows(crashes, parties, STREETS, CONFIG.child_max_age)[0]
    assert first["cause"] == "Wrong side of road"
    assert (first["wc"], first["wu"]) == (riding, unclear)
    # The code puts a cyclist against traffic only when it is that cyclist's; cited with the
    # party unclear, nothing does: not the movements' suggestion, nor making the paths meet.
    assert bool(first["p"][0].get("wr")) == (riding and move != "Q")
    if unclear:
        assert first["ws"] == "" and first["fit"] in ("fits", "nomeet")
        assert not diagram.against(first["p"][0], bool(first["ws"]))
    assert movement.wrong_side(first) == ("coded" if riding else "unclear")


def test_wrong_side_needs_the_cause_or_the_cyclists_own_movement() -> None:
    bike = {"k": codes.BICYCLE, "m": "B", "f": True}
    car = {"k": codes.CAR, "m": "Q", "f": True}
    assert movement.wrong_side_coded(False, [bike, car]) == (False, False)
    assert movement.wrong_side_coded(True, []) == (False, True)


def test_a_mid_block_crash_counts_for_its_own_street_only() -> None:
    ways = _network()
    crashes = _placed_crashes().assign(SECONDARY_RD="OAK AV")  # the nearest cross street
    area = box(*_at(-1000, -1000), *_at(1000, 1000))
    at, _ = merged_records.place(crashes, ways, area)
    corner, mid = merged_records.crash_rows(crashes, PARTIES, ways, CONFIG.child_max_age, at)
    assert corner["si"] is not None and corner["cs"] == ["Main Street", "Oak Avenue"]
    assert mid["si"] is None and mid["cs"] == ["Main Street"]
    assert mid["st"] == "Main Street / Oak Avenue"  # the pop-up still names the cross street


def test_tables_name_a_street_as_the_map_does() -> None:
    # (mapped name, metres)
    mapped = [
        ("Foothill Boulevard", 500),
        ("East Foothill Boulevard", 500),  # the same street: a compass word aside
        ("Distel Drive", 500),
        ("Distel Avenue", 400),  # two streets of one name: the short name stays
        ("Mountain Avenue", 2000),
        ("Mountain Drive", 100),  # nearly all of the corridor is the avenue
        (None, 500),
    ]
    ways = gpd.GeoDataFrame(
        {"highway": "residential", "name": [name for name, _ in mapped]},
        geometry=[LineString([_at(0, i), _at(m, i)]) for i, (_, m) in enumerate(mapped)],
        crs=CRS,
    )
    assert movement.street_names(ways) == {
        "Foothill": "Foothill Boulevard",
        "Mountain": "Mountain Avenue",
    }
    assert movement.street_names(ways.drop(columns="name")) == {}


@pytest.mark.parametrize(("age", "band"), [(0, "18 or under"), (100, "adult"), (105, "")])
def test_the_pop_ups_age_band_uses_the_ages_the_crash_group_does(age: int, band: str) -> None:
    party = pd.Series(
        {
            "PARTY_TYPE": "4",
            "STWD_VEHICLE_TYPE": "L",
            "DIR_OF_TRAVEL": "N",
            "MOVE_PRE_ACC": "B",
            "PARTY_AGE": age,
            "AT_FAULT": "N",
        }
    )
    assert merged_records.party_entry(party, [], 18)["a"] == band
    # The crash group (and so the age filter) draws the line at the same ages.
    from bike_safety_ca.crashes.groups import MAX_AGE

    assert (band != "") == (0 <= age <= MAX_AGE)


RELATIONS = (0, 90, 180, 270)  # the other party's heading less the cyclist's
CROSS = [(0, 8.6), (90, 5.8), (180, 8.6), (270, 5.8)]  # a wide street crossing a narrow one


def test_a_pattern_sorts_the_same_from_every_compass_direction() -> None:
    # Every pair of movements, the other party coming each way, on bearings that used to
    # sit on a knife edge; with and without mapped streets turned to the same bearing.
    odd = []
    for bike_move, other_move, turn in itertools.product(codes.MOVES, codes.MOVES, RELATIONS):
        for streets in (False, True):
            found = set()
            for bearing in (0, 90, 180, 270, 45, 200, 90.1):
                legs = [[(bearing + a) % 360, h] for a, h in CROSS] if streets else []
                parties = [
                    _party("bicycle", bike_move, bearing),
                    _party("car or truck", other_move, (bearing + turn) % 360),
                ]
                found.add(diagram.fit(parties, legs, False, False))
            if len(found) > 1:
                odd.append((bike_move, other_move, turn, streets, sorted(map(str, found))))
    assert odd == []


def test_each_crash_has_a_short_key_that_holds_across_builds(crashes: gpd.GeoDataFrame) -> None:
    # The address names an open crash by this key (crash=): made from the crash's merged
    # id, so a link still opens the same crash when the page is built from newer records.
    rows = merged_records.crash_rows(crashes, PARTIES, STREETS, CONFIG.child_max_age)
    keys = [r["k"] for r in rows]
    assert all(re.fullmatch(r"[0-9a-f]{12}", k) for k in keys) and len(set(keys)) == len(keys)
    again = merged_records.crash_rows(crashes.iloc[::-1], PARTIES, STREETS, CONFIG.child_max_age)
    assert {r["k"] for r in again} == set(keys)
    assert movement.crash_key("made-up-1") == movement.crash_key("made-up-1")
    # Two crashes with one key: neither keeps it, so no address opens the wrong one.
    same = movement._unique_keys([{"k": "ab"}, {"k": "ab"}, {"k": "cd"}])
    assert [r["k"] for r in same] == ["", "", "cd"]


def test_the_area_label_names_the_city_line_only_for_the_city_s_own_outline() -> None:
    # "with corners on the city line" is true only where the outline is the city limit;
    # a custom area that takes in a neighbour keeps the plain "whole area".
    from bike_safety_ca.report.__main__ import _same_shape

    city = box(0, 0, 1000, 1000)
    assert _same_shape(city, box(0, 0, 1000, 1000.0000001))
    assert not _same_shape(city, box(0, 0, 2000, 1000))


def test_an_area_given_with_area_is_not_named_for_the_configured_margin() -> None:
    # CLN-04: "<city> and 150 m around it" names only an outline that is the city and that
    # margin; another area, from --area or the config's area_file, keeps "whole area".
    # A map margin names its own view.
    from bike_safety_ca.report.__main__ import _city_and_margin, area_label

    def label(
        on_line: bool = False,
        area_margin_m: float | None = 150.0,
        map_margin_m: float | None = None,
        from_margin: bool = True,
    ) -> str:
        return area_label(
            "Alder",
            on_line=on_line,
            area_margin_m=area_margin_m,
            map_margin_m=map_margin_m,
            from_margin=from_margin,
        )

    assert label() == "Alder and about 490 feet (150 m) around it"
    assert label(from_margin=False) == "whole area"
    assert label(on_line=True) == "Alder, with intersections on the city boundary"
    assert label(area_margin_m=None) == "whole area"
    assert label(from_margin=False, map_margin_m=150.0) == (
        "Alder and about 490 feet (150 m) around it"
    )
    # MWP-02: a margin of 0 is valid and adds nothing around the city, so the label does
    # not say "about 10 feet (0 m) around it"; 1 m is 3 feet, not rounded up to 10.
    # MWP-03: nor is it just "Alder", the first choice's name, since this choice also
    # takes crashes inside the city filed by another agency; and with the city as the
    # outline it adds no intersections on the boundary. Both outlines read the same.
    within = "All crashes within the Alder city limits"
    assert label(from_margin=False, map_margin_m=0) == within
    assert label(on_line=True, map_margin_m=0) == within
    assert label(area_margin_m=0) == within
    assert label(map_margin_m=1) == "Alder and about 3 feet (1 m) around it"
    assert label(area_margin_m=1.0) == "Alder and about 3 feet (1 m) around it"
    alder = box(0, 0, 1000, 1000)
    # The margin clipped on one side (a neighbour not listed) is still the margin outline.
    clipped = alder.buffer(150).intersection(box(-500, -500, 1000, 1500)).union(alder)
    assert _city_and_margin(alder, alder.buffer(150), 150)
    assert _city_and_margin(alder, clipped, 150)
    birch = box(2000, 0, 3000, 1000)
    assert not _city_and_margin(alder, birch, 150)
    assert not _city_and_margin(alder, alder.union(birch), 150)
    # A supplied outline is never taken for the margin, even one that lies within it.
    from bike_safety_ca.report.__main__ import _from_margin

    near = alder.buffer(50)
    config = replace(CONFIG, area_margin_m=150.0, area_file=None)
    assert _from_margin(config, None, alder, clipped)
    assert not _from_margin(config, Path("near.geojson"), alder, near)
    assert not _from_margin(replace(config, area_file=Path("near.geojson")), None, alder, near)
    assert not _from_margin(replace(config, area_margin_m=None), None, alder, clipped)
    assert not _from_margin(config, None, None, clipped)


def test_every_kind_of_crash_is_shown_in_plain_words_of_its_own() -> None:
    ways = [*movement.RELATION.values(), "direction not stated"]
    kinds = {
        f"{who} {move}; {party} {other}, {way}"
        for who in ("cyclist", "cyclist, direction not stated,")
        for move in codes.MOVES.values()
        for party in movement.PARTY_WORDS
        for other in codes.MOVES.values()
        for way in ways
        if who == "cyclist" or way == "direction not stated"
    }
    kinds |= {f"cyclist {move}{movement.NO_OTHER}" for move in codes.MOVES.values()}
    said = {kind: movement.plain(kind) for kind in kinds}
    assert not [kind for kind, words in said.items() if words == kind]
    assert len(set(said.values())) == len(kinds)  # no two kinds read alike
    assert said["cyclist going straight; car or truck right turn, same direction"] == (
        "the cyclist was going straight and a car or truck was turning right in the same direction"
    )
    assert movement.plain("car or truck going straight, crossing") == (
        "a car or truck was going straight across the cyclist's path"
    )
    assert movement.plain("words of another kind") == "words of another kind"


def test_the_record_s_not_in_the_road_is_read_for_each_crash() -> None:
    # SWITRS PED_ACTION, one letter a crash: F is the pedestrian "not in the road", as the
    # walking map's own words for it say.
    assert walking.ACTION[crash_table.NOT_IN_ROAD] == "not in the road"
    actions = pd.DataFrame({"PED_ACTION": ["F", " F ", "E", "B", "-", None, float("nan")]})
    found = crash_table.off_road(actions)
    assert found is not None and found.dtype == bool
    assert found.tolist() == [True, True, False, False, False, False, False]
    # A table built before the column was kept says nothing of any pedestrian's place.
    assert crash_table.off_road(pd.DataFrame({"CASE_ID": ["a"]})) is None


@pytest.mark.parametrize(
    ("party_type", "vehicle", "kind", "marked"),
    [
        ("2", "N", "pedestrian", True),
        ("4", "L", "bicycle", False),
        ("1", "A", "car or truck", False),
    ],
)
def test_only_a_pedestrian_is_marked_off_the_road(
    party_type: str, vehicle: str, kind: str, marked: bool
) -> None:
    # The record's word is the crash's, so every party of the crash is offered it: only a
    # pedestrian's entry takes it, and no entry has the key otherwise.
    party = pd.Series(
        {
            "PARTY_TYPE": party_type,
            "STWD_VEHICLE_TYPE": vehicle,
            "DIR_OF_TRAVEL": "N",
            "MOVE_PRE_ACC": "B",
            "PARTY_AGE": 30,
            "AT_FAULT": "N",
        }
    )
    plain = merged_records.party_entry(party, [], 18)
    offered = merged_records.party_entry(party, [], 18, 4, codes.BICYCLE, True)
    assert plain["k"] == kind and "e" not in plain
    assert ("e" in offered, offered.get("e", False)) == (marked, marked)
    assert {k: v for k, v in offered.items() if k != "e"} == plain
