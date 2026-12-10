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
  mode's first route model, and the study's priority places.

Corners are compared within the city only, never across cities. Each is scored
by its extra crashes (recorded minus typical) plus ``SEVERE_WEIGHT`` for each
fatal or serious-injury crash; every record is an injury crash, so the weight
goes to the most severe. A corner whose standing rests on ``FEW`` crashes or
fewer is not listed unless one was fatal or serious: up to ``WATCH`` of those are
places to watch, those with the most potential walking and cycling first. One is
heavily used when its potential trips are at least the median over all the city's
stand-out corners (within the city only). Use by school routes only
breaks ties. At most ``MOST`` corners are kept, and ``CORRIDOR`` or more of them
on one street become one corridor entry.
"""

from __future__ import annotations

import argparse
import json
import math
import re
import statistics
from collections import Counter
from collections.abc import Iterable, Sequence
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Any

import geopandas as gpd
import pandas as pd
import yaml
from shapely.geometry import Point

from bike_safety_ca.actions import facilities
from bike_safety_ca.network.junctions import street_key
from bike_safety_ca.report import codes, movement, ranking
from bike_safety_ca.site import build

FORMAT = 1  # raised when a change would break a reader of facts.json

SEVERE = ("1", "2")  # fatal, serious injury (``codes.SEVERITY``)
# Added to a corner's score for each fatal or serious-injury crash: severity counts, but
# one serious crash does not outweigh two more crashes (Geoff, 2026-12-09).
SEVERE_WEIGHT = 1.0
FEW = 2  # a corner with this many bike crashes or fewer needs a severe one to be kept
WATCH = 5  # the most places to watch: corners left out for resting on FEW crashes
MOST = 10  # the most corners a report lists
CORRIDOR = 3  # this many kept corners on one street make a corridor entry
NEAR_M = 30.0  # a route or priority place this close to a corner is at it
SITE_M = 15.0  # the crash map's intersection and the ranked corner must be this close
SHOWN_PATTERNS = 8  # the patterns a report lists, most widely shared first; the rest are counted
KID_PEOPLE = 5  # potential trips to a school through a corner for it to count as a school route

# The steps a report may suggest, and nothing else: process steps a resident, an
# advocate or staff can take, never a particular engineering treatment.
STEPS = {
    "corridor_study": "Ask the city for a corridor safety study along the street.",
    "srts_funding": (
        "Bring the corner to the schools' Safe Routes to School team and include it in the"
        " city's next Safe Routes to School or Active Transportation Program application."
    ),
    "safety_study": "Ask the city for a traffic safety study of the corner.",
    "severe_crash_review": (
        "Ask city staff to review the police reports of the fatal or serious-injury crashes here."
    ),
    "pattern_review": "Ask city staff to look at the crash pattern repeated here.",
    "plan_check": (
        "Check the list against the city's adopted active transportation plan and capital"
        " improvement program, and ask how each corner is covered."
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
    """An estimate as the pages write it: "under 0.1", else "about" and one decimal."""
    return ranking.shown(value)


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


# What a crash may share with others, for the patterns: (kind, label) pairs.
def traits(crash: dict[str, Any]) -> list[tuple[str, str]]:
    found = []
    # "other" and "not stated" say nothing a reader can act on.
    if crash.get("coll") and crash["coll"] not in ("not stated", "other"):
        found.append(("type", f"{crash['coll']} crash"))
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
        found.append(("severity", "fatal or serious injury"))
    return found


# --- route studies ----------------------------------------------------------


@dataclass
class RouteUse:
    """What a city's route studies found at one corner."""

    # (study folder, destination id) -> {"walk": people, "bike": people}, potential trips
    destinations: dict[tuple[str, str], dict[str, float]] = field(default_factory=dict)
    names: dict[tuple[str, str], str] = field(default_factory=dict)
    kinds: dict[tuple[str, str], str] = field(default_factory=dict)  # school, downtown, ...
    schools: set[tuple[str, str]] = field(default_factory=set)  # those of them that count
    priority: list[dict[str, Any]] = field(default_factory=list)

    def people(self, mode: str, schools_only: bool = False) -> float:
        return sum(
            modes.get(mode, 0.0)
            for key, modes in self.destinations.items()
            if not schools_only or key in self.schools
        )

    @property
    def school_names(self) -> set[str]:
        return {self.names[key] for key in self.schools}

    @property
    def demand(self) -> float:
        """Potential walking and cycling trips through the corner, to every destination."""
        return self.people("walk") + self.people("bike")

    @property
    def kid_people(self) -> float:
        return self.people("walk", True) + self.people("bike", True)


