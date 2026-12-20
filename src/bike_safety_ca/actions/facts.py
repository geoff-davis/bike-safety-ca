"""The facts a city's action report is written from (``python -m bike_safety_ca.actions``).

A report's narrative may only repeat what is here: which corners, in what order,
and every figure, each already worded and under a stable id such as
``corner.3.injury_crashes``. The data picks and orders the places; a writer, a
person or a language model, words them, and a check can confirm that every figure
the text cites is one of these.

Read from what the site build already has for the city (``site/cities.yaml``):

- the stand-out corners, "More crashes than similar corners"
  (``report.ranking.unusual``), with their recorded bike crashes and the count
  typical for a corner like them;
- the crashes at each corner, from the city's crash map (the page the site
  publishes), for their severity, kind, hour, light and parties;
- the city's walkbike-routes studies: each destination's routes under its
  mode's first route model, the study's priority places, and its barrier screen
  (where a change would open new routes), which its route map page carries.
- corners where one kind of crash stands out against the city's other corners
  (``crash_kinds``), from the same crash map;
- the streets the corridor model expects the most bike crashes on, from the table
  ``checks.corridors --out <city folder>/corridors`` writes, where it has been run.

Corners are compared within the city only, never across cities. The stronger ones
are in the site's order, by the model's extra crashes (``corner_states.ORDER``): a
serious or fatal crash is said at its corner but does not move it up (Geoff,
2026-12-19). A corner whose standing rests on ``FEW`` crashes or fewer is not
listed, however serious (``crash_history.weak``): up to ``WATCH`` of those are
places to watch, in the reports' order for them (``corner_states.ORDER["watch"]``): any
with a serious or fatal crash first, then the most students on modeled school routes,
then the most extra crashes; but only where fewer than ``ROOM`` corners have stronger
evidence. One is heavily used when its potential trips (the most people on modeled
routes to one destination in one mode, ``RouteUse.busiest``) are at least the median
over all the city's stand-out corners (within the city only). ``CORRIDOR``
or more kept corners on one street, each within ``CORRIDOR_M`` of another, become
one corridor entry, and at most ``MOST`` places (a corridor counting as one) are
kept.
"""

from __future__ import annotations

import argparse
import json
import math
import re
import statistics
from collections import Counter
from collections.abc import Callable, Collection, Iterable, Mapping, Sequence
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Any

import geopandas as gpd
import pandas as pd
import yaml
from shapely.geometry import Point

from bike_safety_ca.actions import facilities
from bike_safety_ca.model import crash_history
from bike_safety_ca.network.junctions import street_key
from bike_safety_ca.report import codes, corner_states, kinds, movement, ranking, study_streets
from bike_safety_ca.report.kinds import metres
from bike_safety_ca.site import build

FORMAT = 1  # raised when a change would break a reader of facts.json

SEVERE = crash_history.SEVERE  # fatal, serious injury (``codes.SEVERITY``)
# A corner with this many bike crashes or fewer is a place to watch at most, however
# serious: the rule is ``crash_history.weak``, which the site and the crash map use too.
FEW = crash_history.FEW
WATCH = 5  # the most places to watch: corners left out for resting on FEW crashes
MOST = 25  # the most corners a full report lists; the briefing lists its first ten
ROOM = 10  # places to watch only where fewer corners than this have stronger evidence
RISK_TOP = 5  # the model's riskiest intersections a report names, beside its stand-out corners
# One kind of crash standing out at a corner (Highway Safety Manual's "excess proportion"
# screen, Geoff 2026-12-14): a corner with at least KIND_LEAST bike crashes, KIND_MATCH or
# more of one conflict, whose share of that conflict the rest of the city's corners make
# unlikely, with the false discovery rate over every pair tested held to KIND_FDR.
KIND_LEAST = kinds.LEAST
KIND_MATCH = kinds.MATCH
KIND_FDR = kinds.FDR
KIND_TOP = kinds.TOP  # the most such corners a report lists, strongest evidence first
STREET_TOP = study_streets.TOP  # the streets the corridor model expects the most crashes on
CORRIDOR = 3  # this many kept corners on one street make a corridor entry
CORRIDOR_M = 800  # ...each within this of another of them: about half a mile (Geoff, 2026-12-14)
NEAR_M = 30.0  # a route or priority place this close to a corner is at it
SITE_M = 15.0  # the crash map's intersection and the ranked corner must be this close
SHOWN_PATTERNS = 8  # the patterns a report lists, most widely shared first; the rest are counted
KID_PEOPLE = 5  # potential trips to a school through a corner for it to count as a school route
# The fewest modeled trips a day a report gives as a number, by mode, and that a route
# study's city-wide finding must serve: fewer is a family or two's routes, within the
# model's noise (Geoff, 2026-12-14).
SHOWN_TRIPS = 10
# Modeled school walking plus cycling trips a day that mark a corner as heavily used by
# children: the one rule for the badge, the opening paragraph and the written passages.
HEAVY_SCHOOL_TRIPS = 50
TOP_PLACES = 1  # city-wide, each study's first priority places listed, of each kind and mode
TOP_BARRIERS = 4  # city-wide, the barrier changes listed: each kind's best, most helped first
PLACE_KINDS = {"C": "crossing", "S": "street"}  # a priority place's kind, by its tag's letter
# A barrier change a crossing already there would make, by the screen's key: what
# OpenStreetMap must show for it to be there already (``facilities.at``'s fields).
NO_CROSSWALK = "no marked crosswalk"  # a route study's words where its map shows none
# ... and its words since walkbike-routes #178 was fixed (PR #179).
NO_CROSSWALK_WORDS = (NO_CROSSWALK, "no crosswalk", "crosswalk unknown")


def no_crosswalk(text: str) -> bool:
    """Whether a route study's reason (or reasons) scores a crosswalk it does not see."""
    return any(w in text.lower() for w in NO_CROSSWALK_WORDS)


def crossed_roads(why: str) -> list[str]:
    """The roads a route study's crossing reasons name ("crossing North El Monte Avenue:
    ..." or "crossing Fremont Avenue / Tyndall Street: ..."), or none."""
    m = re.match(r"\s*crossing ([^:;]+):", why)
    return [r.strip() for r in m.group(1).split(" / ")] if m else []


# The route studies' priority rule: 3 or more danger points (and enough people, which a
# crosswalk does not change). walkbike-routes ``FixFirst.min_points``.
PRIORITY_POINTS = 3.0
ALREADY = {"signal": ("signal",), "crosswalk": ("signal", "marked_crossings")}

# The steps a report may suggest, and nothing else: process steps a resident, an
# advocate or staff can take, never a particular engineering treatment. Each reads on
# its own, for one place or several; the report's page leads each with the places it
# covers (``city_report.STEP_WORDS``).
STEPS = {
    "corridor_study": (
        "Ask the city for a safety study of the whole street (a corridor safety study) at"
        " each place that is a group of intersections along one street."
    ),
    "srts_funding": (
        "Bring each of these places to the schools' Safe Routes to School team."
        " Include each in the city's next Safe Routes to School or Active Transportation"
        " Program application."
    ),
    "safety_study": "Ask the city for a traffic safety study of each of these intersections.",
    "severe_crash_review": (
        "Ask city staff to review the police reports of the serious or fatal crashes at each"
        " of these places."
    ),
    "pattern_review": (
        "Ask city staff to look at the kind of crash that repeats at each of these places."
    ),
    "plan_check": (
        "Compare the list with the city's adopted active transportation plan and capital"
        " improvement program. Ask how each place is covered."
    ),
    "walk_audit": (
        "Ask city staff to include the difficult crossings the route studies found in the"
        " next Safe Routes to School walk audit. Ask whether each is already in the city's"
        " adopted plans."
    ),
    "watch_recheck": (
        "Look at the places to watch again when new crash records arrive. Move any that"
        " gain crashes into the main list."
    ),
    "watch_visit": (
        "Ask for an early site visit at the places to watch on an estimated busy school route."
    ),
    "risk_review": (
        # Every one of them may already have crashes recorded, so not "before crashes
        # happen" (CR-12).
        "Consider the intersections where the crash model expects the most bike crashes for"
        " a safety review to prevent further crashes. This could be in the city's Local"
        " Road Safety Plan or another review of the whole street network (a systemic"
        " review)."
    ),
    # Geoff, 2026-12-11: a fix at a corner on the city line may need both cities.
    "city_line": (
        "Ask who is responsible for the other side of the boundary at each place on it. A"
        " change there may need work from both sides."
    ),
}

# Hours of the day, as bands a reader knows.
HOURS = (
    (range(6, 9), "6 to 9 am"),
    (range(9, 15), "9 am to 3 pm"),
    (range(15, 19), "3 to 7 pm"),
    (range(19, 30), "7 pm to 6 am"),
)


# --- numbers ----------------------------------------------------------------


class Numbers:
    """Every figure a report may cite, by a stable id, with its words."""

    def __init__(self) -> None:
        self.held: dict[str, dict[str, Any]] = {}

    def add(self, key: str, value: float | int, text: str | None = None, unit: str = "") -> str:
        if key in self.held:
            raise ValueError(f"two figures share the id {key}")
        shown = text if text is not None else f"{value:,}" if isinstance(value, int) else str(value)
        self.held[key] = {"value": value, "text": shown, **({"unit": unit} if unit else {})}
        return key


def about(value: float) -> str:
    """An estimate as a report writes it: a whole number from 10 up ("about 53"), else
    as every page does ("about 3.2", "under 0.1"). The report's page says "fewer than 1"
    before one these words put below 1 (``city_report._small``, which reads the words).

    The words are made once, from the estimate as it was computed, and its stored value
    is that same unrounded estimate (RPW-04): 10.54 stored as 10.5 read "about 11" in
    its entry and "about 10" in a total, and 0.951 stored as 0.95 read "fewer than 1
    (about 1.0)"."""
    return f"about {value:.0f}" if round(value, 1) >= 10 else ranking.shown(value)


KM_PER_MILE = study_streets.KM_PER_MILE


def miles(km: float) -> str:
    """A length in miles, as a report gives it: "6.9 miles"."""
    return f"{km / KM_PER_MILE:.1f} miles"


def count(n: int, one: str, many: str) -> str:
    return f"{n:,} {one if n == 1 else many}"


# --- crashes ----------------------------------------------------------------


def _held(text: str, name: str, page: Path) -> list[dict[str, Any]]:
    at = re.search(rf"\bconst\s+{name}\s*=\s*", text)
    if at is None:
        raise ValueError(f"{page}: no {name} in the page")
    held, _ = json.JSONDecoder().raw_decode(text, at.end())
    if not isinstance(held, list):
        raise ValueError(f"{page}: its {name} is not a list")
    return [c for c in held if isinstance(c, dict)]


def map_crashes(page: Path) -> list[dict[str, Any]]:
    """The bike crashes a city's crash map holds (``DATA`` in ``movement_map.html``)."""
    return _held(page.read_text(), "DATA", page)


def map_child_age(page: Path | None) -> int | None:
    """The oldest age the crash map counts as a child cyclist, as its age filter names it
    ("18 or under", from the config it was drawn with): the age behind its child flags,
    whatever the city's config says now (RW-02). None when the page does not say."""
    if page is None:
        return None
    found = re.search(r'<option value="child">(\d+) or under</option>', page.read_text())
    return int(found.group(1)) if found else None


def map_sites(page: Path) -> dict[int, tuple[float, float]]:
    """Where each intersection the crash map's crashes are placed at is (``SITES``), by
    its number. The numbers are given afresh by each build, so a crash is matched to a
    ranked corner only when its site is also at the corner (``SITE_M``)."""
    return {
        int(s["i"]): (float(s["lat"]), float(s["lon"]))
        for s in _held(page.read_text(), "SITES", page)
        if isinstance(s.get("i"), int) and "lat" in s and "lon" in s
    }


def hour_band(hour: Any) -> str:
    if not isinstance(hour, int) or isinstance(hour, bool):
        return ""
    hour = hour if hour >= 6 else hour + 24
    return next((label for hours, label in HOURS if hour in hours), "")


# A police collision type a reader may not know, with plain words before it.
COLLISION_WORDS = {"broadside": "side-impact (broadside)"}


