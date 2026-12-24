"""The crash map of a made-up place whose records say less than California's.

No directions, movements, fault, ages, causes or exact dates: a crash is a dot, and what the
place does not record is left out of the page.  Every crash and street here is invented.
"""

from __future__ import annotations

import json
import re
from dataclasses import replace
from typing import Any

import geopandas as gpd
import pandas as pd
import pytest
from shapely.geometry import LineString, Point, box
from test_movement_page import CONFIG, NODE, _crash, _node

from bike_safety_ca.report import crashes as crash_tables
from bike_safety_ca.report import movement
from bike_safety_ca.report.places import CALIFORNIA, RECORDS, Place
from crash_corners import CHILD, UNKNOWN_AGE, standard
from crash_corners.languages import ANY

CRS = "EPSG:32611"
X, Y = 403_089.6, 3_768_197.1  # the middle of the stand-in browser's window
PLACE = Place(
    credit="crash records: the made-up Office of Roads",
    short_credit="Crash records: made up.",
    records=frozenset({"spot", "control"}),
    severity={"1": "fatal", "2": "serious injury", "5": "injury, how bad not stated"},
    names=ANY,
    feet=False,
    drives_on_left=True,
    named_by_corner=True,
)
WANTED = "Turning across a cyclist"


def _streets() -> gpd.GeoDataFrame:
    def way(i: int, name: str, nodes: list[int], points: list[tuple[float, float]]) -> dict:
        line = LineString([(X + x, Y + y) for x, y in points])
        return {
            "osm_id": i,
            "highway": "secondary",
            "name": name,
            "lanes": None,
            "oneway": None,
            "node_ids": json.dumps(nodes),
            "geometry": line,
        }

    return gpd.GeoDataFrame(
        [
            way(1, "Långa gatan", [1, 2, 3], [(-200, 0), (0, 0), (200, 0)]),
            way(2, "Kirkkokatu", [4, 2, 5], [(0, -200), (0, 0), (0, 200)]),
        ],
        crs=CRS,
    )


def _tables() -> tuple[gpd.GeoDataFrame, pd.DataFrame]:
    """Five crashes: three at the corner, two of one kind; one mid-block; one of cars alone."""
    rows: list[dict[str, Any]] = [
        {"severity": "injury", "month": 6, "type_label": WANTED, "light": "dark, lit"},
        {"severity": "serious", "month": 7, "type_label": WANTED},
        {"severity": "fatal", "month": 8, "crash_type": "head-on", "control": "traffic lights"},
        {"severity": "injury", "street": "Långa gatan", "spot": "cycle path"},
        {"severity": "injury", "month": 11, "bicycle": False},
    ]
    at = [(1, 1), (-1, 2), (2, -1), (-120, 0), (0, 0)]
    table = pd.DataFrame(rows)
    table["crash_id"] = [f"c{i}" for i in range(len(rows))]
    table["year"] = 2019
    table["bicycle"] = table["bicycle"].astype("boolean").fillna(True)
    table["pedestrian"] = False
    table = table.reindex(columns=[*standard.CRASH_COLUMNS, *standard.CRASH_OPTIONAL])
    crashes = gpd.GeoDataFrame(
        table.astype(standard.CRASH_COLUMNS | standard.CRASH_OPTIONAL),
        geometry=[Point(X + x, Y + y) for x, y in at],
        crs=CRS,
    )
    kinds = [(c, k) for c in table.crash_id for k in ("bicycle", "car or truck")]
    parties = (
        pd.DataFrame(kinds, columns=["crash_id", "kind"])
        .reindex(columns=list(standard.PARTY_COLUMNS))
        .astype(standard.PARTY_COLUMNS)
    )
    standard.check(crashes, parties)
    return crashes, parties


@pytest.fixture(scope="module")
def page(tmp_path_factory: pytest.TempPathFactory) -> str:
    crashes, parties = _tables()
    config = replace(CONFIG, city="Madeup", first_year=2018)
    out = tmp_path_factory.mktemp("place") / "map.html"
    movement.build(
        crash_tables.from_standard(crashes, parties, config.child_max_age),
        parties,
        _streets(),
        config,
        out,
        area=box(X - 300, Y - 300, X + 300, Y + 300),
        margin_m=400,
        location=PLACE,
    )
    return out.read_text()