def metres(a: tuple[float, float], b: tuple[float, float]) -> float:
    """Distance between two (lat, lon) points, near enough at a city's scale."""
    lat = math.radians((a[0] + b[0]) / 2)
    dy = (a[0] - b[0]) * 111_320
    dx = (a[1] - b[1]) * 111_320 * math.cos(lat)
    return math.hypot(dx, dy)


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
        manifest = run / "manifest.json"
        presets = (
            json.loads(manifest.read_text()).get("settings", {}).get("presets", {})
            if manifest.exists()
            else {}
        )
        for dest in study.get("destinations", []):
            key = (str(folder), str(dest.get("id")))
            for mode in ("walk", "bike"):
                first = (presets.get(mode) or [None])[0]
                flows = run / str(dest.get("id")) / f"{mode}-{first}" / "flows.parquet"
                if first is None or not flows.exists():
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
                    if dest.get("kind") == "school" and people >= KID_PEOPLE:
                        found[i].schools.add(key)
        for place in study.get("priority", []):
            at = place.get("at")
            if not (isinstance(at, list) and len(at) == 2):
                continue
            for i, point in enumerate(points):
                if metres(point, (float(at[0]), float(at[1]))) <= near:
                    found[i].priority.append(
                        {
                            "study": study.get("study", ""),
                            **{k: place.get(k) for k in ("mode", "tag", "where", "why", "people")},
                        }
                    )
    return found


# --- choosing the corners ---------------------------------------------------


@dataclass
class Corner:
    row: pd.Series
    crashes: list[dict[str, Any]]
    routes: RouteUse = field(default_factory=RouteUse)

    @property
    def name(self) -> str:
        return ranking.named(self.row.streets)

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
    def fatal(self) -> int:
        return sum(c.get("sv") == "1" for c in self.crashes)

    @property
    def injury(self) -> int:
        return sum(c.get("sv") in {"1", "2", "3", "4"} for c in self.crashes)

    @property
    def score(self) -> float:
        return self.excess + SEVERE_WEIGHT * self.severe

    @property
    def streets(self) -> list[str]:
        keys = self.row.get("street_keys")
        return [s.strip() for s in str(keys).split(";") if s.strip()] if pd.notna(keys) else []


def choose(
    corners: Iterable[Corner], most: int = MOST
) -> tuple[list[Corner], list[Corner], list[dict[str, str]]]:
    """The corners a report lists, best first; the places to watch (corners resting on
    ``FEW`` crashes or fewer, none severe), most walking and cycling first; and those
    left out of both with why."""
    if not 1 <= most <= MOST:
        raise ValueError(f"a report lists 1 to {MOST} corners, not {most}")
    kept: list[Corner] = []
    weak: list[Corner] = []
    left: list[dict[str, str]] = []
    for corner in corners:
        (weak if corner.bike <= FEW and corner.severe == 0 else kept).append(corner)
    kept.sort(key=lambda c: (-c.score, -c.routes.kid_people, int(c.row.place)))
    weak.sort(key=lambda c: (-c.routes.demand, -c.score, int(c.row.place)))
    for corner in kept[most:]:
        left.append({"name": corner.name, "why": f"below the first {most}"})
    for corner in weak[WATCH:]:
        left.append(
            {
                "name": corner.name,
                "why": f"rests on {count(corner.bike, 'crash', 'crashes')}, none severe,"
                f" and is not among the {WATCH} places to watch",
            }
        )
    return kept[:most], weak[:WATCH], left