# What a crash may share with others, for the patterns: (kind, label) pairs.
def traits(crash: dict[str, Any]) -> list[tuple[str, str]]:
    found = []
    # "other" and "not stated" say nothing a reader can act on.
    if crash.get("coll") and crash["coll"] not in ("not stated", "other"):
        found.append(("type", f"{COLLISION_WORDS.get(crash['coll'], crash['coll'])} crash"))
    conflict = movement.conflict(str(crash.get("pk") or ""))
    if conflict:
        found.append(("conflict", conflict))
    if crash.get("lt") in codes.DARK:
        found.append(("light", "in the dark"))
    band = hour_band(crash.get("h"))
    if band:
        found.append(("hour", band))
    if crash.get("child"):
        found.append(("party", "child cyclist"))
    # As the crash map counts it (``movement.wrong_side``): coded in the report, or only
    # suggested by the recorded movements; a wrong side cited with the party unclear is
    # neither.
    side = movement.wrong_side({"ws": "", "wc": False, "wu": False, **crash})
    if side == "coded":
        found.append(("party", "cyclist riding against traffic (in the police report)"))
    elif side == "suggested":
        found.append(
            (
                "party",
                "cyclist possibly riding against traffic (suggested by the recorded movements)",
            )
        )
    if crash.get("sv") in SEVERE:
        found.append(("severity", "serious or fatal injury"))
    return found


# --- route studies ----------------------------------------------------------


@dataclass
class RouteUse:
    """What a city's route studies found at one corner."""

    # (study folder, destination id) -> {"walk": people, "bike": people}, potential trips
    destinations: dict[tuple[str, str], dict[str, float]] = field(default_factory=dict)
    names: dict[tuple[str, str], str] = field(default_factory=dict)
    kinds: dict[tuple[str, str], str] = field(default_factory=dict)  # school, downtown, ...
    # A study's ``nearest`` group: each home in it goes to its nearest member only, so
    # the members' people can be added up without counting anyone twice.
    groups: dict[tuple[str, str], str] = field(default_factory=dict)
    schools: set[tuple[str, str]] = field(default_factory=set)  # those of them that count
    priority: list[dict[str, Any]] = field(default_factory=list)
    barriers: list[dict[str, Any]] = field(default_factory=list)
    # study folder -> the study's name and each mode's first route model, for its map
    studies: dict[str, dict[str, Any]] = field(default_factory=dict)

    def people(self, mode: str, schools_only: bool = False) -> float:
        return sum(
            modes.get(mode, 0.0)
            for key, modes in self.destinations.items()
            if not schools_only or key in self.schools
        )

    @property
    def school_names(self) -> set[str]:
        return {self.names[key] for key in self.schools}

    def busiest(self) -> tuple[float, str, list[tuple[str, str]]]:
        """The most people whose modeled routes to one destination, or to one ``nearest``
        group of them, in one mode, pass through the corner: (people, "walk" or "bike",
        the destinations), or (0.0, "", []).

        A study models the same residents once walking and once cycling, and a home near
        several destinations once for each, unless the destinations share a ``nearest``
        group (each home then goes to its nearest member). So modes are never added, and
        destinations only within a group: the largest is a floor nobody is counted twice
        in (Geoff, 2026-12-14). A tie goes to the destination met first, then walking."""
        groups: dict[tuple[str, str], list[tuple[str, str]]] = {}
        for key in self.destinations:
            group = (key[0], f"group:{self.groups[key]}") if key in self.groups else key
            groups.setdefault(group, []).append(key)
        best: tuple[float, str, list[tuple[str, str]]] = (0.0, "", [])
        for members in groups.values():
            for mode in ("walk", "bike"):
                people = sum(self.destinations[k].get(mode, 0.0) for k in members)
                if people > best[0]:
                    went = [k for k in members if self.destinations[k].get(mode, 0.0) > 0]
                    best = (people, mode, went)
        return best

    @property
    def demand(self) -> float:
        """The most people on modeled routes through the corner to one destination (or
        ``nearest`` group) in one mode (``busiest``): the figure corners are ordered and
        judged heavily used by."""
        return self.busiest()[0]

    @property
    def kid_people(self) -> float:
        """Students on modeled routes to school through the corner, in the mode with
        more: the schools' attendance areas hold different homes, so schools add up, but
        modes model the same students (``busiest``)."""
        return max(self.people("walk", True), self.people("bike", True))


def school_students(use: RouteUse) -> int:
    """Students a school day on modeled routes to school through a corner, in the mode
    with more (``RouteUse.kid_people``), as a report gives the number."""
    return round(use.kid_people)


def heavy_school(use: RouteUse) -> bool:
    """Whether a corner is heavily used by children: ``HEAVY_SCHOOL_TRIPS`` or more
    students in the mode with more. The one rule for the report's badge and passages and
    the city page's weak corners kept for their school routes (Geoff, 2026-12-18)."""
    return school_students(use) >= HEAVY_SCHOOL_TRIPS


def _segment_m(p: tuple[float, float], a: tuple[float, float], b: tuple[float, float]) -> float:
    """Distance from ``p`` to the segment a-b, all (lat, lon), near enough at a city's scale."""
    scale = 111_320 * math.cos(math.radians(p[0]))

    def xy(q: tuple[float, float]) -> tuple[float, float]:
        return ((q[1] - p[1]) * scale, (q[0] - p[0]) * 111_320)

    (ax, ay), (bx, by) = xy(a), xy(b)
    dx, dy = bx - ax, by - ay
    t = 0.0 if dx == dy == 0 else max(0.0, min(1.0, -(ax * dx + ay * dy) / (dx * dx + dy * dy)))
    return math.hypot(ax + t * dx, ay + t * dy)


def reaches(item: dict[str, Any], point: tuple[float, float], near: float = NEAR_M) -> bool:
    """Whether a barrier change's lines or points come within ``near`` metres of ``point``."""
    if any(metres(point, q) <= near for q in item["points"]):
        return True
    return any(
        _segment_m(point, a, b) <= near for line in item["lines"] for a, b in zip(line, line[1:])
    )


MAP_DATA = re.compile(r'<script id="map-data">\s*const D=')


def map_data(study: dict[str, Any]) -> dict[str, Any] | None:
    """The data a study's route map page carries, or None when the page is missing or
    unreadable. The page is found as the site build finds it: by the file's name alone,
    in the export folder (``files.map``)."""
    name = (study.get("files") or {}).get("map")
    if not name:
        return None
    page = study["_folder"] / Path(str(name)).name
    try:
        text = page.read_text(encoding="utf-8")
        start = MAP_DATA.search(text)
        data = json.JSONDecoder().raw_decode(text, start.end())[0] if start else None
    except OSError, UnicodeDecodeError, ValueError:
        return None
    return data if isinstance(data, dict) else None


def _map_runs(data: dict[str, Any] | None) -> list[dict[str, Any]]:
    runs = data.get("runs") if data else None
    return [r for r in runs if isinstance(r, dict)] if isinstance(runs, list) else []


def first_runs(study: dict[str, Any]) -> dict[str, str]:
    """Each mode's first route model in a study (its run id, such as ``walk-child``): the
    model its priority places and barrier screen are listed under. From the run's
    manifest; without one, each mode's first full-length run on the study's route map."""
    manifest = study["_folder"].parent / "manifest.json"
    presets = (
        json.loads(manifest.read_text()).get("settings", {}).get("presets", {})
        if manifest.exists()
        else {}
    )
    if presets:
        return {m: f"{m}-{presets[m][0]}" for m in ("walk", "bike") if presets.get(m)}
    found: dict[str, str] = {}
    for run in _map_runs(map_data(study)):
        id_ = str(run.get("id") or "")
        # A run's id starts with its mode ("bike-kid"), where the map does not say it.
        mode = run.get("mode") or id_.split("-")[0]
        if mode in ("walk", "bike") and id_ and "@" not in id_:  # "@10": a limited run
            found.setdefault(str(mode), id_)
    return found


def _spots(raw: Any) -> list[tuple[float, float]]:
    """(lat, lon) pairs from a route map's list; ValueError when it is not one."""
    if not isinstance(raw, list):
        raise ValueError("not a list")
    out = [(float(q[0]), float(q[1])) for q in raw]
    if not all(math.isfinite(v) for q in out for v in q):
        raise ValueError("not a finite place")
    return out


