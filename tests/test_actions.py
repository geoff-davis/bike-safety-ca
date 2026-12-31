"""City action report facts and the plan check, on made-up data (no real records)."""

from __future__ import annotations

import csv
import html
import io
import json
import math
import re
import shutil
import types
from pathlib import Path
from typing import Any, cast
from unittest import mock

import geopandas as gpd
import pandas as pd
import pytest
from shapely.geometry import LineString

from bike_safety_ca.actions import facilities
from bike_safety_ca.actions import facts as F
from bike_safety_ca.actions import plan_check as P
from bike_safety_ca.report import ranking
from bike_safety_ca.site import build

# Made-up corners in a made-up town: (intersection, streets, street keys, observed,
# background, chance, lat, lon).
CORNERS = [
    (1, "Elm Street / Main Street", "ELM STREET; MAIN STREET", 6, 1.0, 0.99, 37.0000, -122.0000),
    (2, "Main Street / Oak Street", "MAIN STREET; OAK STREET", 4, 0.5, 0.97, 37.0000, -122.0020),
    (3, "Main Street / Pine Street", "MAIN STREET; PINE STREET", 3, 0.4, 0.95, 37.0000, -122.0040),
    (4, "Ash Street / Birch Street", "ASH STREET; BIRCH STREET", 2, 0.1, 0.99, 37.0100, -122.0100),
    (5, "Cedar Street / Fir Street", "CEDAR STREET; FIR STREET", 3, 0.1, 0.98, 37.0200, -122.0200),
    (6, "Cedar Street / Elm Street", "CEDAR STREET; ELM STREET", 3, 0.3, 0.96, 37.0300, -122.0300),
    # Not a stand-out corner: too likely to be chance.
    (7, "Pine Street / Oak Street", "OAK STREET; PINE STREET", 3, 2.5, 0.40, 37.0400, -122.0400),
]


def _ranking(folder: Path) -> Path:
    rows = [
        {
            "rank": n,
            "intersection": si,
            "streets": streets,
            "street_keys": keys,
            "major": "Arterial",
            "minor": "Local",
            "in_city": True,
            "on_city_line": False,
            "shared_with": "",
            "score": seen,
            "expected_bike_crashes": typical + 0.5,
            "background_bike_crashes": typical,
            "chance_above_background": chance,
            "observed_bike_crashes": seen,
            "car_crashes": 10,
            "first_year": 2015,
            "last_year": 2024,
            "latitude": lat,
            "longitude": lon,
        }
        for n, (si, streets, keys, seen, typical, chance, lat, lon) in enumerate(CORNERS, start=1)
    ]
    path = folder / "ranking" / "intersection_ranking.csv"
    path.parent.mkdir(parents=True)
    pd.DataFrame(rows).to_csv(path, index=False)
    return path


def _crash(si: int | None, year: int, **kw: Any) -> dict[str, Any]:
    base = {"si": si, "y": year, "sv": "3", "coll": "broadside", "h": 8, "lt": "A", "pk": ""}
    return {**base, **kw}


def _crashes() -> list[dict[str, Any]]:
    out = []
    for si, _, _, seen, *_ in CORNERS:
        for i in range(seen):
            out.append(_crash(si, 2016 + i, child=si == 3))
    out[0]["sv"] = "2"  # a serious-injury crash at corner 1
    # Corner 5's second crash was fatal.
    out[[n for n, c in enumerate(out) if c["si"] == 5][1]]["sv"] = "1"
    out.append(_crash(1, 2012))  # before the ranking's years: not counted
    out.append(_crash(None, 2020))  # mid-block
    return out


def _sites(swap: bool = False) -> list[dict[str, Any]]:
    """The crash map's intersections, at the ranked corners; ``swap`` gives corners 1 and
    6 each other's number, as a map from another build might."""
    found = [{"i": si, "lat": lat, "lon": lon} for si, *_, lat, lon in CORNERS]
    if swap:
        found[0]["i"], found[5]["i"] = found[5]["i"], found[0]["i"]
    return found


def _page(
    page: Path, crashes: list[dict[str, Any]], sites: list[dict[str, Any]] | None = None
) -> None:
    page.write_text(
        "<script>const DATA="
        + json.dumps(crashes)
        + ";const SITES="
        + json.dumps(_sites() if sites is None else sites)
        + ";</script>"
    )


def _city(tmp: Path, routes: tuple[Path, ...] = ()) -> build.City:
    folder = tmp / "out" / "town"
    _ranking(folder)
    page = folder / "crash_movement_map.html"
    _page(page, _crashes())
    (folder / "summary").mkdir()
    (folder / "summary" / "area_records.csv").write_text("first,last\n2015-01,2024-11\n")
    return build.City("town", "Exampleton", "example", folder, "town", "town", routes)


def _screen(label: str, key: str, rank: int, helped: float, **at: Any) -> dict[str, Any]:
    return {
        "label": label,
        "treatment": key.replace("_", " "),
        "key": key,
        "rank": rank,
        "helped": helped,
        "lines": at.get("lines", []),
        "points": at.get("points", []),
    }


# A made-up route map page's data: the barrier screen of each run.
SCREENS = {
    "bike-kid": [
        _screen(
            "Main Street (2 sections)",
            "bike_lane",
            1,
            50.4,
            lines=[[[37.0, -122.0045], [37.0, -122.0015]]],
        ),
        _screen("Main Street and Oak Street", "signal", 1, 20.2, points=[[37.0001, -122.0020]]),
        _screen("Ash Street", "bike_lane", 2, 9.0, lines=[[[37.02, -122.03], [37.021, -122.03]]]),
    ],
    "bike-adult": [_screen("Never Street", "signal", 1, 999.0, points=[[37.0, -122.003]])],
    "walk-child": [
        _screen("Far Street and Elm Street", "crosswalk", 1, 12.0, points=[[37.01, -122.01]])
    ],
}


def _study(
    tmp: Path,
    crs: str = "EPSG:26910",
    station: float = 0.0,
    north_m: float = 0.0,
    screens: bool = False,
) -> Path:
    """A made-up walkbike-routes run with one school, its routes along Main Street, in
    ``crs``. With ``station``, a station of the same name, not a school, has that many
    cycling trips along the same street. ``north_m`` moves the routes that far north
    of the corners, on the ground."""
    run = tmp / "routes" / "town_schools"
    site = run / "site"
    site.mkdir(parents=True)
    (run / "manifest.json").write_text(
        json.dumps({"settings": {"presets": {"walk": ["child"], "bike": ["kid", "adult"]}}})
    )
    (site / "site.json").write_text(
        json.dumps(
            {
                "version": 1,
                "study": "Town schools",
                "synthetic": False,
                "destinations": [
                    {"id": "elm", "name": "Elm School", "kind": "school"},
                    *([{"id": "stn", "name": "Elm School", "kind": "station"}] if station else []),
                ],
                "priority": [
                    {
                        "mode": "bike",
                        "tag": "C1",
                        "where": "Main Street and Oak Street",
                        "why": "busy crossing (+3)",
                        "people": 40,
                        "at": [37.0001, -122.0020],
                    }
                ],
                "credits": ["Streets: made up"],
                **({"files": {"map": "map.html"}} if screens else {}),
            }
        )
    )
    if screens:
        runs = [{"id": run, "screen": items} for run, items in SCREENS.items()]
        (site / "map.html").write_text(
            '<script id="map-data">\nconst D=' + json.dumps({"runs": runs}) + ";\n</script>"
        )
    lat = 37.0 + north_m / 111_000  # about 111 km to a degree of latitude here
    line = gpd.GeoSeries([LineString([(-122.0045, lat), (-122.0015, lat)])], crs="EPSG:4326")
    # A busy route about 900 m off, which a buffer in degrees would reach.
    far = gpd.GeoSeries([LineString([(-122.01, 37.008), (-122.0, 37.008)])], crs="EPSG:4326")
    flows = [("elm", "walk", "child", 12.0), ("elm", "bike", "kid", 30.0)]
    if station:
        flows.append(("stn", "bike", "kid", station))
    for dest, mode, preset, people in flows:
        target = run / dest / f"{mode}-{preset}" / "flows.parquet"
        target.parent.mkdir(parents=True)
        gpd.GeoDataFrame(
            {"physical_edge_id": ["a", "b", "c"], "potential_flow": [people, 0.0, 999.0]},
            geometry=[line.to_crs(crs).iloc[0]] * 2 + [far.to_crs(crs).iloc[0]],
            crs=crs,
        ).to_parquet(target)
    # The second bike model must not be read.
    (run / "elm" / "bike-adult").mkdir()
    return site


def test_choose_rank_and_leave_out(tmp_path: Path) -> None:
    from bike_safety_ca.site import city_report

    found = F.facts(_city(tmp_path))
    names = [e["name"] for e in found["entries"]]
    # Corner 7 does not stand out.
    assert "Pine Street / Oak Street" not in names
    # Corner 4 rests on two crashes, neither severe: it is listed after the others, as on
    # the site, with its weak evidence said on it (Geoff, 2026-12-20: "match the site's
    # order"; it was a place to watch before).
    assert found["left_out"] == []
    assert names[-1] == "Ash Street / Birch Street"
    last = found["entries"][-1]
    assert last["corners"][0]["few"] == "Only 2 crashes: too few to be sure."
    assert found["numbers"][last["figures"]["bike_crashes"]]["value"] == 2
    assert found["numbers"]["city.listed_few"]["value"] == 1
    # The rule no longer repeats where weak places come (report-wording pass,
    # 2026-12-20: said once, where the list starts, and in the limits' line on chance).
    assert "2 bike crashes or fewer" in city_report.order(city_report.Facts(found))
    # Three listed corners on Main Street make one corridor entry, at its best corner's place.
    assert found["entries"][0]["kind"] == "corridor"
    assert found["entries"][0]["name"] == "Main Street"
    assert [c["name"] for c in found["entries"][0]["corners"]] == [
        "Elm Street / Main Street",
        "Main Street / Oak Street",
        "Main Street / Pine Street",
    ]
    # Corner 5: 3 crashes, 2.9 extra, plus 1 for its fatal crash, above corner 6's 2.7.
    assert names[1:3] == ["Cedar Street / Fir Street", "Cedar Street / Elm Street"]


def test_figures_have_ids_and_words(tmp_path: Path) -> None:
    found = F.facts(_city(tmp_path))
    held = found["numbers"]
    corridor = found["entries"][0]["figures"]
    assert held[corridor["bike_crashes"]]["value"] == 13  # the 2012 crash is not counted
    assert held[corridor["severe_crashes"]]["value"] == 1
    assert held[corridor["child_crashes"]]["value"] == 3
    assert held["corridor.1.typical_crashes"]["text"] == "about 1.9"
    assert held["corner.2.fatal_crashes"]["value"] == 1
    assert found["records_through"] == "November 2024"
    assert found["years"] == "2015–2024"
    # Every id an entry, pattern or step points at is a held figure.
    for entry in found["entries"]:
        assert set(entry["figures"].values()) <= set(held)
    for pattern in found["patterns"]:
        assert {pattern["corners"], pattern["crashes"], pattern["share"]} <= set(held)


def test_numbers_refuse_a_repeated_id() -> None:
    numbers = F.Numbers()
    numbers.add("corner.1.bike_crashes", 3)
    with pytest.raises(ValueError, match="two figures"):
        numbers.add("corner.1.bike_crashes", 4)


def test_patterns_need_enough_corners(tmp_path: Path) -> None:
    found = F.facts(_city(tmp_path))
    labels = {p["label"] for p in found["patterns"]}
    # Every crash is a morning broadside: at all five listed corners. The label says
    # "side-impact" beside the police word, which few readers know.
    assert "side-impact (broadside) crash" in labels and "6 to 9 am" not in labels
    # Child cyclists only at one corner, the fatal crash at one: not patterns.
    assert "child cyclist" not in labels
    # The severe crashes are at two corners of five: below three.
    assert "serious or fatal injury" not in labels


def test_routes_joined_and_steps(tmp_path: Path) -> None:
    city = _city(tmp_path, (_study(tmp_path),))
    found = F.facts(city)
    corridor = found["entries"][0]
    routes = corridor["routes"]
    assert routes["schools"] == ["Elm School"]
    assert found["numbers"][routes["school_bike_trips"]]["value"] == 30
    assert found["numbers"][routes["school_walk_trips"]]["value"] == 12
    assert [p["tag"] for p in routes["priority_places"]] == ["C1"]
    steps = {s["step"]: s["for"] for s in found["next_steps"]}
    assert steps["corridor_study"] == ["corridor.1"]
    assert steps["safety_study"] == ["corner.2", "corner.3"]
    assert steps["severe_crash_review"] == ["corridor.1", "corner.2"]
    assert steps["plan_check"] == ["city"]
    assert "srts_funding" not in steps  # the only school-route corners are in the corridor
    assert "Streets: made up" in found["credits"]


def test_map_and_ranking_must_agree(tmp_path: Path) -> None:
    city = _city(tmp_path)
    page = city.folder / "crash_movement_map.html"
    _page(page, _crashes()[1:])
    with pytest.raises(ValueError, match="remake one"):
        F.facts(city)


def test_map_sites_must_be_at_the_corners(tmp_path: Path) -> None:
    # Two intersection numbers swapped between builds: the counts could still agree
    # (CRF-01), so the places are checked too.
    city = _city(tmp_path)
    _page(city.folder / "crash_movement_map.html", _crashes(), _sites(swap=True))
    with pytest.raises(ValueError, match="not at the ranked corner"):
        F.facts(city)


def test_wrong_side_only_as_the_report_says_it() -> None:
    coded = {p for _, p in F.traits(_crash(1, 2020, wc=True)) if "against" in p}
    suggested = {p for _, p in F.traits(_crash(1, 2020, ws="against")) if "against" in p}
    fitted = {p for _, p in F.traits(_crash(1, 2020, fit="against")) if "against" in p}
    unclear = {p for _, p in F.traits(_crash(1, 2020, wu=True, ws="x")) if "against" in p}
    assert coded == {"cyclist riding against traffic (in the police report)"}
    # Inferred from the movements, not stated by the police: a report leaves it out.
    assert suggested == fitted == unclear == set()


