"""What OpenStreetMap shows at a report's corners (made-up map features)."""

from __future__ import annotations

import math
from pathlib import Path
from typing import Any

import pytest

from bike_safety_ca.actions import facilities

LAT, LON = 37.0, -122.0


def _off(east_m: float, north_m: float) -> tuple[float, float]:
    """(lon, lat) this many metres east and north of the corner."""
    return (
        LON + east_m / (111_320.0 * math.cos(math.radians(LAT))),
        LAT + north_m / 110_540.0,
    )


def _node(east_m: float, north_m: float, **tags: str) -> dict[str, Any]:
    lon, lat = _off(east_m, north_m)
    return {"id": 1, "lat": lat, "lon": lon, "tags": tags}


def _way(points: list[tuple[float, float]], **tags: str) -> dict[str, Any]:
    return {"id": 2, "coords": [_off(*p) for p in points], "tags": tags}


def _held(nodes: list[dict[str, Any]], ways: list[dict[str, Any]]) -> dict[str, Any]:
    return {
        "as_of": "2026-11-15",
        "source": "test.osm.pbf",
        "box": [LON - 0.01, LAT - 0.01, LON + 0.01, LAT + 0.01],
        "nodes": nodes,
        "ways": ways,
    }


def _at(held: dict[str, Any]) -> dict[str, Any]:
    found = facilities.at(held, LAT, LON)
    assert found is not None
    return found


@pytest.mark.parametrize(
    ("tags", "said"),
    [
        ({"crossing:markings": "zebra"}, True),
        ({"crossing:markings": "no", "crossing": "uncontrolled"}, False),
        ({"crossing": "uncontrolled"}, True),
        ({"crossing": "uncontrolled;marked"}, True),
        ({"crossing": "unmarked"}, False),
        ({"crossing": "traffic_signals"}, None),
        ({}, None),
    ],
)
def test_a_crossing_is_marked_only_when_the_map_says_so(
    tags: dict[str, str], said: bool | None
) -> None:
    assert facilities.marked(tags) is said


def test_what_is_mapped_at_a_corner() -> None:
    held = _held(
        [
            _node(20, 0, highway="crossing", crossing="uncontrolled"),
            _node(-20, 0, highway="crossing", crossing="unmarked"),
            _node(0, 20, highway="crossing", **{"crossing:markings": "ladder"}),
            _node(0, 60, highway="crossing", crossing="marked"),  # too far
            _node(10, 10, highway="stop"),
            _node(-10, 10, highway="stop"),
            _node(10, -10, highway="stop"),
        ],
        [
            _way([(-100, 5), (100, 5)], highway="secondary", name="Main Street", cycleway="lane"),
            _way(
                [(5, -100), (5, 100)],
                highway="residential",
                name="Elm Street",
                cycleway="shared_lane",
            ),
            _way([(-100, 25), (100, 25)], highway="cycleway", name="Creek Trail"),
            _way([(-100, 90), (100, 90)], highway="cycleway"),  # too far
            _way(
                [(25, -100), (25, 100)], highway="service", **{"cycleway:right": "lane"}
            ),  # no name
        ],
    )
    found = _at(held)
    assert found == {
        "signal": False,
        "all_way_stop": True,
        "marked_crossings": True,
        "signal_crossings": False,
        "beacon_crossings": "",
        "beacon_button": False,
        "beacon_source": "",
        "bike_lanes": ["Main Street"],
        "unnamed_bike_lanes": True,
        "shared_lanes": ["Elm Street"],
        "bike_paths": ["Creek Trail"],
    }


def test_a_signal_and_minor_stops() -> None:
    signal = _held([_node(33, 0, highway="traffic_signals")], [])
    assert _at(signal)["signal"]
    at_signal = _held([_node(5, 0, highway="crossing", crossing="traffic_signals")], [])
    found = _at(at_signal)
    assert found["signal"] and found["signal_crossings"] and not found["marked_crossings"]
    minor = _held([_node(5, 5, highway="stop", stop="minor")] * 3, [])
    assert not _at(minor)["all_way_stop"]
    assert _at(_held([], [])) == {
        "signal": False,
        "all_way_stop": False,
        "marked_crossings": False,
        "signal_crossings": False,
        "beacon_crossings": "",
        "beacon_button": False,
        "beacon_source": "",
        "bike_lanes": [],
        "unnamed_bike_lanes": False,
        "shared_lanes": [],
        "bike_paths": [],
    }


def test_the_box_is_padded_around_the_corners() -> None:
    assert facilities.box_around([(37.0, -122.0), (37.1, -121.9)], pad=0.01) == pytest.approx(
        (-122.01, 36.99, -121.89, 37.11)
    )


