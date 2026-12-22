"""Written passages for a city report, drafted by Claude from the city's facts.

``python -m bike_safety_ca.actions.narrative CITY`` (``make narrative CITY=...``)
reads ``output/reports/<city>/facts.json`` (and ``plan_check.json`` beside it),
asks the model for a summary, a sentence for each corner and place to watch, and
short routes, patterns and next-steps paragraphs, and writes ``narrative.json``
beside the facts. The rules the model is given are in ``narrative_prompt.md``.

Nothing written is trusted: :func:`check` takes every sentence apart and keeps it
only when each number, street and corner name in it matches a fact the sentence
cites, and no rule is broken. A part that fails is left out and the report keeps
its own template wording there; the reasons are kept in ``narrative.json``.

The model is asked again only when the facts, the rules or the model change (the
input's hash is kept), and never by ``make check`` or the site build, which only
read a ``narrative.json`` whose hash matches the facts they built.
"""

from __future__ import annotations

import argparse
import copy
import hashlib
import json
import os
import re
import tempfile
from collections.abc import Iterable, Mapping, Sequence
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import yaml
from pydantic import BaseModel, Field, ValidationError

from bike_safety_ca.actions import narrative_slots as slots
from bike_safety_ca.actions.facts import HEAVY_SCHOOL_TRIPS, about

MODEL = "claude-opus-5-5"
PROMPT_VERSION = 8
PROMPT = Path(__file__).with_name("narrative_prompt.md")
REVISE = Path(__file__).with_name("narrative_revise.md")
REVIEWER = Path(__file__).with_name("narrative_reviewer.md")
MOST_REVISIONS = 2
FALLBACK_BETA = "server-side-fallback-2026-07-01"
MAX_TOKENS = 32000  # adaptive thinking at high effort used all of 16000 once
PRICE_PER_MTOK = {"input": 4.0, "output": 20.0}  # US dollars, the model's list price
PLAN_SOURCES = "config/plans/plan_sources.yaml"
REPORTS = "output/reports"
NAME = "narrative.json"
KEY = "ANTHROPIC_API_KEY"
MOST_WORDS = 45
MOST_SUMMARY = 3
MOST_PARAGRAPH = 4

# --- what the model returns -------------------------------------------------------


class Sentence(BaseModel):
    text: str
    facts: list[str] = Field(description="ids of the facts the sentence uses")


class Line(BaseModel):
    id: str = Field(description="the corner's or place's id, such as corner.2 or watch.1")
    text: str
    facts: list[str]


class Draft(BaseModel):
    summary: list[Sentence] = []
    corners: list[Line] = []
    watch: list[Line] = []
    routes: list[Sentence] = []
    patterns: list[Sentence] = []
    next_steps: list[Sentence] = []


class Flag(BaseModel):
    field: str = Field(description="summary, corners, watch, routes, patterns or next_steps")
    part: str = Field(default="", description="the corner's or place's id, for corners and watch")
    guideline: str = Field(
        description="tone, alarm, causation, evidence, children_first, repetition or other"
    )
    reason: str


class Review(BaseModel):
    flags: list[Flag] = []


# --- the writer's input -------------------------------------------------------------


def plan_sources(path: Path, city: str) -> dict[str, Any] | None:
    """The city's plan source from ``plan_sources.yaml``, if listed."""
    if not path.exists():
        return None
    for item in yaml.safe_load(path.read_text()) or []:
        if item.get("city") == city:
            return dict(item)
    return None


def plan_page(source: Mapping[str, Any], plan_id: str) -> int | None:
    """The page of a plan project, or of the project it is part of (``PP12-B``: ``PP12``)."""
    pages = source.get("pages") or {}
    page = pages.get(plan_id, pages.get(plan_id.split("-")[0]))
    return int(page) if page else None


def plan_refs(
    check: Mapping[str, Any] | None,
    source: Mapping[str, Any] | None,
    facts: Mapping[str, Any] | None = None,
) -> dict:
    """``{entry id: {name, url, page}}`` for corners in the city's plan whose plan has
    an address and whose project a page. Near the plan is not in it. With ``facts``, a
    plan check made for another city, or whose corner at an id is not the corner the
    facts list there (the ranking changed since), gives nothing."""
    if not check or not source or not str(source.get("url") or "").strip():
        return {}
    names = {}
    if facts is not None:
        city = check.get("city")
        if (city.get("id") if isinstance(city, dict) else city) != facts["city"].get("id"):
            return {}
        names = {e["id"]: e["name"] for e in facts.get("entries", [])}
    # A page and a project id belong to one document. A check that names the plan its
    # items were read from gives pages only while that plan is the one at the sources'
    # address: a replaced plan's ids and pages say nothing of the new one. A check made
    # before checks named their plan gives the sources' table of pages, as it did.
    document = check.get("plan")
    if isinstance(document, dict) and document:
        if str(document.get("url") or "").strip() != str(source["url"]).strip():
            return {}
    refs = {}
    for corner in check.get("corners", []):
        nearest = corner.get("nearest") or {}
        given = nearest.get("page")
        page = (
            given if isinstance(given, int) else plan_page(source, str(nearest.get("plan_id", "")))
        )
        same = facts is None or names.get(corner.get("entry")) == corner.get("name")
        if corner.get("tag") == "in plan" and page and same:
            refs[corner["entry"]] = {"name": source["name"], "url": source["url"], "page": page}
    return refs


def school_trips(entry: Mapping[str, Any], numbers: Mapping[str, Any]) -> float:
    key = entry["id"]
    # The modes model the same students, so the larger, never the two added.
    return max(
        float(numbers.get(f"{key}.{n}", {}).get("value", 0))
        for n in ("school_walk_trips", "school_bike_trips")
    )


def children_first(facts: Mapping[str, Any]) -> list[str]:
    """Listed corners heavily used by children: at least ``HEAVY_SCHOOL_TRIPS``
    students on modeled routes to school in one mode (the facts' ``heavy_children``)."""
    numbers = facts.get("numbers", {})
    return [
        e["id"]
        for e in facts.get("entries", [])
        if e.get("routes", {}).get("heavy_children", school_trips(e, numbers) >= HEAVY_SCHOOL_TRIPS)
    ]


def _strip(value: Any) -> Any:
    """The facts without map positions, which the writer has no use for."""
    if isinstance(value, dict):
        return {k: _strip(v) for k, v in value.items() if k not in ("lat", "lon", "intersection")}
    if isinstance(value, list):
        return [_strip(v) for v in value]
    return value


# A change note's what and when, and the watching rule's flag and serious-crash years.
CHANGE_KEEP = ("name", "state", "month", "changes", "still_seeing", "serious_years")


def _no_before_after(held: dict[str, Any]) -> dict[str, Any]:
    """The facts without crash counts before and since a street change, which readers
    are not given (Geoff, 2026-12-18): a change note keeps what was changed and when, a
    redesign its changes, and the counts its periods name leave the numbers too."""
    held.pop("past_changes", None)
    gone: set[str] = set()

    def plain(note: Any) -> Any:
        if not isinstance(note, dict):
            return note
        kept = {k: v for k, v in note.items() if k in CHANGE_KEEP}
        # The flag and the serious-crash years are said of a corner still being watched
        # only, as the pages say them (WR-03), also in facts written before this rule.
        if kept.get("state") != "watching":
            kept.pop("still_seeing", None)
            kept.pop("serious_years", None)
        return kept

    def redesigns(owner: dict[str, Any]) -> None:
        for r in owner.get("recent_redesigns") or []:
            if isinstance(r, dict):
                for period in r.pop("periods", None) or []:
                    if isinstance(period, dict) and isinstance(period.get("crashes"), str):
                        gone.add(period["crashes"])
                r.pop("since", None)
                # The crash months and the caution's "say whether crashes were recorded
                # after it" would let the writer give a count after the change (NBA-01).
                r.pop("crash_months", None)
                r.pop("caution", None)

    for entry in held.get("entries") or []:
        if not isinstance(entry, dict):
            continue
        redesigns(entry)
        for spot in entry.get("corners") or []:
            if isinstance(spot, dict) and "change_note" in spot:
                spot["change_note"] = plain(spot["change_note"])
    for place in held.get("watch") or []:
        if isinstance(place, dict) and "change_note" in place:
            place["change_note"] = plain(place["change_note"])
    if isinstance(held.get("changed_watching"), list):
        held["changed_watching"] = [plain(r) for r in held["changed_watching"]]
    if gone and isinstance(held.get("numbers"), dict):
        held["numbers"] = {k: v for k, v in held["numbers"].items() if k not in gone}
    return held