def corridors(kept: Sequence[Corner], least: int = CORRIDOR) -> list[list[Corner]]:
    """The kept corners as entries: one corner each, or ``least`` or more on one street
    as one corridor, placed where its best corner was."""
    on: dict[str, list[Corner]] = {}
    for corner in kept:
        for street in corner.streets:
            on.setdefault(street, []).append(corner)
    taken: set[int] = set()
    groups: dict[int, list[Corner]] = {}
    for _street, members in sorted(on.items(), key=lambda kv: -len(kv[1])):
        free = [c for c in members if id(c) not in taken]
        if len(free) >= least:
            taken.update(id(c) for c in free)
            groups[id(free[0])] = free
    entries = []
    for corner in kept:
        if id(corner) in groups:
            entries.append(groups[id(corner)])
        elif id(corner) not in taken:
            entries.append([corner])
    return entries


def shared_street(members: Sequence[Corner]) -> str:
    common = set.intersection(*(set(c.streets) for c in members))
    return min(common).title() if common else members[0].name


# --- the facts ---------------------------------------------------------------


def candidates(city: build.City) -> tuple[list[Corner], tuple[int, int] | None]:
    """The city's stand-out corners with their crashes, and the ranking's years."""
    path = city.folder / "ranking" / "intersection_ranking.csv"
    listed = ranking.unusual(path) if path.exists() else None
    if listed is None:
        raise ValueError(f"{city.name}: its ranking names no stand-out corners")
    years = ranking.period(path, None)
    page = build.found(city, "crash-map.html")
    if page is None:
        raise ValueError(f"{city.name}: no crash map in {city.folder}")
    crashes = map_crashes(page)
    sites = map_sites(page)
    found = []
    for _, row in listed.iterrows():
        site = sites.get(int(row.intersection))
        corner = (float(row.latitude), float(row.longitude))
        if int(row.observed_bike_crashes) and (site is None or metres(site, corner) > SITE_M):
            raise ValueError(
                f"{city.name}: {ranking.named(row.streets)}: the crash map's intersection"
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
                f"{city.name}: {ranking.named(row.streets)}: the map holds {len(at)} bike"
                f" crashes there, the ranking {int(row.observed_bike_crashes)}; remake one"
            )
        found.append(Corner(row, at))
    return found, years


def _corner_figures(numbers: Numbers, key: str, members: Sequence[Corner]) -> dict[str, str]:
    crashes = [c for m in members for c in m.crashes]
    child = sum(bool(c.get("child")) for c in crashes)
    ids = {
        "bike_crashes": numbers.add(
            f"{key}.bike_crashes",
            sum(m.bike for m in members),
            unit="police-recorded bike crashes in the ranking's years",
        ),
        "injury_crashes": numbers.add(
            f"{key}.injury_crashes", sum(m.injury for m in members), unit="of them injury crashes"
        ),
        "severe_crashes": numbers.add(
            f"{key}.severe_crashes",
            sum(m.severe for m in members),
            unit="fatal or serious-injury crashes",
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
        round(typical, 2),
        about(typical),
        unit="bike crashes typical for corners like these over the same years",
    )
    excess = sum(m.excess for m in members)
    ids["extra_crashes"] = numbers.add(
        f"{key}.extra_crashes",
        round(excess, 2),
        about(excess),
        unit="bike crashes recorded beyond the typical count",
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


def _route_facts(numbers: Numbers, key: str, members: Sequence[Corner]) -> dict[str, Any]:
    schools = sorted({s for m in members for s in m.routes.school_names})
    out: dict[str, Any] = {"schools": schools, "kid_route": bool(schools)}
    for mode, word in (("walk", "walking"), ("bike", "cycling")):
        people = max((m.routes.people(mode, True) for m in members), default=0.0)
        if people >= KID_PEOPLE:
            out[f"school_{mode}_trips"] = numbers.add(
                f"{key}.school_{mode}_trips",
                round(people),
                unit=f"potential {word} trips to school through it a school day (modelled, not counted)",
            )
    places = [p for m in members for p in m.routes.priority]
    out["priority_places"] = [
        {
            **{k: p[k] for k in ("study", "mode", "tag", "where", "why")},
            "people": numbers.add(
                f"{key}.route_place.{i}.people",
                int(p["people"] or 0),
                unit="potential trips on the routes using it (modelled, not counted)",
            ),
        }
        for i, p in enumerate(places, start=1)
    ]
    return out


def heavy_use(corners: Sequence[Corner]) -> float | None:
    """The potential trips a day that mark a place to watch as heavily used: the median
    over the city's stand-out corners; None when the city has no route study's trips."""
    if not any(c.routes.destinations for c in corners):
        return None
    return float(statistics.median(c.routes.demand for c in corners))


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
    kinds = sorted({use.kinds.get(k, "other") for k in use.destinations})
    out: dict[str, Any] = {
        "id": key,
        "place": n,
        "name": corner.name,
        "lat": round(float(corner.row.latitude), 6),
        "lon": round(float(corner.row.longitude), 6),
        "intersection": int(corner.row.intersection),
        "bike_crashes": numbers.add(
            f"{key}.bike_crashes", corner.bike, unit="police-recorded bike crashes"
        ),
        "child_crashes": numbers.add(
            f"{key}.child_crashes",
            sum(bool(c.get("child")) for c in corner.crashes),
            unit="crashes with a child cyclist",
        ),
        "destination_kinds": kinds,
        "destinations": sorted({use.names[k] for k in use.destinations}),
        "heavy_use": heavy is not None and use.demand > 0 and use.demand >= heavy,
    }
    existing = _existing(osm, out["lat"], out["lon"])
    if existing is not None:
        out["existing"] = existing
    if use.destinations:
        out["trips"] = numbers.add(
            f"{key}.trips",
            round(use.demand),
            unit="potential walking and cycling trips through it a day (modelled, not counted)",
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
                    f"{key}.corners", len(at[trait]), unit="of the listed corners have one"
                ),
                "crashes": numbers.add(
                    f"{key}.crashes", crashes[trait], unit="of the listed corners' bike crashes"
                ),
                "share": numbers.add(
                    f"{key}.share",
                    round(crashes[trait] / total, 3) if total else 0.0,
                    f"{round(100 * crashes[trait] / total) if total else 0}%",
                    unit="of the listed corners' bike crashes",
                ),
                "at": sorted({k.split(":")[0] for k in at[trait]}, key=_order),
            }
        )
    numbers.add("patterns.total_crashes", total, unit="bike crashes at the listed corners")
    numbers.add(
        "patterns.left",
        max(0, len(found) - SHOWN_PATTERNS),
        unit=f"more patterns found than the {SHOWN_PATTERNS} a report lists",
    )
    return found


