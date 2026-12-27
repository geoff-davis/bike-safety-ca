"""The walking map: the crash map again, for pedestrian crashes (docs/walking_model.md).

``report map --walking`` draws it beside the crash map, from the same template.  The crashes are
grouped by the pedestrian (``crashes.groups``) and the words here change where the page is
written.  Nothing in this module touches the biking map but ``both``, which the two share.
"""

from __future__ import annotations

import re
from collections.abc import Mapping
from dataclasses import replace
from pathlib import Path
from typing import Any

import geopandas as gpd
import pandas as pd

from bike_safety_ca.report.codes import CAR, MOTORCYCLE, OTHER
from bike_safety_ca.report.places import Place

FILE = "walking_map.html"
# In order: the longer phrases first.  Only prose is matched: the page's code says "bicycle".
WORDS = [
    (
        r"Tested on later years, the model's order picked out the intersections that went on to have "
        r"crashes better than",
        "In a test on the later years of 29 other California cities, the model's order picked out "
        "the intersections that went on to have crashes better than",
    ),
    (r"miss most falls and many crashes with no car involved", "miss some crashes"),
    (
        r"the size of (its|their|the) roads( and|,) the bike crashes along",
        r"the size of \1 roads, the shops and bus stops nearby\2 the bike crashes along",
    ),
    (
        r"more people may ride through it than its streets suggest",
        "shops and bus stops only stand in for how many people walk there",
    ),
    (r"Collision type: \$\{", "Recorded movements: ${"),
    (
        r"How the model works, and how well it ranked intersections in \d+ California cities:",
        "How the model works for pedestrian crashes, and how well it did in 29 other California "
        "cities:",
    ),
    # The streets view: counts on record, not the street model's estimate.
    (
        r'\bstreet(\$\{STUDY\.length===1\?"":"s"\}) to study',
        r"street\1 with the most recorded crashes",
    ),
    (r"Streets to study", "Streets with the most recorded crashes"),
    (r"\bstreets to study", "streets with the most recorded crashes"),
    (r"more than one rider", "more than one pedestrian"),
    (r"\bbike and car crash", "pedestrian and car crash"),
    (r"\bbike crash", "pedestrian crash"),
    (r"\bBike crash", "Pedestrian crash"),
    (r"\bbike injur", "pedestrian injur"),
    (r"\bcyclist", "pedestrian"),
    (r"\bCyclist", "Pedestrian"),
]
# What the report says the pedestrian was doing (SWITRS PED_ACTION).
ACTION = {
    "B": "in a crosswalk at an intersection",
    "C": "in a crosswalk away from an intersection",
    "D": "crossing outside a crosswalk",
    "E": "in the road or on its shoulder",
    "F": "not in the road",
    "G": "by a school bus",
}
DRIVER = {
    "left turn": "driver turning left",
    "right turn": "driver turning right",
    "straight": "driver going straight",
    "backing": "driver backing up",
    "parked": "vehicle parked",
    "stopped": "vehicle stopped",
}


# The two halves of a pedestrian crash's kind (``label``) as clauses of a sentence. What the
# report records is said, and no more: neither half says who was at fault.
ACTION_CLAUSE = {
    ACTION["B"]: "crossing in the crosswalk",
    ACTION["C"]: "crossing in a crosswalk away from an intersection",
    ACTION["D"]: ACTION["D"],
    ACTION["E"]: ACTION["E"],
    ACTION["F"]: ACTION["F"],
    ACTION["G"]: "near a school bus",
}
DRIVER_CLAUSE = {
    DRIVER["parked"]: "a vehicle was parked",
    DRIVER["stopped"]: "a vehicle was stopped",
    "driver making another or unstated movement": "a driver's movement was another kind or not "
    "recorded",
    "more than one parked or stopped vehicle": "more than one vehicle was parked or stopped",
    "more than one moving vehicle": "more than one vehicle was moving",
    "no motor vehicle recorded": "no motor vehicle was recorded",
}


def clause(kind: str) -> str:
    """A pedestrian crash's kind (``label``'s) as a plain clause a sentence can end with:
    "a driver was turning left and a person was crossing in the crosswalk"."""
    head, _, other = kind.partition("; ")
    if head in DRIVER_CLAUSE:
        driver = DRIVER_CLAUSE[head]
    elif head in DRIVER.values():
        driver = f"a driver was {head.removeprefix('driver ')}"
    else:
        driver = head
    action = other.removeprefix("pedestrian ")
    if not action:
        return driver
    if action in ACTION_CLAUSE:
        return f"{driver} and a person was {ACTION_CLAUSE[action]}"
    return f"{driver} and what the person was doing was not recorded"


def reword(text: str) -> str:
    """The page's prose, about pedestrian crashes."""
    for old, new in WORDS:
        text = re.sub(old, new, text)
    return text