def writer_input(facts: Mapping[str, Any], plans: Mapping[str, Any]) -> dict[str, Any]:
    """What the model is given: the facts, each listed corner's plan reference, and the
    corners whose children's routes lead the summary."""
    held = _no_before_after(_strip({k: v for k, v in facts.items() if k != "credits"}))
    numbers = dict(held.get("numbers", {}))
    numbers["city.records_through"] = {"text": facts.get("records_through", "")}
    numbers["city.years"] = {"text": facts.get("years", "")}
    for entry in held.get("entries", []):
        ref = plans.get(entry["id"])
        if ref:
            entry["plan"] = f"{entry['id']}.plan"
            numbers[f"{entry['id']}.plan"] = {
                "text": ref["name"],
                "page": ref["page"],
                "url": ref.get("url", ""),
            }
    held["numbers"] = numbers
    held["children_first"] = children_first(facts)
    # What makes a corner's children's routes heavy, as facts the writer can cite.
    numbers["city.heavy_school_trips"] = {
        "value": HEAVY_SCHOOL_TRIPS,
        "text": str(HEAVY_SCHOOL_TRIPS),
        "unit": "students on estimated routes to school a school day, by one way of travelling,"
        " that mark an estimated busy school route (modeled, not counted)",
    }
    # Counts the summary leads with: the typical count over the listed corners, how
    # many have heavy children's routes, and how many places to watch.
    typical = [
        numbers.get(str(e.get("figures", {}).get("typical_crashes")), {}).get("value")
        for e in held.get("entries", [])
    ]
    if typical and all(isinstance(t, int | float) for t in typical):
        # Summed as stored and worded once, by the rule each place's own figure is
        # worded by: a total rounded first read "about 10" beside a single place's
        # "about 11" (RPW-04).
        total = float(sum(typical))
        numbers["city.listed_typical_crashes"] = {"value": total, "text": about(total)}
    if held["children_first"]:
        n = len(held["children_first"])
        numbers["city.children_first_corners"] = {"value": n, "text": str(n)}
    if held.get("watch"):
        numbers["city.watch_places"] = {
            "value": len(held["watch"]),
            "text": str(len(held["watch"])),
        }
    for entry in held.get("entries", []):
        if entry["id"] in held["children_first"]:
            entry["heavy_school_route"] = f"{entry['id']}.heavy_school_route"
            numbers[entry["heavy_school_route"]] = {
                "text": "on an estimated busy school route (modeled, not counted)",
            }
    return held


def input_hash(given: Mapping[str, Any]) -> str:
    text = json.dumps(given, sort_keys=True, ensure_ascii=False)
    prompts = "\n".join(p.read_text() for p in (PROMPT, REVISE, REVIEWER))
    blob = f"{MODEL}\n{PROMPT_VERSION}\n{prompts}\n{text}"
    return hashlib.sha256(blob.encode()).hexdigest()


# --- the check ----------------------------------------------------------------------

FORBIDDEN = [
    (r"\bdeadl(y|iest)\b", "alarm word"),
    (r"\bmost dangerous\b", "alarm word"),
    (r"\bdeath ?traps?\b", "alarm word"),
    (r"\bfault\b|\bcaused by\b|\bblame", "fault or blame"),
    (r"\bfatal or serious\b", 'say "serious or fatal"'),
    (r"\b[A-Z]{1,3}\d{1,3}(-[A-Z0-9]+)?\b", "internal code"),
    (r"\bGeoff\b", "a person's name"),
    (r"\b(careless|reckless|distracted|drunk|speeding)\b", "describes the people involved"),
    (
        r"\b(worked|succeeded|failed|effective|ineffective|reduc\w*|improv\w*|prevent\w*"
        r"|helped|safer|because|due to|thanks to|as a result|led to|lead to|result\w*|cut|lower\w*"
        r"|dropp?\w*|fell|declin\w*|rose|increas\w*|halved|doubled|stopp\w*|made(?! up)|makes?|hazard\w*|danger\w*"
        r"|risky|riskier|success\w*|better|worse|fix\w*|solv\w*|resolv\w*|eliminat\w*)\b",
        "says what a change or a street did",
    ),
]
PRESCRIPTIONS = (
    r"\b(install\w*|build\w*|add\w*|protected|separated|buffer\w*|bike lanes?|lanes?|signals?"
    r"|signalized|roundabouts?|bulb-?outs?|curb extensions?|road diets?|beacons?|crosswalks?"
    r"|crossings?|speed (hump|bump|table)s?|bollards?|islands?|refuges?|medians?|narrow\w*"
    r"|daylight\w*|raised|lighting|sidewalks?|paths?|paint\w*|markings?|stop signs?"
    r"|diverters?|chicanes?|traffic calming|cycle ?tracks?|redesign\w*)\b"
)
PERCENT = re.compile(r"(?<![\w.])(\d+(?:\.\d+)?)\s*(?:%|per ?cent\b)", re.I)
# Words that end the name before "plan" ("in the city's adopted …").
PLAN_STOPS = set(
    "the a an city's city adopted its their this that current same in of is are was were"
    " to and or by from on under for with not".split()
)
PLAN_WORDS = r"\bplan\b|\bCSMP\b|\bATP\b"
# Counts are written in digits (rule 6); a spelled-out count cannot be checked.
WORD_COUNTS = re.compile(
    r"\b(zero|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|dozens?|hundreds?"
    r"|thousands?|(?:thir|four|fif|six|seven|eigh|nine)teen|twenty|thirty|forty|fifty"
    r"|sixty|seventy|eighty|ninety|several|many)\b|\bone\s+(?:\w+\s+){0,2}?(crash(?:es)?|corners?|places?|trips?"
    r"|child(?:ren)?|cyclists?|people|persons?|riders?)\b"
    # A bare "one" standing for a count ("only one was injured"), but not "no one",
    # "one-way" or "one another"; and a share in words ("half of them").
    r"|(?<!\bno )\bone\b(?!-way\b|\s+another\b)|\b(?:half|halves|majority)\b",
    re.I,
)
# Words after a number that say what it counts, and the fact a matching value must be.
MEASURES = [
    (r"severe|serious", ("severe_crashes",)),
    (r"fatal", ("fatal_crashes",)),
    (r"child(?!ren'?s? routes?)", ("child_crashes",)),
    (r"injur", ("injury_crashes",)),
    (r"walk", ("walk_trips", "school_walk_trips")),
    (r"cycling trip|bike trip|riding", ("bike_trips", "school_bike_trips")),
    (r"combined trips|routes to one destination", (".trips",)),
]
# Words after a number that say what it counts.
COUNTED = (
    r"crash|trip|corner|place|people|person|cyclist|rider|child|injur|severe|serious|fatal"
    r"|walk|cycl|combined|year|time|street|school|student|involv|share"
)
SEVERE = re.compile(r"serious(?:-injury)? or fatal|fatal or serious(?:-injury)?", re.I)
# Read before the checks: a combined count, "none" as 0, clock times dropped.
COMBINED = re.compile(
    r"walking and (?:cycling|biking|bike)(?= trips)|walking and cycling(?= route)", re.I
)
CLOCK = re.compile(
    r"\b\d{1,2}(?::\d\d)?\s*(?:(?:am|pm)\s*)?(?:to|-|–)\s*\d{1,2}(?::\d\d)?\s*(?:am|pm)\b"
    r"|\b\d{1,2}(?::\d\d)?\s*(?:am|pm)\b",
    re.I,
)
STREET_TYPES = (
    "Road|Street|Avenue|Drive|Boulevard|Way|Lane|Expressway|Court|Place|Real|Parkway"
    "|Highway|Terrace|Circle|Plaza|Square|Alley|Loop|Trail|Path|Row|Crescent|Walk|Commons"
    "|Rd|St|Ave|Blvd|Dr|Ct|Ln|Pl|Pkwy|Hwy|Ter|Cir"
)
STREET = re.compile(
    rf"((?:(?!(?:and|or|{STREET_TYPES})\b)[\w'.-]+\s+){{1,4}})({STREET_TYPES})\b", re.I
)
# Lower-case words before a street type that make it an ordinary noun ("a hard street").
COMMON = set(
    "a an the this that these those its each every any some same hard difficult busy side"
    " cross city school local quiet nearby other one two of on at to from along priority"
    " first second third cycling walking".split()
)
# Words a next step may use besides its cited step's own words and place names.
STEP_WORDS = set(
    "and or for with its their city city's staff also both these corners corner them"
    " here there bike crash crashes involved where repeated pattern next application"
    " intersection intersections place places".split()
)
# A sentence that puts a place on the edge of the city. "boundary" is not a general
# word: it is lent by a cited place the facts mark on the city line (``Index.names``),
# and every place the sentence cites must be one (``_boundary_ok``, RPW-02).
BOUNDARY = r"\bboundar(?:y|ies)\b|\bcity\s+(?:line|limits?)\b"
# Words any other sentence may use besides the cited facts' own words and names. A
# sentence is built from these and the facts, so a claim the facts cannot support (what
# a change did, how safe a street is) has no words to be written in.
GENERAL = set(
    "and or for with its their also both them here there where which who when while than"
    " was were are had has have been not none all each more most fewer less only about"
    " almost nearly total together another per after before since until through between"
    " among across against into over day days year years month months time times"
    " january february march april may june july august september october november december"
    " bike crash crashes corner corners intersection intersections street streets road roads"
    " crossing crossings route difficult usually model estimate estimates"
    " routes trip trips study study's studies child children children's cyclist cyclists"
    " injury injuries injured serious fatal severe police recorded documented records"
    " reports listed list places place watch weak weaker evidence own rest line lie lies lying"
    " few sure chance alone unlikely hard explain"
    " heavy heavily high busiest typical typically similar expected estimated potential"
    # "modelled" too: sentences written before the site took US spelling (#315) still pass.
    " modeled modelled counted involved involving involve include including included happened"
    " occurred spread separately extra plan planned adopted active transportation capital"
    " improvement program redesign redesigned view schools schools'"
    " look review team check ask how covered pass passes passing pattern patterns repeated"
    " traffic reported they would city's"
    " use uses used using combined stood stand stands out too".split()
)
NUMBER = re.compile(r"(?<![\w.])\d(?:[\d,]*\d)?(?:\.\d+)?")