def test_findings_deck_key_says_only_the_marks_drawn(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from bike_safety_ca.site import findings_deck

    plain = {"drawn": [["a"]], "all": [["a", "3"]], "box": False, "counted": False}
    held = {
        (1.0, 2.0): plain | {"onward": True, "straight": False},
        (3.0, 4.0): plain
        | {"drawn": [["a", "a"]], "box": True, "all": [["a", "3"]] * 3}
        | {"onward": False, "straight": True},
        # No room for the drawings, or none to draw: the map shows a circle with their count, and no box.
        (7.0, 8.0): plain
        | {"drawn": [], "counted": True, "all": [["a", "3"]] * 15}
        | {"onward": False, "straight": False},
    }
    monkeypatch.setattr(findings_deck.corner_drawings, "kinds", lambda *_: held)
    entries = [
        {"id": f"p.{n}", "corners": [{"lat": lat, "lon": lat + 1}]}
        for n, lat in enumerate((1.0, 3.0, 5.0, 7.0))
    ]
    page = tmp_path / "map.html"
    assert findings_deck.keys(page, entries) == {}  # no map to ask
    page.write_text("a map")
    said = findings_deck.keys(page, entries)
    assert set(said) == {"p.0", "p.1", "p.3"}  # the map gave no drawings at the third
    assert said["p.0"].endswith("not reconstructions. Dashed line: the rest of a turn.")
    assert "Numbered circle" in said["p.1"] and "Dashed box" in said["p.1"]
    assert "Dashed line" not in said["p.1"] and "can look straight" in said["p.1"]
    assert said["p.3"].startswith("Numbered circle") and "ashed" not in said["p.3"]


def test_patterns_count_corners_not_names(tmp_path: Path) -> None:
    # Three corners of one name in a corridor are three corners (CRF-03).
    city = _city(tmp_path)
    found, _ = F.candidates(city)
    for corner in found[:3]:
        corner.row = corner.row.copy()
        corner.row["streets"] = "Main Street"
    numbers = F.Numbers()
    held = F.patterns(numbers, [("corridor.1", found[:3])])
    broadside = next(p for p in held if p["label"] == "side-impact (broadside) crash")
    assert numbers.held[broadside["corners"]]["value"] == 3
    assert broadside["at"] == ["corridor.1"]


@pytest.mark.parametrize(("shared", "left"), [(F.SHOWN_PATTERNS, 0), (11, 3)])
def test_patterns_left_out_are_counted(
    monkeypatch: pytest.MonkeyPatch, shared: int, left: int
) -> None:
    # Every crash shares the same made-up traits, so each is a pattern.
    monkeypatch.setattr(F, "traits", lambda crash: [("type", f"t{n}") for n in range(shared)])
    numbers = F.Numbers()
    held = F.patterns(numbers, [(f"corner.{n}", [_corner(n, 3, 0.1, 0)]) for n in (1, 2, 3)])
    assert len(held) == shared
    assert numbers.held["patterns.left"]["value"] == left


def test_most_is_checked(tmp_path: Path) -> None:
    for most in (0, -1, F.MOST + 1):
        with pytest.raises(ValueError, match="1 to"):
            F.facts(_city(tmp_path / str(most)), most)
    with pytest.raises(SystemExit):
        F.main(["town", "--most", str(F.MOST + 1)])


def test_hour_bands() -> None:
    assert F.hour_band(7) == "6 to 9 am"
    assert F.hour_band(23) == "7 pm to 6 am"
    assert F.hour_band(2) == "7 pm to 6 am"
    assert F.hour_band(None) == ""


def test_write(tmp_path: Path) -> None:
    city = _city(tmp_path)
    target = F.write(city, tmp_path / "reports")
    assert target == tmp_path / "reports" / "town" / "facts.json"
    assert json.loads(target.read_text())["format"] == F.FORMAT
    # RWB-03: the export reads the local reports beside the street changes, as the site does.
    changes = tmp_path / "streets" / "changes.yaml"
    changes.parent.mkdir()
    (changes.parent / F.LOCAL).write_text("- {city: town, road: ' ', facility: beacons}\n")
    with pytest.raises(ValueError, match="source"):
        F.write(city, tmp_path / "reports", changes=changes)


def test_plan_check(tmp_path: Path) -> None:
    city = _city(tmp_path)
    path = city.folder / "ranking" / "intersection_ranking.csv"
    found = F.facts(city)
    # Corner 4 (two crashes) is listed last since Geoff's 2026-12-20 "match the site's
    # order"; it is dropped here, as the 25-place cap drops one, so that a top-tier item
    # at a stand-out corner the report leaves out is still checked.
    assert found["entries"][-1]["name"] == "Ash Street / Birch Street"
    found = {**found, "entries": found["entries"][:-1]}
    plan = tmp_path / "plan_items.json"
    rows = [
        # A segment along Main Street from Elm to Pine: the corridor's corners are on it.
        ["P1", "High", "segment", "Main St", "Elm St", "Pine St", 4],
        # A spot 0.01 degrees from Cedar / Fir: well over 150 m.
        ["P2", "high priority", "spot", "Ash St", "Birch St", "", 5],
        ["P3", "Low", "spot", "Pine Street", "Oak Street", "", 6],
        ["P4", "High", "spot", "Nowhere Road", "Elm Street", "", 7],
        ["P5", "High", "area", "Elm Street", "", "", 8],  # an area is never placed
    ]
    keys = ("id", "priority", "kind", "street", "cross_a", "cross_b", "page")
    items = [dict(zip(keys, row, strict=True)) for row in rows]
    held = {"city": found["city"]["id"], "url": "https://x.test/plan.pdf", "items": items}
    plan.write_text(json.dumps(held))
    table = pd.read_csv(path)
    # CSJ-01: another city's items are refused, not placed at this city's corners.
    with pytest.raises(ValueError, match="not 'elsewhere'"):
        P.read_plan(plan, P.intersections(table), "elsewhere")
    projects, document = P.read_plan(plan, P.intersections(table), found["city"]["id"])
    assert document["url"] == "https://x.test/plan.pdf"
    standouts = ranking.unusual(path)
    assert standouts is not None
    result = P.check(found, projects, standouts, document)
    assert result["plan"]["url"] == "https://x.test/plan.pdf"
    tags = {c["name"]: c["tag"] for c in result["corners"]}
    assert tags["Main Street / Oak Street"] == "in plan"
    assert tags["Cedar Street / Fir Street"] == "not in plan"
    unflagged = {p["plan_id"]: p for p in result["top_tier_not_flagged"]}
    assert set(unflagged) == {"P2"}  # P3 is not top tier, P4 could not be placed
    # P2's spot is the stand-out corner left out.
    assert [s["name"] for s in unflagged["P2"]["standout_corners_near"]] == [
        "Ash Street / Birch Street"
    ]
    # Numbered as the site numbers it (``listed``), not by its place in order of extra
    # crashes: one number for a corner everywhere (Geoff, 2026-12-19).
    renumbered = standouts.assign(listed=pd.array([7] * len(standouts), dtype="Int64"))
    again = P.check(found, projects, renumbered, document)
    near = {p["plan_id"]: p for p in again["top_tier_not_flagged"]}["P2"]
    assert [s["place"] for s in near["standout_corners_near"]] == [7]
    assert "stand-out #7 Ash Street / Birch Street" in P.summary(again)
    off = standouts.assign(listed=pd.array([None] * len(standouts), dtype="Int64"))
    said = P.summary(P.check(found, projects, off, document))
    assert "changed stand-out Ash Street / Birch Street (off the list)" in said
    assert [p["plan_id"] for p in result["not_placed"]] == ["P4", "P5"]
    corner = next(c for c in result["corners"] if c["name"] == "Main Street / Oak Street")
    assert corner["nearest"]["plan_id"] == "P1" and corner["nearest"]["page"] == 4
    assert "not for publishing" in P.summary(result)


# Degrees, US feet, and Web Mercator's metres (a third longer than ground metres here).
@pytest.mark.parametrize("crs", ["EPSG:4326", "EPSG:2227", "EPSG:3857", "EPSG:26910"])
def test_routes_measured_in_ground_metres(tmp_path: Path, crs: str) -> None:
    # CRF-05: a school's routes 27 m from the corners on the ground are at them, in any
    # of these systems, and a busy route about 900 m off is not.
    found = F.facts(_city(tmp_path, (_study(tmp_path, crs=crs, north_m=27.0),)))
    routes = found["entries"][0]["routes"]
    assert routes["schools"] == ["Elm School"]
    assert found["numbers"][routes["school_bike_trips"]]["value"] == 30
    assert "school_walk_trips" not in found["entries"][1]["routes"]


def test_routes_beyond_30_m_are_not_at_the_corner(tmp_path: Path) -> None:
    found = F.facts(_city(tmp_path, (_study(tmp_path, crs="EPSG:3857", north_m=34.0),)))
    assert found["entries"][0]["routes"]["schools"] == []


def test_destinations_kept_apart_by_id(tmp_path: Path) -> None:
    # A station named like the school is not the school (CRF-04).
    found = F.facts(_city(tmp_path, (_study(tmp_path, station=200.0),)))
    routes = found["entries"][0]["routes"]
    assert routes["schools"] == ["Elm School"]
    assert found["numbers"][routes["school_bike_trips"]]["value"] == 30


def _corner(si: int, seen: int, typical: float, severe: int) -> F.Corner:
    row = pd.Series(
        {
            "intersection": si,
            "streets": f"Corner {si}",
            "observed_bike_crashes": seen,
            "background_bike_crashes": typical,
            "place": si,
            "latitude": 37.0,
            "longitude": -122.0,
        }
    )
    crashes = [_crash(si, 2020, sv="2" if n < severe else "3") for n in range(seen)]
    return F.Corner(row, crashes)


def test_the_report_lists_the_stronger_corners_in_the_sites_order() -> None:
    # Geoff, 2026-12-19: the site's order everywhere, by the model's extra crashes (the
    # stand-out place); a serious crash no longer moves a corner up. Under the reports'
    # old order (recorded minus typical, plus 1 a serious crash) Corner 3 (4.9) and
    # Corner 2 (3.7) came before Corner 1 (3.8 would be second).
    four = _corner(1, 4, 0.2, 0)
    three_serious = _corner(2, 3, 0.3, 1)
    four_serious = _corner(3, 4, 0.1, 1)
    four.standout, three_serious.standout, four_serious.standout = 1, 2, 3
    kept, _ = F.choose([four_serious, three_serious, four])
    assert [c.name for c in kept] == ["Corner 1", "Corner 2", "Corner 3"]
    # A states file written before the change, naming the reports' old order, is read
    # with the site's order all the same.
    old = {"strong": {"site": "extra", "report": "score"}, "few": ["serious", "school", "extra"]}
    for corner in (four, three_serious, four_serious):
        corner.order = old
    kept, _ = F.choose([four_serious, three_serious, four])
    assert [c.name for c in kept] == ["Corner 1", "Corner 2", "Corner 3"]
    # Two crashes, one serious, rest on too few to be sure: listed after the stronger
    # corners, as on the site (Geoff, 2026-12-20; a place to watch before).
    kept, left = F.choose([_corner(4, 2, 0.1, 1), four])
    assert [c.name for c in kept] == ["Corner 1", "Corner 4"] and left == []


def _changes(tmp: Path, body: str) -> Path:
    path = tmp / "changes.yaml"
    path.write_text(body)
    return path


ELM = (
    "- city: town\n"
    "  streets: [Cedar Street, Elm Street]\n"
    "  what: Elm Street was redesigned.\n"
    "  changes:\n"
    "    - {month: 2017-06, cutoff: confirmed, label: first, source: https://example.org/a}\n"
    "    - {month: 2018-01, cutoff: planned, label: second, source: https://example.org/b}\n"
)


def _with_months(city: build.City) -> None:
    crashes = _crashes()
    months = iter(["Jan 2016", "Jun 2017", "Mar 2019"])  # corner 6's three crashes
    for crash in crashes:
        crash["ym"] = next(months) if crash["si"] == 6 else f"Jan {crash['y']}"
    _page(city.folder / "crash_movement_map.html", crashes)


def found_standouts(city: build.City) -> pd.DataFrame:
    table = ranking.unusual(city.folder / "ranking" / "intersection_ranking.csv")
    assert table is not None
    return table


def test_redesign_periods(tmp_path: Path) -> None:
    from bike_safety_ca.site import city_report

    other = (
        "- city: elsewhere\n  streets: [Main Street]\n  what: not this town\n"
        "  changes: [{month: 2016-01, cutoff: confirmed, label: x, source: s}]\n"
    )
    changes = _changes(tmp_path, ELM + other)
    city = _city(tmp_path)
    _with_months(city)
    found = F.facts(city, changes=F.street_changes(changes, "town"))
    entry = next(e for e in found["entries"] if e["name"] == "Cedar Street / Elm Street")
    (redesign,) = entry["recent_redesigns"]
    held = found["numbers"]
    assert [held[p["crashes"]]["value"] for p in redesign["periods"]] == [1, 1, 1]
    assert [(p["from"], p["before"]) for p in redesign["periods"]] == [
        (None, "2017-06"),
        ("2017-06", "2018-01"),
        ("2018-01", None),
    ]
    # The records run 2015-01 to 2024-11: each open end names the months it counts.
    assert [p["covered"] for p in redesign["periods"]] == [
        "2015-01 to 2017-05 only",
        "full",
        "2018-01 to 2024-11 only",
    ]
    assert [c["cutoff"] for c in redesign["changes"]] == ["confirmed", "planned"]
    assert redesign["crash_months"] == ["2016-01", "2017-06", "2019-03"]
    # Each crash from the first change on, by month, with its severity and kind only.
    one = {"severity": "other visible injury", "kind": "side-impact (broadside) crash"}
    assert redesign["since"] == {
        "from": "2017-06",
        "crashes": [{"month": "2017-06", **one}, {"month": "2019-03", **one}],
        "known": True,
    }
    # The report gives the changes and their dates only: no counts before, between or
    # since them, and no list of the crashes since (Geoff, 2026-12-18).
    page = city_report.body(found, "December 2026")
    told = page[page.index('<div class="redesign">') :]
    told = told[: told.index("</div>")]
    assert "<strong>Changed recently.</strong>" in told and "Jun 2017" in told
    assert not any(x in told for x in ("Recorded", "Mar 2019", "bike crash", "Too few"))
    assert "Too few crashes" in redesign["caution"]
    assert sum("recent_redesigns" in e for e in found["entries"]) == 1
    note = P.summary(P.check(found, [], found_standouts(city)))
    assert "2018-01 (planned)" in note and "2019-03" in note


def test_modelled_risk_beside_the_standouts(tmp_path: Path) -> None:
    """The model's riskiest corners, each with its expected figure and whether the report
    lists it, and a section setting them against the stand-out corners."""
    from bike_safety_ca.site import city_report

    city = _city(tmp_path)
    found = F.facts(city)
    risky = found["modelled_risk"]
    assert [r["rank"] for r in risky] == list(range(1, min(F.RISK_TOP, len(CORNERS)) + 1))
    held = found["numbers"]
    # Expected over the ranking's ten years, shown per ten years: the same figure.
    assert held[risky[0]["expected"]]["value"] == CORNERS[0][4] + 0.5
    assert risky[0]["per"] == "per 10 years"
    assert all(r["city_line"] == "" for r in risky)  # none of the made-up corners is on it
    entries = {c["name"]: x["id"] for x in found["entries"] for c in x["corners"]}
    for r in risky:
        assert r["entry"] == entries.get(r["name"])
        assert r["listed"] == (r["entry"] is not None)
    assert held["risk.standout"]["value"] == sum(r["standout"] for r in risky)
    # Each carries whether it is at 95% or more, from the ranking's own column.
    chances = F.ranking.top(
        city.folder / "ranking" / "intersection_ranking.csv", len(risky)
    ).chance_above_background
    assert [r["very_likely"] for r in risky] == [float(c) >= 0.95 for c in chances]
    page = city_report.body(found, "December 2026")
    assert "Risky intersections: where the model expects the most bike crashes" in page
    # Each opens the corner's recorded crashes, its collision diagrams drawn (it once
    # opened the risky view, CRF-01; Geoff, 2026-12-17).
    first = risky[0]
    pin = f"{first['lat']:.5f},{first['lon']:.5f}"
    assert f'crash-map.html?corner={pin}"' in page
    # CRF-04: the recorded count names the ranking's years, beside the model's estimate
    # over the same years (one lead line). CR-01: that estimate takes in the corner's own
    # record, so it is never called the typical count the corners above are given.
    assert found["years"].split("–")[0] in page
    section = page[page.index('<section class="risk">') :]
    section = section[: section.index("</section>")]
    assert "The model's estimate for this intersection is about" in section
    assert "would usually have" not in section[section.index("<ol") :]
    # Why it differs from a similar intersection's figure is a method note at the end
    # now (Geoff, 2026-12-20), not in the section's opening.
    limits = page[page.index('<section class="limits">') :]
    assert "includes its own crashes" in limits and "includes its own crashes" not in section
    # Over the ranking's ten years the typical count is the per-ten-years figure.
    assert held[risky[0]["typical_crashes"]]["value"] == held[risky[0]["expected"]]["value"]
    assert "https://safercorners.org/town/methods/risky-intersections.html" not in page
    assert '<a href="https://safercorners.org/methods/risky-intersections.html">' in page
    listed = next(r for r in risky if r["listed"])
    place = next(x["place"] for x in found["entries"] if x["id"] == listed["entry"])
    assert f"(place {place} above)" in page
    assert "on both lists." in section and "None of the intersections below" not in section
    risky[0]["city_line"] = "On the boundary with Elsewhere."
    assert (
        "The model's estimate for this intersection is about 1.5. On the boundary with"
        " Elsewhere.</li>" in city_report.body(found, "December 2026")
    )
    # A city without a ranking file has no such section.


def test_redesign_after_the_records_has_no_count(tmp_path: Path) -> None:
    # CRD-04: a change after the records end leaves the period after it uncounted.
    late = ELM.replace("2018-01", "2025-01")
    city = _city(tmp_path)
    _with_months(city)
    found = F.facts(city, changes=F.street_changes(_changes(tmp_path, late), "town"))
    entry = next(e for e in found["entries"] if e["name"] == "Cedar Street / Elm Street")
    after = entry["recent_redesigns"][0]["periods"][-1]
    assert after["covered"] == "none" and "crashes" not in after


def test_redesign_for_each_corner_and_by_street_type(tmp_path: Path) -> None:
    # CRD-02: two redesigned corners in the corridor each get their own record.
    # CRD-03: "Main Place" is not "Main Street".
    body = (
        "- city: town\n  streets: [Elm Street, Main Street]\n  what: a\n"
        "  changes: [{month: 2018-01, cutoff: confirmed, label: a, source: s}]\n"
        "- city: town\n  streets: [Main Street, Oak Street]\n  what: b\n"
        "  changes: [{month: 2018-01, cutoff: confirmed, label: b, source: s}]\n"
        "- city: town\n  streets: [Main Place, Pine Street]\n  what: c\n"
        "  changes: [{month: 2018-01, cutoff: confirmed, label: c, source: s}]\n"
    )
    city = _city(tmp_path)
    _with_months(city)
    found = F.facts(city, changes=F.street_changes(_changes(tmp_path, body), "town"))
    corridor = found["entries"][0]
    assert [r["corner"] for r in corridor["recent_redesigns"]] == [
        "Elm Street / Main Street",
        "Main Street / Oak Street",
    ]
    ids = [p["crashes"] for r in corridor["recent_redesigns"] for p in r["periods"]]
    assert len(ids) == len(set(ids)) == 4


@pytest.mark.parametrize(
    "months",
    [("2018-01", "2017-01"), ("2018-01", "2018-01"), ("2024-13",), ("2024-00",), ("2024-1",)],
)
def test_redesign_months_checked(tmp_path: Path, months: tuple[str, ...]) -> None:
    items = "".join(f"    - {{month: {m}, cutoff: planned, label: a, source: s}}\n" for m in months)
    changes = _changes(
        tmp_path, f"- city: town\n  streets: [Elm Street]\n  what: x\n  changes:\n{items}"
    )
    with pytest.raises(ValueError, match="each later"):
        F.street_changes(changes, "town")
    assert F.street_changes(tmp_path / "missing.yaml", "town") == []


def test_redesign_cutoff_named(tmp_path: Path) -> None:
    changes = _changes(tmp_path, ELM.replace("cutoff: planned", "cutoff: maybe"))
    with pytest.raises(ValueError, match="confirmed or planned"):
        F.street_changes(changes, "town")


def test_the_report_stops_when_the_map_s_serious_crashes_differ_from_the_file(
    tmp_path: Path,
) -> None:
    # SL-03: the corner states were written from a map where corner 1's serious crash
    # was minor; the map now holds the same number of crashes there, one serious. The
    # report would count it and order its corners otherwise than every page: it stops.
    from bike_safety_ca.report import corner_states

    city = _city(tmp_path)
    path = city.folder / "ranking" / "intersection_ranking.csv"
    old = _crashes()
    old[0] = {**old[0], "sv": "3"}
    corner_states.write(path, corner_states.decide(path, crashes=old, years=(2015, 2024)))
    with pytest.raises(corner_states.StaleStates, match="1 serious or fatal crashes there"):
        F.candidates(city)
    # Written from this map, the file agrees and the report goes on.
    corner_states.write(path, corner_states.decide(path, crashes=_crashes(), years=(2015, 2024)))
    found, _ = F.candidates(city)
    assert next(c for c in found if c.name == "Elm Street / Main Street").severe == 1


def test_redesign_needs_a_street(tmp_path: Path) -> None:
    # CRD-06: an empty street list would match every corner.
    changes = _changes(tmp_path, ELM.replace("[Cedar Street, Elm Street]", "[]"))
    with pytest.raises(ValueError, match="at least one street"):
        F.street_changes(changes, "town")


def test_redesign_coverage_unknown(tmp_path: Path) -> None:
    # CRD-04: without the records' months, coverage is unknown, not full.
    city = _city(tmp_path)
    _with_months(city)
    found, _years = F.candidates(city)
    corner = next(c for c in found if c.name == "Cedar Street / Elm Street")
    changes = F.street_changes(_changes(tmp_path, ELM), "town")
    (record,) = F.redesigns(F.Numbers(), "corner.1", [corner], changes, None)
    assert {p["covered"] for p in record["periods"]} == {"unknown"}


def test_redesign_counts_only_covered_months(tmp_path: Path) -> None:
    # CRD-04: a crash after the records' stated end is not counted in the period.
    city = _city(tmp_path)
    _with_months(city)
    found, _years = F.candidates(city)
    corner = next(c for c in found if c.name == "Cedar Street / Elm Street")
    changes = F.street_changes(_changes(tmp_path, ELM), "town")
    numbers = F.Numbers()
    (record,) = F.redesigns(numbers, "corner.1", [corner], changes, ("2015-01", "2018-12"))
    after = record["periods"][-1]
    assert after["covered"] == "2018-01 to 2018-12 only"
    assert numbers.held[after["crashes"]]["value"] == 0


def test_crashes_since_a_change_only_in_covered_months(tmp_path: Path) -> None:
    # CRF-02: the list of crashes since a change keeps to the months the records cover.
    from bike_safety_ca.site import city_report

    crashes = [
        {"ym": m, "sv": "3", "coll": "broadside", "pk": ""} for m in ("Jun 2017", "Mar 2019")
    ]
    # Records from 2018 on: the 2017 crash is left out, and the list says where it starts.
    later = F._since(crashes, "2017-06", ("2018-01", "2024-11"))
    assert later is not None and later["from"] == "2018-01"
    assert [c["month"] for c in later["crashes"]] == ["2019-03"]
    # Records ending before the change: no list, and the page claims no crash-free time.
    assert F._since(crashes, "2025-01", ("2015-01", "2024-11")) is None
    late = ELM.replace("2017-06", "2025-01").replace("2018-01", "2025-06")
    city = _city(tmp_path)
    _with_months(city)
    found = F.facts(city, changes=F.street_changes(_changes(tmp_path, late), "town"))
    entry = next(e for e in found["entries"] if e["name"] == "Cedar Street / Elm Street")
    assert entry["recent_redesigns"][0]["since"] is None
    page = city_report.body(found, "December 2026")
    assert "No bike crash recorded there since" not in page and "Recorded since" not in page
    # Records that do cover the change but hold no crash after it say so in the facts.
    empty = F._since(crashes, "2020-01", ("2015-01", "2024-11"))
    assert empty == {"from": "2020-01", "crashes": [], "known": True}
    # CRF-02, round 3: with the months unknown, crashes are listed but none is no claim.
    unknown = F._since(crashes, "2025-01", None)
    assert unknown == {"from": "2025-01", "crashes": [], "known": False}
    listed = F._since(crashes, "2019-01", None)
    assert listed is not None and [c["month"] for c in listed["crashes"]] == ["2019-03"]


NOTE = (
    "- city: town\n"
    "  streets: [Cedar Street, Elm Street]\n"
    "  notes:\n"
    "    - {text: The lanes here are painted., source: https://example.org/n}\n"
)


def test_a_note_without_a_dated_change(tmp_path: Path) -> None:
    """A changes-file item with notes and no changes is context for a corner: shown with
    its source, never counted as a redesign."""
    from bike_safety_ca.site import city_report

    city = _city(tmp_path)
    _with_months(city)
    found = F.facts(city, changes=F.street_changes(_changes(tmp_path, NOTE), "town"))
    entry = next(e for e in found["entries"] if e["name"] == "Cedar Street / Elm Street")
    assert entry["street_notes"] == [
        {
            "corner": "Cedar Street / Elm Street",
            "text": "The lanes here are painted.",
            "source": "https://example.org/n",
        }
    ]
    assert "recent_redesigns" not in entry
    assert sum("street_notes" in e for e in found["entries"]) == 1
    page = city_report.body(found, "December 2026")
    assert (
        '<p class="context">The lanes here are painted.'
        ' <a href="https://example.org/n">Source</a></p>' in page
    )
    # With a redesign of the same streets, both are given.
    both = F.facts(city, changes=F.street_changes(_changes(tmp_path, ELM + NOTE), "town"))
    entry = next(e for e in both["entries"] if e["name"] == "Cedar Street / Elm Street")
    assert len(entry["recent_redesigns"]) == 1 and len(entry["street_notes"]) == 1
    # CRF-10: notes ahead of a dated item leave its figures' ids as they were.
    plain = F.facts(city, changes=F.street_changes(_changes(tmp_path, ELM), "town"))
    noted = F.facts(city, changes=F.street_changes(_changes(tmp_path, NOTE * 2 + ELM), "town"))
    ids = [[k for k in x["numbers"] if ".redesign." in k] for x in (plain, noted)]
    assert ids[0] == ids[1]
    # CRF-09: the same words from two sources are both kept; exact repeats once.
    other = NOTE.replace("example.org/n", "example.org/m")
    twice = F.facts(city, changes=F.street_changes(_changes(tmp_path, NOTE * 2 + other), "town"))
    entry = next(e for e in twice["entries"] if e["name"] == "Cedar Street / Elm Street")
    assert [n["source"] for n in entry["street_notes"]] == [
        "https://example.org/n",
        "https://example.org/m",
    ]
    # CRF-08: on a corridor's card the note names its corner.
    corridor = next(e for e in found["entries"] if e["kind"] == "corridor")
    name = corridor["corners"][1]["name"]
    corridor["street_notes"] = [{"corner": name, "text": "Painted.", "source": "https://e.org"}]
    page = city_report.body(found, "December 2026")
    assert f'<p class="context">{html.escape(name)}: Painted.' in page


@pytest.mark.parametrize(
    "notes",
    [
        "  notes: []\n",
        "  notes:\n    - {text: no source}\n",
        "  notes:\n    - just words\n",
        "  notes:\n    - {text: ' ', source: ' '}\n",
        "  notes: words\n",
        "  notes:\n    - {text: [Painted, lanes], source: 123}\n",
    ],
)
def test_a_note_needs_text_and_source(tmp_path: Path, notes: str) -> None:
    body = "- city: town\n  streets: [Elm Street]\n" + notes
    with pytest.raises(ValueError, match="each note needs text and source"):
        F.street_changes(_changes(tmp_path, body), "town")


@pytest.mark.parametrize("done", ["2017-12", "2018", "2018-13"])
def test_likely_done_by_checked(tmp_path: Path, done: str) -> None:
    body = ELM.replace("cutoff: planned,", f"cutoff: planned, likely_done_by: '{done}',")
    with pytest.raises(ValueError, match="likely_done_by"):
        F.street_changes(_changes(tmp_path, body), "town")
    confirmed = ELM.replace("cutoff: confirmed,", "cutoff: confirmed, likely_done_by: '2018-06',")
    with pytest.raises(ValueError, match="likely_done_by"):
        F.street_changes(_changes(tmp_path, confirmed), "town")


def test_an_item_gives_changes_or_notes_not_both(tmp_path: Path) -> None:
    # CRF-07: a dated item with notes would skip their checks.
    body = ELM + "  notes:\n    - {text: words}\n"
    with pytest.raises(ValueError, match="changes or notes, not both"):
        F.street_changes(_changes(tmp_path, body), "town")


def test_few_crash_corners_follow_the_others_by_school_routes() -> None:
    # Geoff, 2026-12-20 ("match the site's order"): weak corners are listed after the
    # stronger ones, those on busy school routes first (only they have a ``school``
    # count), most students first. They were a capped list of places to watch before;
    # now all of them are listed while the places fit (no cap of their own).
    weak = [_corner(si, 2, 0.1, 0) for si in range(1, 8)]
    for corner, trips in zip(weak, [0, 10, 300, 49, 50, 5, 1], strict=True):
        corner.school = trips
        if trips:
            corner.routes.destinations[("s", str(corner.row.intersection))] = {"bike": trips}
            corner.routes.names[("s", str(corner.row.intersection))] = "A school"
            corner.routes.kinds[("s", str(corner.row.intersection))] = "school"
    strong = _corner(99, 4, 0.1, 0)
    kept, left = F.choose([*weak, strong])
    assert [c.name for c in kept] == [
        "Corner 99",
        "Corner 3",
        "Corner 5",
        "Corner 4",
        "Corner 2",
        "Corner 6",
        "Corner 7",
        "Corner 1",
    ]
    assert left == []
    # A shorter list cuts them first, counted as weak.
    kept, left = F.choose([*weak, strong], most=3)
    assert [c.name for c in kept] == ["Corner 99", "Corner 3", "Corner 5"]
    assert all(x["weak"] for x in left) and left[0]["why"] == "below the first 3 places"
    # Heavy use is the top quarter of the corners with any trips (here 1, 5, 10, 49, 50
    # and 300), no longer the median of the stand-out corners.
    heavy = F.heavy_use([c.routes.demand for c in [*weak, strong]])
    assert heavy == 49.75
    assert F.heavy_use([0.0, 0.0]) is None  # no route study's trips at all
    assert F.heavy_use([0.0, 7.0]) == 7.0


def test_a_serious_two_crash_corner_is_listed_with_the_weak_and_says_so() -> None:
    # Geoff, 2026-12-19: a 2-crash corner with a serious or fatal crash is weak like the
    # others. Geoff, 2026-12-20: it is listed after the stronger corners, as on the site:
    # off the school routes, after those on them, serious first, then by extra crashes.
    none = [_corner(si, 2, 0.1, 0) for si in range(1, 5)]
    for corner, trips in zip(none, [5, 300, 50, 1], strict=True):
        corner.school = trips
        corner.routes.destinations[("s", str(corner.row.intersection))] = {"bike": trips}
        corner.routes.names[("s", str(corner.row.intersection))] = "A school"
        corner.routes.kinds[("s", str(corner.row.intersection))] = "school"
    serious = [_corner(11, 2, 0.4, 1), _corner(12, 2, 0.1, 2)]
    # Neither on a school route: the one with more extra crashes (the site's stand-out
    # number, 1 first) comes first.
    serious[0].standout, serious[1].standout = 7, 6
    strong = _corner(99, 4, 0.1, 0)
    kept, left = F.choose([*none, *serious, strong])
    # The school-route ones by students, then the serious ones by extra crashes. Before,
    # the five places to watch put both serious ones first and left Corner 4 out.
    assert [c.name for c in kept] == [
        "Corner 99",
        "Corner 2",
        "Corner 3",
        "Corner 1",
        "Corner 4",
        "Corner 12",
        "Corner 11",
    ]
    assert left == []
    # Where the stronger corners fill the list, the weak ones are left out, marked weak.
    many_strong = [_corner(90 + n, 5, 0.1, 0) for n in range(F.MOST)]
    kept, left = F.choose([*many_strong, serious[0], none[0]])
    assert len(kept) == F.MOST and not any(c.weak for c in kept)
    assert {x["name"] for x in left if x.get("weak")} == {"Corner 11", "Corner 1"}


def test_the_reports_and_the_site_order_the_few_crash_corners_alike() -> None:
    # Geoff, 2026-12-20 ("match the site's order"): the reports list the few-crash
    # corners in the site's order, decided once in the shared file
    # (``corner_states.ORDER``): those on routes to school used by 50 or more students a
    # day first (only they have a ``school`` count), then the others, serious first in
    # each. The reports' own "watch" order (serious first, then students) is gone.
    from bike_safety_ca.report import corner_states

    # (number, serious or fatal crashes, students on school routes, stand-out number)
    made_up = [(1, 0, 0, 3), (2, 1, 0, 5), (3, 0, 80, 4), (4, 0, 0, 1), (5, 1, 60, 2)]
    corners = []
    for si, severe, school, standout in made_up:
        corner = _corner(si, 2, 0.1, severe)
        corner.school, corner.standout = school, standout
        corners.append(corner)
    site = [
        {"rank": si, "standout": n, "weak": True, "severe": sv, "school": sc, "listed": n}
        for si, sv, sc, n in made_up
    ]

    def both(order: dict | None) -> tuple[list[int], list[int]]:
        for corner in corners:
            corner.order = order
        kept, _ = F.choose(corners)
        states = corner_states.States({"corners": site, **({"order": order} if order else {})})
        return [int(c.row.intersection) for c in kept], [c["rank"] for c in states.listing()]

    # School routes first (5 serious, then 3), then 2 (serious), 4, 1: the same in both.
    # Before, the reports' places to watch read 5, 2, 3, 4, 1.
    assert both(None) == ([5, 3, 2, 4, 1], [5, 3, 2, 4, 1])
    # A file written before the school routes came first orders both as it says, and a
    # file that still names a "watch" order is read without it.
    old = {"strong": {"site": "extra"}, "few": ["serious", "school", "extra"]}
    assert both(old) == ([5, 2, 3, 4, 1], [5, 2, 3, 4, 1])
    other = {**corner_states.ORDER, "few": ["extra", "serious"], "watch": ["extra", "school"]}
    assert both(other) == ([4, 5, 1, 3, 2], [4, 5, 1, 3, 2])
    # The stronger corners: the site's order, for the reports too (Geoff, 2026-12-19).
    assert corner_states.ORDER["strong"] == {"site": "extra"}
    assert "watch" not in corner_states.ORDER


def test_a_few_crash_place_says_its_serious_crash_in_both_reports(tmp_path: Path) -> None:
    # Its caveat and its serious crash are said on its own card, in both reports.
    from bike_safety_ca.site import city_report

    city = _city(tmp_path)
    crashes = _crashes()
    crashes[[n for n, c in enumerate(crashes) if c["si"] == 4][0]]["sv"] = "2"
    _page(city.folder / "crash_movement_map.html", crashes)
    held = F.facts(city)
    place = held["entries"][-1]
    assert place["name"] == "Ash Street / Birch Street"
    assert place["corners"][0]["severe_said"] == "One was serious."
    for page in (city_report.briefing(held, "December 2026"), city_report.body(held, "x")):
        part = page[page.index("Ash Street / Birch Street</a>") :][:900]
        # A tag beside the counts now, not a sentence (coordinator, 2026-12-20: each card
        # says it in a few words).
        assert (
            'Only <b>2</b> bike crashes: <span class="few">too few to be sure</span>'
            ' · <b class="sev">One was serious</b>'
        ) in part
        # Each figure once: not "2 bike crashes, 1 serious or fatal" beside it.
        assert "1 serious or fatal" not in part and "Only 2 crashes" not in part
    # Its slide too: once, with the comparison; a line of its own only without one.
    from bike_safety_ca.site import findings_deck

    slide = findings_deck._place(city_report.Facts(held), place, {})
    text = re.sub(r"<[^>]+>", "", slide)
    assert "Only 2 bike crashes: too few to be sure · One was serious · fewer than 1" in text
    assert text.count("too few to be sure") == 1 and "1 serious or fatal" not in text
    bare = {k: v for k, v in place["figures"].items() if k != "typical_crashes"}
    slide = findings_deck._place(city_report.Facts(held), {**place, "figures": bare}, {})
    assert "<b>Only 2 crashes: too few to be sure. One was serious.</b>" in slide
    # Said in the limits' line on chance now, not in the rule (report-wording pass,
    # 2026-12-20: one place on the page for it).
    assert "even where one was serious or fatal" in city_report.body(held, "x")


def test_no_report_points_to_places_to_watch(tmp_path: Path) -> None:
    # The places-to-watch list is gone (Geoff, 2026-12-20): neither report sends the
    # reader looking for it, with or without few-crash places.
    from bike_safety_ca.site import city_report

    city = _city(tmp_path)
    _with_months(city)
    held = F.facts(city, changes=F.street_changes(_changes(tmp_path, ELM), "town"))
    brief, full = city_report.briefing(held, "December 2026"), city_report.body(held, "x")
    for page in (brief, full):
        assert "to watch" not in page.lower()
    assert "estimated routes and plans are in the full report." in brief
    # Geoff, 2026-12-15: the limits say plainly what the next steps are, in both pages.
    plain = "The suggested next steps are questions to ask, not designs. What each place needs"
    assert plain in brief and plain in full


def test_the_stronger_corners_come_first_when_the_list_is_full() -> None:
    # Geoff, 2026-12-14: where the stronger corners fill the list (Oakland has 42), weak
    # ones are not named in their stead; they are left out, marked weak. (Their own room,
    # ROOM, went with the places to watch: the one cap is MOST, or the briefing's 10.)
    strong = [_corner(si, 4, 0.1, 0) for si in range(1, F.MOST + 1)]
    weak = [_corner(si, 2, 0.1, 0) for si in range(50, 53)]
    kept, left = F.choose([*weak, *strong])
    assert len(kept) == F.MOST and not any(c.weak for c in kept)
    weak_left = [x for x in left if x["name"] in {c.name for c in weak}]
    assert len(weak_left) == 3 and all(x["weak"] for x in weak_left)
    # The full report lists up to MOST.
    many = [_corner(si, 4, 0.1, 0) for si in range(1, F.MOST + 2)]
    kept, left = F.choose(many)
    assert len(kept) == F.MOST and not left[0].get("weak")
    # With fewer stronger corners, the weak ones fill the rest; a shorter list cuts them.
    kept, left = F.choose([*weak, *strong[:10]])
    assert len(kept) == 13 and [c.weak for c in kept[10:]] == [True] * 3 and left == []
    kept, left = F.choose([*weak, *strong[:4]], most=4)
    assert len(kept) == 4 and not any(c.weak for c in kept) and len(left) == 3


def test_the_report_names_only_the_stronger_corners_left_out(tmp_path: Path) -> None:
    # WF-01: a weak corner left out is not named beside the stronger ones left out, and
    # the sentence goes when none of those remain. The names here are made up.
    from bike_safety_ca.site import city_report

    city = _city(tmp_path)
    _with_months(city)
    held = F.facts(city, changes=F.street_changes(_changes(tmp_path, ELM), "town"))
    weak = {"name": "Quince Lane / Yew Court", "why": "rests on 1 crash", "weak": True}
    strong = {"name": "Larch Way / Rowan Place", "why": "below the first 4"}
    full = city_report.body({**held, "left_out": [weak, strong]}, "x")
    assert (
        "This intersection also had more bike crashes than similar intersections, but ranked"
        f" below the {len(held['entries'])} places listed: Larch Way / Rowan Place."
    ) in full
    assert "Quince Lane / Yew Court" not in full
    full = city_report.body({**held, "left_out": [weak]}, "x")
    assert "but ranked below the" not in full and "Quince Lane / Yew Court" not in full


def test_a_partial_briefing_says_its_patterns_are_the_full_reports(tmp_path: Path) -> None:
    # WF-02: past BRIEF_PLACES the briefing shows only some places, and the patterns,
    # taken over all the listed corners, are said of the full report's corners.
    from bike_safety_ca.site import city_report

    city = _city(tmp_path)
    _with_months(city)
    held = F.facts(city, changes=F.street_changes(_changes(tmp_path, ELM), "town"))
    assert held["patterns"]
    brief = city_report.briefing(held, "December 2026")
    assert "What the crashes at these intersections have in common" in brief
    assert "places listed are" in brief and "not only the places shown here" not in brief
    last = held["entries"][-1]
    extra = [
        {**last, "id": f"corner.9{n}", "place": len(held["entries"]) + n + 1}
        for n in range(city_report.BRIEF_PLACES + 1 - len(held["entries"]))
    ]
    brief = city_report.briefing({**held, "entries": [*held["entries"], *extra]}, "December 2026")
    assert "more place" in brief and "places listed are" not in brief
    # The opening counts every place, so it says they are the full report's.
    assert f"The full report lists {len(held['entries']) + len(extra)} places (" in (
        city_report.bare(brief)
    )
    assert "bike crashes at them from 2015 through November 2024." in brief
    assert "What the crashes at the full report's intersections have in common" in brief
    assert "places in the full report are" in brief
    assert "cover every place in the full report, not only the places shown here." in brief
    assert "<span>places in the full report" in brief and "places listed" not in brief


def test_the_briefing_keeps_the_reports_essentials(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    # #303: the two-page briefing beside the full report: its places with their counts,
    # next steps, limits, reporting notes and sources, and the full report named for the
    # rest; no pictures, so it stays short.
    from bike_safety_ca.site import city_report

    city = _city(tmp_path)
    _with_months(city)
    held = F.facts(city, changes=F.street_changes(_changes(tmp_path, ELM), "town"))
    note = "Police reporting appears to have fallen in 2024."
    page = city_report.briefing(held, "December 2026", ["Crash records: TIMS"], notes=[note])
    for entry in held["entries"]:
        assert html.escape(entry["name"]) in page
    first = held["entries"][0]["figures"]
    assert f"<b>{held['numbers'][first['bike_crashes']]['text']}</b> bike crashes" in page
    assert '<ul class="headline">' in page and "<img" not in page
    assert "<h2>Suggested next steps</h2>" in page and "<h2>Limits</h2>" in page
    assert "never reported to police" in page and note in page
    assert "<h2>Sources</h2><p>Crash records: TIMS</p>" in page
    # The full report is private: named, with no public address that would open nothing.
    assert "plans are in the full report.<br>" in page
    assert "safercorners.org/town/report" not in page
    assert 'href="https://safercorners.org/town/crash-map.html?view=unusual"' in page
    # A city whose route studies are of stations, not schools (San Francisco), is not
    # promised routes to school: both pointers to the full report say "estimated routes"
    # (the old places-to-watch line, now gone, named the studied destinations itself).
    assert "and the routes to school" not in page and "details, routes to school" not in page
    assert "the estimated walking and cycling routes, <a" in page
    # How sure each listing is, which the briefing's table leaves out, is pointed to.
    pointer = f"Each place's details, {city_report.CHANCE_CUT}, estimated routes and plans"
    assert pointer in city_report.settle(page)
    # Past its limit, the rest are counted and left to the full report.
    monkeypatch.setattr(city_report, "BRIEF_PLACES", 1)
    page = city_report.briefing(held, "December 2026")
    # Not in the list of places (the model's riskiest corners, after it, may name it).
    listed = page.split('<table class="places">')[1].split("</table>")[0]
    assert html.escape(held["entries"][1]["name"]) not in listed
    rest = len(held["entries"]) - 1
    assert f"{rest} more place{'' if rest == 1 else 's'} in the full report." in page
    # The full report offers the briefing at its top, and only when given its address.
    full = city_report.body(held, "December 2026", briefing_link="briefing.pdf")
    assert 'For a meeting, <a href="briefing.pdf">print the two-page briefing</a>' in full
    assert '<p class="sub briefing-link screen">' in full  # not on the report's print
    assert "two-page briefing" not in city_report.body(held, "December 2026")


@pytest.mark.skipif(
    not build.can_print(),
    reason="needs Chrome and pdftotext",
)
def test_a_long_briefing_still_prints_on_two_pages(tmp_path: Path) -> None:
    # #303: ten places with long names, all with high estimated school travel, and a
    # reporting note: the briefing still prints on two Letter pages, every name whole.
    from importlib import resources

    from bike_safety_ca.plan_items import pdf_pages
    from bike_safety_ca.site import city_report

    city = _city(tmp_path)
    _with_months(city)
    held = F.facts(city, changes=F.street_changes(_changes(tmp_path, ELM), "town"))
    model = held["entries"][0]
    long = "Foothill Expressway at the Fremont Avenue exit, near Miramonte Avenue"
    held["entries"] = [
        {
            **model,
            "id": f"corner.{n}",
            "place": n,
            "name": f"{long} ({n})",
            "routes": {
                **model.get("routes", {}),
                "heavy_children": True,
                "school_walk_trips": "walk210",
            },
        }
        for n in range(1, city_report.BRIEF_PLACES + 1)
    ]
    # RRS-03: with the band's map and every card's facts (a school count and a plan
    # line), the build cuts what it must and the briefing still prints on two pages.
    held["numbers"] = {**held["numbers"], "walk210": {"text": "210", "value": 210}}
    held["plan_lines"] = {
        "plan": {"plan": "Town Bicycle and Pedestrian Plan", "url": "https://example.org/p.pdf"},
        "entries": {},
    }
    note = "Police reporting appears to have fallen in 2023-2025. " * 3
    out = tmp_path / "site" / "town" / "report"
    out.mkdir(parents=True)
    style = Path(str(resources.files("bike_safety_ca.site").joinpath("style.css")))
    shutil.copy(style, tmp_path / "site" / "style.css")
    page = out / city_report.BRIEFING
    page.write_text(
        '<!DOCTYPE html><html><head><link rel="stylesheet" href="../../style.css"></head>'
        '<body><main class="report">'
        + city_report.briefing(
            held,
            "December 2026",
            ["Crash records: TIMS"],
            notes=[note],
            pictures={city_report.BAND_MAP: "stand-out-map.webp"},
        )
        + "</main></body></html>"
    )
    from PIL import Image

    Image.new("RGB", city_report.BAND_SIZE, "#ccc").save(out / "stand-out-map.webp")
    printed = build.print_briefing(page)  # stops past two pages
    text = " ".join(pdf_pages(printed))
    assert len(pdf_pages(printed)) <= build.BRIEF_PAGES
    for n in range(1, city_report.BRIEF_PLACES + 1):
        assert f"({n})" in text
    assert "Crash records: TIMS" in text


def test_the_briefing_fills_two_pages_where_it_can(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    # Geoff, 2026-12-13: a city with few places left the briefing half empty. Where
    # there is room it also has the lists the next steps name, each place's details and
    # picture, and the crash patterns; the build cuts them, last first, to fit two pages.
    from bike_safety_ca import plan_items
    from bike_safety_ca.site import build, city_report

    city = _city(tmp_path)
    _with_months(city)
    held = F.facts(city, changes=F.street_changes(_changes(tmp_path, ELM), "town"))
    first = next(x for x in held["entries"] if x["kind"] == "corner")
    first["street_notes"] = [{"text": "A made-up note.", "source": "https://example.org/n"}]
    pictures = {first["id"]: "corner-1.webp"}
    # BF-02: a riskiest corner on the city line says so, as in the full report.
    held["modelled_risk"][-1]["city_line"] = "On the boundary with Elsewhere."
    page = city_report.briefing(held, "December 2026", pictures=pictures)
    risk = page[page.index('<ol class="risk">') :]
    assert "On the boundary with Elsewhere.</li>" in risk[: risk.index("</ol>")]
    # ("watch" went with the places to watch, Geoff 2026-12-20.)
    assert city_report.filled(page) == [
        "risk",
        "patterns",
        "placenotes",  # the map number under a count, last of the parts
        "count",
        "names",
    ]
    assert "Places to watch" not in page
    # How the places are ordered, the 2-crash one after the others, said plainly where
    # the list is (Geoff, 2026-12-19 and 2026-12-20).
    # Cut to two sentences (coordinator, 2026-12-20); the order among those on 2 crashes
    # is said where they start in the full report (``few_lead``).
    assert "Places with 2 bike crashes or fewer come last" in page
    assert "The model's estimate for this intersection" in page
    # The lists come before the next steps that name them.
    assert page.index('<ol class="risk">') < page.index("<h2>Suggested next steps</h2>")
    # On screen, the full report a click away.
    assert '<a href="index.html">read the full report</a>' in page
    # Each place's picture and kept notes are the full report's: the table has no room.
    assert "A made-up note." not in page and "corner-1.webp" not in page
    # Cutting one part removes every copy of it; cutting all leaves the plain briefing.
    assert "<!--fill:patterns-->" not in city_report.unfill(page, "patterns")
    assert '<ol class="risk">' in city_report.unfill(page, "patterns")
    plain = city_report.unfill(page)
    assert city_report.filled(plain) == [] and "<!--" not in plain
    assert "<h2>Suggested next steps</h2>" in plain
    # The build keeps each part in turn that still fits with those kept before: a long
    # part that does not fit leaves room for a later, shorter one.
    target = tmp_path / city_report.BRIEFING
    target.write_text(page)
    printed = tmp_path / city_report.BRIEFING_PDF

    def print_url(_url: str, out: Path) -> Path:  # the "print" is the page as it stands
        out.write_text(target.read_text())
        return out

    monkeypatch.setattr(build.pdf, "print_url", print_url)
    size = {"risk": 5, "patterns": 1, "placenotes": 0, "count": 0, "names": 0}
    room = {"left": 4}

    def counted(_path: Path) -> list[str]:
        used = sum(size[p] for p in city_report.filled(target.read_text()))
        return ["page"] * (3 if used > room["left"] else 2)

    monkeypatch.setattr(plan_items, "pdf_pages", counted)
    assert build.print_briefing(target) == printed
    assert city_report.filled(target.read_text()) == [
        "patterns",
        "placenotes",  # the map number under a count, last of the parts
        "count",
        "names",
    ]
    # BF-01: the print kept is the one measured to fit, matching the page (no reprint).
    assert printed.read_text() == target.read_text()
    # What could help stands in for what the listed intersections' crashes share where it
    # fits, and gives way to that where it does not.
    helped = {**held, "helps": {"briefing": "<section>What could help</section>"}}
    both = city_report.briefing(helped, "December 2026", pictures=pictures)
    assert {"patterns", "helps"} <= set(city_report.filled(both))
    for room["left"], size["helps"], said in ((4, 4, "helps"), (4, 5, "patterns")):
        target.write_text(both)
        build.print_briefing(target)
        shown = city_report.filled(target.read_text())
        assert said in shown and len({"patterns", "helps"} & set(shown)) == 1
        assert {"placenotes", "count", "names"} <= set(shown)
    # All of them, when they fit.
    target.write_text(page)
    room["left"] = 99
    build.print_briefing(target)
    assert city_report.filled(target.read_text()) == city_report.filled(page)
    # Past two pages with none of them: the build stops.
    target.write_text(page)
    room["left"] = -1
    with pytest.raises(SystemExit, match="prints on 3 pages"):
        build.print_briefing(target)
    assert city_report.filled(target.read_text()) == []


def test_each_report_links_its_sources_with_their_addresses(tmp_path: Path) -> None:
    # Geoff, 2026-12-13: the short and long reports (and the residents') say where to
    # find each source, the address written out so a printed copy can be followed.
    from importlib import resources

    from bike_safety_ca.site import advocate_report as A
    from bike_safety_ca.site import build, city_report

    held = F.facts(_city(tmp_path))
    credits = [build.CRASH_CREDIT, build.OSM_CREDIT, "A source with no link."]
    links = build.SOURCE_LINKS
    pages = [
        city_report.body(held, "December 2026", credits=credits, links=links),
        city_report.briefing(held, "December 2026", credits, links=links),
        A.body(held, "December 2026", WHO, credits=credits, links=links),
    ]
    for page in pages:
        said = page[page.index("<h2>Sources</h2>") :]
        assert '<a href="https://tims.berkeley.edu/">tims.berkeley.edu</a>' in said
        assert '<a href="https://data.ca.gov/dataset/ccrs">data.ca.gov/dataset/ccrs</a>' in said
        assert ">openstreetmap.org/copyright</a>)" in said
        assert "· A source with no link.</p>" in said
    # Without links, the credits alone, as before.
    assert city_report.sources_line(["A & B."]) == "A &amp; B."
    # A kept note's source shows its address on paper.
    style = Path(str(resources.files("bike_safety_ca.site").joinpath("style.css"))).read_text()
    assert '.report .context a::after { content: " (" attr(href) ")";' in style


def test_each_printed_report_has_a_qr_code_to_its_web_page(tmp_path: Path) -> None:
    # Geoff, 2026-12-13: a QR code on paper, top right of the first page, with a caption
    # and the address written out; the briefing's opens the full report, the full
    # report's and the residents' version's their own pages.
    import re
    from importlib import resources

    import segno

    from bike_safety_ca.site import advocate_report as A
    from bike_safety_ca.site import city_report

    held = F.facts(_city(tmp_path))
    # Reports are private, so each code opens the city's page, which is on the site.
    city_page = f"{city_report.SITE}/{held['city']['id']}/"
    pages = [
        (page, city_page, city_report.CITY_CODE)
        for page in (
            city_report.briefing(held, "December 2026", []),
            city_report.body(held, "December 2026"),
            A.body(held, "December 2026", WHO),
        )
    ]
    for page, url, caption in pages:
        assert page.count('<figure class="qr"') == 1
        # The figure leads the band, so it floats to the right of the title.
        assert '<div class="band"><figure class="qr"' in page
        figure = page[page.index('<figure class="qr"') : page.index("</figure>")]
        # The code holds this page's address: the same modules segno draws for it.
        drawn = re.search(r'stroke="#000" d="([^"]+)"', figure)
        assert drawn is not None
        assert f'd="{drawn.group(1)}"' in segno.make(url, error="m").svg_inline(border=2)
        bare = url.removeprefix("https://").rstrip("/")
        said = page[page.index("<figcaption>") : page.index("</figcaption>")]
        assert said.startswith(f"<figcaption>{html.escape(caption)}<br>")
        assert re.sub(r"<[^>]+>", "", said.split("<br>")[1]) == bare
        # The address breaks only after a slash.
        assert '<span class="nowrap">safercorners.org</span>/<wbr>' in said
    # On paper only: hidden at the top level, shown inside the print rules (indented).
    style = Path(str(resources.files("bike_safety_ca.site").joinpath("style.css"))).read_text()
    assert "\n.report .band figure.qr { display: none; }" in style
    assert "\n  .report .band figure.qr { display: block; float: right;" in style


def test_the_shared_patterns_say_their_order_and_lead_with_the_corners(tmp_path: Path) -> None:
    # Geoff, 2026-12-13: the patterns are in order of the corners sharing each, but each
    # line led with its crashes, so a pattern with more crashes below one with fewer
    # looked out of place. The intro says the order, and each line leads with corners.
    from bike_safety_ca.site import city_report

    held = F.facts(_city(tmp_path))
    figures = {
        "patterns.total_crashes": (16, "16"),
        "p1.corners": (4, "4"),
        "p1.crashes": (4, "4"),
        "p1.share": (0.25, "25%"),
        "p2.corners": (3, "3"),
        "p2.crashes": (6, "6"),
        "p2.share": (0.375, "38%"),
        "patterns.left": (0, "0"),
    }
    for k, (v, t) in figures.items():
        held["numbers"][k] = {"value": v, "text": t}
    held["patterns"] = [
        {
            "label": "9 am to 3 pm",
            "corners": "p1.corners",
            "crashes": "p1.crashes",
            "share": "p1.share",
        },
        {
            "label": "6 to 9 am",
            "corners": "p2.corners",
            "crashes": "p2.crashes",
            "share": "p2.share",
        },
    ]
    shown = city_report._patterns(city_report.Facts(held))
    # Geoff (2026-12-20): the intro says first what the section is, then the order in
    # one short sentence; the tie order is left to the list itself.
    # Report-wording pass (2026-12-20): "patterns shared by" for "things that ... share".
    assert (
        shown.count("These are patterns shared by the bike crashes at several of the listed") == 1
    )
    assert "The one found at the most intersections comes first." in shown
    assert (
        # Of the 6 listed intersections: the 2-crash corner is one since 2026-12-20.
        "<li><strong>9 am to 3 pm</strong>: at 4 of the 6 intersections, in 4 of the 16 bike"
        " crashes (25%).</li><li><strong>6 to 9 am</strong>: at 3 of the 6 intersections,"
        " in 6 of the 16 bike crashes (38%).</li>"
    ) in shown


def test_a_places_trips_and_school_trips_never_add_modes(tmp_path: Path) -> None:
    # Geoff, 2026-12-14: the route studies model the same people walking and cycling, and
    # once for each destination near them, so neither is added up. A place's trips are
    # the most people on routes to one destination in one mode, its school count the
    # mode with more; where only schools were studied, the school count alone is said.
    from bike_safety_ca.site import city_report

    held = F.facts(_city(tmp_path))
    # (The places to watch, with their rule, order and trips line, are gone since Geoff's
    # 2026-12-20 "match the site's order": a 2-crash corner is a place, checked as one.)
    assert "watch_rule" not in held and "watch_order" not in held
    one = next(x for x in held["entries"] if x["kind"] == "corner")
    figures = {"trips": 180, "school_trips": 162, "walk": 70, "bike": 162}
    for k, v in figures.items():
        held["numbers"][f"one.{k}"] = {"value": v, "text": f"{v:,}"}
    one |= {
        "trips": "one.trips",
        "trips_mode": "walking",
        "trips_to": ["Main Street"],
        "destination_kinds": ["downtown"],
    }
    one["routes"] = {
        "heavy_children": True,
        "school_trips": "one.school_trips",
        "school_mode": "cycling",
        "school_walk_trips": "one.walk",
        "school_bike_trips": "one.bike",
        "schools": ["Elm Elementary School"],
    }

    def card_of(page: str) -> str:
        card = page[
            page.rindex(
                f">{html.escape(one['name'])}<",
                0,
                page.index("</ol>", page.index('<ol class="corners">')),
            ) :
        ]
        return card[: card.index("</div></li>")]

    page = city_report.body(held, "December 2026")
    badge = (
        "<strong>Estimated busy school route.</strong> The cycling routes to school of an"
        " estimated 162 students pass through this intersection each school day."
    )
    trips = (
        "At least 180 people's estimated walking routes to Main Street pass through this"
        " intersection each day"
    )
    card = card_of(page)
    assert badge in card and trips + "." in card
    assert "On estimated routes to Elm Elementary." in card
    assert "232" not in card and "walking and cycling" not in card
    assert "trips in all" not in card and "70" not in card
    # Where schools are all that was studied, the school count says it on a card.
    one |= {"destination_kinds": ["school"], "trips_to": ["Elm Elementary School"]}
    card = card_of(city_report.body(held, "December 2026"))
    assert badge in card and "180" not in card
    # Below the badge, the mode with more is said, with the schools.
    one["destination_kinds"] = ["downtown"]
    one["routes"] = {
        "school_walk_trips": one["routes"]["school_walk_trips"],
        "school_bike_trips": one["routes"]["school_bike_trips"],
        "schools": ["Elm Elementary School"],
    }
    page = city_report.body(held, "December 2026")
    assert (
        "On estimated routes to Elm Elementary. Up to about 162 students' cycling routes to school"
        " pass through this intersection each school day."
    ) in page
    # TO-01: a corridor whose trips and school count are from different corners keeps
    # both, each with its corner, even where schools are all studied.
    corridor = next(x for x in held["entries"] if x["kind"] == "corridor")
    held["numbers"]["c.trips"] = {"value": 64, "text": "64"}
    held["numbers"]["c.walk"] = {"value": 62, "text": "62"}
    corridor |= {
        "trips": "c.trips",
        "trips_mode": "cycling",
        "trips_to": ["Elm Elementary School"],
        "destination_kinds": ["school"],
        "trips_corner": "A St / B St",
    }
    corridor["routes"] = {
        "school_walk_trips": "c.walk",
        "school_corner": "C St / D St",
        "schools": ["Elm Elementary School"],
    }
    page = city_report.body(held, "December 2026")
    assert (
        "At least 64 people's estimated cycling routes to Elm Elementary School pass through"
        " A St / B St each day"
    ) in page
    assert "Up to about 62 students' walking routes to school pass through C St / D St" in page
    # At one corner, where only schools were studied, the school count alone.
    corridor["routes"]["school_corner"] = "A St / B St"
    page = city_report.body(held, "December 2026")
    assert "Up to about 62 students' walking routes to school pass through A St / B St" in page
    assert "At least 64 people's" not in page
    # A group of stations each home goes to the nearest of is counted, where many.
    corridor |= {"trips_to": ["A", "B", "C", "D"], "destination_kinds": ["station"]}
    page = city_report.body(held, "December 2026")
    assert "At least 64 people's estimated cycling routes to 4 stations pass through" in page


def test_the_report_page_is_written_from_the_facts_alone(tmp_path: Path) -> None:
    from bike_safety_ca.site import city_report

    city = _city(tmp_path)
    _with_months(city)
    held = F.facts(city, changes=F.street_changes(_changes(tmp_path, ELM), "town"))
    page = city_report.body(held, "December 2026", {"corner.2": "corner-2.webp"})
    for entry in held["entries"]:
        assert html.escape(entry["name"]) in page
    assert 'src="corner-2.webp"' in page
    # Figures appear in the facts' own words.
    first = held["entries"][0]["figures"]
    # The counts as a row of figures; the corner with a serious or fatal crash marked.
    # The bike crashes are said once at the place and once in the table at the top
    # (Geoff, 2026-12-22).
    crashes = held["numbers"][first["bike_crashes"]]["text"]
    assert page.count(f"<b>{crashes}</b> bike crashes") == 2
    assert 'class="corner severe"' in page and '<b class="sev">' in page
    # The first page's headline figures are the facts' own.
    listed = held["numbers"]["city.listed_bike_crashes"]
    assert listed["value"] == sum(
        held["numbers"][x["figures"]["bike_crashes"]]["value"] for x in held["entries"]
    )
    assert f"<li><b>{listed['text']}</b><span>bike crashes at them</span></li>" in page
    severe = held["numbers"]["city.listed_severe_crashes"]["text"]
    assert f'<li class="sev"><b>{severe}</b><span>serious or fatal</span></li>' in page
    # CRD-01: places as the cards number them, a corridor one place.
    places = held["numbers"]["city.listed_places"]
    assert places["value"] == len(held["entries"]) < held["numbers"]["city.listed"]["value"]
    # Its corridor groups intersections, so the intersections are counted too.
    corners = held["numbers"]["city.listed"]["text"]
    assert (
        f"<li><b>{places['text']}</b><span>places listed ({corners} intersections)</span></li>"
        in page
    )
    # CRD-03: without the severity figure no other tile is marked.
    trimmed = {**held, "numbers": dict(held["numbers"])}
    del trimmed["numbers"]["city.listed_severe_crashes"]
    assert 'class="sev"><b>' not in city_report._headline(city_report.Facts(trimmed))
    # The 2-crash corner is a numbered place now, with its caveat (Geoff, 2026-12-20).
    assert "Places to watch" not in page and "Ash Street / Birch Street" in page
    # Its caveat as a tag (coordinator, 2026-12-20), and the lead-in before it.
    assert 'Only <b>2</b> bike crashes: <span class="few">too few to be sure</span>' in page
    assert '<li class="lead">Place 4 had only 2 bike crashes: too few to be sure.</li>' in page
    assert "Changed recently." in page and "planned date" in page
    assert "Too few crashes to tell" not in page  # no counts, so nothing to caution
    # The school routes are said on each card, so there is no section of them.
    routed = city_report.body(held, "December 2026", has_routes=True)
    assert "Children's routes" not in page and "Children's routes" not in routed
    # What the crashes have in common is said in "What could help", with what to do about
    # it, and no longer in a section of its own (the briefing keeps it where that is left out).
    assert "What the crashes at these intersections have in common" not in page
    assert '<section class="patterns">' not in page
    # The rule says it (report-wording pass, 2026-12-20: the limits' own bullet repeated it).
    assert "compared with each other, never with other cities" in page
    # CRP-02: a corridor's typical count is its corners' together, over the ranking years.
    assert held["entries"][0]["kind"] == "corridor"
    assert "Similar intersections would have about " in page
    assert "Similar intersections would usually have " in page and " in total." in page
    # One lead line: the count and the typical count over the same years, no first and
    # latest years, and no second sentence of the period.
    assert "First in" not in page and "of records from" not in page
    # An estimated busy school route (modeled school trips) is the badge, on a corner's card
    # the all-trip count is said without one. The badge never says
    # children use the corner, and "estimated" comes before the count (#304).
    routes = held["entries"][0].setdefault("routes", {})
    # A count at or over SHOWN_TRIPS, so given (a crash count stood in before the floor).
    trips = held["numbers"][held["entries"][-1]["figures"]["bike_crashes"]]
    held["numbers"]["test.trips"] = {**trips, "value": 60, "text": "60"}
    routes |= {"heavy_children": True, "school_trips": "test.trips"}
    held["entries"][0]["trips"] = "test.trips"
    shown = city_report.body(held, "December 2026")
    badge = shown[shown.index("<strong>Estimated busy school route.</strong>") :]
    assert badge.startswith("<strong>Estimated busy school route.</strong> An estimated ")
    # TC-02: facts from before the count was one mode's held both modes added, which
    # can count a student twice: trips, in the words they were given with.
    assert (
        "walking and cycling trips to school pass through this intersection each school day."
    ) in badge
    assert "students" not in badge[: badge.index("</p>")]
    assert "trips in all pass through this intersection each day" in shown
    assert "used by children" not in shown
    assert "Estimated busy school route.</a>" not in shown  # no map named
    # With the map that shows most of its school trips, the badge links to it there.
    held["route_studies"] = [{"study": "Town schools", "page": "routes-town-schools/map.html"}]
    routes["school_map"] = {
        "study": "Town schools",
        "run": "walk-child",
        "lat": 37.4,
        "lon": -122.1,
    }
    shown = city_report.body(held, "December 2026")
    assert (
        '/routes-town-schools/map.html#37.40000,-122.10000,17,walk-child,">'
        "Estimated busy school route.</a></strong>"
    ) in shown
    assert "See the routes to school" not in shown  # the words themselves link (Geoff)
    del routes["school_map"]
    # Below the mark, or with no route data at all, there is no badge.
    routes["heavy_children"] = False
    assert "Estimated busy school route.</" not in city_report.body(held, "December 2026")
    held["entries"][0]["routes"] = {}
    assert "Estimated busy school route.</" not in city_report.body(held, "December 2026")
    routes = held["entries"][0]["routes"]
    # (The places to watch, with their own badge, site-visit step and route lines, are
    # gone, Geoff 2026-12-20; their route lines are a place's, checked here on one.)
    # RW-01: a route finding starts with what was found.
    routes["priority_places"] = [
        {"study": "s", "mode": "bike", "tag": "W9", "where": None, "why": "busy"}
    ]
    found = city_report.body(held, "December 2026")
    assert "A priority place for cycling: busy. (s route study)" in found
    assert "The route study s marks" not in found
    routes["priority_places"] = []
    # RW-02: a barrier on an unnamed street is named without its road class.
    routes["barriers"] = [
        {
            "study": "s",
            "mode": "bike",
            "key": "bike_lane",
            "rank": 1,
            "treatment": "bike lane",
            "along": True,
            "label": "unnamed secondary link (Elm Avenue to Jay Street)",
            "helped": held["entries"][-1]["figures"]["bike_crashes"],
        }
    ]
    lane = city_report.body(held, "December 2026")
    assert (
        "The s route study estimates that a bike lane on the street between Elm Avenue"
        " and Jay Street would make cycling routes easier for"
    ) in lane
    assert "secondary link" not in lane
    routes["barriers"] = []
    # CRP-01: patterns are counted in corners, not places.
    if held["patterns"]:
        # The intersections lead each line ("at 4 of the 5 intersections, in ..."), Geoff
        # 2026-12-13. Six: the 2-crash corner is listed too since 2026-12-20.
        shared = city_report.briefing(held, "December 2026")
        assert " of the 6 intersections, in " in shared and "listed places" not in shared
    # CRP-04: a priority place with its optional words missing still renders.
    held["entries"][0]["routes"]["priority_places"] = [
        {"study": None, "mode": "bike", "tag": "S1", "where": None, "why": None}
    ]
    assert "The route study marks a priority place for cycling." in city_report.body(
        held, "December 2026"
    )
    # CRF-06: words of blanks are no words; with no link either, nothing is bracketed.
    held["entries"][0]["routes"]["priority_places"] = [
        {"study": None, "mode": "bike", "tag": "S1", "where": "   ", "why": None}
    ]
    assert "The route study marks a priority place for cycling." in city_report.body(
        held, "December 2026"
    )
    # Two places in one study with no location but distinct tags are both said.
    held["entries"][0]["routes"]["priority_places"] = [
        {"study": "s", "mode": "bike", "tag": tag, "where": None, "why": "busy"}
        for tag in ("W1", "W2")
    ]
    both = city_report.body(held, "December 2026")
    assert both.count("A priority place for cycling: busy. (") == 2
    assert "W1" not in both and "W2" not in both
    # More patterns than shown: the page gives the count the facts hold.
    one = {
        "id": "pattern.x",
        "kind": "k",
        "label": "dusk",
        "corners": "c",
        "crashes": "c",
        "share": "s",
        "at": [],
    }
    held["numbers"].update(
        {
            "c": {"value": 3, "text": "3"},
            "s": {"value": 0.5, "text": "50%"},
            "patterns.left": {"value": 3, "text": "3"},
        }
    )
    # (The briefing's list: the full report's went to "What could help".)
    held["patterns"] = [one] * (city_report.PATTERNS + 3)
    page = city_report.briefing(held, "December 2026")
    assert page.count("<strong>Dusk</strong>") == city_report.PATTERNS
    assert "3 more patterns were found. They are not listed here." in page
    held["patterns"] = [one] * (city_report.PATTERNS + 1)
    held["numbers"]["patterns.left"] = {"value": 1, "text": "1"}
    assert "1 more pattern was found. It is not listed here." in city_report.briefing(
        held, "December 2026"
    )
    held["patterns"] = [one] * city_report.PATTERNS
    assert "not listed here" not in city_report.briefing(held, "December 2026")
    # A figure the facts do not hold is an error, never a number made up on the page.
    del held["numbers"][first["bike_crashes"]]
    with pytest.raises(KeyError, match="the facts hold no figure"):
        city_report.body(held, "December 2026")


def test_facts_and_page_say_what_is_mapped_and_how_old_the_map_is(tmp_path: Path) -> None:
    from bike_safety_ca.site import city_report

    city = _city(tmp_path)
    plain = F.facts(city)
    assert plain["osm_facilities"] is None
    assert "existing" not in plain["entries"][0]["corners"][0]
    assert "OpenStreetMap as of" not in city_report.body(plain, "December 2026")
    first = plain["entries"][0]["corners"][0]
    lat, lon = first["lat"], first["lon"]
    kx = 111_320.0 * math.cos(math.radians(lat))
    held = {
        "as_of": "2026-11-15",
        "source": "test.osm.pbf",
        "box": [lon - 1, lat - 1, lon + 1, lat + 1],
        "nodes": [
            {"id": 1, "lat": lat, "lon": lon + 10 / kx, "tags": {"highway": "traffic_signals"}},
            {"id": 2, "lat": lat, "lon": lon + 15 / kx, "tags": {"crossing": "zebra"}},
        ],
        "ways": [],
    }
    (city.folder / facilities.FILE).write_text(json.dumps(held))
    found = F.facts(city)
    assert found["osm_facilities"] == {
        "as_of": "2026-11-15",
        "within_m": facilities.NEAR_M,
        "source": "test.osm.pbf",
    }
    existing = found["entries"][0]["corners"][0]["existing"]
    assert existing["signal"]
    assert existing["marked_crossings"]
    page = city_report.body(found, "December 2026")
    assert "Already there, as mapped in OpenStreetMap (15 November 2026)" in page
    assert ": a traffic signal and marked crosswalks" in page
    # A corner with nothing mapped says only what the map does not show.
    # The distance in feet, rounded (30 m is 98 feet).
    assert facilities.NEAR_M == 30
    assert "maps no signal, all-way stop, marked crosswalk or bike lane within 100 feet" in page
    assert "OpenStreetMap as of 15 November 2026" in page
    # A cut covering only the corridor's first corner, with nothing mapped there: the
    # entry names that corner alone and makes no claim for the corridor as a whole.
    held["nodes"] = []
    held["box"] = [lon - 0.001, lat - 0.001, lon + 0.001, lat + 0.001]
    (city.folder / facilities.FILE).write_text(json.dumps(held))
    partial = F.facts(city)
    corridor = partial["entries"][0]
    assert corridor["kind"] == "corridor"
    assert [("existing" in c) for c in corridor["corners"]] == [True] + [False] * (
        len(corridor["corners"]) - 1
    )
    shown = city_report._existing(city_report.Facts(partial), corridor)
    assert "maps no signal" not in shown
    assert f"{html.escape(corridor['corners'][0]['name'])}: no signal" in shown


def test_route_findings_at_each_place_and_city_wide(tmp_path: Path) -> None:
    from bike_safety_ca.site import city_report

    found = F.facts(_city(tmp_path, (_study(tmp_path, screens=True),)))
    near = found["entries"][0]["routes"]["barriers"]
    # The corridor's two changes from the first bike model, each once though they reach
    # several of its corners; the second bike model's screen is never read.
    assert [(b["label"], b["run"], b["along"]) for b in near] == [
        ("Main Street (2 sections)", "bike-kid", True),
        ("Main Street and Oak Street", "bike-kid", False),
    ]
    assert found["numbers"][near[0]["helped"]]["value"] == 50
    # Ash / Birch (two crashes) is the last place since 2026-12-20, no longer watch.1.
    last = found["entries"][-1]
    assert last["routes"]["barriers"][0]["label"] == "Far Street and Elm Street"
    city = found["route_findings"]
    assert [p["tag"] for p in city["places"]] == ["C1"]
    # CRL-04: the corner reached, not only its corridor.
    assert city["places"][0]["near"] == [{"id": "corridor.1", "corner": "Main Street / Oak Street"}]
    # Each kind's best, most helped first: the second-ranked lane is left out.
    assert [b["label"] for b in city["barriers"]] == [
        "Main Street (2 sections)",
        "Main Street and Oak Street",
        "Far Street and Elm Street",
    ]
    assert [n["id"] for n in city["barriers"][2]["near"]] == [last["id"]]
    assert found["route_studies"] == [
        {"study": "Town schools", "page": "routes-town-schools/map.html"}
    ]
    page = city_report.body(found, "December 2026", has_routes=True)
    # Full addresses on the published site, so a saved PDF's links work; on paper, the
    # one address printed is the crash map's with the stand-out corners shown.
    assert "../crash-map.html" not in page and 'href="../' not in page
    printed = "safercorners.org/town/crash-map.html?view=unusual"
    assert f">{printed}</a>" in page
    assert 'href="https://safercorners.org/town/crash-map.html?corner=37.' in page
    lane = (
        "https://safercorners.org/town/routes-town-schools/map.html"
        "#37.00000,-122.00200,17,bike-kid,b:bike_lane:1"
    )
    assert f'href="{lane}"' in page
    assert "estimates that a bike lane on <a" in page and "estimates that a signal at <a" in page
    # A crossing is said in plain words, "at" the place, linked to the study's map.
    assert "A difficult crossing at <a" in page
    assert ">Main Street and Oak Street</a>" in page
    assert "A difficult crossing is one that scores 3 or more points in the study." in page
    assert "What the route studies found" in page
    # "Modeled, not counted" once in the limits, and "modeled" at the head of the table's
    # students (Geoff, 2026-12-22), not at each place (Geoff, 2026-12-19).
    assert page.count("modeled, not counted") == 1
    # The students are on each place's card, right after a table that left them out.
    assert "Students a day" not in page
    limits = page[page.index("<h2>How the list was made, and its limits</h2>") :]
    assert "modeled, not counted" in limits
    # Place 4: Ash / Birch, listed since 2026-12-20 (it was place to watch 1).
    assert '<span class="at">At place 4.</span></li>' in page
    # City-wide, grouped under the study's name: each line starts with what it found.
    assert '<h3>Town schools</h3><ul class="findings"><li>A difficult crossing at <a' in page
    assert "At place 1 (Main Street / Oak Street).</span></li>" in page
    # The briefing lists the same findings, naming places the same way, without the
    # scoring rules (left to the full report).
    brief = city_report.briefing(found, "December 2026")
    assert "findings" in city_report.filled(brief)
    assert '<h3>Town schools</h3><ul class="findings"><li>A difficult crossing at <a' in brief
    assert "At place 1 (Main Street / Oak Street)." in brief and "At place 4." in brief
    assert "scores 3 or more points" not in brief


def test_a_crossing_already_mapped_is_said(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    from bike_safety_ca.site import city_report

    mapped = {
        "signal": False,
        "all_way_stop": False,
        "marked_crossings": True,
        "signal_crossings": 0,
        "bike_lanes": ["Main Street"],
        "unnamed_bike_lanes": False,
        "shared_lanes": [],
        "bike_paths": [],
    }
    monkeypatch.setattr(F, "_existing", lambda osm, lat, lon: mapped)
    numbers = F.Numbers()
    walk = {
        "study": "s",
        "mode": "walk",
        "run": "walk-child",
        "label": "A and B",
        "treatment": "marked crosswalk",
        "key": "crosswalk",
        "rank": 1,
        "helped": 8.0,
        "at": (37.0, -122.0),
        "lines": [],
        "points": [(37.0, -122.0)],
    }
    assert F._barrier(numbers, "b.1", walk, {})["already"] is True
    signal = {**walk, "key": "signal", "treatment": "signal or crossing beacon"}
    assert F._barrier(numbers, "b.2", signal, {})["already"] is False
    place = {
        "study": "s",
        "mode": "walk",
        "run": "walk-child",
        "where": "A and B",
        "lat": 37.0,
        "lon": -122.0,
        "people": 4,
    }
    said = F._place(
        numbers, "p.1", {**place, "tag": "C1", "why": "no marked crosswalk on the map"}, {}
    )
    assert said["already"] is True
    # A crossing flagged for its traffic alone is not answered by a crosswalk.
    busy = F._place(numbers, "p.2", {**place, "tag": "C2", "why": "4 or more lanes to cross"}, {})
    # A walking crossing flagged for its traffic alone records what is mapped too, so the
    # report can say "even with marked crosswalks there"; it stays priority.
    assert busy["already"] is True
    assert F.still_priority({**place, "tag": "C2", "why": "4 or more lanes to cross (+3)"}, {})
    held = {
        "city": {"id": "town"},
        "numbers": numbers.held,
        "osm_facilities": {"as_of": "2026-11-15", "within_m": 30.0},
    }
    text = city_report._barrier(city_report.Facts(held), F._barrier(numbers, "b.3", walk, {}))
    # Only what is mapped for crossing, not the bike lanes there.
    assert "already maps marked crosswalks there. Check on site" in text
    assert "bike lanes" not in text
    # A place the study says has no crosswalk, where the map shows one: the study's claim
    # is dropped, its other reasons kept, and the two claims are never printed together.
    facts = city_report.Facts(held)
    why = (
        "crossing A Road: 10,000 vehicles a day (+2); no marked crosswalk on the map (+1); 4 lanes"
    )
    both = F._place(numbers, "p.4", {**place, "tag": "C4", "why": why}, {})
    line = city_report._place(facts, both)
    assert "no marked crosswalk" not in line
    assert (
        "finds a difficult crossing at A and B. People walking across A Road face 10,000 vehicles"
        " a day and 4 lanes, even with marked crosswalks there (OpenStreetMap," in line
    )
    # Beacons from a local report carry their own source, apart from OpenStreetMap's.
    local = {"beacon_crossings": "local", "beacon_button": True, "beacon_source": "a resident"}
    lit = {**both, "existing": {**both["existing"], **local}}
    line = city_report._place(facts, lit)
    assert (
        "even with marked crosswalks there (OpenStreetMap, 15 November 2026) that a local"
        " report (a resident) says have push-button flashing beacons (not yet in"
        " OpenStreetMap)" in line
    )
    # With no other reason, the finding is left for a check on site.
    line = city_report._place(facts, said)
    assert "no marked crosswalk" not in line
    assert "maps marked crosswalks there. Check on site." in line
    # RWB-04: local beacons keep their source there too.
    line = city_report._place(facts, {**said, "existing": {**said["existing"], **local}})
    assert (
        "maps marked crosswalks there that a local report (a resident) says have push-button"
        " flashing beacons (not yet in OpenStreetMap). Check on site." in line
    )
    # CRF-12: a location prefix alone is no reason.
    w = "crossing A Road: no marked crosswalk on the map (+1)"
    line = city_report._place(facts, F._place(numbers, "p.5", {**place, "tag": "C5", "why": w}, {}))
    assert "difficult crossing at A and B. OpenStreetMap" in line and "Check on site" in line
    w += "; 4 lanes"
    line = city_report._place(facts, F._place(numbers, "p.6", {**place, "tag": "C6", "why": w}, {}))
    assert "People walking across A Road face 4 lanes, even with" in line
    # Where no crosswalk is mapped, the study's words stay, plainly.
    unmapped = {
        **F._place(numbers, "p.9", {**place, "tag": "C9", "why": why}, {}),
        "already": False,
    }
    line = city_report._place(facts, unmapped)
    assert (
        "face 10,000 vehicles a day and 4 lanes. The map shows no marked crosswalk there." in line
    )
    # CRF-13: the study's words are matched whatever their case.
    w = "No marked crosswalk on the map (+1); 4 lanes"
    upper = F._place(numbers, "p.7", {**place, "tag": "C7", "why": w}, {})
    assert upper["already"] is True
    line = city_report._place(facts, upper)
    assert "marked crosswalk on the map" not in line and "People walking here face 4 lanes" in line
    # CRF-15: a crossing mapped at a signal, with no signal node, answers it as well.
    mapped.update(marked_crossings=False, signal_crossings=1)
    at_signal = F._place(numbers, "p.8", {**place, "tag": "C8", "why": w}, {})
    assert at_signal["already"] is True
    line = city_report._place(facts, at_signal)
    assert "even with crossings at the signal there" in line
    assert "marked crosswalk on" not in line


def test_barrier_screen_missing_or_unreadable(tmp_path: Path) -> None:
    site = _study(tmp_path, screens=True)
    study = {**json.loads((site / "site.json").read_text()), "_folder": site}
    runs = {"bike": "bike-kid"}
    assert len(F.barriers(study, runs)) == 3
    (site / "map.html").write_text('<script id="map-data">\nconst D={"runs": [;</script>')
    assert F.barriers(study, runs) == []
    (site / "map.html").unlink()
    assert F.barriers(study, runs) == []
    assert F.barriers({"_folder": site}, runs) == []


def test_reaches_measures_to_the_line_not_its_ends() -> None:
    item = {"points": [], "lines": [[(37.0, -122.01), (37.0, -121.99)]]}
    assert F.reaches(item, (37.0002, -122.0))  # about 22 m off the middle
    assert not F.reaches(item, (37.0004, -122.0))  # about 44 m off


def test_city_wide_places_are_each_studys_first_by_kind_and_mode(tmp_path: Path) -> None:
    def place(mode: str, tag: str, people: int = 20) -> dict[str, Any]:
        return {
            "mode": mode,
            "tag": tag,
            "where": tag,
            "why": "",
            "people": people,
            "at": [37.0, -122.0],
        }

    # A study can list all its walking places before its cycling ones. One on fewer than
    # SHOWN_TRIPS people's routes is not listed, and the next takes its turn.
    priority = [
        place("walk", "C0", F.SHOWN_TRIPS - 1),
        place("walk", "C1"),
        place("walk", "C2"),
        place("walk", "S1"),
        place("bike", "C1"),
    ]
    study = {"study": "s", "priority": priority, "_folder": tmp_path / "site"}
    found = F.route_findings(F.Numbers(), [study], None, [])
    assert [(p["mode"], p["tag"]) for p in found["places"]] == [
        ("walk", "C1"),
        ("walk", "S1"),
        ("bike", "C1"),
    ]
    # C0, the study's first, serves too few people: the section says it gives the
    # highest-ranked on enough people's routes, and the cap on changes (R2C-10).
    rule = found["rule"]
    assert "highest-ranked crossing and street for walking and for cycling" in rule
    assert f"at least {F.SHOWN_TRIPS} people" in rule and f"up to {F.TOP_BARRIERS} changes" in rule
    assert found["barriers"] == []


def _export(tmp: Path, runs: Any, manifest: bool = True) -> dict[str, Any]:
    """A study dict whose route map page carries ``runs`` (raw JSON text when a str)."""
    site = _study(tmp, screens=True)
    if not manifest:
        (site.parent / "manifest.json").unlink()
    text = runs if isinstance(runs, str) else json.dumps({"runs": runs})
    (site / "map.html").write_text('<script id="map-data">\nconst D=' + text + ";</script>")
    return {**json.loads((site / "site.json").read_text()), "_folder": site}


@pytest.mark.parametrize(
    "runs",
    [
        '{"runs": null}',
        [{"id": "bike-kid", "screen": [{"rank": 1, "points": [["x", 1]]}]}],
        [{"id": "bike-kid", "screen": [{"rank": 1, "lines": 5}]}],
        [{"id": "bike-kid", "screen": ["not an entry"]}],
        [{"id": "bike-kid", "screen": {"not": "a list"}}],
        ["not a run"],
        # Values the JSON decoder accepts that are no amount or place.
        '{"runs": [{"id": "bike-kid", "screen": [{"rank": 1e999, "points": [[37, -122]]}]}]}',
        '{"runs": [{"id": "bike-kid", "screen": [{"rank": 1, "helped": 1e999, "points": [[37, -122]]}]}]}',
        [{"id": "bike-kid", "screen": [{"rank": 1, "helped": "NaN", "points": [[37, -122]]}]}],
        [{"id": "bike-kid", "screen": [{"rank": 1, "points": [["NaN", -122]]}]}],
    ],
)
def test_malformed_screen_drops_barriers_not_the_report(tmp_path: Path, runs: Any) -> None:
    # CRL-01
    assert F.barriers(_export(tmp_path, runs), {"bike": "bike-kid"}) == []


def test_unreadable_page_drops_barriers(tmp_path: Path) -> None:
    study = _export(tmp_path, [])
    (study["_folder"] / "map.html").write_bytes(b'<script id="map-data">const D={"runs": "\xff"}')
    assert F.barriers(study, {"bike": "bike-kid"}) == []


def test_map_found_by_name_as_the_site_finds_it(tmp_path: Path) -> None:
    # CRL-02: a path in files.map is read by its name in the export folder.
    study = {**_export(tmp_path, [{"id": "bike-kid", "screen": SCREENS["bike-kid"]}])}
    study["files"] = {"map": "previous-output/map.html"}
    assert len(F.barriers(study, {"bike": "bike-kid"})) == 3


def test_one_change_of_each_kind_per_study(tmp_path: Path) -> None:
    # CRL-03: a walking and a cycling crosswalk are one kind: the more helped is kept.
    def spot(key: str, helped: float) -> dict[str, Any]:
        return _screen(f"{key} {helped}", key, 1, helped, points=[[37.0, -122.0]])

    runs = [
        {"id": "walk-child", "screen": [spot("crosswalk", 90.0)]},
        {
            "id": "bike-kid",
            "screen": [
                spot("crosswalk", 100.0),
                spot("bike_lane", 80.0),
                spot("signal", 70.0),
                spot("path", 60.0),
            ],
        },
    ]
    found = F.route_findings(F.Numbers(), [_export(tmp_path, runs)], None, [])
    assert [b["label"] for b in found["barriers"]] == [
        "crosswalk 100.0",
        "bike_lane 80.0",
        "signal 70.0",
        "path 60.0",
    ]


def test_mode_from_the_run_id_without_a_manifest(tmp_path: Path) -> None:
    # CRL-06, round 2: runs that do not repeat their mode.
    runs = [{"id": "walk-child"}, {"id": "bike-kid@10"}, {"id": "bike-kid"}, {"id": "car-x"}]
    assert F.first_runs(_export(tmp_path, runs, manifest=False)) == {
        "walk": "walk-child",
        "bike": "bike-kid",
    }


def test_runs_from_the_map_without_a_manifest(tmp_path: Path) -> None:
    # CRL-06: each mode's first full-length run on the map.
    runs = [
        {"id": "walk-a", "mode": "walk"},
        {"id": "bike-b@10", "mode": "bike"},
        {"id": "bike-b", "mode": "bike"},
        {"id": "bike-c", "mode": "bike"},
    ]
    assert F.first_runs(_export(tmp_path, runs, manifest=False)) == {
        "walk": "walk-a",
        "bike": "bike-b",
    }


def test_a_walking_and_a_cycling_place_are_both_said(tmp_path: Path) -> None:
    # CRL-05
    from bike_safety_ca.site import city_report

    found = F.facts(_city(tmp_path, (_study(tmp_path, screens=True),)))
    one = {
        "study": "s",
        "tag": "C1",
        "where": "A and B",
        "why": "busy",
        "lat": 37.0,
        "lon": -122.0,
        "kind": "crossing",
    }
    found["entries"][0]["routes"]["priority_places"] = [
        {**one, "mode": "walk", "run": "walk-child"},
        {**one, "mode": "bike", "run": "bike-kid"},
    ]
    page = city_report.body(found, "December 2026")
    assert "People walking here face busy" in page and "People cycling here face busy" in page


def test_two_places_with_the_same_words_are_both_said(tmp_path: Path) -> None:
    # CRL-05, round 2: told apart by where they are; one place met again is said once.
    from bike_safety_ca.site import city_report

    found = F.facts(_city(tmp_path, (_study(tmp_path, screens=True),)))
    one = {
        "study": "Town schools",
        "mode": "bike",
        "run": "bike-kid",
        "where": "Main Street",
        "why": "busy",
        "kind": "street",
    }
    found["entries"][0]["routes"]["priority_places"] = [
        {**one, "tag": "S1", "lat": 37.0, "lon": -122.002},
        {**one, "tag": "S1", "lat": 37.0, "lon": -122.002},
        {**one, "tag": "S2", "lat": 37.0, "lon": -122.004},
    ]
    page = city_report.body(found, "December 2026")
    # The tags are left off the page (they mean nothing off the study's map), so the
    # two spots read alike and are told apart by where their links open. (The facts
    # file merges alike stretches; these are set on the page's input directly.)
    assert page.count("A difficult street for cycling on <a") == 2
    assert page.count(',bike-kid,S1"') == 1 and page.count(',bike-kid,S2"') == 1


def test_a_crossing_priority_only_for_a_missed_crosswalk_is_left_out(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    """The route studies check only a junction's centre point for a crosswalk. Where the
    map shows one, the "no marked crosswalk" point comes off, and a crossing below the
    studies' 3 points is no longer priority."""
    osm: dict[str, Any] = {"as_of": "2026-11-15"}
    shown = {"marked_crossings": True, "signal": False, "signal_crossings": 0}
    monkeypatch.setattr(F, "_existing", lambda o, lat, lon: None if o is None else shown)
    place = {"tag": "C4", "lat": 37.0, "lon": -122.0}
    two = "crossing A Road: 10,000 vehicles a day (+2); no marked crosswalk on the map (+1)"
    three = two + "; 4 or more lanes to cross (+1)"
    assert F.still_priority({**place, "why": three}, osm) is True
    assert F.still_priority({**place, "why": two}, osm) is False
    assert F.still_priority({**place, "why": two}, None) is True  # nothing mapped to say
    assert F.still_priority({**place, "why": "10,000 vehicles a day (+2)"}, osm) is True
    assert F.still_priority({**place, "tag": "S4", "why": two}, osm) is True
    # One that still qualifies with the point off is kept, and the section's opening
    # says a mapped crosswalk lowers a score, not that such crossings are skipped
    # (R2C-10).
    kept = {**place, "mode": "walk", "at": [37.0, -122.0], "why": three, "people": 35}
    study = {"study": "s", "priority": [kept], "_folder": tmp_path / "site"}
    found = F.route_findings(F.Numbers(), [study], osm, [])
    assert [p["tag"] for p in found["places"]] == ["C4"]
    # Report-wording pass (2026-12-20): one sentence for the two.
    assert "can lower a crossing's score, but the crossing is kept if it still" in found["rule"]
    assert "Crossings and changes" not in found["rule"]


def _cut_with(*nodes: dict) -> dict:
    """An OpenStreetMap cut around (37.0, -122.0) holding the given crossing nodes."""
    return {
        "as_of": "2026-12-04",
        "box": [-122.01, 36.99, -121.99, 37.01],
        "nodes": list(nodes),
        "ways": [],
    }


@pytest.mark.parametrize(
    "missing",
    [
        "crosswalk unknown (none on the map)",
        # exports made since walkbike-routes changed its words
        "no crosswalk recorded on the map (check on site)",
    ],
)
def test_only_a_crosswalk_across_the_crossed_road_answers_a_missing_one(missing: str) -> None:
    """A route study's missing-crosswalk point is dropped for a marked crosswalk across
    the road it scores, not for one across the side street (Sladky Avenue at Springer)."""
    side = {
        "id": 1,
        "lat": 37.00006,
        "lon": -122.0,
        "tags": {"highway": "crossing", "crossing": "uncontrolled"},
        "on": ["Side Street"],
    }
    main = {**side, "id": 2, "on": ["Main Road"]}
    far = {**main, "id": 3, "lat": 37.0004}  # about 44 m away: beyond a junction's reach
    place = {
        "tag": "C1",
        "mode": "walk",
        "lat": 37.0,
        "lon": -122.0,
        "why": "crossing Main Road: 5,000 to 10,000 vehicles a day (+1); 35 mph or faster (+1);"
        f" {missing} (+1)",
    }
    assert F.still_priority(place, _cut_with(side))
    assert F.still_priority(place, _cut_with(far))
    assert not F.still_priority(place, _cut_with(main))
    # A cut made before crosswalks recorded their road falls back to any crosswalk near.
    old = {k: v for k, v in side.items() if k != "on"}
    assert not F.still_priority(place, _cut_with(old))


def test_the_crossed_road_s_check_sets_what_the_report_says_is_there() -> None:
    """RN-01 to RN-03: the report's words follow the crossed road's own check."""
    from bike_safety_ca.site import city_report

    node = {
        "id": 1,
        "lat": 37.0003,  # about 33 m: within a junction's reach, beyond the corner's
        "lon": -122.0,
        "tags": {"highway": "crossing", "crossing": "uncontrolled"},
        "on": ["Main Road"],
    }
    why = "crossing Main Road: 10,000 vehicles a day (+2); No crosswalk (+1)"
    place = {"tag": "C1", "mode": "walk", "lat": 37.0, "lon": -122.0, "why": why}
    # RN-03: the study's plain "No crosswalk" is its claim of none too.
    assert F.no_crosswalk(why) and not F.still_priority(place, _cut_with(node))
    # RN-01: the crosswalk the road's check found is the one the report names.
    check = F._crosswalk_check(place, _cut_with(node))
    assert check["already"] is True and check["existing"]["marked_crossings"] is True
    assert city_report._crossing(check["existing"]) == ["marked crosswalks"]
    # RN-02: a signal answers it, but a crosswalk across the side street is not named.
    signal = {"id": 2, "lat": 37.0, "lon": -122.0, "tags": {"highway": "traffic_signals"}}
    side = {**node, "id": 3, "lat": 37.00006, "on": ["Side Street"]}
    check = F._crosswalk_check(place, _cut_with(signal, side))
    assert check["already"] is True and check["existing"]["marked_crossings"] is False
    assert city_report._crossing(check["existing"]) == ["a traffic signal"]
    # RN-04: a crossing flagged for its traffic alone reads plainly beside a signal.
    held = {
        "city": {"id": "town"},
        "numbers": {},
        "osm_facilities": {"as_of": "2026-12-04", "within_m": 30.0},
    }
    busy = {
        **place,
        "study": "s",
        "where": "Main Road and Side Street",
        "kind": "crossing",
        "why": "crossing Main Road: 20,000 vehicles a day (+3)",
        **check,
    }
    line = city_report._place(city_report.Facts(held), busy)
    assert "face 20,000 vehicles a day, even with a traffic signal there" in line


def test_crossed_roads_reads_the_study_s_words() -> None:
    assert F.crossed_roads("crossing Fremont Avenue / Tyndall Street: busy (+2)") == [
        "Fremont Avenue",
        "Tyndall Street",
    ]
    assert F.crossed_roads("10,000 to 20,000 vehicles a day (+2)") == []


def test_a_priority_street_reads_like_a_hard_crossing() -> None:
    """A street the study ranks first reads "finds a difficult street", with its span in
    brackets, its reasons joined, and the people whose estimated routes use it."""
    from bike_safety_ca.site import city_report

    numbers: dict[str, Any] = {"p.people": {"text": "20", "value": 20}}
    held = {"city": {"id": "town"}, "numbers": numbers}
    street = {
        "study": "Town schools",
        "mode": "walk",
        "kind": "street",
        "where": "Main Street: First Avenue to Second Avenue",
        "why": "no known sidewalk, on a street with 10,000 vehicles a day (+2); 35 mph or"
        " faster (+1)",
        "people": "p.people",
    }
    line = city_report._place(city_report.Facts(held), street)
    assert line == (
        "The route study Town schools finds a difficult street for walking on Main Street (First"
        " Avenue to Second Avenue). The study's reasons: no known sidewalk, on a street with"
        " 10,000 vehicles a day and traffic at 35 mph or faster. It is on about 20 people's"
        " estimated routes."
    )
    # A child's and an adult's cycling model saying the same of one spot: said once.
    bike = {**street, "mode": "bike", "why": "high traffic stress", "lat": 37.0, "lon": -122.0}
    entry = {"routes": {"priority_places": [{**bike, "run": "kid"}, {**bike, "run": "adult"}]}}
    assert (
        "".join(city_report._routes(city_report.Facts(held), entry)).count("difficult street") == 1
    )


def test_alike_stretches_of_one_street_are_one_item() -> None:
    """RW-01, RW-04: stretches of one street a study scores alike are one item, its count
    a figure in the facts; a crossing at the same spot stays its own finding (RW-02)."""
    from bike_safety_ca.site import city_report

    numbers = F.Numbers()
    base = {"study": "s", "mode": "bike", "run": "kid", "why": "high traffic stress (+3)"}
    places = [
        {
            **base,
            "tag": "S1",
            "where": "Main Street: A Avenue to B Avenue",
            "people": 9,
            "lon": -122.0,
        },
        {
            **base,
            "tag": "S2",
            "where": "Main Street: B Avenue to C Avenue",
            "people": 17,
            "lon": -122.001,
        },
        {**base, "tag": "C1", "where": "Main Street and B Avenue", "people": 5, "lon": -122.001},
    ]
    items = [
        F._place(numbers, f"k.route_place.{i}", {**p, "lat": 37.0}, None)
        for i, p in enumerate(places, start=1)
    ]
    out = F._stretches(numbers, "k", items)
    # RW-02: the crossing at S2's own spot, in the same words, is its own finding.
    assert [x["kind"] for x in out] == ["street", "crossing"]
    street = out[0]
    assert numbers.held[street["stretch_count"]]["value"] == 2
    assert numbers.held[street["people"]]["value"] == 17
    # The same spot under a second model of the same mode is one finding, not a stretch.
    again = F._stretches(numbers, "j", [items[0], {**items[0], "run": "adult"}])
    assert len(again) == 1 and "stretches" not in again[0]
    held = {
        "city": {"id": "town"},
        "numbers": numbers.held,
        "route_studies": [{"study": "s", "page": "routes/s/"}],
    }
    line = city_report._place(city_report.Facts(held), street)
    # Each span links to its own stretch on the study's map (round 2 of RW-01).
    assert line.count(',kid,S1"') == 1 and line.count(',kid,S2"') == 1
    assert (
        "finds a difficult street for cycling on Main Street (2 stretches: " in line
        and "B Avenue to C Avenue</a>). The study's reasons: high traffic stress. It is on up to"
        " about 17"
        in line
    )


def test_a_grouped_street_has_no_brackets_inside_brackets() -> None:
    """A study's "(and 4 more stretches nearby)" joins the span the report puts in
    brackets, alone and in a list of stretches; one with no span keeps its own."""
    from bike_safety_ca.site import city_report

    more = "(and 4 more stretches nearby)"
    assert F.street_name(f"Main Street: A to B {more}") == (
        "Main Street",
        "A to B, and 4 more stretches nearby",
    )
    page = city_report.Facts({"city": {"id": "town"}, "numbers": {"n": {"text": "2"}}})
    place = {"study": "s", "mode": "bike"}

    def said(where: str, **also: Any) -> str:
        return city_report._hard_street(page, {**place, **also}, where, "")

    assert "on Main Street (A to B, and 4 more stretches nearby)." in said(
        f"Main Street: A to B {more}"
    )
    assert f"on Main Street near A {more}." in said(f"Main Street near A {more}")
    assert "the street between A and B, and 4 more stretches nearby." in said(
        f"unnamed secondary link: A to B {more}"
    )
    two = [{"where": f"Main Street: A to B {more}"}, {"where": "Main Street: C to D"}]
    assert "(2 stretches: A to B, and 4 more stretches nearby; C to D)." in said(
        two[0]["where"], stretches=two, stretch_count="n"
    )


def test_a_change_the_map_already_shows_is_left_out() -> None:
    """A marked crosswalk the study suggests where OpenStreetMap maps one is not listed."""
    node = {
        "id": 1,
        "lat": 37.0,
        "lon": -122.0,
        "tags": {"highway": "crossing", "crossing": "uncontrolled"},
    }
    change = {"key": "crosswalk", "at": [37.0, -122.0]}
    assert F.already_there(change, _cut_with(node))
    assert not F.already_there(change, _cut_with())
    assert not F.already_there({**change, "key": "sidewalk"}, _cut_with(node))


def test_an_unranked_change_never_takes_a_ranked_one_s_turn(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """RW-03: city-wide, a change with no rank (0) is passed over; a ranked one the map
    already shows is passed over too, and the run's next ranked change takes its turn."""
    node = {"id": 1, "lat": 37.0, "lon": -122.0, "tags": {"highway": "traffic_signals"}}

    def change(rank: int, lon: float, helped: float) -> dict[str, Any]:
        return {
            "study": "s",
            "mode": "bike",
            "run": "kid",
            "label": f"spot {rank}",
            "treatment": "signal",
            "key": "signal",
            "rank": rank,
            "helped": helped,
            "at": [37.0, lon],
            "lines": [],
            "points": [[37.0, lon]],
        }

    found = [change(0, -122.005, 900), change(1, -122.0, 50), change(2, -122.008, 40)]
    monkeypatch.setattr(F, "barriers", lambda study, runs: found)
    monkeypatch.setattr(F, "first_runs", lambda study: {"bike": "kid"})
    out = F.route_findings(F.Numbers(), [{"study": "s", "priority": []}], _cut_with(node), [])
    assert [b["label"] for b in out["barriers"]] == ["spot 2"]


def test_flashing_beacons_are_named_from_the_map_or_a_local_report(tmp_path: Path) -> None:
    """A marked crosswalk's flashing beacons are named from OpenStreetMap's
    ``flashing_lights`` (push-button only for "button"), on any crossing node or way the
    corner counts, or from a local report naming the road it crosses, with its source."""
    from bike_safety_ca.site import city_report

    tags = {"highway": "crossing", "crossing": "uncontrolled"}
    node: dict[str, Any] = {"id": 1, "lat": 37.0, "lon": -122.0, "tags": tags}
    node["on"] = ["South San Antonio Road"]

    def at(cut: dict[str, Any]) -> dict[str, Any]:
        found = facilities.at(cut, 37.0, -122.0)
        assert found is not None
        return found

    def lit(value: str) -> dict[str, Any]:
        return {**node, "tags": {**tags, "flashing_lights": value}}

    found = at(_cut_with(lit("button")))
    assert (found["beacon_crossings"], found["beacon_button"]) == ("osm", True)
    assert city_report._crossing(found) == ["marked crosswalks with push-button flashing beacons"]
    # RWB-06: lights that flash on their own are not called push-button.
    found = at(_cut_with(lit("automatic")))
    assert (found["beacon_crossings"], found["beacon_button"]) == ("osm", False)
    assert city_report._crossing(found) == ["marked crosswalks with flashing beacons"]
    assert at(_cut_with(lit("no")))["beacon_crossings"] == ""
    assert at(_cut_with(node))["beacon_crossings"] == ""
    # RWB-01: a crossing node without highway=crossing, and a crossing way, count too.
    bare = {**node, "tags": {"crossing": "marked", "flashing_lights": "button"}}
    assert at(_cut_with(bare))["beacon_crossings"] == "osm"
    way = {
        "tags": {"footway": "crossing", "crossing": "marked", "flashing_lights": "button"},
        "coords": [[-122.0001, 37.0], [-121.9999, 37.0]],
    }
    assert at({**_cut_with(), "ways": [way]})["beacon_crossings"] == "osm"
    # A local report, with its source in the facts and the words (RWB-04).
    path = tmp_path / "local_facilities.yaml"
    path.write_text(
        "- {city: other, road: Elm Street, facility: beacons, source: a resident}\n"
        "- {city: town, road: San Antonio Road, facility: beacons, source: a resident}\n"
    )
    local = F.local_facilities(path, "town")
    found = at({**_cut_with(node), "local": local})
    assert (found["beacon_crossings"], found["beacon_source"]) == ("local", "a resident")
    assert city_report._crossing(found) == [
        "marked crosswalks with push-button flashing beacons (local report: a resident;"
        " not yet in OpenStreetMap)"
    ]
    # Never at a traffic signal: not a signalled crossing, nor one at a signalled corner.
    for signal_tags in (
        {"crossing": "traffic_signals"},
        {"crossing": "marked", "crossing:signals": "yes"},
        {"crossing": "marked;traffic_signals"},
        {"crossing": "marked; traffic_signals"},  # RWC-02
    ):
        at_light = {**node, "tags": {"highway": "crossing", **signal_tags}}
        assert at({**_cut_with(at_light), "local": local})["beacon_crossings"] == ""
    light = {"id": 9, "lat": 37.0, "lon": -122.0, "tags": {"highway": "traffic_signals"}}
    assert at({**_cut_with(node, light), "local": local})["beacon_crossings"] == ""
    # RWC-01: a signalled crossing way covers the plain crossing node it shares.
    signal_way = {
        "tags": {"footway": "crossing", "crossing": "marked", "crossing:signals": "yes"},
        "coords": [[-122.0001, 37.0], [-121.9999, 37.0]],
        "on": ["South San Antonio Road"],
    }
    shared = {**node, "tags": {"highway": "crossing", "crossing": "marked"}}
    cut = {**_cut_with(shared), "ways": [signal_way], "local": local}
    assert at(cut)["beacon_crossings"] == ""
    roads = ["South San Antonio Road"]
    assert facilities.beacons_on(cut, 37.0, -122.0, roads)["beacon_crossings"] == ""
    # RWB-02: a beacon across the side street is not said of the crossed road's crosswalk.
    main = {**node, "on": ["Main Road"]}
    side = {**lit("button"), "id": 2, "lat": 37.00006, "on": ["Side Street"]}
    why = "crossing Main Road: 10,000 vehicles a day (+2); No crosswalk (+1)"
    place = {"tag": "C1", "mode": "walk", "lat": 37.0, "lon": -122.0, "why": why}
    assert at(_cut_with(main, side))["beacon_crossings"] == "osm"
    check = F._crosswalk_check(place, _cut_with(main, side))
    assert check["existing"]["beacon_crossings"] == ""
    assert city_report._crossing(check["existing"]) == ["marked crosswalks"]
    check = F._crosswalk_check(place, _cut_with({**main, "tags": side["tags"]}, side))
    assert check["existing"]["beacon_crossings"] == "osm"
    # RWB-05: a blank road or source is refused, not matched against every name.
    for bad in ("road: ' ', source: a resident", "road: Elm Street, source: ' '", "road: 1"):
        path.write_text(f"- {{city: town, {bad}, facility: beacons}}\n")
        with pytest.raises(ValueError, match="source"):
            F.local_facilities(path, "town")
    path.write_text("- {city: town, road: San Antonio Road, facility: beacons}\n")
    with pytest.raises(ValueError, match="source"):
        F.local_facilities(path, "town")


WHO = {
    "city": "town",
    "committee": {"name": "Street Safety Committee", "url": "https://example.org/ssc"},
    "council": "Town Council",
    "safe_routes": {"name": "Town Safe Routes to School", "url": "https://example.org/srts"},
}


def test_residents_report_lists_the_staff_reports_places_with_their_counts(tmp_path: Path) -> None:
    from bike_safety_ca.site import advocate_report as A
    from bike_safety_ca.site import city_report

    found = F.facts(_city(tmp_path))
    assert found["entries"]
    staff = city_report.body(found, "December 2026")
    page = A.body(found, "December 2026", WHO, credits=[build.CRASH_CREDIT])
    names = [html.escape(x["name"]) for x in found["entries"]]
    # The same places, in the same order, with the same headline figures.
    assert sorted(names, key=page.index) == names == sorted(names, key=staff.index)
    assert city_report._headline(city_report.Facts(found)) in page
    assert "For residents" in page and "<h2>How to raise this</h2>" in page
    assert "Street Safety Committee" in page and "Town Council" in page
    assert "uggested next steps" not in page and html.escape(build.CRASH_CREDIT) in page
    assert "next steps" not in page  # nor its limits, which point at the staff report's
    assert f'href="{A.COUNTS}"' in page
    assert "Places to watch" not in page  # gone, Geoff 2026-12-20
    # The counts file: one row a place, counts only, the crash credit on each row.
    rows = list(csv.DictReader(io.StringIO(A.counts_csv(found, build.CRASH_CREDIT))))
    assert [r["name"] for r in rows] == [x["name"] for x in found["entries"]]
    assert set(rows[0]) == {*A.COLUMNS, "source"}
    # A place on 2 crashes carries its caveat in the counts too (Geoff, 2026-12-20).
    assert rows[-1]["caveat"] == "Only 2 crashes: too few to be sure."
    assert all(r["caveat"] == "" for r in rows[:-1])
    # On its card, as a tag (coordinator, 2026-12-20).
    assert 'Only <b>2</b> bike crashes: <span class="few">too few to be sure</span>' in page
    assert all(r["source"] == build.CRASH_CREDIT for r in rows)
    held = found["numbers"]
    first = found["entries"][0]["figures"]
    assert rows[0]["bike_crashes"] == str(int(held[first["bike_crashes"]]["value"]))
    # Every count covers the ranking's years, said once for every row (AR-01).
    assert {r["period"] for r in rows} == {
        html.unescape(city_report._years(city_report.Facts(found)))
    }


def test_residents_report_names_safe_routes_only_for_corners_children_use(
    tmp_path: Path,
) -> None:
    from bike_safety_ca.site import advocate_report as A

    found = F.facts(_city(tmp_path))
    for x in found["entries"]:
        x.setdefault("routes", {})["heavy_children"] = False
    assert "Safe Routes" not in A.body(found, "December 2026", WHO)
    one = next(x for x in found["entries"] if x["kind"] == "corner")
    key = f"{one['id']}.school_trips"
    found["numbers"][key] = {"value": 60, "text": "60"}
    one["routes"] |= {"heavy_children": True, "school_trips": key}
    place = one["place"]
    page = A.body(found, "December 2026", WHO)
    assert f"For place {place}, also contact the" in page
    # The counts are said at each place; the table is gone, its file a download in Sources.
    assert "<h2>The counts</h2>" not in page
    assert page.rindex('href="corner-counts.csv"') > page.index("<h2>Sources</h2>")
    # CR-09: "What to bring" names the file too, with no public address: the report is private.
    bring = page[page.index("What to bring") :]
    bring = bring[: bring.index("</li>")]
    assert 'href="corner-counts.csv">corner-counts.csv</a>' in bring
    assert "/report/" not in page and "counts below" not in page
    assert "Town Safe Routes to School" in page
    # A city with no program listed gets no such step.
    assert "Safe Routes" not in A.body(found, "December 2026", {**WHO, "safe_routes": None})


def test_draft_reports_say_so_and_ask_for_comments(tmp_path: Path) -> None:
    # While the reports are drafts (Geoff, 2026-12-13), each of the three pages says so
    # under its opening band and asks for comments at the site's address.
    from bike_safety_ca.site import advocate_report as A
    from bike_safety_ca.site import city_report

    held = F.facts(_city(tmp_path))
    pages = {
        "report": lambda d: city_report.body(held, "December 2026", draft=d),
        "briefing": lambda d: city_report.briefing(held, "December 2026", draft=d),
        "residents": lambda d: A.body(held, "December 2026", WHO, draft=d),
    }
    for name, page in pages.items():
        drafted = page("info@example.org")
        note = drafted[drafted.index('<p class="warn draft-note">') :]
        note = note[: note.index("</p>")]
        assert "<strong>Draft for comment.</strong>" in note, name
        assert 'Write to <a href="mailto:info@example.org">info@example.org</a>.' in note
        # Right under the band, before anything else is said: its headline figures end
        # it, in the box of its words where it has one.
        assert re.search(
            r'<div class="band[^"]*">.*?</ul>(?:</div>)+<p class="warn draft-note">',
            drafted,
            re.S,
        ), name
        assert "draft-note" not in page(None), name  # not a draft: no notice
    # A contact that is not an email address is not offered as one to write to.
    assert "mailto:" not in city_report.draft_note("Made by A & B")
    assert "Draft for comment." in city_report.draft_note("")


def test_residents_report_points_to_the_plan_page_of_each_place_in_it(tmp_path: Path) -> None:
    from bike_safety_ca.site import advocate_report as A

    found = F.facts(_city(tmp_path))
    first = found["entries"][0]
    plan = {"name": "Town Active Plan", "url": "https://example.org/plan.pdf"}
    page = A.body(
        found,
        "December 2026",
        WHO,
        plans={first["id"]: {"page": 12, **plan}},
        plan_source=plan,
    )
    # One place in the plan is cited directly (report-wording pass, review RW-02).
    assert "Town Active Plan" in page and f"place {first['place']} (page 12 of the" in page
    # Without a listed plan the step is left out; with no place in it, no pages.
    assert "Point to the city's own plan" not in A.body(found, "December 2026", WHO)
    alone = A.body(found, "December 2026", WHO, plan_source=plan)
    assert "Town Active Plan" in alone and "(page" not in alone


def test_residents_contacts_list_the_pilot_cities(tmp_path: Path) -> None:
    from bike_safety_ca.site import advocate_report as A

    path = Path(__file__).parent.parent / A.CONTACTS
    for city in ("los-altos", "mountain-view"):
        who = A.contacts(path, city)
        assert who and who["committee"]["name"] and who["council"]
    assert A.contacts(path, "nowhere") is None
    assert A.contacts(tmp_path / "missing.yaml", "los-altos") is None


def test_residents_report_lists_no_crash_on_its_own(tmp_path: Path) -> None:
    from bike_safety_ca.site import advocate_report as A
    from bike_safety_ca.site import city_report

    city = _city(tmp_path)
    _with_months(city)
    found = F.facts(city, changes=F.street_changes(_changes(tmp_path, ELM), "town"))
    staff = city_report.body(found, "December 2026")
    page = A.body(found, "December 2026", WHO)
    # Neither report lists the crashes since the redesign or counts them before and
    # after it, and the facts the residents' was given are left as they were.
    assert "Recorded since" not in staff and "Recorded since" not in page
    assert "Changed recently." in page and "Too few crashes to tell" not in page
    assert any(r.get("since") for x in found["entries"] for r in x.get("recent_redesigns", []))


def test_residents_counts_give_the_typical_count_as_the_page_words_it(tmp_path: Path) -> None:
    # AR-05: the download carries the figure the table shows, rounded once.
    from bike_safety_ca.site import advocate_report as A
    from bike_safety_ca.site import city_report

    found = F.facts(_city(tmp_path))
    key = found["entries"][0]["figures"]["typical_crashes"]
    found["numbers"][key]["value"] = 2.55  # the facts file's own rounding of 2.546
    shown = city_report.Facts(found).text(key)
    rows = list(csv.DictReader(io.StringIO(A.counts_csv(found, build.CRASH_CREDIT))))
    assert rows[0]["typical_crashes"] in html.unescape(shown)
    # A count shown as a bound is exported as that bound, not as a point.
    found["numbers"][key]["value"] = 0.046
    shown = html.unescape(city_report.Facts(found).text(key))
    rows = list(csv.DictReader(io.StringIO(A.counts_csv(found, build.CRASH_CREDIT))))
    assert rows[0]["typical_crashes"] == shown.removeprefix("about ")


def test_residents_report_shows_no_street_design_and_no_corridor_child_claim(
    tmp_path: Path,
) -> None:
    # AR-02, AR-03, AR-04: a group of corners is counted together, is never said to be
    # heavily used by children, and no modeled bike lane or crosswalk is shown.
    from bike_safety_ca.site import advocate_report as A

    found = F.facts(_city(tmp_path))
    corridor = {
        **found["entries"][0],
        "kind": "corridor",
        "corners": [found["entries"][0]["corners"][0]] * 3,
        "routes": {"heavy_children": True, "barriers": [{"treatment": "protected bike lane"}]},
    }
    found["entries"][0] = corridor
    found["route_findings"] = {"barriers": [{"treatment": "marked crosswalk"}], "places": []}
    held = A.residents_facts(found)
    assert held["entries"][0]["routes"] == {"heavy_children": False, "barriers": []}
    assert held["route_findings"]["barriers"] == []
    assert found["entries"][0]["routes"]["heavy_children"] is True  # left as it was
    rows = list(csv.DictReader(io.StringIO(A.counts_csv(found, build.CRASH_CREDIT))))
    # Not judged rather than "no": one of its corners may reach the mark (AR-03, round 2).
    assert rows[0]["corners"] == "3"
    assert rows[0]["high_estimated_school_travel"] == "not judged for a group of intersections"
    page = A.body(found, "December 2026", WHO)
    # The group is said as one on its card (the counts table that also said so is gone).
    assert "Similar intersections would have about " in page
    assert "protected bike lane" not in page and "marked crosswalk" not in page


def test_a_finding_under_its_study_starts_with_what_was_found() -> None:
    from bike_safety_ca.site.city_report import _finding_first

    assert (
        _finding_first("finds a difficult crossing at A and B.")
        == "A difficult crossing at A and B."
    )
    assert (
        _finding_first("finds that a protected bike lane on A Road would help.")
        == "A protected bike lane on A Road would help."
    )
    assert _finding_first("flags a street on A Road.") == "A flagged street on A Road."
    assert _finding_first("marks a priority place.") == "A priority place."


def test_a_report_s_pictures_load_for_print(tmp_path: Path) -> None:
    # A lazily loaded picture below the first page never loaded in a printed report.
    from bike_safety_ca.site import city_report

    found = F.facts(_city(tmp_path))
    pictures = {x["id"]: f"{i}.webp" for i, x in enumerate(found["entries"])}
    page = city_report.body(found, "December 2026", pictures)
    assert page.count('.webp"') == len(pictures) and 'loading="lazy"' not in page


def test_a_month_the_records_hold_only_part_of_reads_into(tmp_path: Path) -> None:
    # Records tabled in their own last month hold only part of it: "into", not "through".
    import os
    from datetime import datetime

    from bike_safety_ca.site import city_report

    city = _city(tmp_path)
    table = city.folder / "summary" / "area_records.csv"
    found = F.facts(city)
    assert found["records_partial"] is False  # tabled long after November 2024
    page = city_report.body(found, "December 2026")
    assert "from 2015 through November 2024" in page and "Records through" in page
    stamp = datetime(2024, 11, 20).timestamp()
    os.utime(table, (stamp, stamp))
    found = F.facts(city)
    assert found["records_partial"] is True
    page = city_report.body(found, "December 2026")
    assert "from 2015 into November 2024" in page and "Records into November 2024" in page
    # AR-06: the residents' report says the same at the top and in its limits.
    from bike_safety_ca.site import advocate_report as A

    residents = A.body(found, "December 2026", WHO)
    assert "Records into November 2024" in residents and "Records through" not in residents


def test_only_the_table_reaching_the_last_month_says_it_is_partial(tmp_path: Path) -> None:
    # CPT-01: a city table ending in October, written in November, says nothing about
    # the area table's November, written in December.
    import os
    from datetime import datetime

    city = _city(tmp_path)
    area = city.folder / "summary" / "area_records.csv"
    own = city.folder / "summary" / f"{city.summary}_records.csv"
    own.write_text("first,last\n2015-01,2024-10\n")
    for table, day in ((area, datetime(2024, 12, 2)), (own, datetime(2024, 11, 5))):
        os.utime(table, (day.timestamp(), day.timestamp()))
    assert build.records_partial(city) is False
    os.utime(area, (datetime(2024, 11, 20).timestamp(),) * 2)
    assert build.records_partial(city) is True


def test_a_corners_route_finding_starts_with_what_was_found() -> None:
    from bike_safety_ca.site.city_report import _found

    item = {"study": "Town schools"}
    said = "The route study Town schools finds a difficult crossing at A and B. Busy."
    assert _found(said, item) == (
        "A difficult crossing at A and B. Busy. (Town schools route study)"
    )
    lane = "The route study Town schools finds that a bike lane on A Road would help."
    assert _found(lane, item) == "A bike lane on A Road would help. (Town schools route study)"
    # Without a study's name the sentence keeps its subject.
    plain = "The route study marks a priority place."
    assert _found(plain, {}) == plain


def test_an_unnamed_street_is_named_by_its_ends() -> None:
    from bike_safety_ca.site.city_report import _unnamed

    assert (
        _unnamed("unnamed secondary link (North El Monte Avenue to Jay Street (south))")
        == "the street between North El Monte Avenue and Jay Street (south)"
    )
    assert _unnamed("unnamed service road") == "an unnamed street"
    # RW-02: the "near" form keeps its place without the road class.
    assert _unnamed("unnamed secondary link near Jay Street") == "an unnamed street near Jay Street"
    assert _unnamed("Main Street (A to B)") == "Main Street (A to B)"


def test_each_place_says_what_the_citys_plan_names_there(tmp_path: Path) -> None:
    from bike_safety_ca.site import city_report

    city = _city(tmp_path)
    _with_months(city)
    held = F.facts(city)
    first, *rest = [x["id"] for x in held["entries"]]
    item = {
        "id": "B1",
        "type": "bike",
        "street": "Maple Avenue",
        "cross_a": "Oak Street",
        "cross_b": "Elm Road",
        "priority": "High",
        "page": 12,
    }
    plan = {
        "plan": "Made-up Active Plan",
        "url": "https://example.org/plan.pdf",
        "page_links": True,
    }
    held["plan_lines"] = {"plan": plan, "entries": {first: [item]}}
    page = city_report.body(held, "December 2026")
    # Each claim names its page, linked to that page; the plan is named in full once in
    # the section (Geoff, 2026-12-19).
    assert (
        "In the city's plan: Maple Avenue, Oak Street to Elm Road (cycling, priority High),"
        ' <a href="https://example.org/plan.pdf#page=12">page 12</a>.'
    ) in page
    named = (
        '<p class="plan">The city\'s plan here is <a href="https://example.org/plan.pdf">the'
        " Made-up Active Plan</a>. Each item gives its page or project ID.</p>"
    )
    section = page[page.index("<h2>Places to start") :]
    assert section[: section.index('<ol class="corners">')].endswith(named)
    # One line for each listed place the plan does not name (and for each corner the
    # model ranks, none of them named either).
    others = sum(1 for r in held.get("modelled_risk") or [] if not r.get("listed"))
    assert page.count("The city's plan does not name this place.") == len(rest) + others
    assert (
        f"The Made-up Active Plan lists projects at 1 of the {len(rest) + 1} places listed here."
        in page
    )
    # PL-04: a plan whose url plan_sources.yaml does not mark as opening the PDF itself
    # (a landing page) is linked without a page number.
    plan |= {"url": "https://example.org/plan", "page_links": False}
    page = city_report.body(held, "December 2026")
    assert '<a href="https://example.org/plan">page 12</a>' in page
    # A place the plan does not name is given the nearest item, in feet to the nearest 10
    # (113 m is 371 feet).
    plan |= {"url": "https://example.org/plan.pdf", "page_links": True}
    held["plan_lines"]["nearest"] = {rest[0]: {**item, "street": "Oak Street", "metres": 113}}
    near = city_report.body(held, "December 2026")
    assert (
        "The city's plan does not name this place. The nearest project in the plan is"
        " about 370 feet away: Oak Street, Oak Street to Elm Road (cycling, priority High),"
        ' <a href="https://example.org/plan.pdf#page=12">page 12</a>.'
    ) in near
    # Without saved plan items the report says nothing of a plan.
    del held["plan_lines"]
    plain = city_report.body(held, "December 2026")
    assert "Made-up Active Plan" not in plain and "city's plan" not in plain


def test_a_place_on_a_street_the_plan_names_without_limits() -> None:
    # Geoff, 2026-12-14: where the plan names a place's street with no limits, the report
    # says so rather than "does not name this place", with the nearest placed item still given.
    from bike_safety_ca.site import city_report as cr

    plan = {"plan": "Made-up Plan", "url": "https://example.org/p.pdf", "page_links": True}
    whole = {
        "id": "P9",
        "type": "bike",
        "street": "Oak St",
        "cross_a": "",
        "cross_b": "",
        "page": 4,
    }
    near = {**whole, "id": "B2", "street": "Pine", "cross_a": "A", "cross_b": "B", "metres": 64}
    held = {
        "entries": [{"id": "corner.1"}, {"id": "corner.2"}],
        "plan_lines": {
            "plan": plan,
            "entries": {"corner.1": [], "corner.2": []},
            "nearest": {"corner.2": near},
            "street": {"corner.1": [whole, dict(whole)], "corner.2": [whole]},
        },
    }
    facts = cr.Facts(held)
    link = '<a href="https://example.org/p.pdf#page=4">page 4</a>'
    said = f"Oak St (cycling, no priority given), {link}"
    assert cr._in_plan(facts, {"id": "corner.1"}) == (
        '<p class="plan">The city\'s plan names this street but does not say where along it:'
        f" {said}.</p>"
    )
    two = cr._in_plan(facts, {"id": "corner.2"})
    assert "does not name this place" not in two
    # 64 m is 210 feet.
    assert "The nearest project in the plan is about 210 feet away: Pine, A to B" in two
    assert cr._plan_note(facts, ["corner.1"]) == (
        f' <span class="plan">The city\'s plan names this street but does not say where along it: {said}.</span>'
    )
    # The count of places the plan names is not raised by a street named without limits.
    # "none of the 2", not "0 of the 2" (report-wording pass, 2026-12-20): the count is the same.
    assert "none of the 2 places listed here" in cr.plan_summary(facts)


def test_route_findings_and_every_section_are_set_against_the_plan() -> None:
    from bike_safety_ca.plan_items import route_id
    from bike_safety_ca.site import city_report as cr

    street = {"study": "S", "mode": "bike", "kind": "street", "where": "Oak St: A to B"}
    places = [
        {**street, "lat": 37.0, "lon": -122.0},
        {**street, "where": "Elm", "lat": 37.1, "lon": -122.0},
    ]
    barrier = {"study": "S", "mode": "walk", "label": "Pine", "lat": 37.2, "lon": -122.0}
    item = {
        "id": "B1",
        "type": "bike",
        "street": "Oak St",
        "cross_a": "A",
        "cross_b": "B",
        "page": 7,
    }
    plan = {"plan": "Made-up Plan", "url": "https://example.org/p.pdf", "page_links": True}
    held = {
        "entries": [{"id": "corner.1"}],
        "modelled_risk": [{"id": "risk.1", "listed": False}, {"id": "risk.2", "listed": True}],
        "route_findings": {"places": places, "barriers": [barrier]},
        "plan_lines": {
            "plan": plan,
            "entries": {"corner.1": [item], route_id(places[0]): [item, item]},
            "nearest": {route_id(barrier): {**item, "street": "Pine", "metres": 64}},
        },
    }
    facts = cr.Facts(held)
    # The plan named once in the count, section by section; a corner already listed
    # above is not counted again among the model's. (No places to watch to count since
    # Geoff's 2026-12-20 "match the site's order".)
    # A list of one is "the one" or "no" (report-wording pass, 2026-12-20: "1 of the 1
    # places" and "0 of the 1 intersections" did not read); the counts are as before.
    assert cr.plan_summary(facts) == (
        '<p class="plan">The Made-up Plan lists projects at the one place listed here. It'
        " also lists projects at no intersection where the model expects the most bike"
        " crashes (not counting the places listed here) and 1 of the 3 route-study findings.</p>"
    )
    # RRF-04: with no main list (and so none of the model's corners left out), no note
    # points back to one.
    bare = {**held, "entries": [], "modelled_risk": [{"id": "risk.1", "listed": False}]}
    said_bare = cr.plan_summary(cr.Facts(bare))
    assert "not counting" not in said_bare and "places listed here" not in said_bare
    # The model's section leads now that no places to watch come before it.
    assert (
        "lists projects at no intersection where the model expects the most bike crashes. It"
        " also lists projects at 1 of the 3"
    ) in said_bare
    link = '<a href="https://example.org/p.pdf#page=7">page 7</a>'
    said = f"Oak St, A to B (cycling, no priority given), {link}"
    # The same item twice is said once.
    assert cr._plan_note(facts, [route_id(places[0])]) == (
        f' <span class="plan">In the city\'s plan: {said}.</span>'
    )
    assert cr._plan_note(facts, [route_id(places[1])]) == (
        ' <span class="plan">The city\'s plan does not name it.</span>'
    )
    assert cr._plan_note(facts, [route_id(barrier)]) == (
        ' <span class="plan">The city\'s plan does not name it. The nearest project in the plan is'
        f" about 210 feet away: {said.replace('Oak St', 'Pine')}.</span>"
    )
    # Every section says a plan item the same way: a place's line and a route finding's
    # note give the same words for it.
    assert f"In the city's plan: {said}." in cr._in_plan(facts, {"id": "corner.1"})
    # PRF-03: one segment described from either end is said once.
    turned = {**item, "cross_a": "B", "cross_b": "A", "page": 9}
    lines: dict[str, Any] = held["plan_lines"]  # type: ignore[assignment]
    lines["entries"][route_id(places[1])] = [item, turned]
    assert cr._plan_note(facts, [route_id(places[1])]).count("Oak St") == 1
    # ... and in abbreviations, but another street type is another street.
    short = {**item, "street": "Oak Street", "cross_a": "B", "cross_b": "A", "page": 9}
    court = {**item, "street": "Oak Ct.", "page": 11}
    lines["entries"][route_id(places[1])] = [item, short, court]
    note = cr._plan_note(facts, [route_id(places[1])])
    assert "page 9" not in note and "Oak Ct., A to B" in note
    del held["plan_lines"]
    assert cr.plan_summary(facts) == "" and cr._plan_note(facts, ["x"]) == ""


def test_a_plan_item_is_worded_by_its_kind() -> None:
    # PRF-07: a segment with one end unnamed is still a stretch, not a spot.
    from bike_safety_ca.site import city_report

    say = city_report._plan_item
    seg = {"street": "Oak Street", "kind": "segment", "cross_a": "", "cross_b": ""}
    assert say({**seg, "cross_a": "Elm Road", "cross_b": "Ash Way"}) == (
        "Oak Street, Elm Road to Ash Way"
    )
    assert say({**seg, "cross_a": "Elm Road"}) == "Oak Street, from Elm Road (other end not given)"
    assert say({**seg, "cross_b": "Elm Road"}) == "Oak Street, to Elm Road (other end not given)"
    assert say({**seg, "kind": "spot", "cross_a": "Elm Road"}) == "Oak Street at Elm Road"
    assert say({**seg, "kind": "area"}) == "Oak Street"


def test_a_spot_and_a_stretch_from_it_are_both_said() -> None:
    # PRF-08: same street, end and use, but a spot and a segment are two places.
    from bike_safety_ca.site import city_report

    spot = {"street": "Oak Street", "cross_a": "Elm Road", "cross_b": "", "type": "bike"}
    items = [{**spot, "kind": "spot", "page": 5}, {**spot, "kind": "segment", "page": 9}]
    assert [m["page"] for m in city_report._distinct(items)] == [5, 9]
    assert len(city_report._distinct([items[0], {**items[0], "page": 7}])) == 1


def test_a_corner_on_the_city_line_says_so_and_where_it_lies() -> None:
    # Geoff, 2026-12-11: a listed corner just outside the city says it is in the
    # neighbour; one inside, on the line, names the city across.
    from bike_safety_ca.site import city_report

    facts = city_report.Facts({"city": {"id": "town", "name": "Exampleton"}})
    inside = {"name": "A / B", "on_city_line": True, "in_city": True, "shared_with": ["Elmtown"]}
    outside = {**inside, "name": "C / D", "in_city": False}
    # Geoff, 2026-12-11: a short tag, not sentences.
    assert city_report._city_line(facts, inside) == "On the boundary with Elmtown"
    assert city_report._city_line(facts, outside) == (
        "On the boundary with Elmtown · just outside Exampleton"
    )
    assert city_report._city_line(facts, {**outside, "shared_with": []}) == (
        "On the city boundary · just outside Exampleton"
    )
    assert city_report._city_line(facts, {**inside, "on_city_line": False}) == ""
    one = city_report._city_lines(facts, {"corners": [outside]})
    assert one == (
        ' <span class="tag">On the boundary with Elmtown · just outside Exampleton</span>'
    )
    many = city_report._city_lines(facts, {"corners": [inside, {"name": "E / F"}]})
    assert many == ' <span class="tag">On the boundary with Elmtown (A / B)</span>'


def test_corners_on_the_city_line_get_a_next_step_and_a_tag_on_route_findings() -> None:
    # Geoff, 2026-12-11: corners on the city line are pointed out everywhere in the reports.
    from bike_safety_ca.site import city_report

    line = {"on_city_line": True, "in_city": True, "shared_with": ["Elmtown"]}
    entries: list[dict[str, Any]] = [
        {
            "id": "c1",
            "place": "1",
            "kind": "corner",
            "corners": [{"name": "A / B", **line}],
            "routes": {"kid_route": False},
            "_severe": False,
            "shared_conflict": False,
        },
        {
            "id": "c2",
            "place": "2",
            "kind": "corner",
            "corners": [{"name": "C / D"}],
            "routes": {"kid_route": False},
            "_severe": False,
            "shared_conflict": False,
        },
    ]
    # A third place, on the line with no one named across it. (It was a place to watch
    # before Geoff's 2026-12-20 "match the site's order"; it is numbered now.)
    entries.append(
        {
            "id": "c3",
            "place": "3",
            "kind": "corner",
            "corners": [{"name": "E / F", **line, "shared_with": []}],
            "routes": {"kid_route": False},
            "_severe": False,
            "shared_conflict": False,
        }
    )
    steps = F.steps(entries)
    assert [s for s in steps if s["step"] == "city_line"] == [
        {
            "id": "step.city_line",
            "step": "city_line",
            "text": F.STEPS["city_line"],
            "for": ["c1", "c3"],
        }
    ]
    assert all(s["step"] != "city_line" for s in F.steps(entries[1:2]))
    held: dict[str, Any] = {"city": {"name": "Exampleton"}, "entries": entries}
    held["next_steps"] = steps
    facts = city_report.Facts(held)
    assert city_report._across(facts, {"id": "c1", "corner": "A / B"}) == "Elmtown"
    assert city_report._across(facts, {"id": "c3", "corner": "E / F"}) == ""
    assert city_report._across(facts, {"id": "c2", "corner": "C / D"}) is None
    said = city_report._steps(facts, {"c1": "1", "c2": "2", "c3": "3"})
    assert (
        "<li><strong>Places 1 and 3:</strong> ask who is responsible for the"
        " other side of the boundary. A change there may need work from both sides.</li>"
    ) in said
    # CL-05: who is across the line is asked, not assumed; CL-06: residents are told too.
    assert F.STEPS["city_line"].startswith(
        "Ask who is responsible for the other side of the boundary"
    )
    from bike_safety_ca.site import advocate_report as A

    assert A._on_line_places(held) == ("places 1 and 3", 2)
    assert A._on_line_places({**held, "next_steps": []}) == ("", 0)
    raised = A._raise(facts, {}, {}, None)
    assert (
        "For places 1 and 3, ask who is responsible for the other side of the"
        " boundary.</strong> Each is on the city boundary. A change there may need work from both"
        " sides.</li>"
    ) in raised


def test_the_facts_say_where_a_corner_lies_against_the_city_limit() -> None:
    row = pd.Series({"on_city_line": True, "in_city": False, "shared_with": "Elmtown; Oakton"})
    beyond = F.Corner(row, [{"si": 1, "la": True}, {"si": 1, "la": False}])
    assert F._city_line(beyond) == {
        "crashes_beyond_line": True,
        "on_city_line": True,
        "in_city": False,
        "shared_with": ["Elmtown", "Oakton"],
    }
    inside = F.Corner(pd.Series({"in_city": "True", "shared_with": float("nan")}), [{"la": True}])
    assert F._city_line(inside) == {
        "crashes_beyond_line": False,
        "on_city_line": False,
        "in_city": True,
        "shared_with": [],
    }


def test_a_place_with_crashes_beyond_the_line_opens_the_map_with_its_margin() -> None:
    # The crash map opens on the city alone, so a corner whose counted crashes lie
    # beyond the line showed none of them in its picture or at its link: both now ask
    # for the margin (area=all), and only where a counted crash needs it.
    from bike_safety_ca.site import city_report

    beyond = {"corners": [{"crashes_beyond_line": False}, {"crashes_beyond_line": True}]}
    assert city_report.area(beyond) == "area=all"
    assert city_report.area({"corners": [{"crashes_beyond_line": False}]}) == ""
    assert city_report.area({"name": "E / F"}) == ""
    assert city_report.area({"crashes_beyond_line": True}) == "area=all"
    facts = city_report.Facts({"city": {"id": "town"}, "numbers": {}})
    link = city_report.crash_link(facts, 37.4, -122.1, place=beyond)
    # A corner's link: its recorded crashes, unframed, so the map frames it close enough
    # for the collision diagrams, with the margin where it has crashes there.
    assert link.endswith("/town/crash-map.html?corner=37.40000,-122.10000&amp;area=all")
    plain = city_report.crash_link(facts, 37.4, -122.1, place={"corners": [{}]})
    assert plain.endswith("/town/crash-map.html?corner=37.40000,-122.10000")
    bare = city_report.crash_link(facts, 37.4, -122.1, page="crash-map.html", place=beyond)
    assert bare.endswith("/town/crash-map.html?corner=37.40000,-122.10000&amp;area=all")
    # A link naming no corner keeps its view and framing.
    wide = city_report.crash_link(facts, 37.4, -122.1, place=beyond, zoom=14)
    assert wide.endswith("/town/crash-map.html?view=unusual&amp;area=all#37.40000,-122.10000,14")
    # A picture's address: the margin where needed, and the cities across for the line's
    # names (empty when none is known, which still has the line drawn to be read).
    # The first corner's neighbours only: the picture is centred there (CTM-02).
    two = {"corners": [{"shared_with": ["Oak Town", "Elmtown"]}, {"shared_with": ["Ashby"]}]}
    assert city_report.picture(two) == "?line=Elmtown%3BOak%20Town"
    assert city_report.picture({"corners": [{}, {"shared_with": ["Ashby"]}]}) == "?line="
    assert city_report.picture({**beyond}) == "?area=all&line="
    assert city_report.picture({"name": "E / F"}) == "?line="
    # The modelled-risk rows carry the flag too (LT-02), and their links use it.
    row = {"lat": 37.4, "lon": -122.1, "crashes_beyond_line": True}
    risk = city_report.crash_link(facts, 37.4, -122.1, city_report.RISK_MAP, place=row)
    assert risk.endswith("crash-map.html?corner=37.40000,-122.10000&amp;area=all")


def test_the_risk_rows_know_the_intersections_with_crashes_beyond_the_line(
    tmp_path: Path,
) -> None:
    # The crash map's intersections with a crash in the years beyond the line (la false).
    rows = [
        {"si": 1, "y": 2020, "la": False},
        {"si": 2, "y": 2020, "la": True},
        {"si": 3, "y": 2010, "la": False},
        {"y": 2020, "la": False},
    ]
    page = tmp_path / "crash_movement_map.html"
    page.write_text(f"<script>const DATA={json.dumps(rows)};</script>")
    city = cast(F.build.City, types.SimpleNamespace(folder=tmp_path, id="town", name="Town"))
    with mock.patch.object(F.build, "found", return_value=page):
        assert F.beyond_line(city, (2018, 2022)) == {1}
        assert F.beyond_line(city, None) == {1, 3}
    with mock.patch.object(F.build, "found", return_value=None):
        assert F.beyond_line(city, None) == set()


def test_corners_on_the_city_line_are_counted_in_the_summary_and_the_counts_file() -> None:
    # Geoff, 2026-12-11: corners on the city line are pointed out everywhere.
    from bike_safety_ca.site import advocate_report as A
    from bike_safety_ca.site import city_report

    line = {"on_city_line": True, "in_city": False, "shared_with": ["Elmtown"]}
    held: dict[str, Any] = {
        "city": {"name": "Exampleton"},
        "entries": [
            {"corners": [{"name": "A / B", **line}]},
            {"corners": [{"name": "C / D"}, {"name": "E / F", **line, "shared_with": []}]},
            {"corners": [{"name": "G / H"}]},
        ],
    }
    facts = city_report.Facts(held)
    # CL-02: the listed places are the denominator; neighbours are not tied to each place.
    assert city_report.on_line_count(facts) == (
        # Not led by a bare count (report-wording pass, 2026-12-20).
        '<p class="line">Of the 3 places, 2 are on the city boundary. Changes there may need'
        " work from both sides of it.</p>"
    )
    # With a different city across at each place, no one city is named for both;
    # one shared by every place is.
    held["entries"][1]["corners"][1]["shared_with"] = ["Oakton"]
    assert "are on the city boundary." in city_report.on_line_count(facts)
    held["entries"][1]["corners"][1]["shared_with"] = ["Oakton", "Elmtown"]
    assert (
        "are on the boundary with Elmtown. Changes there may need work from both cities."
        in city_report.on_line_count(facts)
    )
    held["entries"][1]["corners"][1]["shared_with"] = []
    assert city_report.on_line_count(city_report.Facts({"entries": []})) == ""
    assert [A._on_line(x) for x in held["entries"]] == ["with Elmtown", "yes", "no"]


def _on(si: int, street: str, lat: float) -> F.Corner:
    """A made-up corner on ``street`` at ``lat`` (0.001 degrees is about 111 m)."""
    corner = _corner(si, 4, 0.1, 0)
    corner.row["street_keys"] = f"{street}; CROSS {si}"
    corner.row["latitude"] = lat
    return corner


def test_a_corridor_joins_only_corners_close_together() -> None:
    # Geoff, 2026-12-14: three corners on one street two miles apart are not one place;
    # each corner of a corridor is within CORRIDOR_M of another of them.
    near = [_on(1, "OAK", 37.000), _on(2, "OAK", 37.005), _on(3, "OAK", 37.010)]
    far = [_on(4, "OAK", 37.030), _on(5, "OAK", 37.060), _on(6, "OAK", 37.090)]
    entries = F.corridors([*near, *far])
    assert [len(e) for e in entries] == [3, 1, 1, 1]
    assert {c.row["intersection"] for c in entries[0]} == {1, 2, 3}
    assert len(F.corridors(far)) == 3  # one street, but no two within reach


def test_the_list_holds_most_places_not_most_corners() -> None:
    # Geoff, 2026-12-14: a corridor counts as one place, so grouping never shortens it.
    near = [_on(1, "OAK", 37.000), _on(2, "OAK", 37.005), _on(3, "OAK", 37.010)]
    rest = [_on(si, f"ST {si}", 37.2 + si / 100) for si in range(10, 14)]
    kept, left = F.choose([*near, *rest], most=3)
    assert len(F.corridors(kept)) == 3 and len(kept) == 5  # the corridor and two more
    assert all(x["why"] == "below the first 3 places" for x in left) and len(left) == 2


def test_a_corner_that_completes_a_corridor_can_still_fit() -> None:
    # CN-01: 25, 26 and 27 corners make 25, 26 and 25 places; all 27 fit in 25.
    alone = [_on(si, f"ST {si}", 37.2 + si / 100) for si in range(10, 34)]
    oak = [_on(si, "OAK", 37.5 + (si - 101) / 500) for si in (101, 102, 103)]
    assert [len(F.corridors([*alone, *oak][:n])) for n in (25, 26, 27)] == [25, 26, 25]
    kept, left = F.choose([*alone, *oak])
    assert len(kept) == 27 and not left


def test_the_largest_close_group_on_any_street_goes_first() -> None:
    # CN-02: Oak's far corners do not win it the corner it shares with Pine, whose
    # close group is the larger.
    shared = _on(1, "OAK", 37.000)
    shared.row["street_keys"] = "OAK; PINE"
    oak = [_on(si, "OAK", lat) for si, lat in ((2, 37.001), (3, 37.002), (4, 37.04), (5, 37.08))]
    pine = [_on(si, "PINE", lat) for si, lat in ((6, 36.994), (7, 37.005), (8, 37.006))]
    entries = F.corridors([shared, *oak, *pine])
    groups = sorted(sorted(c.row["intersection"] for c in e) for e in entries if len(e) > 1)
    assert groups == [[1, 6, 7, 8]]


def test_a_corridor_lists_each_corner_with_its_own_counts(tmp_path: Path) -> None:
    # Geoff, 2026-12-14: a corridor's corners each get a row, linked to the map there,
    # with their own counts, in order along the street; the briefing names them.
    from bike_safety_ca.site import city_report

    found = F.facts(_city(tmp_path))
    entry = found["entries"][0]
    assert entry["kind"] == "corridor"
    each = [c["figures"] for c in entry["corners"]]
    value = lambda k: found["numbers"][k]["value"]  # noqa: E731
    total = value(entry["figures"]["bike_crashes"])
    assert sum(value(f["bike_crashes"]) for f in each) == total
    severe = value(entry["figures"]["severe_crashes"])
    assert sum(value(f["severe_crashes"]) for f in each) == severe
    page = city_report.body(found, "December 2026")
    table = page[page.index('<table class="along">') :].split("</table>")[0]
    corners, words = city_report.along(entry["corners"])
    names = [city_report.cross(c["name"], "Main Street") for c in corners]
    assert sorted(names) == ["Elm Street", "Oak Street", "Pine Street"]
    assert [table.index(f">{n}</a>") for n in names] == sorted(
        table.index(f">{n}</a>") for n in names
    )
    # Said under the place's name, before the counts "at these 3 intersections".
    intro = f"This place is 3 intersections on Main Street, listed below from {words}."
    assert intro in page and page.index(intro) < page.index('<ul class="each">')
    for c in corners:
        assert f"crash-map.html?corner={c['lat']:.5f},{c['lon']:.5f}" in table
    brief = city_report.briefing(found, "December 2026")
    assert " at 3 intersections</span>" in brief
    # TC-02: the school column says students for counts of one mode, and trips for
    # older facts' added modes.
    figures = entry["corners"][0]["figures"]
    found["numbers"]["t.school"] = {"value": 60, "text": "60", "unit": "students whose ..."}
    figures["school_trips"] = "t.school"
    assert "Students on estimated school routes a day" in city_report.body(found, "December 2026")
    found["numbers"]["t.school"]["unit"] = "modeled walking and cycling trips to school"
    assert ">Estimated school trips a day<" in city_report.body(found, "December 2026")


def test_a_corridor_s_corners_in_order_along_its_street() -> None:
    from bike_safety_ca.site.city_report import along, cross, stretch

    east = [
        {"lat": 37.0, "lon": -122.0},
        {"lat": 37.0, "lon": -122.01},
        {"lat": 37.001, "lon": -122.005},
    ]
    ordered, words = along(east)
    assert words == "west to east" and [c["lon"] for c in ordered] == [-122.01, -122.005, -122.0]
    north = [{"lat": 37.0, "lon": -122.0}, {"lat": 37.01, "lon": -122.0}]
    ordered, words = along(north)
    assert words == "north to south" and [c["lat"] for c in ordered] == [37.01, 37.0]
    # About 1.1 km apart: centred between them, zoomed out to frame both.
    lat, lon, zoom = stretch(north)
    assert (round(lat, 3), lon, zoom) == (37.005, -122.0, 15)
    assert cross("Grand Avenue / Perkins Street", "Grand Avenue") == "Perkins Street"
    assert cross("A Street / B Street / Grand Avenue", "grand avenue") == "A Street / B Street"
    assert cross("Grand Ave / Perkins Street", "Grand Avenue") == "Grand Ave / Perkins Street"


def test_a_long_corridor_s_link_still_frames_it_on_a_phone() -> None:
    # CRW-01: ten corners about 756 m apart, one group about 6.8 km long.
    from bike_safety_ca.site.city_report import STRETCH_PX, stretch

    oak = [{"lat": 37.0, "lon": -122 + i * 0.0085} for i in range(10)]
    lat, _, zoom = stretch(oak)
    across = 0.0765 * 256 * 2**zoom / 360  # the span in CSS pixels at that zoom
    assert across <= STRETCH_PX < across * 2  # it fits, and one zoom closer would not
    assert stretch([{"lat": 37.0, "lon": -122.0}] * 3)[2] == 18  # one spot: close in


def test_a_draft_plan_is_never_called_adopted() -> None:
    """A city whose plan is a draft (``draft: true``): the report, the briefing and the
    residents' report call it a draft and ask whether it has been adopted."""
    from bike_safety_ca.site import advocate_report as A
    from bike_safety_ca.site import city_report

    entries = [
        {
            "id": "c1",
            "place": "1",
            "kind": "corner",
            "corners": [{"name": "A / B"}],
            "routes": {"kid_route": False},
            "_severe": False,
            "shared_conflict": False,
        }
    ]
    findings = {"places": [{"kind": "crossing"}]}
    held: dict[str, Any] = {
        "city": {"name": "Exampleton"},
        "entries": entries,
        "next_steps": F.steps(entries, findings),
    }
    source = {"name": "Exampleton Active Plan (draft)", "url": "https://example.org/p.pdf"}
    adopted = city_report._steps(city_report.Facts(held), {"c1": "1"})
    assert "adopted active transportation plan" in adopted
    drafted = city_report.Facts({**held, "plan_draft": True})
    shown = city_report._steps(drafted, {"c1": "1"})
    assert "draft active transportation plan" in shown
    assert "whether the plan has been adopted" in shown
    assert "adopted plans" not in shown and "adopted active" not in shown
    plans = {"c1": {"page": 12}}
    raised = A._raise(drafted, {}, plans, {**source, "draft": True})
    assert "is a draft plan for walking and cycling" in raised
    # Report-wording pass (2026-12-20, review RW-02): one place is cited directly, with
    # what its page is a page of; several are listed after what the list cites.
    assert "It proposes a project at place 1 (page 12 of the plan's PDF)." in raised
    two = {"c1": {"page": 12}, "c2": {"page": 14}}
    held2 = {**held, "entries": [*entries, {**entries[0], "id": "c2", "place": "2"}]}
    drafted2 = city_report.Facts({**held2, "plan_draft": True})
    assert (
        "It proposes projects at these places, each with its page in the plan's PDF: place 1"
        " (page 12) and place 2 (page 14)."
        in A._raise(drafted2, {}, two, {**source, "draft": True})
    )
    assert "already agreed" not in raised and "sets the city" not in raised
    assert "already agreed" in A._raise(drafted, {}, plans, source)


RIGHT_TURN = "cyclist going straight; car or truck right turn, same direction"
STRAIGHT = "cyclist going straight; car or truck going straight, same direction"


def test_excess_kinds_finds_a_kind_that_stands_out() -> None:
    """A corner where most crashes are one kind rare elsewhere stands out; one with the
    city's usual mix, or too few crashes, does not (Geoff, 2026-12-14)."""
    tallies = {
        1: ["right turn"] * 5 + ["straight"],
        2: ["straight"] * 4,
        3: ["right turn"] * 3,  # too few crashes to test
        **{n: ["straight"] * 3 + ["fall"] for n in range(4, 12)},
    }
    found = F.excess_kinds(tallies)
    assert [(site, kind, x, n) for _, site, kind, x, n, _ in found] == [(1, "right turn", 5, 6)]
    # Its baseline leaves the corner out, and keeps corner 3 though too small to test:
    # the others' right turns, 3 of 39 (4 + 3 + 8 x 4).
    assert found[0][5] == pytest.approx(3 / 39)
    # The city's usual mix everywhere: nothing stands out.
    assert F.excess_kinds({n: ["straight"] * 3 + ["fall"] for n in range(1, 12)}) == []


def test_crash_kinds_and_streets_to_study_in_the_report(tmp_path: Path) -> None:
    from bike_safety_ca.site import city_report

    city = _city(tmp_path)
    crashes = _crashes()
    first = [c for c in crashes if c["si"] == 1 and c["y"] >= 2015]
    for c in crashes:
        c["pk"] = STRAIGHT
    for c in first[:5]:
        c["pk"] = RIGHT_TURN
    _page(city.folder / "crash_movement_map.html", crashes)
    held = F.facts(city)
    kinds = held["crash_kinds"]
    assert [(k["name"], k["kind"]) for k in kinds] == [
        ("Elm Street / Main Street", "car or truck right turn")
    ]
    numbers = held["numbers"]
    assert numbers[kinds[0]["crashes"]]["value"] == 5 and numbers[kinds[0]["of"]]["value"] == 6
    assert numbers[kinds[0]["city_share"]]["text"] == "0%"
    assert kinds[0]["listed"] and kinds[0]["entry"]
    # No street table for the city: no streets to study.
    assert held["streets_to_study"] == []
    # Said in "What could help" (``site/what_helps.py``), not in a list of its own.
    page = city_report.body(held, "December 2026")
    assert "Streets to study" not in page

    table = city.folder / "corridors" / "corridor_forecast_cyclists_city.csv"
    table.parent.mkdir()
    pd.DataFrame(
        {
            # The table's tidied name, written out from the ranking's streets.
            "": ["Main (Exampleton)"] + [f"Street {n} (Exampleton)" for n in range(2, 7)],
            "km": [3.21] * 6,
            "past crashes": [20 - n for n in range(6)],
            "expected": [19.04 - n for n in range(6)],
            "expected per km": [5.0] * 6,
            "of which at corners": [12.0] * 6,
            "between corners": [7.04 - n for n in range(6)],
        }
    ).to_csv(table, index=False)
    held = F.facts(city)
    streets = held["streets_to_study"]
    assert [s["name"] for s in streets] == ["Main Street"] + [
        f"Street {n}" for n in range(2, F.STREET_TOP + 1)
    ]
    numbers = held["numbers"]
    assert numbers[streets[0]["km"]]["text"] == "3.2 km"
    # The page gives miles (3.21 km is 1.99 miles), and an estimate of 10 or more as a
    # whole number.
    assert numbers[streets[0]["miles"]]["text"] == "2.0 miles"
    assert numbers[streets[0]["expected"]]["text"] == "about 19"
    page = city_report.body(held, "December 2026")
    assert "<h2>Streets to study</h2>" in page
    assert (
        "<strong>Main Street</strong> (2.0 miles in the city): police recorded 20 bike"
        " crashes on it."
    ) in page


def test_what_could_help_opens_the_reports_and_the_table_ends_the_full_one(tmp_path: Path) -> None:
    from bike_safety_ca.site import advocate_report, city_report

    said = {"staff": "[S]", "residents": "[R]", "briefing": "[B]"}
    held = F.facts(_city(tmp_path)) | {"helps": said, "compared": "[T]"}
    staff = city_report.body(held, "December 2026")
    order = [
        "What this report finds",
        "[S]",
        '<ol class="corners',
        "How the list was made, and its limits",
        "[T]",
        "<h2>Sources",
    ]
    assert sorted(order, key=staff.index) == order
    own = advocate_report.body(held, "December 2026", {})
    assert own.index("[R]") < own.index("How to raise this")
    assert "[S]" not in own and "[T]" not in own
    # What the crashes share is said there in both, and in the briefing alone otherwise.
    assert held["patterns"] and "have in common" not in staff + own
    # A third or more of the crashes with a child is said among the findings (Geoff's
    # project, 2026-12-29), with the places it is for; a smaller share is not.
    figures = [x["figures"] for x in held["entries"]]
    for there in (True, False):
        for f in figures:
            crashes = held["numbers"][f["bike_crashes"]]["value"]
            held["numbers"][f["child_crashes"]] = {"value": crashes if there else 0, "text": ""}
        for page in (city_report.body(held, "x"), advocate_report.body(held, "x", {})):
            assert ("A child was cycling in " in page) is there
    # In the briefing only while it still prints on two pages.
    brief = city_report.briefing(held, "December 2026")
    assert "[B]" in brief and "helps" in city_report.filled(brief)
    assert "[B]" not in city_report.plain(brief)


def test_excess_kinds_counts_every_city_kind_at_a_tested_corner() -> None:
    """SCR-01: the false discovery rate is over every kind the city has at each tested
    corner, not only the kinds seen there, so a weak case is not kept."""
    tallies = {1: list("AAAA"), 2: list("AAB"), 3: list("BBA"), 4: list("AB")}
    assert F.excess_kinds(tallies) == []


def test_crash_kinds_refuse_a_map_from_another_build(tmp_path: Path) -> None:
    """SCR-02: a crash counts for a ranked corner only when the map's intersection is at
    it, for every corner, not only the stand-out ones."""
    city = _city(tmp_path)
    sites = _sites()
    sites[6]["lat"] = 37.05  # corner 7, not a stand-out corner, a kilometre off
    _page(city.folder / "crash_movement_map.html", _crashes(), sites)
    with pytest.raises(ValueError, match="Pine Street / Oak Street"):
        F.facts(city)


@pytest.mark.parametrize(
    ("methods", "said", "lead"),
    [
        (
            ("street-length model", "length and car crash model"),
            "The street model's estimate is",
            # Geoff (2026-12-20): the section says first what it is.
            "These are the streets where the site's street model expects the most bike crashes",
        ),
        (
            ("street-length model", "past crashes"),
            "Its figures between intersections are the bike crashes police recorded there, not",
            "These are the streets with the highest figures from the site's street model",
        ),
        (
            ("past crashes", "past crashes"),
            "Its figures at intersections and between intersections are the bike crashes police",
            "These are the streets with the most bike crashes recorded by police in the city",
        ),
        (
            None,
            "Whether its figures are estimates or recorded counts was not given.",
            "These are the streets with the highest figures from the site's street model",
        ),
    ],
)
def test_streets_to_study_say_when_the_model_fell_back(
    tmp_path: Path, methods: tuple[str, str] | None, said: str, lead: str
) -> None:
    """SCR-03: a part the street model fell back on is its recorded count, and the page
    neither calls it an estimate nor says the model expects the streets' crashes."""
    from bike_safety_ca.site import city_report

    city = _city(tmp_path)
    folder = city.folder / "corridors"
    folder.mkdir()
    pd.DataFrame(
        {"": ["Main (Exampleton)"], "km": [1.0], "past crashes": [5], "expected": [5.0]}
        | {"expected per km": [5.0], "of which at corners": [3.0], "between corners": [2.0]}
    ).to_csv(folder / "corridor_forecast_cyclists_city.csv", index=False)
    if methods is not None:
        pd.DataFrame(
            {
                "outcome": ["All cyclists", "Cyclists 18 or under"],
                "at corners": [methods[0], "past crashes"],
                "between corners": [methods[1], "past crashes"],
                "fallback reasons": ["", "too few"],
            }
        ).to_csv(folder / "corridor_forecast_methods.csv", index=False)
    page = city_report.body(F.facts(city), "December 2026")
    assert said in page and lead in page
    fitted = said == "The street model's estimate is"
    assert ("The street model's estimate is" in page) == fitted
    # The section alone: the next steps after it name the list of intersections "where
    # the model expects the most bike crashes".
    section = page.split("Streets to study")[1].split("</section>")[0]
    assert ("expects" in section) == fitted


def test_an_estimate_is_stored_as_computed_and_a_group_s_is_a_total() -> None:
    """RPW-04: the stored value is the estimate itself, so its words, a total over the
    places and "fewer than 1" are all decided from one number. RPW-03: a group's figure
    is the sum over its intersections, and its unit says so. Made-up corners."""
    from bike_safety_ca.site import city_report

    numbers = F.Numbers()
    ids = F._corner_figures(numbers, "corner.1", [_corner(1, 3, 0.951, 0)])
    held = numbers.held[ids["typical_crashes"]]
    assert held["value"] == 0.951 and held["text"] == "about 1.0"
    assert "in total" not in held["unit"]
    facts = city_report.Facts({"numbers": numbers.held})
    assert city_report._estimate(facts, ids["typical_crashes"]) == "about 1.0"
    members = [_corner(2, 9, 5.27, 0), _corner(3, 8, 5.27, 0), _corner(4, 2, 0.004, 0)]
    ids = F._corner_figures(numbers, "corridor.2", members)
    held = numbers.held[ids["typical_crashes"]]
    assert held["value"] == pytest.approx(10.544) and held["text"] == "about 11"
    assert held["unit"].endswith("in total over this place's intersections")
    # One of its intersections, in the group's table: the same rule, without "about".
    one = F._one_corner(numbers, "corridor.2.corner.3", members[2])
    assert numbers.held[one["typical_crashes"]] == {
        "value": 0.004,
        "text": "under 0.1",
        "unit": "bike crashes a similar intersection would usually have over the same years",
    }


def test_no_overlap_with_the_main_list_is_not_no_intersection_with_more_crashes(
    tmp_path: Path,
) -> None:
    """RPW-01: the overlap fact counts intersections that met the main list's test. The
    page (Geoff, 2026-12-20) says which are on the report's list by place number, in
    plain words with no "test", and one off the report's list that met it says so."""
    from bike_safety_ca.site import city_report

    found = F.facts(_city(tmp_path))
    unit = found["numbers"]["risk.standout"]["unit"]
    assert "met the test the main list is drawn by: at least 2 bike crashes" in unit
    assert "had more bike crashes" not in unit
    for r in found["modelled_risk"]:
        r["standout"] = r["listed"] = False
        r["entry"] = None
    found["numbers"]["risk.standout"] = {"value": 0, "text": "0", "unit": unit}
    page = city_report.body(found, "December 2026")
    section = page[page.index('<section class="risk">') :]
    section = section[: section.index("</section>")]
    assert "None of the intersections below is on that list." in section
    assert "that test" not in section and "list's test" not in section
    assert "not one of the places in this report" not in section
    # One that met it without being listed above says so in plain words.
    found["modelled_risk"][0]["standout"] = True
    page = city_report.body(found, "December 2026")
    section = page[page.index('<section class="risk">') :]
    section = section[: section.index("</section>")]
    assert section.count("It is not one of the places in this report.") == 1
    assert "that test" not in section and "list's test" not in section
    # Chance is spoken of only at 95% or more (CRF-01).
    first = found["modelled_risk"][0]
    said = "It also had more bike crashes than similar intersections"
    for sure, words in ((False, f"{said}. It is not"), (True, f"{said}, which is hard to explain")):
        first["very_likely"] = sure
        found["numbers"][first["bike_crashes"]]["value"] = 3
        page = city_report.body(found, "December 2026")
        section = page[page.index('<section class="risk">') :]
        section = section[: section.index("</section>")]
        assert words in section and ("by chance" in section) == sure
    # R2C-09: one on too few crashes keeps that caution, and one still watched after a
    # change says so rather than that it is past the report's places.
    first = found["modelled_risk"][0]
    found["numbers"][first["bike_crashes"]]["value"] = 2
    first["change_note"] = {"changes": [{"label": "Protected bike lane", "month": "2024-05"}]}
    page = city_report.body(found, "December 2026")
    section = page[page.index('<section class="risk">') :]
    section = section[: section.index("</section>")]
    assert "similar intersections, but too few to be sure." in section
    assert "by chance" not in section
    assert "The city rebuilt it recently, so it is watched rather than ranked." in section


def test_the_band_maps_key_says_only_the_marks_it_has() -> None:
    # Geoff, 2026-12-19: the map at the top numbers only the report's own places and draws
    # the site's other stand-out corners with no number; the caption is its key, and
    # names only the marks the picture has. (The W marks for places to watch went with
    # them, Geoff 2026-12-20: a 2-crash corner is a numbered place.)
    from bike_safety_ca.site import city_report

    corner = {"lat": 34.0, "lon": -118.0}
    held: dict[str, Any] = {
        "entries": [{"corners": [corner]}, {"corners": [corner, corner, corner]}],
        "numbers": {"city.standout_corners": {"value": 9, "text": "9"}},
    }
    key = city_report.band_key(city_report.Facts(held))
    assert "A number is the place's number in this report." in key
    assert "one of the site's other such intersections" in key  # 9 > 4
    assert "dashed" not in key and "W1" not in key and "to watch" not in key
    # Every stand-out corner in the report and one changed corner still watched: no
    # unnumbered circles to name, and the dashed ring said.
    held["changed_watching"] = [{"name": "A Street / B Street"}]
    held["numbers"]["city.standout_corners"]["value"] = 5
    key = city_report.band_key(city_report.Facts(held))
    assert "other such" not in key
    assert "A dashed grey ring is a corner the city has changed, still being watched." in key
    # One more stand-out corner than the marks: it is a circle with no number.
    held["numbers"]["city.standout_corners"]["value"] = 6
    assert "other such" in city_report.band_key(city_report.Facts(held))


def test_the_restyled_report_and_briefing(tmp_path: Path) -> None:
    # Geoff, 2026-12-15: a title band with the stand-out corners map, the findings set
    # apart, the method folded away, each place's comparison as bars, and in the
    # briefing short facts on each card in place of the comparison's sentence.
    from bike_safety_ca.site import city_report

    city = _city(tmp_path)
    _with_months(city)
    held = F.facts(city, changes=F.street_changes(_changes(tmp_path, ELM), "town"))
    band = {city_report.BAND_MAP: "stand-out-map.webp"}
    full, plain = city_report.body(held, "x", band), city_report.body(held, "x")
    brief = city_report.briefing(held, "December 2026", pictures=band)
    for page in (full, brief):
        assert '<figure class="bmap"><img src="stand-out-map.webp"' in page
        assert "<h2>What this report finds</h2>" in page
        assert '<details class="how"><summary>How this list was made</summary>' in page
    assert "bmap" not in plain and '<div class="band">' in plain
    # In the briefing the map and the cards' facts are parts the build may cut.
    assert '<!--fill:bandmap--><figure class="bmap">' in brief
    assert "<!--fill:" not in full
    timed = [x for x in held["entries"] if x["figures"].get("typical_crashes") is not None]
    assert timed and full.count('<div class="crashes">') == len(timed)
    # A table of the places opens both; in the briefing it takes the cards' place.
    for page in (full, brief):
        assert page.count('<table class="places">') == 1
    assert '<ol class="corners">' in full and '<ol class="corners">' not in brief


def test_a_slide_says_what_the_plan_says_of_its_place() -> None:
    # RRS-02: the card's plan line keeps the full report's three cases: the place named,
    # its street named with no limits, or neither.
    from bike_safety_ca.site import city_report as cr

    plan = {"plan": "Made-up Plan", "url": "https://example.org/p.pdf", "page_links": True}
    item = {"id": "P9", "type": "bike", "street": "Oak St", "cross_a": "", "cross_b": "", "page": 4}
    held = {
        "entries": [],
        "numbers": {"n": {"text": "3", "value": 3}, "z": {"text": "0", "value": 0}},
        "plan_lines": {
            "plan": plan,
            "entries": {"corner.1": [item], "corner.2": [], "corner.3": []},
            "street": {"corner.2": [item]},
        },
    }
    facts = cr.Facts(held)
    said = {n: cr._brief_facts(facts, {"id": f"corner.{n}"}) for n in (1, 2, 3)}
    assert "<b>City plan:</b> Named in the Made-up Plan." in said[1]
    assert "The Made-up Plan names this street but does not say where along it." in said[2]
    assert "<b>City plan:</b> Not named in the Made-up Plan." in said[3]


def test_a_slide_says_the_students_as_the_site_does() -> None:
    """The mode with more, as potential students a school day."""
    from bike_safety_ca.site import city_report as cr

    numbers = {"w": {"text": "40", "value": 40}, "b": {"text": "162", "value": 162}}
    routes = {"school_walk_trips": "w", "school_bike_trips": "b"}
    said = cr._brief_facts(
        cr.Facts({"entries": [], "numbers": numbers}), {"id": "corner.1", "routes": routes}
    )
    assert (
        "Up to about 162 students a school day on estimated cycling routes to school (modeled)."
        in said
    )


def test_a_plan_table_row_is_cited_by_its_row_not_a_page(tmp_path: Path) -> None:
    from bike_safety_ca.site import advocate_report as A
    from bike_safety_ca.site import city_report as cr

    plan = {"plan": "Town Bike Plan (2019)", "url": "https://example.org/projects.xls"}
    item = {
        "id": "3007",
        "type": "bike",
        "kind": "segment",
        "street": "Maple Avenue",
        "cross_a": "Oak Street",
        "cross_b": "Elm Road",
        "priority": "Yes",
        "page": None,
        "row": "proposed projects, ID 3007",
        "project": "Class IV Separated Bikeway",
        "status": "Short Term",
    }
    said = cr._plan_said(plan, item)
    assert "Maple Avenue, Oak Street to Elm Road" in said
    assert "(Class IV Separated Bikeway, Short Term, priority Yes)" in said
    # The row alone: the section names the plan once (Geoff, 2026-12-19).
    assert '<a href="https://example.org/projects.xls">proposed projects, ID 3007</a>' in said
    assert "page" not in said
    # The residents' report lists the place by the row, said to be a table row.
    plans, source = build.lined_plans({"plan": plan, "entries": {"corner.1": [item]}})
    assert plans == {"corner.1": {"row": "proposed projects, ID 3007"}}
    found = F.facts(_city(tmp_path))
    first = found["entries"][0]
    page = A.body(
        found,
        "December 2026",
        WHO,
        plans={first["id"]: plans["corner.1"]},
        plan_source={"name": plan["plan"], "url": plan["url"]},
    )
    # Report-wording pass (2026-12-20, review RW-02): one place, cited directly as a row
    # of the plan's project tables.
    assert (
        f"It has a project at place {first['place']} (proposed projects, ID 3007, in the plan's"
        " project tables)." in page
    )
    assert "PDF" not in page


def test_a_place_gives_three_plan_items_and_counts_the_rest() -> None:
    # Geoff, 2026-12-19: each place gives at most three plan items, each by its page or
    # row alone, then how many more the plan has there; one intersection named from
    # either street is said once.
    from bike_safety_ca.site import city_report as cr

    plan = {"plan": "Made-up Plan", "url": "https://example.org/p.xls"}
    rows = [
        {
            "type": "bike",
            "kind": "segment",
            "street": "Oak St",
            "cross_a": f"{i} St",
            "cross_b": f"{i + 1} St",
            "page": None,
            "row": f"projects, ID {i}",
        }
        for i in range(1, 6)
    ]
    spot = {"type": "bike", "kind": "spot", "street": "Oak St", "cross_a": "Elm St", "page": 3}
    turned = dict(spot, street="Elm St", cross_a="Oak St", row="intersections, ID 9", page=None)
    held: dict[str, Any] = {
        "plan_lines": {"plan": plan, "entries": {"corner.1": [spot, turned, *rows]}}
    }
    said = cr._in_plan(cr.Facts(held), {"id": "corner.1"})
    assert said.count("<a ") == 3 and said.endswith("; and 3 more in the plan.</p>")
    assert ">page 3</a>" in said and ">projects, ID 1</a>" in said and "Made-up Plan" not in said
    assert "intersections, ID 9" not in said  # the same intersection from Elm St
    # RT-02: with no item at the place, the nearest takes one of the three: two of the
    # street's rows, how many more, then the nearest.
    whole = [
        dict(r, kind="segment", cross_a=None, cross_b=None, row=f"projects, ID {i}")
        for i, r in enumerate(rows[:4], 1)
    ]
    near = dict(rows[4], street="Pine St", metres=64)
    held["plan_lines"] |= {
        "entries": {"corner.1": []},
        "street": {"corner.1": whole},
        "nearest": {"corner.1": near},
    }
    said = cr._in_plan(cr.Facts(held), {"id": "corner.1"})
    assert said.count("<a ") == 3 and "; and 2 more in the plan." in said
    assert ">projects, ID 5</a>" in said  # the nearest
    del held["plan_lines"]["street"], held["plan_lines"]["nearest"]
    # Three or fewer: no count of more.
    held["plan_lines"]["entries"]["corner.1"] = rows[:3]
    assert "more in the plan" not in cr._in_plan(cr.Facts(held), {"id": "corner.1"})
    # The section names the plan once, in full, linked.
    assert cr.plan_named(cr.Facts(held)) == (
        'The city\'s plan here is <a href="https://example.org/p.xls">the Made-up Plan</a>.'
        " Each item gives its page or project ID."
    )
    assert cr.plan_named(cr.Facts({})) == ""


def test_one_street_change_is_suggested_once_at_a_place() -> None:
    # Geoff, 2026-12-19: a study that scores one change on one street as two runs of
    # sections said it twice at one place; the one that helps the most people is kept.
    from bike_safety_ca.site import city_report as cr

    numbers = {"a": {"value": 568, "text": "568"}, "b": {"value": 853, "text": "853"}}
    lane = {"study": "S", "mode": "bike", "treatment": "protected bike lane", "along": True}
    one = dict(lane, label="Main Street (110 sections)", helped="a", key="k", rank=2)
    two = dict(lane, label="Main Street (69 sections)", helped="b", key="k", rank=1)
    other = dict(lane, label="Elm Street (3 sections)", helped="a", key="k", rank=3)
    kept = cr._one_each(cr.Facts({"numbers": numbers}), [one, other, two])
    assert kept == [two, other]
    # A different change on the same street is its own suggestion.
    signal = dict(one, treatment="signal")
    assert len(cr._one_each(cr.Facts({"numbers": numbers}), [one, signal])) == 2
    # RT-01: two crossings of one street on a corridor, alike in words, are two places.
    cross = {
        "study": "S",
        "mode": "walk",
        "treatment": "signal",
        "label": "Crossing of Main Street",
    }
    first = dict(cross, run="walk", key="signal", rank=1, helped="b", lat=37.003)
    second = dict(cross, run="walk", key="signal", rank=2, helped="a", lat=37.006)
    assert cr._one_each(cr.Facts({"numbers": numbers}), [first, second]) == [first, second]


def test_two_rows_of_a_project_table_at_one_place_are_both_said() -> None:
    from bike_safety_ca.site import city_report as cr

    one = {
        "type": "bike",
        "kind": "segment",
        "street": "Oak St",
        "cross_a": "A St",
        "cross_b": "B St",
        "page": None,
        "row": "projects, ID 1",
    }
    two = dict(one, row="projects, ID 2")
    assert [m["row"] for m in cr._distinct([one, two, dict(one)])] == [
        "projects, ID 1",
        "projects, ID 2",
    ]
    # Items read from a PDF are still said once for one place and use.
    pdf = dict(one, row="", page=4)
    assert len(cr._distinct([pdf, dict(pdf, page=9)])) == 1


def _findings_site(city: build.City) -> build.Site:
    return build.Site("Bike safety", "Intro.", (), {}, (city,), url="https://example.org")


def test_a_city_s_findings_deck_is_its_report_in_slides(tmp_path: Path) -> None:
    # The findings as slides (Geoff, 2026-12-16: "a deck as an alternative sharing
    # mechanism to the 2-pager / full report"): every figure from the facts, as the
    # reports give them, each place's own slide from the first, and no plan slide
    # without the plan's lines.
    from bike_safety_ca.site import city_report, findings_deck

    city = _city(tmp_path)
    _with_months(city)
    held = F.facts(city)
    entries = held["entries"]
    first = entries[0]
    pictures = {first["id"]: "1.webp", city_report.BAND_MAP: "stand-out-map.webp"}
    page = findings_deck.page(
        _findings_site(city),
        held,
        pictures,
        {first["id"]: "diagram-1.webp"},
        "briefing.html",
        ["Made-up credit."],
    )
    slides = re.findall(r'<section class="slide[ "]', page)
    shown = min(findings_deck.SHOWN, len(entries))
    patterns = 1 if city_report._patterns(city_report.Facts(held)) else 0
    assert len(slides) == 3 + shown + patterns + 1
    name = held["city"]["name"]
    assert f"Bike safety findings · {html.escape(name)}" in page
    assert f"<h1>Bike safety in {html.escape(name)}: places to start</h1>" in page
    # The pictures beside the report's page, the diagrams beside the deck's.
    assert 'src="../stand-out-map.webp"' in page and 'src="../1.webp"' in page
    assert 'src="diagram-1.webp"' in page
    # Each place's slide gives its count in the facts' own words.
    facts = city_report.Facts(held)
    for x in entries[:shown]:
        assert f"Place {x['place']}" in page
        assert f"{city_report._count(facts, x['figures'])} recorded" in page
    # Its links: the full report and the briefing beside it, and the sources.
    assert 'href="../index.html">The full report' in page
    assert 'href="../briefing.html">The two-page briefing' in page
    assert "Made-up credit." in page
    assert "top " not in page.lower().replace("top:", "")
    assert "city's plan says" not in page and 'class="dots"' not in page
    assert "Draft" not in page


def test_a_findings_deck_shows_the_plan_check_as_dots_each_with_its_page(
    tmp_path: Path,
) -> None:
    from bike_safety_ca.site import findings_deck

    city = _city(tmp_path)
    _with_months(city)
    held = F.facts(city)
    ids = [x["id"] for x in held["entries"]]
    assert len(ids) >= 2  # the fixture lists a place named and one not
    item = {
        "id": "B1",
        "type": "bike",
        "street": "Maple Avenue",
        "cross_a": "Oak Street",
        "cross_b": "Elm Road",
        "priority": "High",
        "page": 12,
    }
    plan = {
        "plan": "Made-up Active Plan",
        "url": "https://example.org/plan.pdf",
        "page_links": True,
    }
    held["plan_lines"] = {"plan": plan, "entries": {ids[0]: [item]}, "street": {}}
    page = findings_deck.page(_findings_site(city), held, {}, {}, "briefing.html", [], draft=True)
    dots = page[page.index('<ul class="dots">') :]
    dots = dots[: dots.index("</ul>")]
    assert dots.count("<li") == min(len(ids), 10)
    named, *others = re.findall(r'<li class="(\w+)">', dots)
    assert named == "named" and set(others) == {"none"}
    # The claim names the plan and its page, linked to that page.
    # Each place's page is linked to it; the plan is named once, above the dots.
    assert 'href="https://example.org/plan.pdf#page=12">page 12</a>' in dots
    assert "Made-up Active Plan lists projects at 1 of the" in page
    # No pictures: no figure, and the report's draft label on the cover.
    assert "<img" not in page
    assert '<span class="draft">Draft</span>' in page


def test_a_findings_slide_gives_a_place_s_first_plan_items_and_counts_the_rest(
    tmp_path: Path,
) -> None:
    # A long plan line ran off its slide (Oakland, four items): the slide gives the
    # first two, each with its page, and says how many more the full report has.
    from bike_safety_ca.site import city_report, findings_deck

    city = _city(tmp_path)
    _with_months(city)
    held = F.facts(city)
    first, second, *_ = held["entries"]
    plan = {"plan": "Made-up Plan", "url": "https://example.org/p.pdf", "page_links": True}
    items = [
        {"id": f"B{n}", "type": "bike", "street": f"Street {n}", "priority": "High", "page": n}
        for n in (3, 4, 5)
    ]
    held["plan_lines"] = {"plan": plan, "entries": {first["id"]: items}, "street": {}}
    facts = city_report.Facts(held)
    line = findings_deck._plan_line(facts, first)
    assert "Street 3" in line and "Street 4" in line and "Street 5" not in line
    assert 'href="https://example.org/p.pdf#page=4">page 4</a>' in line
    assert "1 more in the full report" in line
    assert "does not name this place" in findings_deck._plan_line(facts, second)
    held["plan_lines"]["street"] = {second["id"]: [items[2]]}
    street = findings_deck._plan_line(city_report.Facts(held), second)
    assert "names this street but does not say where along it" in street
    assert ">page 5</a>" in street


def test_a_findings_deck_links_each_place_once_escaped_and_names_a_corridor_s_corner(
    tmp_path: Path,
) -> None:
    # FD-01: the crash map's address escaped once, so its query reads as written;
    # FD-04: a place of several intersections is pictured at its first, and says so.
    from urllib.parse import parse_qs, urlsplit

    from bike_safety_ca.site import findings_deck

    city = _city(tmp_path)
    _with_months(city)
    held = F.facts(city)
    held["entries"][0]["corners"][0]["crashes_beyond_line"] = True
    diagrams = {x["id"]: f"d{n}.webp" for n, x in enumerate(findings_deck.shown(held))}
    page = findings_deck.page(_findings_site(city), held, {}, diagrams, "briefing.html", [])
    assert "&amp;amp;" not in page
    hrefs = [html.unescape(h) for h in re.findall(r'href="([^"]*crash-map[^"]*)"', page)]
    assert hrefs and all("amp;" not in h for h in hrefs)
    assert any("area" in parse_qs(urlsplit(h).query) for h in hrefs)
    corridors = [x for x in findings_deck.shown(held) if len(x["corners"]) > 1]
    assert corridors  # the fixture's Main Street corridor
    many = len(corridors[0]["corners"])
    assert f"the first of this place&#x27;s {many} intersections.</figcaption>" in page


def test_a_findings_plan_slide_counts_the_places_past_its_dots(tmp_path: Path) -> None:
    # FD-03: the summary counts the whole report; the places past the dots get a line.
    from bike_safety_ca.site import findings_deck

    city = _city(tmp_path)
    _with_months(city)
    held = F.facts(city)
    base = held["entries"]
    held["entries"] = [{**base[n % len(base)], "id": f"p{n}", "place": n + 1} for n in range(11)]
    plan = {"plan": "Made-up Plan", "url": "https://example.org/p.pdf", "page_links": True}
    item = {"id": "B1", "type": "bike", "street": "Oak", "priority": "High", "page": 7}
    held["plan_lines"] = {"plan": plan, "entries": {"p10": [item]}, "street": {}}
    page = findings_deck.page(_findings_site(city), held, {}, {}, "briefing.html", [])
    assert "Places 11 to 11 are in the full report: the plan lists projects at 1 of them." in page


def test_a_listed_place_s_link_opens_its_corner_s_collision_diagrams() -> None:
    # Geoff, 2026-12-16: "See each crash on the crash map" for a corridor opened the
    # stand-out view with nothing open; 2026-12-17: open them on the diagrams. A
    # corner's link opens its recorded crashes; a corridor's, its first corner's.
    from bike_safety_ca.site import city_report

    facts = city_report.Facts({"city": {"id": "town"}, "numbers": {}})
    one = {"kind": "corner", "corners": [{"lat": 37.4, "lon": -122.1}]}
    assert city_report.place_link(facts, one).endswith(
        "/town/crash-map.html?corner=37.40000,-122.10000"
    )
    # A corridor's lands on its first corner's diagrams: its corners together fit only
    # at a zoom with none.
    corners = [{"lat": 37.41, "lon": -122.1}, {"lat": 37.4, "lon": -122.1}]
    corridor = {"kind": "corridor", "corners": corners}
    link = city_report.place_link(facts, corridor)
    assert link.endswith("/town/crash-map.html?corner=37.41000,-122.10000")
    # RD-01: the corner as the map keys it, a tie rounded away from zero as JavaScript's
    # toFixed does (Python's own formatting writes 34.01562), for a corner and a
    # corridor's first alike: with no framing, a key the map does not know opens the city.
    tie = {"kind": "corner", "corners": [{"lat": 34.015625, "lon": -118.04}]}
    assert city_report.place_link(facts, tie).endswith("?corner=34.01563,-118.04000")
    ties = {"kind": "corridor", "corners": [*tie["corners"], {"lat": 34.02, "lon": -118.04}]}
    assert city_report.place_link(facts, ties).endswith("?corner=34.01563,-118.04000")
    # With the margin, where a crash at one of its corners is beyond the city line.
    beyond = {
        "kind": "corner",
        "corners": [{"lat": 37.4, "lon": -122.1, "crashes_beyond_line": True}],
    }
    assert city_report.place_link(facts, beyond).endswith(
        "?corner=37.40000,-122.10000&amp;area=all"
    )


def test_a_findings_deck_lists_every_place_and_links_each_number_to_a_slide(
    tmp_path: Path,
) -> None:
    # Geoff, 2026-12-16: the next steps named places 4 to 25, which no slide showed. The
    # deck lists every place, ten to a slide, and each place number links to the slide
    # that shows it: its own where it has one, else the slide that lists it.
    from bike_safety_ca.site import findings_deck

    city = _city(tmp_path)
    _with_months(city)
    held = F.facts(city)
    first = held["entries"][0]
    held["entries"] = [
        {**first, "id": f"corner.{n}", "place": n, "name": f"Made-up Street {n}"}
        for n in range(1, 26)
    ]
    page = findings_deck.page(_findings_site(city), held, {}, {}, "briefing.html", [])
    assert page.count("<li data-place=") == 25
    assert page.count('aria-label="The places, continued"') == 2
    assert ": 11 to 20</h2>" in page and ": 21 to 25</h2>" in page
    assert "#place-" not in page and "more in the full report" not in page.split("steps")[0]
    count = len(re.findall(r'<section class="slide[ "]', page))
    targets = [int(n) for n in re.findall(r'href="#(\d+)"', page)]
    assert targets and all(1 <= n <= count for n in targets)
    # Place 1 has a slide of its own; place 25 only its row, which links to the map.
    own = 3 + 2 + 1  # the cover, the comparison, three slides of places, then place 1's
    assert f'<li data-place="1"><a href="#{own}">' in page
    assert '<li data-place="25"><a href="https://' in page


def test_next_step_numbers_link_only_the_places_the_deck_lists() -> None:
    from bike_safety_ca.site import findings_deck

    # Place 20 is not on the deck's slides: its number is said, not linked.
    label = "Places 2, 13 and 20"
    linked = findings_deck._linked_numbers(label, {"1", "2", "13"})
    assert linked == ('Places <a href="#place-2">2</a>, <a href="#place-13">13</a> and 20')
    # Counts of places are not places: neither number is a link.
    for counted in ("5 of the 8 places", "All places", "11 of the 25 places"):
        assert findings_deck._linked_numbers(counted, {str(n) for n in range(1, 26)}) == counted
    with pytest.raises(ValueError, match="place 7"):
        findings_deck._numbered(['<section aria-label="x"><a href="#place-7">7</a></section>'])


def test_a_stacked_deck_s_links() -> None:
    # AP-01: a stacked deck (a phone) scrolls to the slide a number links to, also on a
    # second tap of a link to the slide already in the address (no hashchange fires
    # then). (AP-02's "Place to watch 1" label went with the places to watch.)
    from bike_safety_ca.site import deck

    assert "else if(s[asked()])s[asked()].scrollIntoView();" in deck.SCRIPT
    assert "addEventListener('hashchange',go)" in deck.SCRIPT
    # AP-03: only a slide number (#n) is handled; #main (Skip to content) keeps the
    # browser's own fragment navigation.
    assert (
        "/^#\\d+$/.test(a.hash)&&a.hash===location.hash){ev.preventDefault();go();}" in deck.SCRIPT
    )


def _changed(at: list[float], state: str, reason: str, month: str = "2021-05") -> dict[str, Any]:
    return {
        "name": "a corner",
        "month": month,
        "changes": [{"month": month, "label": "protected bike lane", "source": ""}],
        "state": state,
        "reason": reason,
        "word": "fewer",
        "since": 1,
        "at": at,
    }


def test_changed_corners_leave_the_list_or_keep_a_note(tmp_path: Path) -> None:
    city = _city(tmp_path)
    before = F.facts(city)
    spot = {c["name"]: [c["lat"], c["lon"]] for e in before["entries"] for c in e["corners"]}
    near = [spot["Cedar Street / Elm Street"][0] + 0.0001, spot["Cedar Street / Elm Street"][1]]
    rows = [
        _changed(spot["Cedar Street / Fir Street"], "watching", "fewer"),
        _changed(near, "noted", "no_lower"),  # about 11 m off: the same corner
    ]
    (city.folder / "rough_change.json").write_text(json.dumps({"corners": rows}))
    found = F.facts(city)
    names = [e["name"] for e in found["entries"]]
    assert "Cedar Street / Fir Street" not in names
    assert names[1] == "Cedar Street / Elm Street"
    assert [e["place"] for e in found["entries"]] == list(range(1, len(names) + 1))
    (watched,) = found["changed_watching"]
    assert watched["name"] == "Cedar Street / Fir Street"
    assert watched["reason"] == "fewer" and "before" not in watched
    (corner,) = found["entries"][1]["corners"]
    assert corner["change_note"]["state"] == "noted"
    assert before["changed_watching"] == []


def test_a_cleared_corner_leaves_the_list_altogether(tmp_path: Path) -> None:
    # Geoff, 2026-12-18: past its watching years with a record since that does not stand
    # out, a changed corner is neither ranked nor watched, and the rest move up.
    city = _city(tmp_path)
    before = F.facts(city)
    spot = {c["name"]: [c["lat"], c["lon"]] for e in before["entries"] for c in e["corners"]}
    rows = [_changed(spot["Cedar Street / Fir Street"], "cleared", "not_since")]
    (city.folder / "rough_change.json").write_text(json.dumps({"corners": rows}))
    found = F.facts(city)
    names = [c["name"] for e in found["entries"] for c in e["corners"]]
    assert "Cedar Street / Fir Street" not in names
    assert found["changed_watching"] == []
    assert [e["place"] for e in found["entries"]] == list(range(1, len(found["entries"]) + 1))


def test_a_changed_few_crash_corner_still_watched_is_named_with_its_caveat(
    tmp_path: Path,
) -> None:
    # CS-04 before 2026-12-20: a changed place to watch kept its place there, since that
    # list was not ranked. Now a 2-crash corner is a ranked place (Geoff, "match the
    # site's order"), so a changed one still watched leaves the list as any watched
    # corner does, and is named under "Changed, still watching" with its caveat, as the
    # city page names it.
    city = _city(tmp_path)
    before = F.facts(city)
    w = before["entries"][-1]["corners"][0]
    assert w["name"] == "Ash Street / Birch Street" and w["few"]
    rows = [_changed([w["lat"], w["lon"]], "watching", "fewer")]
    (city.folder / "rough_change.json").write_text(json.dumps({"corners": rows}))
    found = F.facts(city)
    (watched,) = found["changed_watching"]
    assert watched["name"] == w["name"] and watched["state"] == "watching"
    assert watched["few"] == "Only 2 crashes: too few to be sure."
    assert [e["name"] for e in found["entries"]] == [e["name"] for e in before["entries"][:-1]]
    assert found["left_out"] == []
    # On the band map it is the crash map's dashed ring, with no number, and the map's
    # key says so.
    from bike_safety_ca.site import build, city_report

    assert '"W1"' not in build.report_marks(found)
    key = city_report.band_key(city_report.Facts(found))
    assert "A dashed grey ring is a corner the city has changed, still being watched." in key
    page = city_report.body(found, "December 2026")
    changed = page[page.index('<table class="changed">') :]
    row = changed[changed.index(html.escape(w["name"])) :]
    assert "too few to be sure" in row[: row.index("</tr>")]
    # Only noted: it keeps its place, with the note.
    rows = [_changed([w["lat"], w["lon"]], "noted", "no_lower")]
    (city.folder / "rough_change.json").write_text(json.dumps({"corners": rows}))
    kept = F.facts(city)["entries"][-1]["corners"][0]
    assert kept["name"] == w["name"] and kept["change_note"]["reason"] == "no_lower"


def test_no_watching_corner_is_promoted_into_the_list(tmp_path: Path) -> None:
    from bike_safety_ca.site import city_report

    # CS-07: with two strong corners in a row still being watched and room for one, the
    # first is named under "Changed, still watching" and the second is not moved up into
    # the list in its place; it is left out, with why. The two are the places after the
    # first, a group of three on Main Street, so room for two places leaves one for them.
    city = _city(tmp_path)
    before = F.facts(city, most=2)
    strong = [e["corners"][0] for e in F.facts(city)["entries"][1:3]]
    rows = [_changed([c["lat"], c["lon"]], "watching", "too_soon") for c in strong]
    (city.folder / "rough_change.json").write_text(json.dumps({"corners": rows}))
    found = F.facts(city, most=2)
    assert [w["name"] for w in found["changed_watching"]] == [strong[0]["name"]]
    names = [c["name"] for e in found["entries"] for c in e["corners"]]
    assert strong[0]["name"] not in names and strong[1]["name"] not in names
    assert all("change_note" not in c for e in found["entries"] for c in e["corners"])
    assert before["entries"][1]["corners"][0]["name"] == strong[0]["name"]
    # CS-08: the one below the cut is left out as watched, not as ranked below.
    (out,) = [x for x in found["left_out"] if x["name"] == strong[1]["name"]]
    assert out["watching"] is True
    body = city_report.body(found, "December 2026")
    said = re.search(r"ranked below the[^<]*", body)
    assert said is None or strong[1]["name"] not in said.group(0)
    # Every strong corner watched: no "ranked below the 0 places listed".
    every = [c for e in F.facts(city)["entries"] for c in e["corners"]]
    rows = [_changed([c["lat"], c["lon"]], "watching", "too_soon") for c in every]
    (city.folder / "rough_change.json").write_text(json.dumps({"corners": rows}))
    assert "ranked below the 0" not in city_report.body(F.facts(city, most=1), "December 2026")


def test_two_studies_finding_one_street_are_said_once(tmp_path: Path) -> None:
    # Report follow-up (2026-12-19): a schools study and a downtown study flagging the same
    # stretch for the same reasons read as one finding said twice. It is given once, with
    # the larger count and both studies; one study's two alike spots stay two.
    from bike_safety_ca.site import city_report

    held = F.facts(_city(tmp_path))
    # Checked on the 2-crash place, a place to watch before Geoff's 2026-12-20 change.
    place = held["entries"][-1]
    watch = place["routes"]

    def card(page: str) -> str:
        found = page[
            page.rindex(
                f">{html.escape(place['name'])}<",
                0,
                page.index("</ol>", page.index('<ol class="corners">')),
            ) :
        ]
        return found[: found.index("</div></li>")]

    for k, v in {"few": 29, "many": 492}.items():
        held["numbers"][f"watch.{k}"] = {"value": v, "text": f"{v:,}"}
    street = {
        "kind": "street",
        "mode": "bike",
        "where": "unnamed secondary link (Elm Avenue to Jay Street)",
        "why": "high traffic stress",
    }
    watch["priority_places"] = [
        {**street, "study": "Town schools", "people": "watch.few"},
        {**street, "study": "Downtown Town", "people": "watch.many"},
    ]
    page = city_report.body(held, "December 2026")
    found = card(page)
    # Report-wording pass (2026-12-20): an unnamed street after a comma, not "on the street".
    assert found.count("A difficult street for cycling, the street between Elm Avenue") == 1
    assert "about 492 people" in found and "about 29 people" not in found
    assert "(Town schools and Downtown Town route studies)" in found
    # One study's two spots worded alike are two places.
    watch["priority_places"] = [
        {**street, "study": "Town schools", "people": "watch.few", "lat": 37.0, "lon": -122.0},
        {**street, "study": "Town schools", "people": "watch.many", "lat": 37.1, "lon": -122.1},
    ]
    page = city_report.body(held, "December 2026")
    found = card(page)
    assert found.count("A difficult street for cycling") == 2
    # A street one study found in two stretches and another in one of them is two
    # findings: neither study is credited with a stretch it did not find.
    for k, v in {"one": 100, "two": 200, "three": 300, "stretches": 2}.items():
        held["numbers"][f"watch.{k}"] = {"value": v, "text": f"{v:,}"}
    oak = {"kind": "street", "mode": "bike", "why": "high traffic stress"}
    watch["priority_places"] = [
        {
            **oak,
            "study": "Town schools",
            "where": "Oak Street (Elm Street to Pine Street)",
            "people": "watch.two",
            "stretch_count": "watch.stretches",
            "stretches": [
                {"study": "Town schools", "where": "Oak Street (Elm Street to Pine Street)"},
                {"study": "Town schools", "where": "Oak Street (Pine Street to Ash Street)"},
            ],
        },
        {
            **oak,
            "study": "Downtown Town",
            "where": "Oak Street (Elm Street to Pine Street)",
            "people": "watch.three",
        },
    ]
    page = city_report.body(held, "December 2026")
    found = card(page)
    assert "(Town schools route study)" in found and "(Downtown Town route study)" in found
    assert "route studies)" not in found


def test_each_place_gives_its_number_on_the_sites_list(tmp_path: Path) -> None:
    # Geoff (2026-12-20): no "[site N]" brackets. Where every number is the site's, the
    # list says so once; a place numbered otherwise on the site's map says so under
    # its name, and a group gives each corner's number in its own table.
    from bike_safety_ca.site import advocate_report, city_report, findings_deck

    held = F.facts(_city(tmp_path))
    numbers = [c["site_number"] for e in held["entries"] for c in e["corners"]]
    assert numbers == list(range(1, len(numbers) + 1))
    # The 2-crash corner is the last place, numbered as on the site (Geoff, 2026-12-20).
    assert held["entries"][-1]["name"] == "Ash Street / Birch Street"
    page = city_report.body(held, "December 2026")
    assert "[site " not in page
    differ = [x for x in held["entries"] if city_report.site_differs(x)]
    said = city_report.SITE_NUMBERS_DIFFER if differ else city_report.SITE_NUMBERS
    assert page.count(said) == 1
    resident = advocate_report.body(held, "December 2026", {"name": "Exampleton"})
    assert resident.count(said) == 1 and "[site " not in resident
    # What to check before a meeting comes ahead of the other steps.
    checked = advocate_report.body(
        held, "December 2026", {"name": "Exampleton", "council": "council"}, check="<li>Look</li>"
    )
    assert "<ol><li>Look</li><li><strong>Speak at a council meeting." in checked
    # Every one-corner place numbered as on the site: the line, and no notes.
    singles = [x for x in held["entries"] if x["kind"] != "corridor"]
    for x in singles:
        x["corners"][0]["site_number"] = x["place"]
    for x in held["entries"]:
        if x["kind"] == "corridor":
            for c in x["corners"]:
                c.pop("site_number", None)
    page = city_report.body(held, "December 2026")
    assert page.count(city_report.SITE_NUMBERS) == 1 and 'class="site-no"' not in page
    assert "on the site's map" not in page
    listed = "".join(findings_deck._places(city_report.Facts(held), {}))
    assert listed.count(city_report.SITE_NUMBERS) == 1 and 'class="tag map"' not in listed
    # One numbered otherwise: a note under its name, in each output, and the other line.
    singles[0]["corners"][0]["site_number"] = 8
    note = "Number 8 on the site&#x27;s map."
    page = city_report.body(held, "December 2026")
    assert page.count(city_report.SITE_NUMBERS_DIFFER) == 1
    assert city_report.SITE_NUMBERS not in page and note in page
    # A briefing cut to fit without the map numbers says where they are instead (RSS-04).
    brief = city_report.briefing(held, "December 2026")
    kept, cut = city_report.settle(brief), city_report.unfill(brief, "placenotes")
    assert note in kept and note not in cut
    assert kept.count(city_report.SITE_NUMBERS_DIFFER) == 1
    assert city_report.SITE_NUMBERS_FULL not in kept
    assert cut.count(city_report.SITE_NUMBERS_FULL) == 1
    assert city_report.SITE_NUMBERS_DIFFER not in cut
    assert city_report.SITE_NUMBERS_FULL not in page
    assert note in advocate_report.body(held, "December 2026", {"name": "Exampleton"})
    assert note in findings_deck._place(city_report.Facts(held), singles[0], {})
    # The deck's list of places too, past its own slides, and its line once (R2C-07).
    listed = "".join(findings_deck._places(city_report.Facts(held), {}))
    assert listed.count(city_report.SITE_NUMBERS_DIFFER) == 1
    assert '<span class="tag map">Number 8 on the site&#x27;s map</span>' in listed
    assert listed.count('class="tag map"') == 1
    # A group gives each corner's number in its table.
    group = next((x for x in held["entries"] if x["kind"] == "corridor"), None)
    if group:
        for n, c in enumerate(group["corners"], start=20):
            c["site_number"] = n
        page = city_report.body(held, "December 2026")
        assert "Number on the site&#x27;s map</th>" in page and ">20</td>" in page
        listed = "".join(findings_deck._places(city_report.Facts(held), {}))
        assert re.search(r"Numbers 2\d(, 2\d)* and 2\d on the site&#x27;s map", listed)
    # With no site numbers at all, nothing is said.
    for x in held["entries"]:
        for c in x["corners"]:
            c.pop("site_number", None)
    page = city_report.body(held, "December 2026")
    assert city_report.SITE_NUMBERS not in page and city_report.SITE_NUMBERS_DIFFER not in page
    assert 'class="site-no"' not in page


def test_a_group_mixing_few_crash_corners_says_each_part_plainly(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    # Review R2C-01 to R2C-04 (2026-12-20): a group of intersections where only some rest
    # on too few crashes keeps its street study, names the weak ones with their caveat and
    # the others with their chance line (cross streets escaped), and its deck tag says how
    # many of its intersections are too few; a group all on too few crashes has no street
    # study, only the look again. The names are made up.
    from bike_safety_ca.site import city_report, findings_deck

    rows = list(CORNERS)
    rows[0] = (1, "A <West> / Main Street", "A WEST; MAIN STREET", *CORNERS[0][3:])
    rows[2] = (*CORNERS[2][:3], 2, *CORNERS[2][4:])  # Pine Street: two crashes
    monkeypatch.setitem(globals(), "CORNERS", rows)
    found = F.facts(_city(tmp_path / "mixed"))
    group = found["entries"][0]
    assert group["kind"] == "corridor" and group["name"] == "Main Street"
    assert [bool(c.get("few")) for c in group["corners"]] == [False, False, True]
    page = city_report.body(found, "x")
    assert "A <West>" not in page and "&lt;West&gt;" in page
    assert "hard to explain by chance" not in page[: page.index("<h2>Risky")].lower()
    assert "At Pine Street: only 2 crashes: too few to be sure." in page
    steps = {s["step"]: s["for"] for s in found["next_steps"]}
    assert group["id"] in steps["corridor_study"]
    assert group["id"] not in steps.get("few_recheck", [])
    assert findings_deck._few_tag(group) == "1 of its 3 intersections: too few crashes to be sure"
    places = "".join(findings_deck._places(city_report.Facts(found), {}))
    assert "1 of its 3 intersections: too few crashes to be sure" in places
    # A serious crash moves a weak corner up among the weak only: the words say so.
    words = city_report.order(city_report.Facts(found))
    # Short sentences (coordinator, 2026-12-20): the stronger places first, by the model.
    assert "Places with more than 2 bike crashes come first, ordered by how many" in words
    assert "serious or fatal crash is noted at its place but does not move it up." in words
    # The rule no longer repeats the order said where the list starts (Geoff,
    # 2026-12-20: no repetition), but a serious crash still moves a weak place up among
    # the weak, so "does not move it up" is said of the stronger only (R2C-08).
    # Report-wording pass (2026-12-20): the rule no longer gives the order at all, and the
    # list's start says "does not move it up" of the stronger places only.
    assert "Among them, a serious or fatal crash is noted at its place" in words
    assert "serious" not in found["rule"]
    # One corner alone: its count and its serious crash, as its card says them.
    single = found["entries"][-1]
    assert findings_deck._few_tag(single) == "Only 2 crashes: too few to be sure"
    serious = {**single, "corners": [{**single["corners"][0], "severe_said": "One was serious."}]}
    assert findings_deck._few_tag(serious) == (
        "Only 2 crashes: too few to be sure · One was serious"
    )
    # Every corner of the group on two crashes: no street study, a look again.
    rows = [(*r[:3], 2, *r[4:]) if r[0] in (1, 2, 3) else r for r in rows]
    monkeypatch.setitem(globals(), "CORNERS", rows)
    found = F.facts(_city(tmp_path / "few"))
    group = next(x for x in found["entries"] if x["kind"] == "corridor")
    steps = {s["step"]: s["for"] for s in found["next_steps"]}
    assert group["id"] not in steps.get("corridor_study", [])
    assert group["id"] in steps["few_recheck"]
    assert findings_deck._few_tag(group) == "Each intersection: too few crashes to be sure"
    # Round 2: a group past the deck's own slides says each weak intersection's count and
    # serious crash under its row. Here it ranks below a stronger corner and is fourth.
    assert group["corners"][0]["severe_said"] == "One was serious."  # the serious crash at 1
    others = [x for x in found["entries"] if x is not group]
    order = [*others[:3], group, *others[3:]]
    held = {**found, "entries": [{**x, "place": n} for n, x in enumerate(order, start=1)]}
    assert group["id"] not in {x["id"] for x in findings_deck.shown(held)}
    places = "".join(findings_deck._places(city_report.Facts(held), {}))
    row = places[places.index('data-place="4"') :]
    row = row[: row.index("</li>")]
    assert (
        '<p class="fewline">At A &lt;West&gt;: only 2 crashes: too few to be sure. One was'
        " serious. At Oak Street: only 2 crashes: too few to be sure. At Pine Street: only 2"
        " crashes: too few to be sure.</p>"
    ) in row