def mixed_up(walks: bool, own: Path | None, other: Path | None, allowed: bool) -> str | None:
    """What is wrong with the rankings a map is asked for, if anything: ``own`` must be of the
    map's crashes (pedestrian ones when ``walks``) and ``other`` of the other map's."""
    from bike_safety_ca.report import ranking

    if other is not None and not allowed:
        return "--other-ranking is for a city whose settings have walking: true"
    # A walking map can be of a city with too few pedestrian crashes to rank.
    if other is not None and own is None and not walks:
        return "--other-ranking goes with --ranking"
    for option, path, walked in (("--ranking", own, walks), ("--other-ranking", other, not walks)):
        if path is None:
            continue
        if not path.is_file():
            return f"{option}: no file {path}"
        if ranking.walks(path) != walked:
            wanted, held = ("pedestrian", "bike") if walked else ("bike", "pedestrian")
            return f"{option}: {path} ranks by {held} crashes, and this map needs {wanted} ones"
    return None


# ``both`` where the other map has no ranking.
NONE: dict[str, list[str]] = {"risk": [], "unusual": []}


def both(ranking_file: Path, top: int, changes_file: Path | None = None) -> dict[str, Any]:
    """The corners on each list of the other map, by their place to six decimals: two corners
    can be the same to five. Its list leaves out the corners still watched or cleared after a
    change, decided from its changed corners as they are now (``changes_file``), as when it
    is drawn: the states an earlier run wrote beside the biking ranking may be of older ones.
    Without ``changes_file`` those states are read, where there are any. ``n`` has the
    crashes recorded at each and ``s`` its name, in the same order, and ``b`` the extent of every
    corner that map ranks, listed or not: its south-west and north-east."""
    # They read the map's module, which reads this one.
    from bike_safety_ca.report import changed, corner_states, ranking

    if changes_file is None:
        states = corner_states.load(ranking_file)
    else:
        rows = changed.load(changes_file)
        states = corner_states.States(corner_states.decide(ranking_file, changes=rows))
    odd = ranking.standouts(ranking_file, None, states)
    if states is not None:
        odd = corner_states.map_lists(states, odd, (), None)[0] or {"c": []}
    lists = {
        "risk": ranking.markers(ranking.top(ranking_file, top, states), None),
        "unusual": odd["c"],
    }
    return (
        {name: [f"{k['lat']:.6f},{k['lon']:.6f}" for k in rows] for name, rows in lists.items()}
        | {
            key: {name: [k[of] for k in rows] for name, rows in lists.items()}
            for key, of in (("n", "o"), ("s", "n"))
        }
        | {"b": _extent(ranking_file)}
    )


def _extent(ranking_file: Path) -> list[list[float]]:
    places = pd.read_csv(ranking_file, usecols=["latitude", "longitude"])[["latitude", "longitude"]]
    return [[round(float(v), 6) for v in end] for end in (places.min(), places.max())]


# The kinds of street change that alter a street for people walking, whatever they were for.
WALKING = frozenset({"signal", "crossing", "traffic_calming", "road_diet", "construction"})


def _marked(change: Mapping[str, Any], counted: Mapping[tuple[str, str], bool]) -> bool:
    key = (str(change.get("month")), str(change.get("label", "")))
    return change.get("kind") in WALKING or counted.get(key, False)


def changes(entries: list[Any], counted: Mapping[tuple[str, str], bool]) -> list[Any]:
    """The street change lists' entries the walking map marks: not the bike projects, but
    for those that count for people walking too (``change_files.counted``)."""
    kept = []
    for item in entries:
        some = [c for c in item.get("changes") or () if _marked(c, counted)]
        if some:
            kept.append({**item, "changes": some})
    return kept


def place(location: Place) -> Place:
    """What the page can say of these crashes.  The diagrams keep a cyclist to a lane on the
    curb side; reports do not say which leg a pedestrian was crossing, so none is drawn."""
    return replace(location, records=location.records - {"directions"})


def kinds(crash_ids: pd.Series, action: pd.Series, parties: pd.DataFrame) -> pd.Series:
    """Each pedestrian crash in words: what the driver and the pedestrian were doing."""
    motor = parties[parties.kind.isin([CAR, MOTORCYCLE, OTHER])]
    moving = motor[~motor.movement.isin(["parked", "stopped"])]
    # A parked or stopped vehicle is named only when no other was moving.
    still = motor[~motor.crash_id.isin(moving.crash_id)]
    motor = pd.concat([moving, still])
    said = motor.drop_duplicates("crash_id").set_index("crash_id").movement.map(DRIVER)
    said = said.fillna("driver making another or unstated movement")
    for rows, words in (
        (moving, "more than one moving vehicle"),
        (still, "more than one parked or stopped vehicle"),
    ):
        count = rows.groupby("crash_id").size().reindex(said.index)
        said = said.mask(count.gt(1), words)
    driver = crash_ids.map(said).fillna("no motor vehicle recorded")
    walker = action.astype("string").str.strip().map(ACTION).fillna("action not stated")
    return (driver + "; pedestrian " + walker).astype("string")


def label(points: gpd.GeoDataFrame, crashes: pd.DataFrame, people: pd.DataFrame) -> pd.Series:
    """``kinds`` for the map's crashes, ``crashes`` being the merged rows in the same order."""
    # Tables built before the column was kept lack it.
    action = crashes.get("PED_ACTION", pd.Series(pd.NA, index=crashes.index, dtype="string"))
    return kinds(points.crash_id, action.reset_index(drop=True), people)