class Index:
    """The facts a sentence may cite, by id."""

    def __init__(self, given: Mapping[str, Any]) -> None:
        self.numbers: dict[str, Any] = dict(given.get("numbers", {}))
        self.items: dict[str, Mapping[str, Any]] = {}
        for group in ("entries", "watch", "patterns", "next_steps"):
            for item in given.get(group, []):
                self.items[item["id"]] = item
        self.city = str(given.get("city", {}).get("name", ""))
        # Each route place or barrier by its fact id ("routes.place.2"): a street named
        # with a route count must be that place's own street, not another's.
        found = given.get("route_findings") or {}
        self.routes: dict[str, str] = {
            f"routes.{kind}.{i}": "\n".join(_strings(item))
            for kind, group in (("place", "places"), ("barrier", "barriers"))
            for i, item in enumerate(found.get(group, []) if isinstance(found, Mapping) else [], 1)
        }
        # Each route place or barrier's own name ("Cuesta Drive and Fordham Way").
        self.route_names: dict[str, str] = {
            f"routes.{kind}.{i}": re.sub(
                r"\s*\(.*?\)", "", str(item.get("where") or item.get("label") or "")
            ).strip()
            for kind, group in (("place", "places"), ("barrier", "barriers"))
            for i, item in enumerate(found.get(group, []) if isinstance(found, Mapping) else [], 1)
            if isinstance(item, Mapping)
        }
        # Every place and street name, for telling a name from the start of a longer one.
        self.all_names: list[str] = []
        for name in self.route_names.values():
            self.all_names += [name, *_route_streets(name)]
        for item in self.items.values():
            for c in [item, *_listed(item.get("corners"))]:
                name = str(c.get("name", "")) if isinstance(c, Mapping) else str(c)
                self.all_names += [name, *(n.strip() for n in name.split("/"))]
                if isinstance(c, Mapping):
                    self.all_names += [str(r) for r in c.get("roads", [])]
        self.children = list(given.get("children_first", []))

    def known(self, key: str) -> bool:
        return key in self.numbers or key in self.items or key in self.route_names

    def owner(self, key: str) -> Mapping[str, Any] | None:
        """The corner, place or pattern a fact id belongs to (``corner.2.x``: ``corner.2``)."""
        parts = key.split(".")
        for n in range(len(parts), 0, -1):
            found = self.items.get(".".join(parts[:n]))
            if found:
                return found
        return None

    def names(self, keys: Iterable[str]) -> str:
        """Every name the cited facts cover, lower-cased, one per line."""
        out = [self.city]
        for key in keys:
            item = self.owner(key)
            if item:
                out.append(str(item.get("name", "")))
                out.append(str(item.get("label", "")))
                routes = item.get("routes")
                if isinstance(routes, Mapping):
                    out.extend(str(x) for x in routes.get("schools", []) or [])
                for corner in _listed(item.get("corners")):
                    if not isinstance(corner, Mapping):
                        out.append(str(corner))
                        continue
                    out.append(str(corner.get("name", "")))
                    out.extend(str(r) for r in corner.get("roads", []))
                for d in item.get("destinations", []):
                    out.append(str(d.get("name", d)) if isinstance(d, dict) else str(d))
                conflict = item.get("shared_conflict")
                if isinstance(conflict, Mapping):
                    out.append(str(conflict.get("conflict", "")))
                # A place on the city line lends the words for it, and its neighbours.
                across = _across_line(item)
                if across is not None:
                    out.append("on the city boundary")
                    out.extend(f"on the boundary with {name}" for name in across)
            if key.startswith("routes."):
                out.append(self.routes.get(".".join(key.split(".")[:3]), ""))
            n = self.numbers.get(key, {})
            out.append(str(n.get("text", "")))
            out.append(str(n.get("unit", "")))
        return "\n".join(out).lower()

    def values(self, keys: Iterable[str]) -> set[float]:
        """Every number the cited facts hold: values, numbers in their texts and names."""
        found: set[float] = set()
        for key in keys:
            n = self.numbers.get(key)
            if n:
                if isinstance(n.get("value"), int | float):
                    found.add(round(float(n["value"]), 2))
                if isinstance(n.get("page"), int):
                    found.add(float(n["page"]))
            found |= _numbers(self.names([key]))
            item = self.items.get(key)
            if item and isinstance(item.get("place"), int):
                found.add(float(item["place"]))
            owner = self.owner(key)
            for redesign in (owner or {}).get("recent_redesigns", []) or []:
                found |= {float(y) for y in re.findall(r"\b(?:19|20)\d\d\b", json.dumps(redesign))}
        return found

    def kind(self, key: str, kinds: tuple[str, ...], words: str) -> bool:
        """The cited fact counts what ``words`` names: by its id, or a pattern's label."""
        if key.endswith(kinds):
            return True
        if key.startswith("pattern.") and key.endswith(".crashes"):
            label = str(self.items.get(key.removesuffix(".crashes"), {}).get("label", ""))
            return bool(re.search(words, label.lower()))
        return False


def _across_line(item: Mapping[str, Any]) -> list[str] | None:
    """The cities across the city line from a listed place or place to watch: each one
    its intersections on the line are shared with, none named where the facts name none,
    and None when no intersection of the place is on the line (``facts._city_line``)."""
    corners = [c for c in _listed(item.get("corners")) if isinstance(c, Mapping)] or [item]
    on_line = [c for c in corners if c.get("on_city_line") is True]
    if not on_line:
        return None
    return list(dict.fromkeys(str(n) for c in on_line for n in _listed(c.get("shared_with"))))


def _boundary_ok(sentence: str, cited: Sequence[str], index: Index) -> list[str]:
    """Why a sentence may not say a place is on the city boundary: it must cite a listed
    place or place to watch, and the facts must mark every such place it cites on the
    city line. A sentence that cites one place on the line and one off it could be
    about either, so it is refused too."""
    if not re.search(BOUNDARY, sentence, flags=re.I):
        return []
    places = {
        str(owner["id"]): owner
        for k in cited
        if (owner := index.owner(k))
        and str(owner.get("id", "")).startswith(("corner.", "corridor.", "watch."))
    }
    off = [str(p.get("name", i)) for i, p in places.items() if _across_line(p) is None]
    if not places:
        return ["says a place is on the city boundary without citing the place"]
    return [f"puts {name} on the city boundary: the facts do not" for name in off]