def _data(page: str, name: str = "DATA") -> Any:
    found = re.search(rf"const {name}=(.*?);const ", page)
    assert found
    return json.loads(found[1])


def test_the_table_is_what_the_ranking_counts() -> None:
    crashes, parties = _tables()
    kept = crash_tables.from_standard(crashes, parties, 18, box(X - 50, Y - 50, X + 50, Y + 50))
    assert kept.group.tolist()[:4] == [UNKNOWN_AGE] * 4 and len(kept) == 5
    assert kept.in_city.tolist() == [True, True, True, False, True]


def test_a_crash_carries_what_the_place_says_and_no_more(page: str) -> None:
    rows = _data(page)
    assert [r["ym"] for r in rows] == ["Jun 2019", "Jul 2019", "Aug 2019", "2019"]
    assert [r["sv"] for r in rows] == ["5", "2", "1", "5"]
    assert [r["pk"] for r in rows] == [WANTED, WANTED, "head-on", ""]
    assert all(r["fit"] is None and not r["ws"] and "w" not in r for r in rows)
    assert [r["st"] for r in rows] == ["Kirkkokatu / Långa gatan"] * 3 + ["Långa gatan"]
    assert rows[2]["ct"] == "traffic lights" and rows[3]["sp"] == "cycle path"
    assert rows[3]["cs"] == ["Långa gatan"] and len({r["si"] for r in rows[:3]}) == 1
    assert ", records to November 2019" in page and "imperial:false" in page


def test_nothing_on_the_page_speaks_of_what_is_not_recorded(page: str) -> None:
    shown = page[page.index("<header>") : page.index("<script>")]
    for word in ("Other party", "Wrong side", "Cyclists <select", "school commute hours only"):
        assert word not in shown
    assert not re.search(r"/\*[?!/][a-z]", page)
    assert 'id="howto"' not in page and "Wrong side, by street" not in page


@pytest.mark.skipif(NODE is None, reason="needs node")
def test_the_page_runs_at_every_zoom(page: str) -> None:
    script = page[page.rindex("<script>") + len("<script>") : page.rindex("</script>")]
    found = _node(
        script,
        "const out={};for(const z of [14,15,18]){T_.view(z);out[z]=[T_.count(),T_.panel(),T_.key()];}"
        "out.pop=DATA.map(r=>T_.text(popup(r)));out.dot=diagram(DATA[0]).html;"
        "console.log(JSON.stringify(out));",
    )
    said = " ".join(" ".join(found[z]) for z in ("14", "15", "18")) + " ".join(found["pop"])
    for word in (
        "diagram",
        "direction",
        "fault",
        "against traffic",
        "police:",
        "feet",
        "undefined",
    ):
        assert word not in said, word
    assert "Kinds of crash" in found["14"][1] and WANTED in found["14"][1]
    assert "Jun 2019, hour not stated" in found["pop"][0]
    assert "injury, how bad not stated" in found["pop"][0]
    assert "Traffic control: traffic lights." in found["pop"][2]
    assert "Part of the road: cycle path." in found["pop"][3]
    assert "<path" not in found["dot"]


@pytest.mark.skipif(NODE is None, reason="needs node")
@pytest.mark.parametrize("missing", sorted(RECORDS))
def test_the_page_runs_with_any_one_thing_not_recorded(missing: str) -> None:
    place = replace(CALIFORNIA, records=RECORDS - {missing})
    page = movement.page(
        [_crash(sp="cycle path", ct="lights")],
        {key: [] for key in "MTLSP"},
        [],
        CONFIG,
        (34.05, -118.05),
        location=place,
    )
    script = page[page.rindex("<script>") + len("<script>") : page.rindex("</script>")]
    pop = _node(
        script,
        "for(const z of [14,15,18]){T_.view(z);T_.panel();T_.key();}"
        "console.log(JSON.stringify(T_.text(popup(DATA[0]))));",
    )
    said = {
        "directions": "northbound",
        "cause": "Improper turning",
        "spot": "cycle path",
        "control": "lights",
    }
    assert {name: word in pop for name, word in said.items()} == {
        name: name != missing for name in said
    }