def barriers(study: dict[str, Any], runs: dict[str, str]) -> list[dict[str, Any]]:
    """The study's barrier screen under each mode's first route model: the changes that
    would open new routes, ranked within their kind. Read from the data the study's route
    map page carries, since the export's site.json does not list them; none when the page
    or its data is missing, and an entry that cannot be read is left out."""
    out = []
    modes = {run: mode for mode, run in runs.items()}
    for run in _map_runs(map_data(study)):
        mode = modes.get(str(run.get("id")))
        screen = run.get("screen") if mode else None
        for s in screen if isinstance(screen, list) else []:
            try:
                lines = [line for line in map(_spots, s.get("lines") or []) if line]
                points = _spots(s.get("points") or [])
                rank, helped = int(s.get("rank", 0)), float(s.get("helped") or 0.0)
                if not math.isfinite(helped):
                    raise ValueError("not a finite amount")
            except AttributeError, IndexError, OverflowError, TypeError, ValueError:
                continue
            if not lines and not points:
                continue
            middle = lines[len(lines) // 2] if lines else []
            out.append(
                {
                    "study": study.get("study", ""),
                    "mode": mode,
                    "run": run["id"],
                    "label": str(s.get("label", "")),
                    "treatment": str(s.get("treatment", "")),
                    "key": str(s.get("key", "")),
                    "rank": rank,
                    "helped": helped,
                    "at": points[0] if points else middle[len(middle) // 2],
                    "lines": lines,
                    "points": points,
                }
            )
    return out


def route_use(
    studies: Sequence[dict[str, Any]], points: Sequence[tuple[float, float]], near: float = NEAR_M
) -> list[RouteUse]:
    """What each study found within ``near`` metres of each (lat, lon) point.

    A destination's routes are its mode's first route model's flows (the model
    the study's priority places are listed under); its potential trips through
    a point are the largest flow on a link within ``near`` of it.
    """
    found = [RouteUse() for _ in points]
    for study in studies:
        folder: Path = study["_folder"]
        run = folder.parent
        runs = first_runs(study)
        for dest in study.get("destinations", []):
            key = (str(folder), str(dest.get("id")))
            for mode in ("walk", "bike"):
                flows = run / str(dest.get("id")) / str(runs.get(mode)) / "flows.parquet"
                if mode not in runs or not flows.exists():
                    continue
                links = gpd.read_parquet(flows)
                links = links[pd.to_numeric(links.potential_flow, errors="coerce") > 0]
                if links.empty:
                    continue
                if links.crs is None:
                    raise ValueError(f"{flows}: no coordinate system")
                # Distances are measured in the area's UTM zone, whatever the file's own
                # system: degrees, feet, or metres stretched as Web Mercator's are.
                crs = links.estimate_utm_crs()
                links = links.to_crs(crs)
                here = gpd.GeoSeries(
                    [Point(lon, lat) for lat, lon in points], crs="EPSG:4326"
                ).to_crs(crs)
                for i, spot in enumerate(here):
                    hits = links.sindex.query(spot.buffer(near), predicate="intersects")
                    if len(hits) == 0:
                        continue
                    people = float(links.potential_flow.iloc[hits].max())
                    if people < 0.5:
                        continue
                    found[i].destinations.setdefault(key, {})[mode] = people
                    found[i].names[key] = str(dest.get("name") or dest.get("id"))
                    found[i].kinds[key] = str(dest.get("kind") or "other")
                    if dest.get("nearest"):
                        found[i].groups[key] = str(dest["nearest"])
                    if dest.get("kind") == "school" and people >= KID_PEOPLE:
                        found[i].schools.add(key)
                        found[i].studies[str(folder)] = {
                            "study": str(study.get("study", "")),
                            "runs": dict(runs),
                        }
        for place in study.get("priority", []):
            at = place.get("at")
            if not (isinstance(at, list) and len(at) == 2):
                continue
            for i, point in enumerate(points):
                if metres(point, (float(at[0]), float(at[1]))) <= near:
                    found[i].priority.append(
                        {
                            "study": study.get("study", ""),
                            "run": runs.get(str(place.get("mode")), ""),
                            **{k: place.get(k) for k in ("mode", "tag", "where", "why", "people")},
                            "lat": round(float(at[0]), 6),
                            "lon": round(float(at[1]), 6),
                        }
                    )
        for item in barriers(study, runs):
            for i, point in enumerate(points):
                if reaches(item, point, near):
                    found[i].barriers.append({**item, "near": point})
    return found


# --- choosing the corners ---------------------------------------------------


@dataclass
class Corner:
    row: pd.Series
    crashes: list[dict[str, Any]]
    routes: RouteUse = field(default_factory=RouteUse)
    # From the city's corner states (``report.corner_states``): whether it rests on too
    # few crashes (``None``: judged here, by the same rule) and its listed change, if any.
    few: bool | None = None
    change: dict[str, Any] | None = None
    # Its place in order of extra crashes and the students on its school routes (weak
    # corners), and how the states order the corners (``corner_states.ORDER``).
    standout: int = 0
    school: int = 0
    order: dict[str, Any] | None = None
    # Its number on the site's stand-out list and crash map (the states' ``listed``, 1..N
    # with no gap), so a report's reader can find it there; none for a corner off it.
    listed: int | None = None

    @property
    def name(self) -> str:
        return ranking.label(self.row)

    @property
    def bike(self) -> int:
        return int(self.row.observed_bike_crashes)

    @property
    def typical(self) -> float:
        return float(self.row.background_bike_crashes)

    @property
    def excess(self) -> float:
        return self.bike - self.typical

    @property
    def severe(self) -> int:
        return sum(c.get("sv") in SEVERE for c in self.crashes)

    @property
    def weak(self) -> bool:
        """Whether it rests on too few crashes to be sure (``crash_history.weak``), as the
        city's corner states say."""
        return self.few if self.few is not None else crash_history.weak(self.bike, self.severe)

    @property
    def fatal(self) -> int:
        return sum(c.get("sv") == "1" for c in self.crashes)

    @property
    def injury(self) -> int:
        return sum(c.get("sv") in {"1", "2", "3", "4"} for c in self.crashes)

    @property
    def streets(self) -> list[str]:
        keys = self.row.get("street_keys")
        return [s.strip() for s in str(keys).split(";") if s.strip()] if pd.notna(keys) else []


def choose(
    corners: Iterable[Corner], most: int = MOST
) -> tuple[list[Corner], list[Corner], list[dict[str, Any]]]:
    """The corners a report lists, best first; the places to watch (corners resting on
    ``FEW`` crashes or fewer) in the reports' order for them (``_watch_order``); and those
    left out of both
    with why. A weak corner left out is marked ``weak``: the report
    names only the stronger ones it leaves out."""
    if not 1 <= most <= MOST:
        raise ValueError(f"a report lists 1 to {MOST} corners, not {most}")
    kept: list[Corner] = []
    weak: list[Corner] = []
    left: list[dict[str, Any]] = []
    for corner in corners:
        (weak if corner.weak else kept).append(corner)
    order = next((c.order for c in kept + weak if c.order), corner_states.ORDER)
    how = corner_states.strong_how(order)
    kept.sort(
        key=lambda c: (
            *corner_states.strong_key(how, extra=c.standout),
            -c.routes.kid_people,
            int(c.row.place),
        )
    )
    weak.sort(key=lambda c: _watch_order(c, order))
    cut = _places_cut(kept, most)
    for corner in kept[cut:]:
        left.append({"name": corner.name, "why": f"below the first {most} places"})
    # Places to watch only where few corners have stronger evidence: with more, weak
    # ones would be named in place of strong ones (Geoff, 2026-12-14).
    enough = min(ROOM, most)
    room = len(kept) < enough
    watch = weak[:WATCH] if room else []
    for corner in weak[len(watch) :]:
        why = (
            f"is not among the {WATCH} places to watch"
            if room
            else f"and {enough} or more intersections have stronger evidence"
        )
        left.append(
            {
                "name": corner.name,
                "why": (
                    f"had {count(corner.bike, 'crash', 'crashes')},"
                    f" {crash_history.severe_phrase(corner.severe, corner.fatal, corner.bike)},"
                    f" {why}"
                ),
                "weak": True,
            }
        )
    return kept[:cut], watch, left


def _watch_order(corner: Corner, order: Mapping[str, Any]) -> tuple[float, ...]:
    """A place to watch's place in its list, in the reports' order for them
    (``corner_states.few_key`` by ``corner_states.watch_how``, the states' ``order``):
    any serious or fatal crash first, then the students on its school routes, then extra
    crashes (Geoff, 2026-12-19). The site's numbered list puts the corners on busy school
    routes first instead (``ORDER["few"]``); the reports keep a serious crash first, so a
    serious corner off the school routes stays among their five."""
    return (
        *corner_states.few_key(
            corner_states.watch_how(order),
            severe=corner.severe,
            school=corner.school,
            extra=corner.standout,
        ),
        int(corner.row.place),
    )


def corridors(kept: Sequence[Corner], least: int = CORRIDOR) -> list[list[Corner]]:
    """The kept corners as entries: one corner each, or ``least`` or more on one street
    as one corridor, placed where its best corner was."""
    on: dict[str, list[Corner]] = {}
    for corner in kept:
        for street in corner.streets:
            on.setdefault(street, []).append(corner)
    order = {id(c): n for n, c in enumerate(kept)}
    taken: set[int] = set()
    groups: dict[int, list[Corner]] = {}
    while True:
        # Only corners near one another: two miles of one street are two places, not
        # one (Geoff, 2026-12-14). Each is within CORRIDOR_M of another in its group.
        # The largest such group on any street goes first, then its corners are taken
        # and every street's groups are drawn again from the corners still free.
        found = [
            (near, street)
            for street, members in on.items()
            for near in _near_groups([c for c in members if id(c) not in taken])
            if len(near) >= least
        ]
        if not found:
            break
        near, _street = min(found, key=lambda f: (-len(f[0]), order[id(f[0][0])], f[1]))
        taken.update(id(c) for c in near)
        groups[id(near[0])] = near
    entries = []
    for corner in kept:
        if id(corner) in groups:
            entries.append(groups[id(corner)])
        elif id(corner) not in taken:
            entries.append([corner])
    return entries


def _near_groups(corners: Sequence[Corner]) -> list[list[Corner]]:
    """Corners in groups joined by gaps of at most ``CORRIDOR_M``, each group in the
    corners' order (best first)."""
    point = {id(c): (float(c.row.latitude), float(c.row.longitude)) for c in corners}
    groups: list[list[Corner]] = []
    for corner in corners:
        # By identity: a corner's equality compares its row, which is not a yes or no.
        near = [
            n
            for n, g in enumerate(groups)
            if any(metres(point[id(corner)], point[id(o)]) <= CORRIDOR_M for o in g)
        ]
        merged = [c for n in near for c in groups[n]] + [corner]
        groups = [g for n, g in enumerate(groups) if n not in near] + [merged]
    order = {id(c): n for n, c in enumerate(corners)}
    return [sorted(g, key=lambda c: order[id(c)]) for g in groups]


def _places_cut(kept: Sequence[Corner], most: int) -> int:
    """How many of the best corners make at most ``most`` places, a corridor being one
    place: the list holds ``most`` places, not ``most`` corners (Geoff, 2026-12-14)."""
    # The longest prefix that fits: a corner that completes a corridor can bring the
    # count back down, so the first prefix over ``most`` does not end the search.
    # Corners joined by a shared street within CORRIDOR_M can only share a place, so
    # a prefix with more than ``most`` such clusters cannot fit and is not drawn.
    least = min(most, len(kept))
    clusters = _clusters(kept)
    for n in range(len(kept), least, -1):
        if clusters[n] <= most and len(corridors(kept[:n])) <= most:
            return n
    return least


def _clusters(kept: Sequence[Corner]) -> list[int]:
    """For each n, how many clusters the first n corners make, two corners being in
    one cluster when a chain of shared streets within ``CORRIDOR_M`` joins them."""
    point = [(float(c.row.latitude), float(c.row.longitude)) for c in kept]
    parent = list(range(len(kept)))

    def root(i: int) -> int:
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i

    counts, count = [0], 0
    for i, corner in enumerate(kept):
        count += 1
        for j in range(i):
            near = metres(point[i], point[j]) <= CORRIDOR_M
            if near and set(corner.streets) & set(kept[j].streets) and root(i) != root(j):
                parent[root(j)] = root(i)
                count -= 1
        counts.append(count)
    return counts


ORDINAL = re.compile(r"\b(\d+)(St|Nd|Rd|Th)\b")


def shared_street(members: Sequence[Corner]) -> str:
    """A corridor's street, as its corners' names write it ("8th Street"), found by its
    street key (``junctions.street_key``); a key no corner's name gives is title-cased
    with its ordinals kept lower case ("8TH STREET" is "8th Street", never "8Th Street").
    With no street shared, the first corner's name."""
    common = set.intersection(*(set(c.streets) for c in members))
    if not common:
        return members[0].name
    key = min(common)
    for corner in members:
        for street in str(corner.row.get("streets") or "").split(" / "):
            if street.strip() and street_key(street) == key:
                return street.strip()
    return ORDINAL.sub(lambda m: m[1] + m[2].lower(), key.title())


def _road_owner(row: pd.Series) -> dict[str, str]:
    """Who else runs a road at a corner (``build.road_owner``: "On a state highway", "On
    a county expressway"), as the site's lists tag it; nothing for a city street."""
    keys = row.get("street_keys")
    owner = build.road_owner(keys) if isinstance(keys, str) else ""
    return {"road_owner": owner} if owner else {}


# --- the facts ---------------------------------------------------------------


def candidates(city: build.City) -> tuple[list[Corner], tuple[int, int] | None]:
    """The city's stand-out corners with their crashes, and the ranking's years."""
    path = city.folder / "ranking" / "intersection_ranking.csv"
    states = build.states(city)
    # Every stand-out corner, those changed too, as the city's corner states list them.
    listed = ranking.unusual(path, states) if states is not None else None
    if listed is None:
        raise ValueError(f"{city.name}: its ranking names no stand-out corners")
    years = ranking.period(path, None)
    page = build.found(city, "crash-map.html")
    if page is None:
        raise ValueError(f"{city.name}: no crash map in {city.folder}")
    crashes = map_crashes(page)
    sites = map_sites(page)
    found = []
    for number, (_, row) in enumerate(listed.iterrows(), start=1):
        site = sites.get(int(row.intersection))
        corner = (float(row.latitude), float(row.longitude))
        if int(row.observed_bike_crashes) and (site is None or metres(site, corner) > SITE_M):
            raise ValueError(
                f"{city.name}: {ranking.label(row)}: the crash map's intersection"
                f" {int(row.intersection)} is not at the ranked corner; the map and the"
                " ranking were made from different builds: remake one"
            )
        at = [
            c
            for c in crashes
            if c.get("si") == int(row.intersection)
            and (years is None or years[0] <= int(c.get("y", 0)) <= years[1])
        ]
        if len(at) != int(row.observed_bike_crashes):
            raise ValueError(
                f"{city.name}: {ranking.label(row)}: the map holds {len(at)} bike"
                f" crashes there, the ranking {int(row.observed_bike_crashes)}; remake one"
            )
        assert states is not None
        held = states.by_rank.get(int(row["rank"]), {})
        corner_ = Corner(
            row,
            at,
            few=held.get("weak"),
            change=held.get("change"),
            standout=int(held.get("standout", number)),
            school=int(held.get("school", 0)),
            order=states.order,
            listed=int(held["listed"]) if held.get("listed") is not None else None,
        )
        # The report counts serious and fatal crashes from the map, as the states did:
        # a map whose counts differ from what the states decided from is another build's,
        # and the report would order its corners otherwise than every page (SL-03).
        if "severe" in held and (
            (corner_.severe, corner_.fatal) != (held["severe"], held.get("fatal", 0))
        ):
            raise corner_states.StaleStates(
                f"{city.name}: {ranking.label(row)}: the crash map holds {corner_.severe}"
                f" serious or fatal crashes there ({corner_.fatal} fatal), its corner states"
                f" {held['severe']} ({held.get('fatal', 0)}); remake the report folder"
            )
        found.append(corner_)
    return found, years


def listed_record(rows: pd.DataFrame) -> tuple[int, int, float]:
    """The stand-out corners of ``rows`` (a ranking's rows, ``build.unusual``'s) counted
    as a report counts its corners (``Corner``): how many, their bike crashes recorded,
    and the bike crashes similar intersections would usually have had there, in all. The
    city page's sentence above its stand-out table (``build.listed_finding``)."""
    held = [Corner(row, []) for _, row in rows.iterrows()]
    return len(held), sum(c.bike for c in held), sum(c.typical for c in held)


def _one_corner(numbers: Numbers, key: str, corner: Corner) -> dict[str, str]:
    """One corner of a corridor: its bike crashes, serious or fatal ones, typical count
    and, where its routes reach schools, its modeled school trips a day."""
    ids = {
        "bike_crashes": numbers.add(
            f"{key}.bike_crashes",
            corner.bike,
            unit="bike crashes recorded by police at this intersection",
        ),
        "severe_crashes": numbers.add(
            f"{key}.severe_crashes", corner.severe, unit="serious or fatal crashes"
        ),
        "typical_crashes": numbers.add(
            f"{key}.typical_crashes",
            corner.typical,
            about(corner.typical).removeprefix("about "),
            unit="bike crashes a similar intersection would usually have over the same years",
        ),
    }
    # Counted as a single corner's are (_school_facts): the mode with more, where it has
    # SHOWN_TRIPS or more.
    # The cutoff before rounding, as for the corner's own school facts: 9.9 is not shown.
    kept = [p for m in ("walk", "bike") if (p := corner.routes.people(m, True)) >= SHOWN_TRIPS]
    trips = round(max(kept, default=0.0))
    if kept:
        ids["school_trips"] = numbers.add(
            f"{key}.school_trips",
            trips,
            unit="students whose estimated routes to school pass through it a school day,"
            " walking or cycling, whichever has more (modeled, not counted)",
        )
    return ids


def _corner_figures(numbers: Numbers, key: str, members: Sequence[Corner]) -> dict[str, str]:
    crashes = [c for m in members for c in m.crashes]
    child = sum(bool(c.get("child")) for c in crashes)
    ids = {
        "bike_crashes": numbers.add(
            f"{key}.bike_crashes",
            sum(m.bike for m in members),
            unit="bike crashes recorded by police in the ranking's years",
        ),
        "injury_crashes": numbers.add(
            f"{key}.injury_crashes", sum(m.injury for m in members), unit="of them injury crashes"
        ),
        "severe_crashes": numbers.add(
            f"{key}.severe_crashes",
            sum(m.severe for m in members),
            unit="serious or fatal crashes",
        ),
        "fatal_crashes": numbers.add(
            f"{key}.fatal_crashes", sum(m.fatal for m in members), unit="fatal crashes"
        ),
        "child_crashes": numbers.add(
            f"{key}.child_crashes", child, unit="crashes with a child cyclist"
        ),
    }
    typical = sum(m.typical for m in members)
    ids["typical_crashes"] = numbers.add(
        f"{key}.typical_crashes",
        typical,
        about(typical),
        unit="bike crashes similar intersections would usually have over the same years"
        + (", in total over this place's intersections" if len(members) > 1 else ""),
    )
    excess = sum(m.excess for m in members)
    ids["extra_crashes"] = numbers.add(
        f"{key}.extra_crashes",
        excess,
        about(excess),
        unit="bike crashes recorded above the figure for similar intersections",
    )
    if crashes:
        ids["first_year"] = numbers.add(
            f"{key}.first_year",
            min(int(c["y"]) for c in crashes),
            str(min(c["y"] for c in crashes)),
        )
        ids["last_year"] = numbers.add(
            f"{key}.last_year", max(int(c["y"]) for c in crashes), str(max(c["y"] for c in crashes))
        )
    return ids


def _crossing_check(
    osm: dict[str, Any] | None, lat: float, lon: float, needs: Sequence[str]
) -> dict[str, Any]:
    """What OpenStreetMap shows where a route study points to a crossing, and whether it
    already shows what the finding is about (any of ``needs``, ``facilities.at``'s
    fields). Nothing when the map was not cut there."""
    existing = _existing(osm, lat, lon)
    if existing is None:
        return {}
    return {"existing": existing, "already": any(bool(existing[n]) for n in needs)}


def _crosswalk_check(p: dict[str, Any], osm: dict[str, Any] | None) -> dict[str, Any]:
    """``_crossing_check`` for a crossing the study scores as having no crosswalk: a
    signal there answers it, and so does a marked crosswalk across the road the study
    names as crossed, but not one across the side street. A map cut before the cut
    recorded each crosswalk's road (``facilities.crosswalk_on``), or a reason naming no
    road, falls back to any marked crosswalk within the corner's reach."""
    out = _crossing_check(osm, p["lat"], p["lon"], (*ALREADY["crosswalk"], "signal_crossings"))
    if not out or osm is None:
        return out
    existing = out["existing"]
    roads = crossed_roads(str(p.get("why") or ""))
    across = [facilities.crosswalk_on(osm, p["lat"], p["lon"], r) for r in roads]
    if roads and all(a is not None for a in across):
        # What the report says is there follows the crossed road's own check, at its
        # reach, and a signal still answers a missing crosswalk.
        # So do its beacons: not those of a crosswalk on the side street.
        existing = out["existing"] = {
            **existing,
            "marked_crossings": any(across),
            **facilities.beacons_on(osm, p["lat"], p["lon"], roads),
        }
        out["already"] = bool(existing["signal"] or existing["signal_crossings"] or any(across))
    return out


def still_priority(p: dict[str, Any], osm: dict[str, Any] | None) -> bool:
    """Whether a route study's priority crossing stays priority once its "no marked
    crosswalk" point is taken off where OpenStreetMap maps a crosswalk or signal there
    (the study checks only the junction's centre point: walkbike-routes #178). The study writes each reason's
    points, as in "4 or more lanes to cross (+1)"; without them it is kept."""
    why = str(p.get("why") or "")
    if PLACE_KINDS.get(str(p.get("tag") or "")[:1]) != "crossing" or not no_crosswalk(why):
        return True
    if not _crosswalk_check(p, osm).get("already"):
        return True
    scored = [
        (r, float(m.group(1)))
        for r in why.split(";")
        if (m := re.search(r"\(\+(\d+(?:\.\d+)?)\)", r))
    ]
    if not scored:
        return True
    left = sum(n for r, n in scored if not no_crosswalk(r))
    return left >= PRIORITY_POINTS


def _place(numbers: Numbers, key: str, p: dict[str, Any], osm: dict[str, Any] | None) -> dict:
    out = {
        **{k: p[k] for k in ("study", "mode", "run", "tag", "where", "why", "lat", "lon")},
        "kind": PLACE_KINDS.get(str(p.get("tag") or "")[:1], "other"),
        "people": numbers.add(
            f"{key}.people",
            int(p["people"] or 0),
            unit="potential trips on the estimated routes that use it (modeled, not counted)",
        ),
    }
    # Where the study says no crosswalk is mapped, and at every walking crossing: one it
    # flags for its traffic alone is not answered by a crosswalk already there, but the
    # report says it is there ("even with marked crosswalks there").
    if out["kind"] == "crossing" and (
        no_crosswalk(str(p.get("why") or "")) or p.get("mode") == "walk"
    ):
        # A crossing mapped at a signal (a footway crossing tagged with the signal, no
        # signal node of its own) answers it too; barriers keep ALREADY as it is.
        out.update(_crosswalk_check({**p, "lat": out["lat"], "lon": out["lon"]}, osm))
    return out


def _barrier(
    numbers: Numbers,
    key: str,
    b: dict[str, Any],
    osm: dict[str, Any] | None,
    at: tuple[float, float] | None = None,
) -> dict[str, Any]:
    """A barrier change, located at ``at`` (a listed corner it reaches) or its own spot."""
    lat, lon = at or b["at"]
    out = {
        **{k: b[k] for k in ("study", "mode", "run", "label", "treatment", "key", "rank")},
        "along": bool(b["lines"]),  # a change along a street, not at one spot
        "lat": round(float(lat), 6),
        "lon": round(float(lon), 6),
        "helped": numbers.add(
            f"{key}.helped",
            round(b["helped"]),
            unit="people whose estimated route the change would make easier (modeled, not counted)",
        ),
    }
    if b["key"] in ALREADY:
        out.update(_crossing_check(osm, b["at"][0], b["at"][1], ALREADY[b["key"]]))
    return out


def already_there(b: dict[str, Any], osm: dict[str, Any] | None) -> bool:
    """Whether OpenStreetMap already shows what a barrier change asks for at its spot."""
    if b["key"] not in ALREADY:
        return False
    return bool(_crossing_check(osm, b["at"][0], b["at"][1], ALREADY[b["key"]]).get("already"))


def street_name(where: str) -> tuple[str, str]:
    """A route study's street label as (street, span): "Main Street: A to B" and "Main
    Street near A" give "Main Street" and "A to B" or "near A"."""
    words = where.strip()
    road, sep, span = words.partition(": ")
    if sep and span:
        return road.strip(), span.strip()
    road, sep, span = words.partition(" near ")
    return (road.strip(), f"near {span.strip()}") if sep and span else (words, "")


def _stretches(numbers: Numbers, key: str, items: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """A listed place's priority places, each finding once: one spot a study marks again
    under another route model of the same mode is said once, and stretches of one street
    a study scores alike (often either side of a junction) are one item, its
    ``stretches`` each stretch and its people the most on any of them (their routes
    overlap)."""
    seen: set[tuple[Any, ...]] = set()
    groups: dict[tuple[Any, ...], list[dict[str, Any]]] = {}
    for i, p in enumerate(items):
        at = (p.get("lat"), p.get("lon"))
        why = re.sub(r" \(\+\d+(?:\.\d+)?\)", "", str(p.get("why") or ""))
        said = (p.get("study"), p.get("mode"), p.get("kind"), at, why)
        if said in seen:
            continue
        seen.add(said)
        road = street_name(str(p.get("where") or ""))[0] if p.get("kind") == "street" else ""
        which = (p.get("study"), p.get("mode"), "street", road, why) if road else (i,)
        groups.setdefault(which, []).append(p)
    out = []
    for n, group in enumerate(groups.values(), start=1):
        if len(group) == 1:
            out.append(group[0])
            continue
        most = max(group, key=lambda p: numbers.held[p["people"]]["value"])
        out.append(
            {
                **group[0],
                "people": most["people"],
                "stretches": [
                    {k: p.get(k) for k in ("study", "run", "mode", "tag", "where", "lat", "lon")}
                    for p in group
                ],
                "stretch_count": numbers.add(
                    f"{key}.route_place_group.{n}.stretches",
                    len(group),
                    unit="stretches of one street the route study scores alike",
                ),
            }
        )
    return out


def _route_items(
    numbers: Numbers, key: str, uses: Sequence[RouteUse], osm: dict[str, Any] | None
) -> dict[str, Any]:
    """The route studies' priority places and barrier changes at a listed place."""
    places = [p for u in uses for p in u.priority]
    seen: set[tuple[Any, ...]] = set()
    found = []
    for u in uses:
        for b in u.barriers:
            said = (b["study"], b["run"], b["key"], b["rank"])
            # A change easing fewer than SHOWN_TRIPS people's routes is not offered.
            if b["helped"] < SHOWN_TRIPS:
                continue
            if said not in seen and not already_there(b, osm):
                seen.add(said)
                found.append(b)
    items = [
        _place(numbers, f"{key}.route_place.{i}", p, osm)
        for i, p in enumerate([p for p in places if still_priority(p, osm)], start=1)
    ]
    return {
        "priority_places": _stretches(numbers, key, items),
        "barriers": [
            _barrier(numbers, f"{key}.barrier.{i}", b, osm, b["near"])
            for i, b in enumerate(found, start=1)
        ],
    }


def route_findings(
    numbers: Numbers,
    studies: Sequence[dict[str, Any]],
    osm: dict[str, Any] | None,
    spots: Sequence[tuple[str, str, float, float]],
) -> dict[str, Any]:
    """City-wide, what the route studies rank first: each study's first ``TOP_PLACES``
    priority crossings and streets for each mode, in its own order, and the change of each kind that
    helps the most people, up to ``TOP_BARRIERS``. ``spots``: the listed corners and
    places to watch, (entry id, corner name, lat, lon), named where an item reaches one."""
    places = []
    for study in studies:
        runs = first_runs(study)
        taken: Counter[tuple[str, Any]] = Counter()
        for place in study.get("priority", []):
            kind = PLACE_KINDS.get(str(place.get("tag") or "")[:1])
            at = place.get("at")
            if kind is None or not (isinstance(at, list) and len(at) == 2):
                continue
            found = {
                "study": study.get("study", ""),
                "run": runs.get(str(place.get("mode")), ""),
                **{k: place.get(k) for k in ("mode", "tag", "where", "why", "people")},
                "lat": round(float(at[0]), 6),
                "lon": round(float(at[1]), 6),
            }
            # A crossing that is priority only for a crosswalk the map shows is left out,
            # and the next of the study's places takes its turn.
            if not still_priority(found, osm):
                continue
            # One serving fewer than SHOWN_TRIPS people's routes is not a finding to list.
            if int(place.get("people") or 0) < SHOWN_TRIPS:
                continue
            # By mode too: a study can list all its walking places before its cycling ones.
            if taken[kind, place.get("mode")] >= TOP_PLACES:
                continue
            taken[kind, place.get("mode")] += 1
            places.append(found)
    # One change of each kind from each study: its rank-1 change helping the most people,
    # over the modes (a walking and a cycling crosswalk are one kind).
    # A change OpenStreetMap shows is there already (a crosswalk where one is mapped) is
    # left out, as a crossing is, and the run's next change of that kind takes its turn.
    best: dict[tuple[Any, str], dict[str, Any]] = {}
    for study in studies:
        first: dict[tuple[Any, str], dict[str, Any]] = {}
        for b in sorted(barriers(study, first_runs(study)), key=lambda b: b["rank"]):
            # An unranked change (rank 0) never takes a ranked one's turn.
            if b["rank"] < 1 or (b["run"], b["key"]) in first:
                continue
            # Nor a change making routes easier for fewer than SHOWN_TRIPS people.
            if b["helped"] < SHOWN_TRIPS:
                continue
            if not already_there(b, osm):
                first[b["run"], b["key"]] = b
        for b in first.values():
            which = (study.get("study", ""), b["key"])
            if which not in best or b["helped"] > best[which]["helped"]:
                best[which] = b
    ranked = sorted(best.values(), key=lambda b: -b["helped"])

    def reached(hit: Callable[[float, float], bool]) -> list[dict[str, str]]:
        # The corner itself, not only its entry: a corridor's corners are told apart.
        return [{"id": n, "corner": name} for n, name, lat, lon in spots if hit(lat, lon)]

    out_places = []
    for i, p in enumerate(places, start=1):
        item = _place(numbers, f"routes.place.{i}", p, osm)
        at = (float(p["lat"]), float(p["lon"]))

        def by_place(lat: float, lon: float, at: tuple[float, float] = at) -> bool:
            return metres((lat, lon), at) <= NEAR_M

        item["near"] = reached(by_place)
        out_places.append(item)
    out_barriers = []
    for i, b in enumerate(ranked[:TOP_BARRIERS], start=1):
        item = _barrier(numbers, f"routes.barrier.{i}", b, osm)

        def by_change(lat: float, lon: float, b: dict[str, Any] = b) -> bool:
            return reaches(b, (lat, lon))

        item["near"] = reached(by_change)
        out_barriers.append(item)
    return {
        "places": out_places,
        "barriers": out_barriers,
        "rule": (
            "This section lists, from each route study, its top-ranked crossing and its"
            " top-ranked street for walking and for cycling, in the study's own order. It"
            " also lists, for each kind of change, the one that would make routes easier for"
            " the most people, largest first. Each item is on the estimated routes of at"
            f" least {SHOWN_TRIPS} people. The studies do not rank one kind of change against"
            " another."
        ),
    }


def _city_line(corner: Corner) -> dict[str, Any]:
    """Where a corner lies against the city limit, as the ranking marks it:
    ``on_city_line`` within ``model.ranking.LINE_M`` of the limit, inside or out;
    ``in_city`` inside it; ``shared_with`` the cities across the line. And
    ``crashes_beyond_line``, whether any crash counted there is beyond the line, which
    the crash map shows only with its margin chosen (its ``area=all``)."""
    row = corner.row
    shared = row.get("shared_with")
    return {
        "crashes_beyond_line": any(not c.get("la", True) for c in corner.crashes),
        "on_city_line": str(row.get("on_city_line", "")).lower() == "true",
        "in_city": str(row.get("in_city", "")).lower() == "true",
        "shared_with": [x for x in str(shared).split("; ") if x] if isinstance(shared, str) else [],
    }


def _on_line(place: Mapping[str, Any]) -> bool:
    """Whether a listed place or place to watch has a corner on the city line."""
    return any(c.get("on_city_line") for c in place.get("corners") or [place])


def _route_facts(
    numbers: Numbers, key: str, members: Sequence[Corner], osm: dict[str, Any] | None = None
) -> dict[str, Any]:
    out = _school_facts(
        numbers,
        key,
        [m.routes for m in members],
        [(float(m.row.latitude), float(m.row.longitude)) for m in members],
        [m.name for m in members],
    )
    out.update(_route_items(numbers, key, [m.routes for m in members], osm))
    return out


def _school_facts(
    numbers: Numbers,
    key: str,
    uses: Sequence[RouteUse],
    at: Sequence[tuple[float, float]] = (),
    names: Sequence[str] = (),
) -> dict[str, Any]:
    """The schools a corner's modeled routes lead to, its students on them a school day
    by mode, and whether it is heavily used by children (``HEAVY_SCHOOL_TRIPS`` or more
    in the mode with more).
    ``at``: each use's corner, (lat, lon); with it, a corner heavily used by children
    names the route map that shows the most of its school trips (``school_map``).
    ``names``: each use's corner name; with more than one corner, the one the school
    trips are counted at is named (``school_corner``, RRF-03)."""
    schools = sorted({s for u in uses for s in u.school_names})
    out: dict[str, Any] = {"schools": schools, "kid_route": bool(schools)}
    # One corner's trips, the one with the most to school (a corridor's corners are not
    # mixed mode by mode). Each mode models the same students, so the two are never
    # added: the count is the larger (Geoff, 2026-12-14).
    pick = max(range(len(uses)), key=lambda i: uses[i].kid_people, default=None)
    busiest = None if pick is None else uses[pick]
    kept = {
        mode: round(people)
        for mode in ("walk", "bike")
        if busiest is not None and (people := busiest.people(mode, True)) >= SHOWN_TRIPS
    }
    if kept and len(uses) > 1 and pick is not None and pick < len(names):
        out["school_corner"] = names[pick]
    for mode, word in (("walk", "walking"), ("bike", "cycling")):
        if mode in kept:
            out[f"school_{mode}_trips"] = numbers.add(
                f"{key}.school_{mode}_trips",
                kept[mode],
                unit=f"students whose estimated {word} routes to school pass through it a"
                " school day (modeled, not counted)",
            )
    # The larger mode; a tie goes to walking.
    top = max(kept, key=lambda m: (kept[m], m == "walk"), default=None)
    total = kept[top] if top else 0
    # The same as ``heavy_school(busiest)``: the larger mode, rounded, is ``total``.
    out["heavy_children"] = busiest is not None and heavy_school(busiest)
    if out["heavy_children"]:
        out["school_trips"] = numbers.add(
            f"{key}.school_trips",
            total,
            unit=f"students whose estimated {MODE_WORDS[str(top)]} routes to school pass"
            " through it a school day, more than by the other way of travelling (modeled, not"
            " counted)",
        )
        out["school_mode"] = MODE_WORDS[str(top)]
        # The map from the same corner the count is from (RRF-02).
        shown = (
            _school_map([uses[pick]], [at[pick]], str(top))
            if pick is not None and pick < len(at)
            else None
        )
        if shown:
            out["school_map"] = shown
    return out


@dataclass(frozen=True)
class Busiest:
    """The most people on modeled routes to one destination, or one ``nearest`` group,
    in one mode, at a place's busiest corner (``RouteUse.busiest``)."""

    people: float = 0.0
    mode: str = ""  # "walk" or "bike"
    names: tuple[str, ...] = ()  # the destinations' names
    kinds: tuple[str, ...] = ()  # school, downtown, ...
    corner: int | None = None  # which of the uses it is at (its index)


def busiest_trips(uses: Sequence[RouteUse]) -> Busiest:
    """A place's trips: the most people on modeled routes to one destination (or group)
    in one mode, at whichever of its corners has the most (RRF-01, RRF-03);
    ``Busiest()`` with none."""
    i = max(range(len(uses)), key=lambda i: uses[i].demand, default=None)
    if i is None:
        return Busiest()
    use = uses[i]
    people, mode, keys = use.busiest()
    if not keys:
        return Busiest()
    names = tuple(sorted({use.names.get(k, k[1]) for k in keys}))
    kinds = tuple(sorted({use.kinds.get(k, "other") for k in keys}))
    return Busiest(people, mode, names, kinds, i)


MODE_WORDS = {"walk": "walking", "bike": "cycling"}
TRIPS_UNIT = (
    "people whose estimated {mode} routes to {name} pass through it a day, the most to one"
    " destination, or one group of destinations where each home goes to the nearest, by"
    " one way of travelling (modeled, not counted)"
)


def _trips_facts(numbers: Numbers, key: str, top: Busiest) -> dict[str, Any]:
    """A place's trips (``busiest_trips``) as facts: the count, its mode and its
    destinations; nothing where no route passes."""
    if top.people <= 0:
        return {}
    mode = MODE_WORDS[top.mode]
    to = top.names[0] if len(top.names) == 1 else f"{len(top.names)} destinations"
    return {
        "trips": numbers.add(
            f"{key}.trips",
            round(top.people),
            unit=TRIPS_UNIT.format(mode=mode, name=to),
        ),
        "trips_mode": mode,
        "trips_to": list(top.names),
        "destination_kinds": list(top.kinds),
    }


def _school_map(
    uses: Sequence[RouteUse], at: Sequence[tuple[float, float]], only: str | None = None
) -> dict[str, Any] | None:
    """The route map showing the most of a corner's school trips: the study, the mode's
    first route model and the corner, for the study whose school routes carry the most
    trips through it in one mode (``only``: that mode, the one whose count is given);
    None without a corner's place or a study's name."""
    best: tuple[float, str, str, int] | None = None
    for i, use in enumerate(uses):
        if i >= len(at):
            break
        for folder, study in use.studies.items():
            for mode, run in study["runs"].items():
                if only is not None and mode != only:
                    continue
                people = sum(
                    modes.get(mode, 0.0)
                    for k, modes in use.destinations.items()
                    if k in use.schools and k[0] == folder
                )
                # The most trips; a tie goes to the first study and mode met.
                if study["study"] and people > 0 and (best is None or people > best[0]):
                    best = (people, study["study"], str(run), i)
    if best is None:
        return None
    _, name, run, i = best
    return {"study": name, "run": run, "lat": round(at[i][0], 6), "lon": round(at[i][1], 6)}


def heavy_use(demand: Sequence[float]) -> float | None:
    """The potential trips a day that mark a corner as heavily used: the top quarter
    (75th percentile) of ``demand``, the trips at every corner of the city on a route
    study's routes; None when no corner has any. Stand-out corners and places to watch are
    judged by this one rule, which their crashes play no part in."""
    on = sorted(d for d in demand if d > 0)
    if not on:
        return None
    return float(statistics.quantiles(on, n=4, method="inclusive")[2]) if len(on) > 1 else on[0]


def city_demand(city: build.City, studies: Sequence[dict[str, Any]]) -> list[float]:
    """The modeled trips a day (``RouteUse.demand``) through each of the city's ranked
    intersections, from the route studies (``route_use``)."""
    path = city.folder / "ranking" / "intersection_ranking.csv"
    if not studies or not path.exists():
        return []
    table = ranking._in_city(pd.read_csv(path))
    points = [(float(a), float(b)) for a, b in zip(table.latitude, table.longitude, strict=True)]
    return [use.demand for use in route_use(studies, points)]


def _watch(
    numbers: Numbers,
    n: int,
    corner: Corner,
    heavy: float | None,
    osm: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """A place to watch: a corner whose crashes alone are weak evidence, with the
    walking and cycling the route studies estimate through it. ``heavy``: the trips
    that mark heavy use (``heavy_use``)."""
    key = f"watch.{n}"
    use = corner.routes
    out: dict[str, Any] = {
        "id": key,
        "place": n,
        "name": corner.name,
        "lat": round(float(corner.row.latitude), 6),
        "lon": round(float(corner.row.longitude), 6),
        "intersection": int(corner.row.intersection),
        "bike_crashes": numbers.add(
            f"{key}.bike_crashes", corner.bike, unit="bike crashes recorded by police"
        ),
        # How many were serious or fatal, said after its crashes when any was: one does
        # not make so few crashes stronger evidence, but is a fact of its own.
        "severe_crashes": numbers.add(
            f"{key}.severe_crashes", corner.severe, unit="serious or fatal crashes"
        ),
        "severe_said": crash_history.severe_words(corner.severe, corner.fatal, corner.bike),
        "child_crashes": numbers.add(
            f"{key}.child_crashes",
            sum(bool(c.get("child")) for c in corner.crashes),
            unit="crashes with a child cyclist",
        ),
        "typical_crashes": numbers.add(
            f"{key}.typical_crashes",
            corner.typical,
            about(corner.typical),
            unit="bike crashes a similar intersection would usually have over the same years",
        ),
        "destinations": sorted({use.names[k] for k in use.destinations}),
        "heavy_use": heavy is not None and use.demand > 0 and use.demand >= heavy,
        **_city_line(corner),
        **_road_owner(corner.row),
        **({"site_number": corner.listed} if corner.listed is not None else {}),
    }
    existing = _existing(osm, out["lat"], out["lon"])
    if existing is not None:
        out["existing"] = existing
    out["routes"] = _school_facts(numbers, key, [use], [(out["lat"], out["lon"])])
    out.update(_route_items(numbers, key, [use], osm))
    out.update(_trips_facts(numbers, key, busiest_trips([use])))
    if corner.school > 0:
        # The figure the places to watch are ordered by (``_watch_order``), from the city's
        # corner states, so each entry shows it and the order can be read off the list.
        out["students"] = numbers.add(
            f"{key}.students",
            corner.school,
            unit="students whose estimated routes to school pass through it a school day,"
            " the figure the places to watch are ordered by (modeled, not counted)",
        )
    return out


def _existing(osm: dict[str, Any] | None, lat: float, lon: float) -> dict[str, Any] | None:
    """What OpenStreetMap shows at a corner (``facilities.at``), when the map was cut
    and its box covers the corner."""
    return None if osm is None else facilities.at(osm, lat, lon)


def _roads(row: pd.Series) -> list[str]:
    found = []
    for value in (row.major, row.minor):
        if isinstance(value, str):
            word = ranking.ROAD_WORDS.get(value.lower(), value.lower())
            if word not in found:
                found.append(word)
    return found


def _top_conflict(crashes: Sequence[dict[str, Any]]) -> tuple[str, int]:
    found = Counter(c for c in (movement.conflict(str(x.get("pk") or "")) for x in crashes) if c)
    return found.most_common(1)[0] if found else ("", 0)


def patterns(
    numbers: Numbers, entries: Sequence[tuple[str, Sequence[Corner]]]
) -> list[dict[str, Any]]:
    """What the listed corners' crashes have in common, kept when it is at ``CORRIDOR``
    corners or half the list, whichever is fewer."""
    corners = [(key, c) for key, members in entries for c in members]
    total = sum(len(c.crashes) for _, c in corners)
    least = min(CORRIDOR, math.ceil(len(corners) / 2))
    at: dict[tuple[str, str], set[str]] = {}
    crashes: Counter[tuple[str, str]] = Counter()
    for key, corner in corners:
        for crash in corner.crashes:
            for trait in set(traits(crash)):
                # By the corner's intersection number: corners can share a name.
                at.setdefault(trait, set()).add(f"{key}:{int(corner.row.intersection)}")
                crashes[trait] += 1
    found = []
    ranked = sorted(at, key=lambda t: (-len(at[t]), -crashes[t], t))
    for n, trait in enumerate((t for t in ranked if len(at[t]) >= max(least, 1)), start=1):
        kind, label = trait
        key = f"pattern.{n}"
        found.append(
            {
                "id": key,
                "kind": kind,
                "label": label,
                "corners": numbers.add(
                    f"{key}.corners", len(at[trait]), unit="of the listed intersections have one"
                ),
                "crashes": numbers.add(
                    f"{key}.crashes",
                    crashes[trait],
                    unit="of the listed intersections' bike crashes",
                ),
                "share": numbers.add(
                    f"{key}.share",
                    round(crashes[trait] / total, 3) if total else 0.0,
                    f"{round(100 * crashes[trait] / total) if total else 0}%",
                    unit="of the listed intersections' bike crashes",
                ),
                "at": sorted({k.split(":")[0] for k in at[trait]}, key=_order),
            }
        )
    numbers.add("patterns.total_crashes", total, unit="bike crashes at the listed intersections")
    numbers.add(
        "patterns.left",
        max(0, len(found) - SHOWN_PATTERNS),
        unit=f"more patterns found than the {SHOWN_PATTERNS} a report lists",
    )
    return found


def beyond_line(city: build.City, years: tuple[int, int] | None) -> set[int]:
    """The crash map's intersections (its ``si``) with a bike crash in the ranking's
    years beyond the city line (``la`` false), which the map shows only with its margin."""
    page = build.found(city, "crash-map.html")
    if page is None:
        return set()
    return {
        int(c["si"])
        for c in map_crashes(page)
        if c.get("si") is not None
        and not c.get("la", True)
        and (years is None or years[0] <= int(c.get("y", 0)) <= years[1])
    }


def modelled_risk(
    numbers: Numbers,
    city: build.City,
    years: tuple[int, int] | None,
    found: Sequence[Corner],
    grouped: Sequence[tuple[str, Sequence[Corner]]],
    n: int = RISK_TOP,
    beyond: Collection[int] = (),
) -> list[dict[str, Any]]:
    """The model's riskiest intersections in the city, the crash map's "risky intersections"
    view: the most bike crashes expected at a corner like each, a figure driven mostly by
    how busy it is. Each says whether it is also a stand-out corner, and the report's
    entry (``grouped``: entry key and its corners) that lists it, if one does, and
    whether a crash counted there is beyond the city line (``beyond``: the crash map's
    intersections with one, see ``beyond_line``)."""
    # The report needs the ranking (``candidates``), so it is there.
    path = city.folder / "ranking" / "intersection_ranking.csv"
    standout = {int(c.row.intersection) for c in found}
    listed = {int(c.row.intersection): key for key, members in grouped for c in members}
    out = []
    states = build.states(city)
    for place, (_, row) in enumerate(ranking.top(path, n, states).iterrows(), start=1):
        key = f"risk.{place}"
        expected = ranking._per(ranking._estimate(row.expected_bike_crashes), years)
        item: dict[str, Any] = {
            "id": key,
            "rank": int(row["rank"]),
            "name": ranking.label(row),
            "lat": round(float(row.latitude), 6),
            "lon": round(float(row.longitude), 6),
            "bike_crashes": numbers.add(
                f"{key}.bike_crashes",
                int(row.observed_bike_crashes),
                unit="bike crashes recorded by police in the ranking's years",
            ),
            "standout": int(row.intersection) in standout,
            "listed": int(row.intersection) in listed,
            "entry": listed.get(int(row.intersection)),
            "per": ranking.unit(years),
            # A corner on the city line counts for the city, as on its page and map.
            "city_line": ranking._line(row).strip(),
            "crashes_beyond_line": int(row.intersection) in beyond,
            **_road_owner(row),
        }
        # Still watched or cleared after a change, it keeps its risky rank and says what
        # was changed and when (Geoff, 2026-12-19), from the city's corner states.
        if states is not None and states.risky_note(row["rank"]) is not None:
            item["change_note"] = _change_line(states.change(row["rank"]) or {})
        # The same estimate over the ranking's years, beside the count recorded in them.
        whole = ranking._estimate(row.expected_bike_crashes)
        if whole is not None:
            item["typical_crashes"] = numbers.add(
                f"{key}.typical_crashes",
                whole,
                about(whole),
                unit="bike crashes the model estimates for this intersection over the ranking's"
                " years, its own crashes included (not the figure for a similar intersection)",
            )
        if expected is not None:
            item["expected"] = numbers.add(
                f"{key}.expected",
                expected,
                ranking.shown(expected),
                unit="bike crashes the model estimates for this intersection, its own crashes"
                f" included, {ranking.unit(years)}",
            )
        out.append(item)
    numbers.add(
        "risk.standout",
        sum(1 for r in out if r["standout"]),
        unit="of the intersections where the model expects the most bike crashes that also"
        f" met the test the main list is drawn by: at least {crash_history.UNUSUAL_CRASHES}"
        " bike crashes, and more of them than chance is likely to explain at a similar"
        " intersection (an intersection with more crashes than a similar one can still"
        " fail it)",
    )
    return out


excess_kinds = kinds.excess  # one test for the report and the crash map (``report.kinds``)


def crash_kinds(
    numbers: Numbers,
    city: build.City,
    years: tuple[int, int] | None,
    grouped: Sequence[tuple[str, Sequence[Corner]]],
    n: int = KIND_TOP,
    beyond: Collection[int] = (),
) -> list[dict[str, Any]]:
    """Corners in the city where one kind of crash stands out (``excess_kinds``), from
    the crash map's crashes in the ranking's years at the ranking's corners inside the
    city. The kind is the conflict the report's patterns use (``movement.conflict``),
    which points to a fix. Each says whether the report's entries list it, and whether
    a crash counted there is beyond the city line (``beyond``, see ``beyond_line``), so
    its link opens the map with the margin."""
    path = city.folder / "ranking" / "intersection_ranking.csv"
    page = build.found(city, "crash-map.html")
    if page is None or not path.exists():
        return []
    # In the city or on its line, as the ranking's own lists count a corner.
    table = ranking._in_city(ranking.read(path))
    rows = {int(r.intersection): r for _, r in table.iterrows()}
    sites = map_sites(page)
    checked: set[int] = set()
    crashes = map_crashes(page)
    for crash in crashes:
        site = crash.get("si")
        if site is None or int(site) not in rows:
            continue
        # The map numbers its intersections afresh each build: a crash counts for a ranked
        # corner only when the map's intersection is at it, as ``candidates`` checks (SCR-02).
        if int(site) not in checked:
            row = rows[int(site)]
            at = sites.get(int(site))
            if at is None or metres(at, (float(row.latitude), float(row.longitude))) > SITE_M:
                raise ValueError(
                    f"{city.name}: {ranking.label(row)}: the crash map's intersection"
                    f" {int(site)} is not at the ranked corner; the map and the ranking"
                    " were made from different builds: remake one"
                )
            checked.add(int(site))
    listed = {int(c.row.intersection): key for key, members in grouped for c in members}
    out = []
    found = kinds.tallies(crashes, rows, years)
    for place, (_, site, kind, x, total, share) in enumerate(excess_kinds(found)[:n], 1):
        row = rows[site]
        key = f"kind.{place}"
        out.append(
            {
                "id": key,
                "name": ranking.label(row),
                "lat": round(float(row.latitude), 6),
                "lon": round(float(row.longitude), 6),
                "kind": kind,
                "crashes": numbers.add(
                    f"{key}.crashes", x, unit="bike crashes of this kind at the intersection"
                ),
                "of": numbers.add(
                    f"{key}.of",
                    total,
                    unit="bike crashes at the intersection where police recorded how the"
                    " crash happened",
                ),
                "city_share": numbers.add(
                    f"{key}.city_share",
                    round(share, 3),
                    f"{round(100 * share)}%",
                    unit="share of this kind among bike crashes at the city's other intersections",
                ),
                "listed": site in listed,
                "entry": listed.get(site),
                "crashes_beyond_line": site in beyond,
            }
        )
    return out


def streets_method(city: build.City) -> dict[str, bool] | None:
    """Whether the street table's figures for all cyclists are the model's, at corners
    and between them (``study_streets.method``; SCR-03). None without the file."""
    return study_streets.method(city.folder)


def streets_to_study(numbers: Numbers, city: build.City, n: int = STREET_TOP) -> list[dict]:
    """The streets the corridor model (``checks.corridors``, run with ``--out`` into the
    city's folder as ``corridors/``) expects the most bike crashes on in the city,
    at corners and between them, most first. Empty when the city has no such table."""
    table = study_streets.table(city.folder, n)
    if table.empty:
        return []
    # The table names a street by its tidied name where its spellings differ ("Mary"):
    # the ranking's commonest full name for it, as the crash map names it.
    full = study_streets.full_names(city.folder / "ranking" / "intersection_ranking.csv")
    out = []
    for place, (name, row) in enumerate(table.iterrows(), start=1):
        key = f"street.{place}"
        expected, between = float(row["expected"]), float(row["between corners"])
        out.append(
            {
                "id": key,
                # The table names the city's piece of a street: "Mary (Sunnyvale)".
                "name": study_streets.full_name(study_streets.label(name), full),
                "km": numbers.add(
                    f"{key}.km", float(row["km"]), f"{float(row['km']):.1f} km", unit="long"
                ),
                # The same length as a report gives it: the street's length in the
                # city, a divided street's two one-way halves counted once
                # (``corridors.piece_lengths``).
                "miles": numbers.add(
                    f"{key}.miles",
                    round(float(row["km"]) / KM_PER_MILE, 1),
                    miles(float(row["km"])),
                    unit="along the street in the city, the two sides of a divided street"
                    " counted once",
                ),
                "past": numbers.add(
                    f"{key}.past",
                    int(row["past crashes"]),
                    unit="bike crashes recorded by police on the street, at intersections and"
                    " between them",
                ),
                "expected": numbers.add(
                    f"{key}.expected",
                    round(expected, 1),
                    about(expected),
                    unit="bike crashes the street model gives the street, its own crashes included"
                    " (its recorded count for a part the model fell back on, ``streets_method``)",
                ),
                "between": numbers.add(
                    f"{key}.between",
                    round(between, 1),
                    about(between),
                    unit="of those expected between intersections rather than at them",
                ),
            }
        )
    return out


def _order(key: str) -> tuple[int, str]:
    tail = key.rsplit(".", 1)[-1]
    return (int(tail), key) if tail.isdigit() else (0, key)


def steps(
    entries: Sequence[dict[str, Any]],
    watch: Sequence[dict[str, Any]] = (),
    findings: Mapping[str, Any] | None = None,
    risk: Sequence[dict[str, Any]] = (),
) -> list[dict[str, Any]]:
    """The next steps from the fixed menu (``STEPS``), each with what it is for: listed
    entries, places to watch, or a section (``route_findings``, ``watch``,
    ``modelled_risk``) as a whole."""
    for_step: dict[str, list[str]] = {name: [] for name in STEPS}
    for entry in entries:
        # The Safe Routes to School step is for the places on estimated busy school routes,
        # the ones the report's opening counts and names, a group of intersections among
        # them; a place on a quieter school route has the safety study instead, so the
        # step's places and the opening's count are the same places.
        busy = bool(entry["routes"].get("heavy_children"))
        if entry["kind"] == "corridor":
            for_step["corridor_study"].append(entry["id"])
        elif not busy:
            for_step["safety_study"].append(entry["id"])
        if busy:
            for_step["srts_funding"].append(entry["id"])
        if entry["_severe"]:
            for_step["severe_crash_review"].append(entry["id"])
        if entry["shared_conflict"]:
            for_step["pattern_review"].append(entry["id"])
    for_step["plan_check"] = ["city"]
    if findings and any(p.get("kind") == "crossing" for p in findings.get("places", [])):
        for_step["walk_audit"] = ["route_findings"]
    if watch:
        for_step["watch_recheck"] = ["watch"]
        for_step["watch_visit"] = [
            w["id"] for w in watch if w.get("routes", {}).get("heavy_children")
        ]
    if risk:
        for_step["risk_review"] = ["modelled_risk"]
    for_step["city_line"] = [x["id"] for x in [*entries, *watch] if _on_line(x)]
    return [
        {"id": f"step.{name}", "step": name, "text": STEPS[name], "for": ids}
        for name, ids in for_step.items()
        if ids
    ]


LOCAL = "local_facilities.yaml"  # beside config/streets/changes.yaml


def local_facilities(path: Path | None, city: str) -> list[dict[str, Any]]:
    """Local reports of what is there and OpenStreetMap does not yet show
    (``config/streets/local_facilities.yaml``): each the city, the road (matched within
    the names of the roads a crosswalk crosses), the facility ("beacons") and its source."""
    if path is None or not path.exists():
        return []
    found = []
    for item in yaml.safe_load(path.read_text()) or []:
        if item.get("city") != city:
            continue
        named = all(isinstance(item.get(k), str) and item[k].strip() for k in ("road", "source"))
        if not named or item.get("facility") != "beacons":
            raise ValueError(f"{path}: {item}: name a road, facility: beacons and a source")
        found.append(item)
    return found


def street_changes(path: Path | None, city: str) -> list[dict[str, Any]]:
    """The city's known street redesigns (``config/streets/changes.yaml``); none without
    the file. Months are real calendar months, each later than the one before. An item
    with ``notes`` in place of ``changes`` is context for a corner with no dated change
    to count around: each note a sentence and its public source."""
    if path is None or not path.exists():
        return []
    found = []
    for item in yaml.safe_load(path.read_text()) or []:
        if item.get("city") != city:
            continue
        if not item.get("streets") or not all(street_key(str(x)) for x in item["streets"]):
            raise ValueError(f"{path}: {item.get('streets')}: name at least one street")
        if "notes" in item:
            if "changes" in item:
                raise ValueError(f"{path}: {item['streets']}: give changes or notes, not both")
            notes = item["notes"]
            if (
                not isinstance(notes, list)
                or not notes
                or not all(
                    isinstance(n, dict)
                    and all(isinstance(n.get(k), str) and n[k].strip() for k in ("text", "source"))
                    for n in notes
                )
            ):
                raise ValueError(f"{path}: {item['streets']}: each note needs text and source")
            found.append(item)
            continue
        months = [str(c["month"]) for c in item["changes"]]
        try:
            for month in months:
                if datetime.strptime(month, "%Y-%m").strftime("%Y-%m") != month:
                    raise ValueError(month)
        except ValueError:
            months = []
        if not months or any(a >= b for a, b in zip(months, months[1:], strict=False)):
            raise ValueError(
                f"{path}: {item['streets']}: months must be YYYY-MM, each later than the last"
            )
        for change in item["changes"]:
            if change.get("cutoff") not in ("confirmed", "planned"):
                raise ValueError(f"{path}: {item['streets']}: cutoff is confirmed or planned")
            # A planned change may say when it was likely done by, as its sources suggest.
            done = change.get("likely_done_by")
            if done is not None and not (
                change["cutoff"] == "planned"
                and re.fullmatch(r"\d{4}-(0[1-9]|1[0-2])", str(done))
                and str(done) >= str(change["month"])
            ):
                raise ValueError(
                    f"{path}: {item['streets']}: likely_done_by is YYYY-MM, on a planned"
                    " change, not before its month"
                )
        found.append(item)
    return found


def _month(text: str) -> str:
    """A crash's month as the map writes it ("Apr 2025") as YYYY-MM."""
    return datetime.strptime(text, "%b %Y").strftime("%Y-%m")


def _month_before(month: str) -> str:
    """The calendar month before a YYYY-MM month."""
    year, n = int(month[:4]), int(month[5:])
    return f"{year - 1}-12" if n == 1 else f"{year}-{n - 1:02d}"


def _since(
    crashes: Sequence[dict[str, Any]], first: str, covered: tuple[str, str] | None
) -> dict[str, Any] | None:
    """Each crash recorded from the first change on, by month, with only its severity and
    kind, so a reader can see what happened after the street changed: ``from``, the
    month the list starts (the first change, or the records' first month if later), and
    ``crashes``. Only months the records cover count; ``None`` when they end before the
    first change. Without known months (``covered`` None) crashes are still listed, but
    an empty list proves nothing."""
    if covered is not None and first > covered[1]:
        return None
    start = max(first, covered[0]) if covered is not None else first
    out = []
    for crash in crashes:
        month = _month(str(crash["ym"]))
        if month < start or (covered is not None and month > covered[1]):
            continue
        conflict = movement.conflict(str(crash.get("pk") or ""))
        kind = str(crash.get("coll") or "")
        out.append(
            {
                "month": month,
                "severity": codes.SEVERITY.get(str(crash.get("sv")), "severity not recorded"),
                "kind": conflict
                or (
                    f"{COLLISION_WORDS.get(kind, kind)} crash"
                    if kind and kind not in ("not stated", "other")
                    else ""
                ),
            }
        )
    # ``known``: the records' months are known, so an empty list means none was recorded.
    return {
        "from": start,
        "crashes": sorted(out, key=lambda c: c["month"]),
        "known": covered is not None,
    }


def street_notes(
    members: Sequence[Corner], changes: Sequence[dict[str, Any]]
) -> list[dict[str, str]]:
    """The hand-kept notes (``notes`` items of the changes file) for the entry's corners:
    the corner, the sentence and its source, each note once."""
    found: list[dict[str, str]] = []
    for member in members:
        streets = set(member.streets)
        for item in changes:
            if "notes" not in item or not {street_key(s) for s in item["streets"]} <= streets:
                continue
            for note in item["notes"]:
                said = {
                    "corner": member.name,
                    "text": str(note["text"]).strip(),
                    "source": str(note["source"]).strip(),
                }
                if said not in found:  # exact repeats only
                    found.append(said)
    return found


def redesigns(
    numbers: Numbers,
    key: str,
    members: Sequence[Corner],
    changes: Sequence[dict[str, Any]],
    covered: tuple[str, str] | None,
) -> list[dict[str, Any]]:
    """Each known redesign at one of the entry's corners: the corner's crashes before,
    between and after the changes, with the sources. ``covered`` is the first and last
    month the crash records cover: a period outside them gets no count, one partly
    outside names the months it is counted over, and without ``covered`` the coverage
    is "unknown". Too few crashes to claim a rate change."""
    found = []
    for member in members:
        streets = set(member.streets)
        si = int(member.row.intersection)
        # Numbered among the dated items only, so adding notes never renumbers a figure.
        dated = [item for item in changes if "changes" in item]
        for i, item in enumerate(dated, start=1):
            if not {street_key(s) for s in item["streets"]} <= streets:
                continue
            months = [str(c["month"]) for c in item["changes"]]
            crashes = sorted(_month(str(c["ym"])) for c in member.crashes)
            bounds: list[str | None] = [None, *months, None]
            periods = []
            for n, (start, end) in enumerate(zip(bounds, bounds[1:], strict=False), start=1):
                period: dict[str, Any] = {"from": start, "before": end}
                if covered and (
                    (start is not None and start > covered[1])
                    or (end is not None and end <= covered[0])
                ):
                    period["covered"] = "none"
                else:
                    inside = [
                        c
                        for c in crashes
                        if (start is None or c >= start)
                        and (end is None or c < end)
                        and (covered is None or covered[0] <= c <= covered[1])
                    ]
                    if covered is None:
                        period["covered"] = "unknown"
                    else:
                        lo = covered[0] if start is None or start < covered[0] else start
                        last = _month_before(end) if end is not None else covered[1]
                        hi = min(last, covered[1])
                        partial = end is None or last > covered[1] or lo != start
                        period["covered"] = f"{lo} to {hi} only" if partial else "full"
                    period["crashes"] = numbers.add(
                        f"{key}.redesign.{si}.{i}.period.{n}.crashes",
                        len(inside),
                        unit="bike crashes recorded in the period",
                    )
                periods.append(period)
            found.append(
                {
                    "corner": member.name,
                    "intersection": si,
                    "what": item["what"],
                    "changes": [
                        {k: str(c[k]) for k in ("month", "cutoff", "label", "source")}
                        | (
                            {"likely_done_by": str(c["likely_done_by"])}
                            if c.get("likely_done_by")
                            else {}
                        )
                        for c in item["changes"]
                    ],
                    "crash_months": crashes,
                    "periods": periods,
                    "since": _since(member.crashes, months[0], covered),
                    "caution": (
                        "Too few crashes to tell whether the redesign changed the crash rate;"
                        " say only whether crashes were recorded after it. A planned cutoff is"
                        " when the work was meant to be done, not a confirmed finish."
                    ),
                }
            )
    return found


def _change_line(row: Mapping[str, Any]) -> dict[str, Any]:
    """What a report says of a changed corner: its changes, why it stands where it does,
    the "still seeing crashes" flag and the years of serious crashes since; no crash
    counts before and since (Geoff, 2026-12-18)."""
    return {
        "state": row["state"],
        "reason": row["reason"],
        "month": row["month"],
        "changes": [
            {k: c[k] for k in ("month", "label", "source", "note_only") if c.get(k)}
            for c in row.get("changes", [])
        ],
        # The watching rule's flag and dated line (Geoff, 2026-12-18): no counts.
        "still_seeing": bool(row.get("still_seeing")),
        "serious_years": [int(y) for y in row.get("serious_years") or []],
        "watch_years": row.get("watch_years"),
    }


def facts(
    city: build.City,
    most: int = MOST,
    changes: Sequence[dict[str, Any]] = (),
    local: Sequence[dict[str, Any]] = (),
) -> dict[str, Any]:
    """The facts for the city's report, as ``facts.json`` holds them."""
    found, years = candidates(city)
    studies = build.route_studies(city)
    uses = route_use(studies, [(float(c.row.latitude), float(c.row.longitude)) for c in found])
    for corner, use in zip(found, uses, strict=True):
        corner.routes = use
    # Changed corners (issue 414, watching rule 2026-12-18): a corner strong enough to
    # rank with a physical change in its watching years leaves the ranked list, and the
    # places below it move up; a cleared one leaves it with no mark; only those the list would have shown are named under
    # "Changed, still watching" (CS-07: none is promoted into the list in their place).
    # Any other keeps its place with a dated note. A place to watch stays a place to
    # watch, with the note: that list is not ranked.
    stood = {id(c): c.change for c in found}
    # A corner past its watching years whose record since the change does not stand out
    # is off the list altogether (Geoff, 2026-12-18): not ranked, not watched.
    found = [c for c in found if (stood[id(c)] or {}).get("state") != "cleared"]
    ranked = {id(c) for c in choose(found, most)[0]}
    held_back = [c for c in found if (stood[id(c)] or {}).get("state") == "watching" and not c.weak]
    watching = [
        {
            "name": c.name,
            "lat": round(float(c.row.latitude), 6),
            "lon": round(float(c.row.longitude), 6),
            "intersection": int(c.row.intersection),
            **_change_line(stood[id(c)] or {}),
        }
        for c in held_back
        if id(c) in ranked
    ]
    back = {id(c) for c in held_back}
    kept, weak, left = choose([c for c in found if id(c) not in back], most)
    # A watched corner on too few crashes to be sure is named here too, as the city page
    # names it, unless it is a place to watch, where it keeps its note (CS-04).
    watched_few = {id(c) for c in weak}
    watching += [
        {
            "name": c.name,
            "lat": round(float(c.row.latitude), 6),
            "lon": round(float(c.row.longitude), 6),
            "intersection": int(c.row.intersection),
            **_change_line(stood[id(c)] or {}),
            "few": f"Only {count(c.bike, 'crash', 'crashes')}: too few to be sure.",
            "severe_said": crash_history.severe_words(c.severe, c.fatal, c.bike),
        }
        for c in found
        if c.weak and (stood[id(c)] or {}).get("state") == "watching" and id(c) not in watched_few
    ]
    watching.sort(key=lambda w: (w["month"], w["name"]))
    # How many still watched would have ranked below the list's cut: said, not named.
    below = sum(1 for c in held_back if id(c) not in ranked)
    # One below the list's cut is still said to be left out, with why.
    left += [
        {"name": c.name, "why": "changed by the city; still watching", "watching": True}
        for c in held_back
        if id(c) not in ranked
    ]
    osm = facilities.load(city.folder)
    if osm is not None and local:
        osm = {**osm, "local": list(local)}
    numbers = Numbers()
    numbers.add(
        "city.standout_corners",
        len(found),
        unit="intersections in the city with more bike crashes than similar intersections",
    )
    numbers.add("city.listed", len(kept), unit="intersections in the report")
    numbers.add(
        "city.listed_places",
        len(corridors(kept)),
        unit="places in the report: its intersections, three or more close together on one"
        " street as one place",
    )
    numbers.add(
        "city.listed_bike_crashes",
        sum(c.bike for c in kept),
        unit="bike crashes recorded by police at the intersections in the report",
    )
    numbers.add(
        "city.listed_severe_crashes",
        sum(c.severe for c in kept),
        unit="serious or fatal bike crashes at the intersections in the report",
    )
    if years:
        numbers.add("city.first_year", years[0], str(years[0]))
        numbers.add("city.last_year", years[1], str(years[1]))
    entries: list[dict[str, Any]] = []
    # Month coverage only where the city's records say when they end: a ranking's
    # last year alone does not show the records reach December.
    last = build._records_end(city)
    covered = (f"{years[0]}-01", min(last, f"{years[1]}-12")) if years and last else None
    grouped = []
    for n, members in enumerate(corridors(kept), start=1):
        corridor = len(members) > 1
        key = f"{'corridor' if corridor else 'corner'}.{n}"
        grouped.append((key, members))
        crashes = [c for m in members for c in m.crashes]
        conflict, shared = _top_conflict(crashes)
        entry: dict[str, Any] = {
            "id": key,
            "place": n,
            "kind": "corridor" if corridor else "corner",
            "name": shared_street(members) if corridor else members[0].name,
            "corners": [
                {
                    "name": m.name,
                    "lat": round(float(m.row.latitude), 6),
                    "lon": round(float(m.row.longitude), 6),
                    "intersection": int(m.row.intersection),
                    "roads": _roads(m.row),
                    "very_likely": bool(
                        float(m.row.chance_above_background) >= ranking.VERY_LIKELY
                    ),
                    **_city_line(m),
                    **_road_owner(m.row),
                    **({"site_number": m.listed} if m.listed is not None else {}),
                    **(
                        {"change_note": _change_line(stood[id(m)] or {})}
                        if stood.get(id(m))
                        else {}
                    ),
                }
                for m in members
            ],
            "figures": _corner_figures(numbers, key, members),
            "routes": _route_facts(numbers, key, members, osm),
            "shared_conflict": None,
            "_severe": sum(m.severe for m in members) > 0,
        }
        if corridor:
            # Each corner's own counts, so a corridor's table tells its corners apart
            # (Geoff, 2026-12-14).
            for i, (spot, m) in enumerate(zip(entry["corners"], members, strict=True), 1):
                spot["figures"] = _one_corner(numbers, f"{key}.corner.{i}", m)
        for spot in entry["corners"]:
            existing = _existing(osm, spot["lat"], spot["lon"])
            if existing is not None:
                spot["existing"] = existing
        changed = redesigns(numbers, key, members, changes, covered)
        if changed:
            entry["recent_redesigns"] = changed
        notes = street_notes(members, changes)
        if notes:
            entry["street_notes"] = notes
        if shared >= CORRIDOR and shared * 2 >= len(crashes):
            entry["shared_conflict"] = {
                "conflict": conflict,
                "crashes": numbers.add(
                    f"{key}.shared_conflict_crashes",
                    shared,
                    unit="of its bike crashes are of this kind",
                ),
            }
        entries.append(entry)
    heavy = heavy_use(city_demand(city, studies))
    if heavy is not None:
        numbers.add(
            "city.heavy_use_trips",
            round(heavy),
            unit="people a day on estimated routes to one destination (or one group where"
            " each home goes to the nearest) by one way of travelling that mark heavy use: the"
            " top quarter of the city's intersections on the route studies' routes (modeled,"
            " not counted)",
        )
    for entry, (_, members) in zip(entries, grouped, strict=True):
        # A corridor's corners share their trips, so its busiest corner speaks for it.
        top = busiest_trips([m.routes for m in members])
        entry.update(_trips_facts(numbers, entry["id"], top))
        # A corridor names the corner the count is from, which need not be the one its
        # school trips are counted at (RRF-03).
        if top.people > 0 and len(members) > 1 and top.corner is not None:
            entry["trips_corner"] = members[top.corner].name
        busiest = top.people
        entry["heavy_use"] = heavy is not None and busiest > 0 and busiest >= heavy
    watch = [
        _watch(numbers, n, corner, heavy, osm)
        | ({"change_note": _change_line(stood[id(corner)] or {})} if stood.get(id(corner)) else {})
        for n, corner in enumerate(weak, start=1)
    ]
    spots = [(x["id"], c["name"], c["lat"], c["lon"]) for x in entries for c in x["corners"]]
    spots += [(w["id"], w["name"], w["lat"], w["lon"]) for w in watch]
    findings = route_findings(numbers, studies, osm, spots) if studies else None
    found_patterns = patterns(numbers, grouped)
    beyond = beyond_line(city, years)
    risk = modelled_risk(numbers, city, years, found, grouped, beyond=beyond)
    stand_out_kinds = crash_kinds(numbers, city, years, grouped, beyond=beyond)
    to_study = streets_to_study(numbers, city)
    next_steps = steps(entries, watch, findings, risk)
    for entry in entries:
        del entry["_severe"]
    credits = [ranking.CREDIT.strip("*")]
    for study in studies:
        credits += [c for c in study.get("credits", []) if c not in credits]
    return {
        "format": FORMAT,
        "city": {"id": city.id, "name": city.name},
        "records_through": build.records_to(city),
        # The last month only partly in the records: the report says "into" it.
        "records_partial": build.records_partial(city),
        # The oldest age counted as a child cyclist, said where the counts start (CR-11):
        # the age the crash map that holds the counts was drawn with (RW-02).
        "child_max_age": map_child_age(build.found(city, "crash-map.html")),
        "years": ranking._period(years),
        "rule": (
            f"The list covers {city.name} only. Intersections are compared with other"
            f" intersections in {city.name}, never with other cities. An intersection is"
            " listed when it had more bike crashes than a similar intersection would usually"
            " have. The order is the site's: by how many more the model expects there. A"
            " serious or fatal crash is said at its place but does not move it up. An"
            f" intersection with {FEW} bike crashes or fewer is not listed, even where one"
            " was serious or fatal" + (" (see the places to watch)." if watch else ".")
        ),
        "entries": entries,
        "watch": watch,
        "watch_rule": (
            "These intersections also had more bike crashes than similar intersections. But"
            f" each had only {FEW} bike crashes or fewer: too few to be sure, because so few"
            " crashes can happen by chance, even where one was serious or fatal."
        ),
        # How the places to watch are picked and ordered: the full report says it, the
        # briefing leaves it to the full report.
        "watch_order": (
            f"The list has up to {WATCH} intersections. Those with a serious or fatal crash"
            " come first, then those with the most students on estimated school routes,"
            " then those with the most extra bike crashes. The list appears"
            f" only where fewer than {ROOM} intersections have stronger evidence."
        ),
        "left_out": left,
        "osm_facilities": (
            {"as_of": osm["as_of"], "within_m": facilities.NEAR_M, "source": osm["source"]}
            if osm is not None
            else None
        ),
        "route_studies": [
            {
                "study": str(s.get("study", "")),
                "page": f"routes-{build._slug(str(s['study']))}/map.html",
            }
            for s in studies
        ],
        "route_findings": findings,
        "modelled_risk": risk,
        "crash_kinds": stand_out_kinds,
        "streets_to_study": to_study,
        "streets_method": streets_method(city),
        "patterns": found_patterns,
        "next_steps": next_steps,
        "changed_watching": watching,
        # Still watched corners strong enough to rank, but below the list's cut: counted
        # in the report's section, named on the city's page.
        "changed_watching_below": below,
        "numbers": numbers.held,
        "credits": credits,
    }


def write(city: build.City, out: Path, most: int = MOST, changes: Path | None = None) -> Path:
    """Write the city's facts, with the street changes in ``changes`` and the local
    reports in the ``local_facilities.yaml`` beside it, as the site build reads them."""
    local = local_facilities(changes.parent / LOCAL if changes else None, city.id)
    found = facts(city, most, street_changes(changes, city.id), local)
    target = out / city.id / "facts.json"
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(found, indent=1, ensure_ascii=False) + "\n")
    return target


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("cities", nargs="+", help="city ids from cities.yaml, e.g. los-altos")
    parser.add_argument("--config", type=Path, default=Path("site/cities.yaml"))
    parser.add_argument("--root", type=Path, default=Path("."), help="where output/ paths start")
    parser.add_argument("--out", type=Path, default=Path("output/reports"))
    parser.add_argument("--most", type=int, default=MOST, help="the most corners a report lists")
    parser.add_argument(
        "--changes",
        type=Path,
        default=Path("config/streets/changes.yaml"),
        help="known street redesigns (skipped if the file is missing)",
    )
    args = parser.parse_args(argv)
    if not 1 <= args.most <= MOST:
        parser.error(f"--most must be 1 to {MOST}")
    site = build.load(args.config, args.root)
    by_id = {c.id: c for c in site.cities}
    for wanted in args.cities:
        if wanted not in by_id:
            parser.error(f"no city {wanted!r} in {args.config}")
    for wanted in args.cities:
        target = write(by_id[wanted], args.out, args.most, args.changes)
        print(f"wrote {target}")