def _route_streets(name: str) -> list[str]:
    """The streets in a route place's name ("Maple Road: Cedar Avenue to Larch Street",
    "Pepper Drive, Elm Road and Oak Street")."""
    parts = re.split(r":|,| and | from | to |/", name)
    return [p.strip() for p in parts if p.strip()]


def _listed(value: Any) -> list[Any]:
    """A list as it stands; anything else (a pattern's ``corners`` is a fact id) none."""
    return list(value) if isinstance(value, list) else []


def _strings(value: Any) -> list[str]:
    if isinstance(value, str):
        return [value]
    if isinstance(value, Mapping):
        return [s for v in value.values() for s in _strings(v)]
    if isinstance(value, list):
        return [s for v in value for s in _strings(v)]
    return []


def _numbers(text: str) -> set[float]:
    return {float(m.replace(",", "")) for m in NUMBER.findall(text)}


def _streets_ok(text: str, names: str) -> list[str]:
    """Street names in the text that no cited fact covers."""
    bad = []
    for m in STREET.finditer(text):
        words = m.group(1).split()
        tail = m.group(2).lower()
        if m.group(2).islower() and (
            words[-1].lower() in COMMON or words[-1].replace(",", "").isdigit()
        ):
            continue  # an ordinary noun: "a hard street", "1 place to watch"
        if not any(f"{' '.join(words[i:]).lower()} {tail}" in names for i in range(len(words))):
            bad.append(m.group(0).strip())
    return bad


def mentions(text: str, item: Mapping[str, Any], others: Sequence[str] = ()) -> bool:
    """The text names the corner or place, or one of its streets. ``others``: every
    place name, so that the start of a longer one is not taken for this one."""
    whole = [str(item.get("name", ""))] + [
        str(c.get("name", "")) if isinstance(c, Mapping) else str(c)
        for c in item.get("corners", [])
    ]
    # The whole name, not the start of a longer one ("Ash Lane Extension").
    if any(n and _whole_name(n, text, others) for n in whole):
        return True
    # Or every street of the place: a shared street alone names another corner too.
    parts = [[n.strip() for n in str(item.get("name", "")).split("/") if n.strip()]]
    parts += [
        [str(r) for r in c.get("roads", [])]
        for c in item.get("corners", [])
        if isinstance(c, Mapping)
    ]
    return any(len(ps) > 1 and all(_whole_name(r, text, others) for r in ps) for ps in parts)


def _whole_name(name: str, text: str, others: Sequence[str] = ()) -> bool:
    """The name in the text, not the start of a longer one ("Ash Lane Extension"),
    in any letter case: not followed by a capitalised word, nor by the rest of a
    longer place name in ``others``."""
    # The name, or its last street ("Ash Lane" of "Pine Avenue / Ash Lane"), followed
    # by the rest of a longer known name ("Ash Lane Extension").
    ends = {name, name.split("/")[-1].strip()}
    longer = [
        o[len(t) :]
        for t in ends
        if t
        for o in others
        if len(o) > len(t) and o.lower().startswith(t.lower())
    ]
    # Or preceded by the start of one ("North Ash Lane", "Pine Avenue at North Ash Lane").
    starts = {name, name.split("/")[0].strip()}
    leading = [
        o[: len(o) - len(t)]
        for t in starts
        if t
        for o in others
        if len(o) > len(t) and o.lower().endswith(t.lower())
    ]
    for m in re.finditer(rf"(?i:{re.escape(name)})(?![\w-]|\s+[A-Z])", text):
        before, after = text[: m.start()].lower(), text[m.end() :].lower()
        if not any(after.startswith(rest.lower()) for rest in longer if rest.strip()) and not any(
            before.endswith(lead.lower()) for lead in leading if lead.strip()
        ):
            return True
    return False


def _measured(sentence: str, cited: Sequence[str], index: Index) -> list[str]:
    """Numbers followed by words naming what they count must match a cited fact of
    that kind ("1 serious or fatal crash" needs a cited count of severe crashes of 1)."""
    problems = []
    sentence = SEVERE.sub("severe", sentence)
    said = {round(n, 2) for n in _numbers(sentence)}
    for words, kinds in MEASURES:
        if (
            re.search(words, sentence.lower())
            and said
            and not any(
                index.kind(k, kinds, words)
                and isinstance(index.numbers[k].get("value"), int | float)
                and round(float(index.numbers[k]["value"]), 2) in said
                for k in cited
                if k in index.numbers
            )
        ):
            problems.append(f"names {kinds[0]} but gives none of the cited counts of it")
    for m in NUMBER.finditer(sentence):
        n = round(float(m.group(0).replace(",", "")), 2)
        after = " ".join(re.split(r"[,;:]", sentence[m.end() :])[0].split()[:3]).lower()
        # A number that says nothing after it of what it counts is bound by the words
        # before it, back to the last number or comma ("the number of crashes that
        # caused a serious injury there was 5").
        if not re.search(COUNTED, after):
            before = re.split(r"[,;:]|\d|\band\b", sentence[: m.start()])[-1]
            after += " | " + " ".join(before.split()).lower()
        for words, kinds in MEASURES:
            if re.search(words, after) and not any(
                index.kind(k, kinds, words)
                and isinstance(index.numbers[k].get("value"), int | float)
                and round(float(index.numbers[k]["value"]), 2) == n
                for k in cited
                if k in index.numbers
            ):
                problems.append(f"number {n:g} is not a cited count of {kinds[0]}")
    return problems


def _percent_ok(p: float, cited: Sequence[str], index: Index) -> bool:
    """A percentage matches a cited share whose own crash count is at least 5."""
    for k in cited:
        share = index.numbers.get(k, {})
        if not k.endswith(".share"):
            continue
        base = index.numbers.get(k.removesuffix(".share") + ".crashes", {}).get("value", 0)
        value = share.get("value")
        matches = p in _numbers(str(share.get("text", ""))) or (
            isinstance(value, int | float) and abs(value * 100 - p) < 0.5
        )
        if matches and float(base) >= 5:
            return True
    return False


def _clock_words(text: str) -> str:
    """A time written one way: "3–7 PM" and "3 to 7 pm" both "3 to 7 pm"."""
    text = re.sub(r"\s*(?:-|–|—)\s*", " to ", text.lower())
    text = re.sub(r"(\d)\s*(am|pm)\b", r"\1 \2", text)
    # "3 pm to 7 pm" is "3 to 7 pm".
    text = re.sub(r"(\d+(?::\d\d)?) (am|pm) to (\d+(?::\d\d)?) \2\b", r"\1 to \3 \2", text)
    return " ".join(text.split())


def _direction_ok(word: str, before: str, rest: str, cited: Sequence[str], index: Index) -> bool:
    """A comparison goes the way its numbers do. The count compared is the last number
    before the word, compared with the number after "than", or else with each cited
    typical count: "6 bike crashes, fewer than the expected 3" does not hold. A number
    right before the word is a difference ("6 bike crashes, 2 more than the expected
    4"): the count before it, less the other side, must be that difference. With no
    count before the word ("fewer than 3 bike crashes") it is a bound, not a count."""
    counts = [float(m.group(0).replace(",", "")) for m in NUMBER.finditer(before)]
    if not counts:
        return False
    after = re.search(
        r"\bthan\s+(?:the\s+|about\s+)*(?:(?:typical|expected|similar)\s+)?(\d[\d,]*(?:\.\d+)?)",
        rest,
        flags=re.I,
    )
    if after:
        against = [float(after.group(1).replace(",", ""))]
    else:
        against = [
            float(v)
            for k in cited
            if re.search(r"typical|expected", k)
            and isinstance((v := index.numbers.get(k, {}).get("value")), int | float)
        ]
    if not against:
        return False
    lower = word.lower() in ("fewer", "less")
    if re.search(r"\d\s*$", before):  # "2 more than": a difference
        if len(counts) < 2:
            return False
        count, gap = counts[-2], counts[-1]
        return all(abs((a - count if lower else count - a) - gap) < 0.01 for a in against)
    return all(counts[-1] < a if lower else counts[-1] > a for a in against)