def test_without_directions_a_corner_shares_its_kind_of_crash() -> None:
    rows = [{"si": 1, "pk": WANTED}, {"si": 1, "pk": WANTED}, {"si": 1, "pk": ""}]
    assert movement.shared(rows, 1, directed=False) == [2, 3, WANTED]


def _full() -> tuple[gpd.GeoDataFrame, pd.DataFrame]:
    """The same tables with everything filled in, though the place says it is not recorded."""
    crashes, parties = _tables()
    filled: dict[str, Any] = {"age_min": 9, "age_max": 9, "at_fault": True, "movement": "wrong way"}
    return crashes.assign(cause="Wrong side of road"), parties.assign(**filled).astype(
        standard.PARTY_COLUMNS
    )


def test_what_a_place_does_not_record_stays_out_though_its_table_has_it() -> None:
    crashes, parties = _full()
    drawn = crash_tables.from_standard(crashes, parties, 18).assign(commute=True)
    assert CHILD in set(drawn.group)
    place = replace(PLACE, wrong_side_causes=frozenset({"Wrong side of road"}))
    for row in movement.crash_rows(drawn, parties, _streets(), 18, location=place):
        assert not any(row[k] for k in ("wc", "wu", "ws", "child", "adult", "com"))
        assert row["cause"] != "Wrong side of road"
        assert all((p["m"], p["f"], p["a"]) == ("-", False, "") for p in row["p"])


def test_a_crash_with_no_year_is_left_out_and_not_guessed() -> None:
    crashes, parties = _tables()
    crashes.loc[0, ["year", "month"]] = pd.NA
    standard.check(crashes, parties)
    drawn = crash_tables.from_standard(crashes, parties, 18)
    assert drawn.crash_id.tolist() == ["c1", "c2", "c3", "c4"]
    assert len(movement.crash_rows(drawn, parties, _streets(), 18, location=PLACE)) == 3
    with pytest.raises(ValueError, match="1 crashes have no year"):
        movement.crash_rows(crashes.assign(group=UNKNOWN_AGE), parties, _streets(), 18)


def test_the_key_the_print_line_and_the_search_follow_the_records() -> None:
    def script(place: Place) -> str:
        page = movement.page(
            [_crash()], {k: [] for k in "MTLSP"}, [], CONFIG, (34.05, -118.05), location=place
        )
        return page[page.rindex("<script>") :]

    whole, less = (
        script(CALIFORNIA),
        script(replace(CALIFORNIA, records=RECORDS - {"fault", "ages"}, feet=False)),
    )
    for words in (
        "dot on the tail: at fault",
        "A dot on the tail",
        "Cited, not the cyclist",
        "at fault with the cause",
        '"cyclists of all ages"',
        "} miles (${far",
    ):
        assert words in whole and words not in less, words


def test_a_place_cannot_be_drawn_wrongly() -> None:
    with pytest.raises(ValueError, match="driving on the right"):
        replace(CALIFORNIA, drives_on_left=True)
    with pytest.raises(ValueError, match="weather"):
        replace(CALIFORNIA, records=RECORDS | {"weather"})
    with pytest.raises(ValueError, match="severity key"):
        replace(CALIFORNIA, severity={"9": "worse"})


def test_a_mark_without_its_pair_is_refused() -> None:
    assert movement.for_place("a/*?fault*/b/*/fault*//*!fault*/c/*/fault*/", CALIFORNIA) == "ab"
    with pytest.raises(ValueError, match="no pair"):
        movement.for_place("a/*?fault*/b", CALIFORNIA)


def test_an_optional_column_must_be_text() -> None:
    crashes, parties = _tables()
    with pytest.raises(ValueError, match="spot"):
        standard.check(crashes.assign(spot=1), parties)