def _order(key: str) -> tuple[int, str]:
    tail = key.rsplit(".", 1)[-1]
    return (int(tail), key) if tail.isdigit() else (0, key)


def steps(entries: Sequence[dict[str, Any]]) -> list[dict[str, Any]]:
    """The next steps from the fixed menu (``STEPS``), each with the entries it is for."""
    for_step: dict[str, list[str]] = {name: [] for name in STEPS}
    for entry in entries:
        if entry["kind"] == "corridor":
            for_step["corridor_study"].append(entry["id"])
        elif entry["routes"]["kid_route"]:
            for_step["srts_funding"].append(entry["id"])
        else:
            for_step["safety_study"].append(entry["id"])
        if entry["_severe"]:
            for_step["severe_crash_review"].append(entry["id"])
        if entry["shared_conflict"]:
            for_step["pattern_review"].append(entry["id"])
    for_step["plan_check"] = ["city"]
    return [
        {"id": f"step.{name}", "step": name, "text": STEPS[name], "for": ids}
        for name, ids in for_step.items()
        if ids
    ]


def street_changes(path: Path | None, city: str) -> list[dict[str, Any]]:
    """The city's known street redesigns (``config/streets/changes.yaml``); none without
    the file. Months are real calendar months, each later than the one before."""
    if path is None or not path.exists():
        return []
    found = []
    for item in yaml.safe_load(path.read_text()) or []:
        if item.get("city") != city:
            continue
        if not item.get("streets") or not all(street_key(str(x)) for x in item["streets"]):
            raise ValueError(f"{path}: {item.get('streets')}: name at least one street")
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
        found.append(item)
    return found


def _month(text: str) -> str:
    """A crash's month as the map writes it ("Apr 2025") as YYYY-MM."""
    return datetime.strptime(text, "%b %Y").strftime("%Y-%m")