def _times_ok(sentence: str, cited: Sequence[str], index: Index) -> list[str]:
    """A count next to a time of day is a cited count of the pattern at that time:
    "3 from 9 am to 12 pm" needs 3 to be that pattern's own count. Each count goes
    with the nearest time in its clause (split at ";", ",", "and", "while", "whereas",
    "but"); a clause that is only a time ("From 3 to 7 pm,") goes with the next."""
    own: dict[str, set[tuple[float, str]]] = {}
    for k in cited:
        pattern = index.owner(k) or {}
        value = index.numbers.get(k, {}).get("value")
        if str(pattern.get("id", "")).startswith("pattern.") and isinstance(value, int | float):
            for m in CLOCK.finditer(str(pattern.get("label", ""))):
                own.setdefault(_clock_words(m.group(0)), set()).add(
                    (round(float(value), 2), "." + k.rsplit(".", 1)[-1])
                )
    # The base of a share ("17 of the 39 crashes") is the whole, not the time's count.
    # Only a cited crash count (the whole) can be that base.
    totals = {
        round(float(v), 2)
        for k in cited
        if k.endswith("crashes")
        and isinstance((v := index.numbers.get(k, {}).get("value")), int | float)
    }
    problems = []
    lead: str | None = None
    for clause in re.split(r";|,(?!\d{3})|\b(?:and|while|whereas|but)\b", sentence):
        clocks = [(m.start(), _clock_words(m.group(0))) for m in CLOCK.finditer(clause)]
        # The times blanked out where they stand, so positions still line up.
        rest = CLOCK.sub(lambda m: " " * len(m.group(0)), clause).lower()
        counts = list(NUMBER.finditer(rest))
        if not counts:
            lead = clocks[-1][1] if clocks else lead
            continue
        if not clocks and lead is None:
            continue
        bases = set()  # where the denominators stand
        for b in re.finditer(r"(\d[\d,]*)\s+of (?:the |all )?(\d[\d,]*)", rest):
            whole = round(float(b.group(2).replace(",", "")), 2)
            if whole in totals and whole >= float(b.group(1).replace(",", "")):
                bases.add(b.start(2))
        for m in counts:
            if m.start() in bases or re.match(r"\s*(?:%|percent\b)", rest[m.end() :]):
                continue  # a share is not a count
            n = round(float(m.group(0).replace(",", "")), 2)
            after = rest[m.end() :]
            measure = (
                ".corners"
                if re.match(r"\s+(?:\w+\s+){0,2}corners?", after)
                else ".crashes"
                if re.match(r"\s+of\s+(?:the\s+|all\s+)?\d|\s+(?:\w+\s+){0,2}crash", after)
                else ""
            )
            time = min(clocks, key=lambda c: abs(c[0] - m.start()))[1] if clocks else lead
            assert time is not None
            if not any(
                v == n and (not measure or measure == kind) for v, kind in own.get(time, set())
            ):
                problems.append(f"{n:g} is not a cited count at {time}")
        lead = None
    return problems


def _route_places_ok(sentence: str, cited: Sequence[str], index: Index) -> list[str]:
    """Each street in a sentence giving route counts belongs to the count of its own
    statement (split at ";", ",", "and", "versus", "while"): "Maple Road has 190 … and
    Alder Street has an estimated 75" binds Alder Street to 75. Streets in a statement
    with no count go with the next statement's count, or the last one's at the end.
    Within one statement a street takes the nearest count. Places may share a count."""
    routes = [
        (round(float(n["value"]), 2), index.routes.get(".".join(k.split(".")[:3]), "").lower())
        for k in cited
        if k.startswith("routes.")
        and isinstance((n := index.numbers.get(k, {})).get("value"), int | float)
    ]
    values = {v for v, _ in routes}
    problems: list[str] = []

    def bind(streets: list[str], value: float) -> None:
        owners = "\n".join(own for v, own in routes if v == value)
        for street in streets:
            for bad in _streets_ok(street, owners):
                problems.append(f"the route count of {bad}'s statement is not its own")

    pending: list[str] = []
    last: float | None = None
    # "Maple Road and Cedar Avenue" names one crossing: not split at its "and".
    joined = re.sub(
        rf"\b({STREET_TYPES})\s+and\s+(?=(?:(?:\d+(?:st|nd|rd|th)|[^\W\d_a-z][\w'.-]*)\s+){{1,4}}(?:{STREET_TYPES})\b)",
        r"\1 & ",
        sentence,
    )
    for piece in re.split(r";|,(?!\d{3})|\band\b|\bversus\b|\bvs\.?|\bwhile\b|\bwhereas\b", joined):
        counts = [
            (m.start(), v)
            for m in NUMBER.finditer(piece)
            if (v := round(float(m.group(0).replace(",", "")), 2)) in values
        ]
        streets = [(m.start(), m.group(0)) for m in STREET.finditer(piece)]
        if not counts:
            pending += [name for _, name in streets]
            continue
        bind(pending, counts[0][1])
        pending = []
        for at, name in streets:
            bind([name], min(counts, key=lambda c: abs(c[0] - at))[1])
        last = counts[-1][1]
    if pending and last is not None:
        bind(pending, last)
    return problems


CLAUSES = re.compile(r";|,(?!\d{3})|\b(?:and|while|whereas|but)\b", re.I)


def _clause_spans(sentence: str) -> list[tuple[int, int]]:
    cuts = [0, *(m.end() for m in CLAUSES.finditer(sentence)), len(sentence) + 1]
    return list(zip(cuts, cuts[1:], strict=False))