def test_a_crossing_mapped_as_a_way_counts() -> None:
    # OSMF-01: a marked crossing with no crossing node, only a footway crossing way.
    way = _way(
        [(10, -8), (10, 8)], highway="footway", footway="crossing", **{"crossing:markings": "zebra"}
    )
    assert _at(_held([], [way]))["marked_crossings"]


def test_a_corner_the_cut_does_not_cover_is_not_described() -> None:
    # OSMF-03: nothing is said where the map was not cut, not even "nothing mapped".
    held = _held([], [])
    held["box"] = [LON - 0.01, LAT - 0.01, LON + 0.0002, LAT + 0.01]  # about 18 m east
    assert facilities.at(held, LAT, LON) is None


Bounds = tuple[float, float, float, float]
WIDE: Bounds = (-122.1, 36.9, -121.9, 37.1)


def _pbf(path: Path, bounds: Bounds, dated: bool = True) -> Path:
    """A made-up extract: a street with a bike lane whose two nodes are far either side
    of the corner, and a marked crossing node beside it."""
    osmium = pytest.importorskip("osmium")
    header = osmium.io.Header()
    if dated:
        header.set("osmosis_replication_timestamp", "2026-11-15T21:22:28Z")
    west, south, east, north = bounds
    header.add_box(
        osmium.osm.Box(osmium.osm.Location(west, south), osmium.osm.Location(east, north))
    )
    writer = osmium.SimpleWriter(str(path), header=header, overwrite=True)
    for n, (east_m, tags) in enumerate(
        [(-500, {}), (500, {}), (5, {"highway": "crossing", "crossing": "marked"})], start=1
    ):
        writer.add_node(osmium.osm.mutable.Node(id=n, location=_off(east_m, 0), tags=tags))
    writer.add_way(
        osmium.osm.mutable.Way(
            id=10,
            nodes=[1, 2],
            tags={"highway": "secondary", "name": "Main Street", "cycleway": "lane"},
        )
    )
    writer.close()
    return path


def test_the_cut_keeps_a_way_crossing_the_box_and_the_map_date(tmp_path: Path) -> None:
    box = facilities.box_around([(LAT, LON)])
    cut = facilities.extract(_pbf(tmp_path / "x.osm.pbf", WIDE), {"town": box})["town"]
    assert cut["as_of"] == "2026-11-15"
    found = _at(cut)
    assert found is not None
    assert found["bike_lanes"] == ["Main Street"] and found["marked_crossings"]


def test_the_cut_refuses_a_box_outside_the_extract(tmp_path: Path) -> None:
    box = facilities.box_around([(LAT, LON)])
    narrow = (-122.1, 36.9, -122.0005, 37.1)
    with pytest.raises(ValueError, match="outside the extract"):
        facilities.extract(_pbf(tmp_path / "x.osm.pbf", narrow), {"town": box})


def test_an_undated_extract_or_cut_is_refused(tmp_path: Path) -> None:
    box = facilities.box_around([(LAT, LON)])
    with pytest.raises(ValueError, match="no date"):
        facilities.extract(_pbf(tmp_path / "x.osm.pbf", WIDE, dated=False), {"town": box})
    (tmp_path / facilities.FILE).write_text('{"as_of": "", "box": [0, 0, 1, 1]}')
    with pytest.raises(ValueError, match="no date"):
        facilities.load(tmp_path)


def test_a_bike_lane_on_an_unnamed_road_is_said() -> None:
    # OSMF-05: an unnamed road's lane is not hidden behind "no bike lane".
    from bike_safety_ca.site import city_report

    found = {
        "signal": False,
        "all_way_stop": False,
        "marked_crossings": False,
        "signal_crossings": False,
        "beacon_crossings": "",
        "beacon_button": False,
        "beacon_source": "",
        "bike_lanes": ["Main Street"],
        "unnamed_bike_lanes": True,
        "shared_lanes": [],
        "bike_paths": [],
    }
    assert city_report._mapped(found) == ["bike lanes on Main Street and an unnamed road"]
    found["bike_lanes"] = []
    assert city_report._mapped(found) == ["bike lanes on an unnamed road"]


def test_a_bike_crossing_way_is_kept_and_counted() -> None:
    tags = {"highway": "path", "cycleway": "crossing", "crossing:markings": "zebra"}
    assert facilities._kept_way(tags)
    assert _at(_held([], [_way([(10, -8), (10, 8)], **tags)]))["marked_crossings"]