def _month_before(month: str) -> str:
    """The calendar month before a YYYY-MM month."""
    year, n = int(month[:4]), int(month[5:])
    return f"{year - 1}-12" if n == 1 else f"{year}-{n - 1:02d}"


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
        for i, item in enumerate(changes, start=1):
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
                        for c in item["changes"]
                    ],
                    "crash_months": crashes,
                    "periods": periods,
                    "caution": (
                        "Too few crashes to tell whether the redesign changed the crash rate;"
                        " say only whether crashes were recorded after it. A planned cutoff is"
                        " when the work was meant to be done, not a confirmed finish."
                    ),
                }
            )
    return found


def facts(
    city: build.City, most: int = MOST, changes: Sequence[dict[str, Any]] = ()
) -> dict[str, Any]:
    """The facts for the city's report, as ``facts.json`` holds them."""
    found, years = candidates(city)
    studies = build.route_studies(city)
    uses = route_use(studies, [(float(c.row.latitude), float(c.row.longitude)) for c in found])
    for corner, use in zip(found, uses, strict=True):
        corner.routes = use
    kept, weak, left = choose(found, most)
    osm = facilities.load(city.folder)
    numbers = Numbers()
    numbers.add("city.standout_corners", len(found), unit="stand-out corners in the city")
    numbers.add("city.listed", len(kept), unit="corners in the report")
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
                    "on_city_line": str(m.row.get("on_city_line", "")).lower() == "true",
                }
                for m in members
            ],
            "figures": _corner_figures(numbers, key, members),
            "routes": _route_facts(numbers, key, members),
            "shared_conflict": None,
            "_severe": sum(m.severe for m in members) > 0,
        }
        for spot in entry["corners"]:
            existing = _existing(osm, spot["lat"], spot["lon"])
            if existing is not None:
                spot["existing"] = existing
        changed = redesigns(numbers, key, members, changes, covered)
        if changed:
            entry["recent_redesigns"] = changed
        if shared >= CORRIDOR and shared * 2 >= len(crashes):
            entry["shared_conflict"] = {
                "conflict": conflict,
                "crashes": numbers.add(
                    f"{key}.shared_conflict_crashes", shared, unit="of its bike crashes share it"
                ),
            }
        entries.append(entry)
    heavy = heavy_use(found)
    if heavy is not None:
        numbers.add(
            "city.heavy_use_trips",
            round(heavy),
            unit="potential walking and cycling trips a day that mark heavy use: the median"
            " at the city's stand-out corners (modelled, not counted)",
        )
    watch = [_watch(numbers, n, corner, heavy, osm) for n, corner in enumerate(weak, start=1)]
    found_patterns = patterns(numbers, grouped)
    next_steps = steps(entries)
    for entry in entries:
        del entry["_severe"]
    credits = [ranking.CREDIT.strip("*")]
    for study in studies:
        credits += [c for c in study.get("credits", []) if c not in credits]
    return {
        "format": FORMAT,
        "city": {"id": city.id, "name": city.name},
        "records_through": build.records_to(city),
        "years": ranking._period(years),
        "rule": (
            f"Stand-out corners in {city.name} only, never compared with other cities, in"
            " order of their extra bike crashes (recorded minus typical for a corner like"
            f" them) plus {SEVERE_WEIGHT:g} for each fatal or serious-injury crash. Corners"
            f" with {FEW} bike crashes or fewer are not listed unless one was fatal or serious"
            " (see the places to watch)."
            " Use by school routes only breaks ties."
        ),
        "entries": entries,
        "watch": watch,
        "watch_rule": (
            f"Corners that also stood out but rest on {FEW} bike crashes or fewer, none"
            f" fatal or serious: weak evidence on its own. Up to {WATCH}, those with the most"
            " potential walking and cycling trips through them first (modelled routes to"
            " schools and other destinations). Heavily used: at least as many potential"
            " trips as half of the city's stand-out corners."
        ),
        "left_out": left,
        "osm_facilities": (
            {"as_of": osm["as_of"], "within_m": facilities.NEAR_M, "source": osm["source"]}
            if osm is not None
            else None
        ),
        "patterns": found_patterns,
        "next_steps": next_steps,
        "numbers": numbers.held,
        "credits": credits,
    }


def write(city: build.City, out: Path, most: int = MOST, changes: Path | None = None) -> Path:
    found = facts(city, most, street_changes(changes, city.id))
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