def check(
    sentence: str,
    cited: Sequence[str],
    index: Index,
    field: str,
    most_words: int = MOST_WORDS,
    lent: str = "",
) -> list[str]:
    """Why a sentence cannot be used; empty when it can. ``lent`` is what the slots
    were filled with: their words are the facts' own."""
    original = sentence
    # A possessive is its name ("Testville's plan" names Testville), unless the "'s"
    # is part of a known name ("King's Road").
    named = " ".join(index.all_names).lower().replace("\u2019", "'")
    sentence = re.sub(
        r"(\w+)['\u2019]s\b",
        lambda m: m.group(0) if f"{m.group(1).lower()}'s" in named else m.group(1),
        sentence,
    )
    told = {_clock_words(m.group(0)) for m in CLOCK.finditer(index.names(cited))}
    problems = [
        f"time {m.group(0)} not in the cited facts"
        for m in CLOCK.finditer(sentence)
        if _clock_words(m.group(0)) not in told
    ]
    problems += _times_ok(sentence, cited, index)
    sentence = CLOCK.sub(
        " ", re.sub(r"\bnone\b", "0", COMBINED.sub("combined", sentence), flags=re.I)
    )
    problems += [f"unknown fact {k}" for k in cited if not index.known(k)]
    if not cited:
        problems.append("cites no fact")
    if len(sentence.split()) > most_words:
        problems.append("too long")
    if len(re.findall(r"(?<!\b[A-Z])[.!?](?:\s+|$)", original.strip())) > 1:
        problems.append("more than one sentence")
    values = index.values(cited)
    for n in sorted(_numbers(sentence)):
        if round(n, 2) not in values:
            problems.append(f"number {n:g} not in the cited facts")
    for m in WORD_COUNTS.finditer(sentence):
        problems.append(f"count in words ({m.group(0)}): write it in digits")
    problems += _measured(sentence, cited, index)
    problems += _route_places_ok(sentence, cited, index)
    # A next step repeats its cited step's own words ("the other side of the boundary").
    if field != "next_steps":
        problems += _boundary_ok(sentence, cited, index)
    # No crash count is set before, after or since a street change (Geoff, 2026-12-18):
    # "After the redesign, Elm had 5 bike crashes" gives an all-years count as an after
    # count (NBA-02).
    counted = any("crash" in k for k in cited) or re.search(
        r"\b\d+(?:\.\d+)?\s+(?:\w+\s+){0,2}crash", sentence, flags=re.I
    )
    if (
        counted
        and re.search(r"\b(?:after|since|before|following|until)\b", sentence, flags=re.I)
        and re.search(
            r"\b(?:redesign\w*|chang\w*|rebuil\w*|project\w*|work)\b", sentence, flags=re.I
        )
    ):
        problems.append("a crash count set against a street change")
    # A comparison ("fewer bike crashes") needs the numbers it compares, or a cited
    # typical count to compare with.
    # Each "fewer/more/less" must say what it is compared with: "than" and a number or
    # the typical count ("more than typical", "more than a similar intersection would
    # usually have"); "5 fewer after the redesign" is a claim.
    if field != "next_steps":
        for m in re.finditer(r"\b(?:fewer|more|less)\b", sentence, flags=re.I):
            rest = re.split(r"[;,]", sentence[m.end() :])[0]
            if not re.search(
                r"\bthan\s+(?:the\s+|about\s+|an?\s+|at\s+)*(?:\d|typical|expected|similar)",
                rest,
                flags=re.I,
            ):
                problems.append("a comparison without the counts it compares")
                break
            if not _direction_ok(m.group(0), sentence[: m.start()], rest, cited, index):
                problems.append("a comparison its numbers do not support")
                break
    for street in _streets_ok(sentence, index.names(cited)):
        problems.append(f"street {street} not in the cited facts")
    steps = [index.items[k] for k in cited if k.startswith("step.") and k in index.items]
    step_text = " ".join(str(step.get("text", "")) for step in steps).lower()
    # A route change's own modeled count is worded "would make routes easier".
    plain = sentence
    if any(k.endswith(".helped") for k in cited):
        plain = re.sub(r"\bwould make (?:\w+ ){0,2}?routes? easier\b", " ", plain, flags=re.I)
    for pattern, why in FORBIDDEN:
        flags = re.I if "A-Z" not in pattern else 0
        found = [m.group(0) for m in re.finditer(pattern, plain, flags=flags)]
        # A next step may repeat its cited step's own words ("how each corner is covered").
        if found and not (field == "next_steps" and all(f.lower() in step_text for f in found)):
            problems.append(why)
    for m in PERCENT.finditer(sentence):
        if not _percent_ok(float(m.group(1)), cited, index):
            problems.append(f"{m.group(0)} is not a cited share of at least 5 crashes")
    plan_step = field == "next_steps" and all(
        m.group(0).lower() in step_text for m in re.finditer(PLAN_WORDS, sentence, flags=re.I)
    )
    if (
        re.search(PLAN_WORDS, sentence, flags=re.I)
        and not plan_step
        and not any(k.endswith(".plan") for k in cited)
    ):
        problems.append("names the city's plan without a plan reference")
    # A next step may ask whether the plan covers a place; only the asking clause is let
    # off (up to a comma, "and" or a relative "that/which/who"), so a claim of coverage
    # elsewhere in the sentence still needs its reference.
    claims = sentence
    if field == "next_steps":
        claims = re.sub(
            r"\b(?:ask|check)\s+(?:how|whether|if)\b(?:(?!\b(?:and|that|which|who)\b)[^,;])*",
            " ",
            sentence,
            flags=re.I,
        )
    if re.search(PLAN_WORDS, sentence, flags=re.I) and any(k.endswith(".plan") for k in cited):
        named = " ".join(
            str(index.numbers.get(k, {}).get("text", "")) for k in cited if k.endswith(".plan")
        ).lower()
        # The words naming a plan ("active transportation plan") must all be in the
        # referenced plan's own name, in any letter case.
        for m in re.finditer(r"\bplan\b", sentence, flags=re.I):
            words = []
            for w in reversed(re.findall(r"[\w'()-]+", sentence[: m.start()])):
                if w.lower() in PLAN_STOPS or re.fullmatch(r"\(?\d{4}\)?", w):
                    break
                words.append(w.lower())
            missing = [w for w in words if w not in set(re.findall(r"[\w'-]+", named))]
            if missing:
                problems.append(
                    f"names a {' '.join(reversed(words))} plan, not the referenced plan"
                )
    if any(
        re.search(PLAN_WORDS, clause, flags=re.I)
        and re.search(
            r"\b(?:not|no|never|isn't|aren't|wasn't|weren't|without|outside|missing)\b",
            clause,
            flags=re.I,
        )
        for clause in re.split(r"[;]|,(?!\d{3})|\b(?:and|while|whereas|but)\b", sentence)
    ):
        problems.append("says a place is not in a plan: the facts give only references")
    # "… and it covered Elm Road": a coverage word stands for the plan too.
    if re.search(PLAN_WORDS + r"|\bcover\w*", claims, flags=re.I):
        planned = {str((index.owner(k) or {}).get("id", "")) for k in cited if k.endswith(".plan")}
        for k in cited:
            owner = index.owner(k)
            if owner and str(owner.get("id", "")).startswith(("corner.", "watch.")):
                if mentions(claims, owner, index.all_names) and str(owner.get("id")) not in planned:
                    problems.append(f"names {owner.get('name')} beside a plan it is not in")
    for k in cited:
        owner = index.owner(k)
        if (
            owner
            and str(owner.get("id", "")).startswith(("corner.", "watch."))
            and not mentions(sentence, owner, index.all_names)
        ):
            problems.append(f"cites {k} for a place the sentence does not name")
    if field == "next_steps":
        if re.search(PRESCRIPTIONS, sentence, flags=re.I):
            problems.append("prescribes a design")
        if not steps:
            problems.append("a next step that cites none of the facts' next steps")
        allowed = set(re.findall(r"[a-z']+", index.names(cited) + lent.lower()))
        allowed |= COMMON | STEP_WORDS
        for step in steps:
            allowed |= set(re.findall(r"[a-z']+", str(step.get("text", "")).lower()))
        extra = sorted(
            {w for w in re.findall(r"[a-z']+", sentence.lower()) if len(w) > 2} - allowed
        )
        if extra:
            problems.append(f"words not in the cited next step: {', '.join(extra)}")
    else:
        # A pattern's label or a shared conflict ("car or truck rear end") lends its
        # words only as the whole phrase, so "end" alone is not a word the facts give.
        phrases = [
            p.lower()
            for k in cited
            for p in (
                str((index.owner(k) or {}).get("label", "")),
                str(((index.owner(k) or {}).get("shared_conflict") or {}).get("conflict", "")),
            )
            if p.strip()
        ]
        names = index.names(cited)
        for p in phrases:
            names = names.replace(p, " ")
        allowed = set(re.findall(r"[a-z']+", names + " " + lent.lower())) | COMMON | GENERAL
        plain = re.sub(r"\bmade up\b", " ", sentence.lower())
        for p in sorted(phrases, key=len, reverse=True):
            plain = plain.replace(p, " ")
        words = re.findall(r"[a-z']+", plain)
        extra = sorted({w for w in words if len(w) > 2} - allowed)
        if extra:
            problems.append(f"words the facts do not give: {', '.join(extra)}")
    # The site's words for a place to watch: "too few (crashes) to be sure".
    if field == "watch" and not re.search(r"\btoo few (?:\w+ )?to be sure", sentence.lower()):
        problems.append('a place to watch not called "too few to be sure"')
    return problems


def _run(text: str, places: list[tuple[int, int, str]], first: int, step: int) -> list:
    """The name slots listed together with ``places[first]`` ("{a}, {b} and {c}"),
    going back (``step`` -1) or forward (1)."""
    run = [places[first]]
    i = first + step
    while 0 <= i < len(places):
        a, b = (places[i], run[-1]) if step < 0 else (run[-1], places[i])
        if not re.fullmatch(
            r"\s*(?:,\s*)?(?:(?:and|or|&)\s+)?(?:(?:also|then|again|likewise|too)\s+)?"
            r"(?:(?:at|in|on|for|to)\s+)?(?:the\s+)?",
            text[a[1] : b[0]],
            re.I,
        ):
            break
        run.append(places[i])
        i += step
    return run


def slot_names(index: Index) -> dict[str, str]:
    """What each name slot shows: a corner's, place's or pattern's name, or a route
    place's."""
    names = {
        k: str(v.get("name") or v.get("label") or "")
        for k, v in index.items.items()
        if isinstance(v, Mapping) and (v.get("name") or v.get("label"))
    }
    return names | {k: v for k, v in index.route_names.items() if v}


def _slotted(
    text: str, index: Index, line: str = ""
) -> tuple[str, list[str], list[str], list[str]]:
    """A slotted sentence filled in (``narrative_slots``), why its slots do not hold,
    the slots it uses and what they were filled with. Each number slot's place is the
    name slot before it back to ";" (with the name slots listed with it), or else the
    name slots that follow it in its clause, or the line's own place; it must be the
    number's own place. A year is the report's period and belongs to no place."""
    names = slot_names(index)
    problems = slots.slot_problems(text, list(index.all_names), CLOCK)
    shown, missing, fills = slots.render(text, index.numbers, index.owner, names)
    problems += [f"slot {{{k}}} is not in the facts" for k in missing]
    found = [(m.start(), m.end(), m.group(1)) for m in slots.SLOT.finditer(text)]
    places = [f for f in found if f[2] in names and not f[2].startswith("pattern.")]
    for start, end, key in found:
        fact = index.numbers.get(key)
        if (
            key in names
            or not isinstance(fact, Mapping)
            or slots.BARE.search(key)
            or slots.MARK.search(key)
            or slots.PLACE_COUNTS.search(key)
        ):
            continue
        route = re.match(r"routes\.(?:place|barrier)\.\d+(?=\.)", key)
        owner = route.group(0) if route else (index.owner(key) or {}).get("id")
        owner = owner if owner in names and not str(owner).startswith("pattern.") else None
        stop = text.rfind(";", 0, start) + 1
        before = [i for i, p in enumerate(places) if stop <= p[0] < start]
        listed = _run(text, places, before[-1], -1) if before else []
        if not listed:
            clause_end = next(b for a, b in _clause_spans(text) if a <= start < b)
            after = [i for i, p in enumerate(places) if end <= p[0] < clause_end]
            listed = _run(text, places, after[0], 1) if after else []
        given = {p[2] for p in listed} or ({line} if line else set())
        if owner and given != {owner}:
            problems.append(f"slot {{{key}}} is given for another place than its own")
        elif not owner and {p[2] for p in listed}:
            problems.append(f"slot {{{key}}} is city-wide but given for a place")
    return shown, problems, [f[2] for f in found], fills


def accept(draft: Mapping[str, Any], given: Mapping[str, Any]) -> tuple[dict, list[dict]]:
    """The parts of a draft that pass :func:`check`, and why the rest were left out.
    A paragraph is kept whole or not at all; corner and watch lines one by one."""
    index = Index(given)
    kept: dict[str, Any] = {}
    left: list[dict[str, Any]] = []

    def failed(field: str, part: str, problems: list[str]) -> None:
        left.append({"field": field, "part": part, "reasons": problems})

    for field, most in (
        ("summary", MOST_SUMMARY),
        ("routes", MOST_PARAGRAPH),
        ("patterns", MOST_PARAGRAPH),
        ("next_steps", max(MOST_PARAGRAPH, len(given.get("next_steps", [])))),
    ):
        sentences = draft.get(field) or []
        if not sentences:
            continue
        problems = [f"more than {most} sentences"] if len(sentences) > most else []
        shown: list[dict[str, Any]] = []
        for s in sentences:
            text, slotted, used, fills = _slotted(s["text"], index)
            cited = list(dict.fromkeys([*(s.get("facts") or []), *used]))
            found = slotted + check(text, cited, index, field, lent=" ".join(fills))
            problems += [f"{s['text']!r}: {p}" for p in found]
            shown.append({"text": text, "facts": cited, "slots": used})
        if field == "summary" and index.children:
            if not any(
                (index.owner(k) or {}).get("id") == child
                and mentions(shown[0]["text"], index.items[child], index.all_names)
                for child in index.children
                for k in shown[0]["facts"]
            ):
                problems.append("the first sentence is not about the children's-route corners")
        if problems:
            failed(field, "", problems)
        else:
            kept[field] = shown
    for field, group in (("corners", "entries"), ("watch", "watch")):
        ids = {x["id"] for x in given.get(group, [])}
        lines: dict[str, Any] = {}
        for line in draft.get(field) or []:
            problems = [] if line["id"] in ids else [f"unknown {field} id {line['id']}"]
            if line["id"] in lines:
                problems.append("a second line for the same place")
            text, slotted, used, fills = _slotted(line["text"], index, line["id"])
            cited = list(dict.fromkeys([*(line.get("facts") or []), *used]))
            if not any((index.owner(k) or {}).get("id") == line["id"] for k in cited):
                problems.append("does not cite its own place")
            problems += slotted + check(text, cited, index, field, lent=" ".join(fills))
            if problems:
                failed(field, line["id"], problems)
            else:
                lines[line["id"]] = {"text": text, "facts": cited, "slots": used}
        if lines:
            kept[field] = lines
    return kept, left


# --- reading and writing ------------------------------------------------------------


def _read(path: Path) -> Any:
    """A JSON file's contents; None when it is missing or unreadable (cut short, say)."""
    try:
        return json.loads(path.read_text())
    except OSError, ValueError:
        return None


def given_for(facts: Mapping[str, Any], folder: Path, root: Path) -> dict[str, Any]:
    """The writer's input for a city's facts, with plan references from the plan check
    beside them and the plan sources under ``root``."""
    plan_check = _read(folder / "plan_check.json")
    source = plan_sources(root / PLAN_SOURCES, str(facts["city"]["id"]))
    return writer_input(facts, plan_refs(plan_check, source, facts))


def load(facts: Mapping[str, Any], folder: Path, root: Path) -> dict[str, Any] | None:
    """The passages a report may use: from ``narrative.json`` in ``folder`` when it was
    written from these very facts, checked again; None when there is none or it is stale.
    Plan references are added for the page to show."""
    held = _read(folder / NAME)
    if not isinstance(held, dict) or not held.get("draft"):
        return None
    given = given_for(facts, folder, root)
    if held.get("input_hash") != input_hash(given):
        return None
    try:
        draft = Draft.model_validate(held["draft"]).model_dump()
    except ValidationError:
        return None
    kept, _ = accept(draft, given)
    kept = _unflagged(kept, held.get("flagged") or [])
    source = plan_sources(root / PLAN_SOURCES, str(facts["city"]["id"])) or {}
    kept["plans"] = {
        k: {"name": v["text"], "url": source.get("url", ""), "page": v["page"]}
        for k, v in given["numbers"].items()
        if k.endswith(".plan")
    }
    return kept


def cost(usage: Mapping[str, Any]) -> float:
    inp = sum(
        int(usage.get(k) or 0)
        for k in ("input_tokens", "cache_creation_input_tokens", "cache_read_input_tokens")
    )
    out = int(usage.get("output_tokens") or 0)
    return round(inp * PRICE_PER_MTOK["input"] / 1e6 + out * PRICE_PER_MTOK["output"] / 1e6, 4)


def _call(
    system: str, content: Mapping[str, Any], fmt: type[BaseModel]
) -> tuple[dict[str, Any] | None, dict[str, Any]]:
    """One call to the model with a structured answer: the answer (None on a refusal or
    a cut-off answer) and what to record about the call."""
    import anthropic

    client = anthropic.Anthropic()
    raw = client.beta.messages.with_raw_response.parse(
        model=MODEL,
        max_tokens=MAX_TOKENS,
        timeout=1800,  # a long answer without streaming
        system=system,
        messages=[{"role": "user", "content": json.dumps(content, ensure_ascii=False)}],
        thinking={"type": "adaptive"},
        output_config={"effort": "high"},
        output_format=fmt,
        betas=[FALLBACK_BETA],
        fallbacks="default",
    )
    return answer(raw.http_response.json(), raw.parse)


def ask(given: Mapping[str, Any]) -> tuple[dict[str, Any] | None, dict[str, Any]]:
    """Ask the writer for a draft."""
    return _call(PROMPT.read_text(), given, Draft)


def review(
    given: Mapping[str, Any], kept: Mapping[str, Any]
) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    """Ask the reviewer to flag kept passages against the guidelines. It can only flag:
    a passage it does not flag still had to pass :func:`check`. A failed call flags
    nothing (the check has already passed what is kept)."""
    if not kept:
        return [], {}
    found, record = _call(REVIEWER.read_text(), {"facts": given, "passages": kept}, Review)
    if found is None and record.get("stop_reason") == "end_turn":
        # Finished, but nothing usable: not a review, so earlier flags stand.
        record = dict(record, stop_reason="end_turn, but no usable review")
    flags = (found or {}).get("flags") or []
    # Only flags on passages that were kept count.
    return [
        f
        for f in flags
        if f.get("field") in kept
        and (f.get("field") not in ("corners", "watch") or f.get("part") in kept[f["field"]])
    ], record


def revise(
    given: Mapping[str, Any], draft: Mapping[str, Any], todo: Sequence[Mapping[str, Any]]
) -> tuple[dict[str, Any] | None, dict[str, Any]]:
    """Ask the writer to rewrite the refused or flagged parts, given the reasons."""
    system = PROMPT.read_text() + "\n\n" + REVISE.read_text()
    return _call(system, {"facts": given, "draft": draft, "fix": list(todo)}, Draft)


def merge(
    draft: Mapping[str, Any], fix: Mapping[str, Any], todo: Sequence[Mapping[str, Any]]
) -> dict[str, Any]:
    """The draft with the rewritten parts in place: only the parts asked for."""
    out = copy.deepcopy(dict(draft))
    for item in todo:
        field, part = item["field"], item.get("part", "")
        if field in ("corners", "watch"):
            new = [x for x in fix.get(field) or [] if x.get("id") == part]
            rest = [x for x in out.get(field) or [] if x.get("id") != part]
            out[field] = rest + new[:1]
        elif fix.get(field):
            out[field] = fix[field]
    return out


def _todo(left: Sequence[Mapping[str, Any]], flags: Sequence[Mapping[str, Any]]) -> list[dict]:
    """The parts to rewrite, each once, with every reason given for it."""
    out: dict[tuple[str, str], dict[str, Any]] = {}
    for item in left:
        key = (item["field"], item.get("part", ""))
        out.setdefault(key, {"field": key[0], "part": key[1], "reasons": []})["reasons"] += item[
            "reasons"
        ]
    for f in flags:
        key = (f["field"], f.get("part", "") if f["field"] in ("corners", "watch") else "")
        out.setdefault(key, {"field": key[0], "part": key[1], "reasons": []})["reasons"].append(
            f"{f.get('guideline', 'other')}: {f.get('reason', '')}"
        )
    return list(out.values())


def _part(kept: Mapping[str, Any], flag: Mapping[str, Any]) -> str:
    """The text of the kept passage a flag is on ("" when it is not kept)."""
    found = kept.get(flag.get("field", ""))
    if isinstance(found, Mapping):
        found = found.get(flag.get("part", ""))
    return json.dumps(found, sort_keys=True) if found else ""


def _unflagged(kept: Mapping[str, Any], flags: Sequence[Mapping[str, Any]]) -> dict[str, Any]:
    """The kept passages without those the reviewer still flags."""
    out = copy.deepcopy(dict(kept))
    for f in flags:
        field = f.get("field", "")
        if field in ("corners", "watch") and field in out:
            out[field].pop(f.get("part", ""), None)
            if not out[field]:
                del out[field]
        else:
            out.pop(field, None)
    return out


def answer(body: Mapping[str, Any], parse: Any) -> tuple[dict[str, Any] | None, dict[str, Any]]:
    """The draft from the API's answer, and the record of the call. A refusal, a cut-off
    answer or one that does not fit the schema gives no draft; the record keeps its
    stop reason and cost either way. ``parse`` validates the answer against
    :class:`Draft` (the SDK's parsed message)."""
    usage = body.get("usage") or {}
    record = {
        "served_by": body.get("model"),
        "stop_reason": body.get("stop_reason"),
        "usage": {k: usage.get(k) for k in ("input_tokens", "output_tokens")},
        "cost_usd": cost(usage),
    }
    if body.get("stop_reason") != "end_turn":
        return None, record
    try:
        parsed = parse().parsed_output
    except ValidationError as err:
        record["stop_reason"] = f"end_turn, but not in the schema ({err.error_count()} errors)"
        return None, record
    return (parsed.model_dump() if parsed is not None else None), record


def _whole(held: Mapping[str, Any]) -> bool:
    """A stored answer that can be used: no usable answer (an explicit null draft, kept
    with its stop reason) or a draft that validates. An object with no draft is not one."""
    if "draft" not in held:
        return False
    if held["draft"] is None:
        return True
    try:
        Draft.model_validate(held["draft"])
    except ValidationError:
        return False
    return True


def run(folder: Path, root: Path, force: bool = False) -> dict[str, Any]:
    """Write ``narrative.json`` for the facts in ``folder``; skip the call when it is
    already up to date."""
    facts = json.loads((folder / "facts.json").read_text())
    given = given_for(facts, folder, root)
    digest = input_hash(given)
    path = folder / NAME
    if not force:
        held = _read(path)
        if isinstance(held, dict) and held.get("input_hash") == digest and _whole(held):
            return dict(held, skipped=True)
    draft, record = ask(given)
    calls = [dict(record, call="writer")]
    rounds: list[dict[str, Any]] = []
    kept: dict[str, Any] = {}
    left: list[dict[str, Any]] = []
    flags: list[dict[str, Any]] = []
    if draft:
        # Check, have the reviewer flag what passed, and send what was refused or
        # flagged back with its reasons; at most MOST_REVISIONS times.
        for n in range(MOST_REVISIONS + 1):
            kept, left = accept(draft, given)
            earlier = flags
            flags, seen = review(given, kept)
            if not seen or seen.get("stop_reason") != "end_turn":
                # No review this time: a flag stands while its passage is unchanged.
                flags = [f for f in earlier if f.get("text") == _part(kept, f)]
            else:
                flags = [dict(f, text=_part(kept, f)) for f in flags]
            if seen:
                calls.append(dict(seen, call=f"reviewer, round {n}"))
            rounds.append({"round": n, "kept": sorted(kept), "left_out": left, "flags": flags})
            todo = _todo(left, flags)
            if not todo or n == MOST_REVISIONS:
                break
            fix, done = revise(given, draft, todo)
            calls.append(dict(done, call=f"reviser, round {n + 1}"))
            if fix:
                draft = merge(draft, fix, todo)
        kept = _unflagged(kept, flags)
        left = left + [
            {
                "field": f["field"],
                "part": f.get("part", ""),
                "reasons": [f"flagged ({f.get('guideline', 'other')}): {f.get('reason', '')}"],
            }
            for f in flags
        ]
    held = {
        "format": 2,
        "model": MODEL,
        "prompt_version": PROMPT_VERSION,
        "input_hash": digest,
        "written": datetime.now(UTC).isoformat(timespec="seconds"),
        **record,
        "cost_usd": round(sum(float(c.get("cost_usd") or 0) for c in calls), 4),
        "calls": calls,
        "rounds": rounds,
        "draft": draft,
        "flagged": flags,
        "kept": sorted(kept),
        "left_out": left
        if draft
        else [
            {
                "field": "all",
                "part": "",
                "reasons": [f"no usable answer (stop reason {record['stop_reason']})"],
            }
        ],
    }
    # Written whole to a file of its own, then moved into place.
    with tempfile.NamedTemporaryFile(
        "w", dir=folder, prefix=".narrative-", suffix=".part", delete=False
    ) as part:
        part.write(json.dumps(held, indent=2, ensure_ascii=False) + "\n")
    Path(part.name).replace(path)
    return held


def key_from(env_file: Path) -> None:
    """Take ``ANTHROPIC_API_KEY`` from a ``.env`` file when the environment lacks it.
    Only that line is read, and its value is never shown."""
    if os.environ.get(KEY) or not env_file.is_file():
        return
    for line in env_file.read_text().splitlines():
        name, sep, value = line.removeprefix("export ").partition("=")
        if sep and name.strip() == KEY:
            os.environ[KEY] = value.strip().strip("'\"")
            return


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("city", help="the city's id, such as los-altos")
    parser.add_argument("--root", type=Path, default=Path("."))
    parser.add_argument("--reports", type=Path, default=None, help=f"default ROOT/{REPORTS}")
    parser.add_argument("--force", action="store_true", help="ask again even if up to date")
    args = parser.parse_args(argv)
    folder = (args.reports or args.root / REPORTS) / args.city
    key_from(args.root / ".env")
    held = run(folder, args.root, args.force)
    print(
        f"{args.city}: {'up to date, not asked' if held.get('skipped') else 'written'};"
        f" kept {', '.join(held.get('kept', [])) or 'nothing'};"
        f" left out {len(held.get('left_out', []))};"
        f" cost ${held.get('cost_usd', 0):.4f}"
    )


if __name__ == "__main__":
    main()
