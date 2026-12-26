"""Each corner's standing, decided once for a city and written beside its ranking.

Which corners stand out (more bike crashes than similar intersections), where each
stands on that list, which of them rest on too few crashes to be sure
(``few_crashes.weak``), which weak ones are kept near the top for their school routes,
what a listed street change does to each (``checks.rough_change``: still watched,
cleared or only noted) and each corner's place on the risky list were decided in about
eight places: the crash map, its printed lists, the city page, the corner pages, the
region page, the deck and the city report. They drifted (a cleared corner's page kept
its stand-out words), so the report step decides them here, once, and writes
``corner_states.json`` beside ``intersection_ranking.csv``; every page reads that file
(Geoff, 2026-12-19: "Yes, build the shared list").

Per corner in the city (in the ranking's ``in_city`` or on its line) the file holds:

- ``rank``: its rank in the ranking (the area's), which the file is keyed by;
- ``si``: its intersection, as the crash map's crashes name theirs (``None`` if the
  ranking does not record it);
- ``risky``: its place on the city's risky list (``ranking.top``'s order), the crash
  map showing the first ``risky_top`` (``States.on_risky_map``);

and for a stand-out corner also its ``name``, ``lat`` and ``lon`` (as the crash map
places it), ``standout`` (its place in the order of extra crashes, ``ranking.unusual``'s),
``listed`` (its number on the one numbered list every page, map and report reads, 1 to N
with no gap: the stronger corners, then weak ones on routes to school used by
``facts.HEAVY_SCHOOL_TRIPS`` or more students a day, then the other weak ones; ``None``
for one off the list, still watched or cleared after a change), ``severe`` (its
fatal or severe-injury bike crashes in the ranking's years) and ``fatal`` (the fatal
ones among them), which a page says after a weak corner's "too few to be sure", and
``weak`` (``few_crashes.weak``), all three when the crashes were known; and
``school`` (students a school day on its modeled routes, for a weak corner heavily used
by children); and ``street``, the note on a street with many bike crashes between
intersections near it (``street_notes``). A corner within ``changed.NEAR_M`` of a listed
change has the change's row as ``rough_change.json`` holds it (``change``), wherever
the corner is in the ranking, as a page kept for a corner off the lists says it too.

The file also records how its stand-out corners are ordered (``order``, from ``ORDER``),
which the pages and the report read. It records what it was decided from (the ranking's and the change file's SHA-256,
and the route studies), so a page made from a newer ranking, change file or route
study stops rather than read another ranking's lists.
"""

from __future__ import annotations

import functools
import hashlib
import json
import math
from collections.abc import Callable, Iterable, Mapping, Sequence
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

from bike_safety_ca.model import few_crashes
from bike_safety_ca.report import changed, ranking

FILE = "corner_states.json"
FORMAT = 1
NOTES = "street_notes.json"

# A weak corner's students a school day on modeled routes, by its intersection, from its
# intersection and place: (si, lat, lon) in, those heavily used by children out.
School = Callable[[list[tuple[int, float, float]]], Mapping[int, int]]


class StaleStates(ValueError):
    """A corner-state file decided from another ranking, change file or route study."""


def path_for(ranking_path: Path) -> Path:
    """Where a ranking's corner states are: beside it."""
    return ranking_path.parent / FILE


def notes_path(ranking_path: Path) -> Path:
    """Where a ranking's street notes are (``model.street_note``): beside it."""
    return ranking_path.parent / NOTES


def street_notes(ranking_path: Path) -> dict[int, dict[str, Any]]:
    """By intersection, what the note on its street says (``model.street_note``):
    ``name``, ``n`` bike crashes between intersections within half a mile, and ``most``,
    what nine in ten of the ``city``'s have at most, in ``years``. None without the file; one
    decided from another ranking stops."""
    path = notes_path(ranking_path)
    # The notes beside a walking ranking are the biking one's, of bike crashes.
    if not path.exists() or ranking.walks(ranking_path):
        return {}
    held = json.loads(path.read_text())
    if held["ranking"]["sha256"] != digest(ranking_path):
        raise StaleStates(f"{path} was made from another ranking: run model.street_note again")
    return {
        int(c["si"]): {
            "name": c["street"],
            "n": int(c["half"]),
            "most": int(held["nine_in_ten"]["half"]),
            "years": held["years"],
            "city": held["city"],
        }
        for c in held["corners"]
    }


def street_words(note: Mapping[str, Any]) -> tuple[str, str]:
    """The street note as a corner's page and the crash map's pop-up say it."""
    first, last = note["years"]
    return (
        f"Crashes are high along this part of {note['name']}, not only at this intersection."
        f" Police recorded {note['n']} bike crashes between intersections within half a mile"
        f" of here in {first}\N{EN DASH}{last}. Nine in ten {note['city']} intersections have"
        f" {note['most']} or fewer.",
        "A city fixing this intersection may want to look at the street as a whole.",
    )


def street_line(note: Mapping[str, Any]) -> str:
    """The street note in one line, for a list."""
    return (
        f"Crashes are also high along this part of {note['name']}: {note['n']} between"
        " intersections within half a mile"
    )


def digest(path: Path) -> str | None:
    """A file's SHA-256, or ``None`` when it is missing."""
    try:
        return hashlib.sha256(path.read_bytes()).hexdigest()
    except FileNotFoundError:
        return None


def _site(row: pd.Series) -> int | None:
    value = pd.to_numeric(pd.Series([row.get("intersection")]), errors="coerce").iloc[0]
    return int(value) if pd.notna(value) and float(value).is_integer() else None


def _place(row: pd.Series) -> tuple[float, float] | None:
    where = pd.to_numeric(pd.Series([row.get("latitude"), row.get("longitude")]), errors="coerce")
    lat, lon = float(where.iloc[0]), float(where.iloc[1])
    return (lat, lon) if math.isfinite(lat) and math.isfinite(lon) else None


def _changes_at(table: pd.DataFrame, rows: Sequence[Mapping[str, Any]]) -> dict[int, dict]:
    """By rank, the listed change at each of the ranking's corners (``changed.at``, at its
    place as the crash map rounds it); none where no change is near."""
    if not rows or table.empty:
        return {}
    lats = pd.to_numeric(table.latitude, errors="coerce").to_numpy(dtype=float)
    lons = pd.to_numeric(table.longitude, errors="coerce").to_numpy(dtype=float)
    near = np.zeros(len(table), dtype=bool)
    for row in rows:
        lat, lon = float(row["at"][0]), float(row["at"][1])
        # A box a little wider than ``changed.NEAR_M`` either way: the exact test follows.
        reach = 2 * changed.NEAR_M / 111_195.0
        across = reach / max(math.cos(math.radians(lat)), 0.1)
        near |= (np.abs(lats - lat) <= reach) & (np.abs(lons - lon) <= across)
    found: dict[int, dict] = {}
    ranks = table["rank"].to_numpy()
    for i in np.flatnonzero(near):
        hit = changed.at(rows, round(float(lats[i]), 6), round(float(lons[i]), 6))
        if hit is not None:
            found[int(ranks[i])] = dict(hit)
    return found


def decide(
    path: Path,
    *,
    crashes: Iterable[Mapping[str, Any]] | None = None,
    years: tuple[int, int] | None = None,
    changes: Sequence[Mapping[str, Any]] = (),
    school: School | None = None,
    changes_digest: str | None = None,
    routes: Sequence[str] = (),
    risky_top: int = 20,
) -> dict[str, Any]:
    """Every corner's standing (see the module's note), from the ranking at ``path``, the
    crash map's bike crashes (``crashes``: ``si``, ``y``, ``sv`` each; ``None`` where
    there is no map to read them from: each corner is still judged for too few crashes,
    which needs only the ranking's count, but its serious and fatal crashes are not
    known, so it has no ``severe`` or ``fatal``), the ranking's ``years``, the listed
    changes (``changes``, ``changed.load``'s) and the students on modeled routes to
    school at the weak corners (``school``). ``changes_digest`` and ``routes`` record
    what the changes and the students were read from; ``risky_top`` is how many of the
    risky list the crash map shows (the report's ``--top``)."""
    table = ranking.read(path)
    if "rank" in table and table["rank"].duplicated().any():
        raise ValueError(f"{path}: two corners have one rank; the file is keyed by rank")
    town = ranking._in_city(table)
    entries: dict[int, dict[str, Any]] = {}
    for place, (_, row) in enumerate(town.iterrows(), start=1):
        rank = int(row["rank"])
        entries[rank] = {"rank": rank, "si": _site(row), "risky": place}
    odd = ranking._unusual_table(table)
    # Read once: an iterator would be spent by the first count (SL-04).
    held_crashes = None if crashes is None else list(crashes)
    known = held_crashes is not None
    severe = ranking.severe_at(held_crashes, years) if held_crashes is not None else {}
    fatal = ranking.severe_at(held_crashes, years, ("1",)) if held_crashes is not None else {}
    streets = street_notes(path)
    stand: list[dict[str, Any]] = []
    for place, (_, row) in enumerate([] if odd is None else odd.iterrows(), start=1):
        entry = entries[int(row["rank"])]
        entry |= {
            "name": ranking.label(row),
            "lat": round(float(row.latitude), 6),
            "lon": round(float(row.longitude), 6),
            "standout": place,
        }
        # The rule stays in few_crashes.weak alone; the counts are kept so a page can
        # say how many of a weak corner's crashes were serious or fatal. Unknown (no
        # map) is kept apart from none: no count at all (SL-02).
        number = _site_number(entry["si"])
        if known:
            entry["severe"] = int(severe.get(number, 0)) if number is not None else 0
            entry["fatal"] = int(fatal.get(number, 0)) if number is not None else 0
        entry["weak"] = few_crashes.weak(int(row.observed_bike_crashes), entry.get("severe"))
        if number is not None and number in streets:
            entry["street"] = streets[number]  # a note only: no place or word follows from it
        stand.append(entry)
    if school is not None:
        weak = [
            (c["si"], float(row.latitude), float(row.longitude))
            for c, (_, row) in zip(stand, [] if odd is None else odd.iterrows(), strict=True)
            if c.get("weak") and c["si"] is not None and _place(row) is not None
        ]
        students = school(weak) if weak else {}
        for c in stand:
            if c.get("weak") and c["si"] is not None and int(students.get(c["si"], 0)) > 0:
                c["school"] = int(students[c["si"]])
    found = _changes_at(table, changes)
    for rank, change in found.items():
        if rank not in entries:
            held = table[table["rank"] == rank].iloc[0]
            where = _place(held)
            entries[rank] = {
                "rank": rank,
                "si": _site(held),
                "name": ranking.label(held),
                **(
                    {"lat": round(where[0], 6), "lon": round(where[1], 6)}
                    if where is not None
                    else {}
                ),
            }
        entries[rank]["change"] = change
    number = 0
    for c in sorted(stand, key=_listing):
        if (c.get("change") or {}).get("state") in changed.UNLISTED:
            c["listed"] = None
            c.pop("street", None)  # off the list, so nothing to add a note to
        else:
            number += 1
            c["listed"] = number
    inside = sorted((e for e in entries.values() if "risky" in e), key=lambda e: e["risky"])
    beyond = sorted((e for e in entries.values() if "risky" not in e), key=lambda e: e["rank"])
    return {
        "format": FORMAT,
        "ranking": {"sha256": digest(path)},
        "changes": {"sha256": changes_digest},
        "routes": list(routes),
        "street_notes": {"sha256": digest(notes_path(path))},
        "years": list(years) if years else None,
        "risky_top": risky_top,
        "standouts": odd is not None,
        # Every stand-out corner is judged for too few crashes; ``severity`` says whether
        # its serious and fatal crashes are known (from the crash map).
        "judged": True,
        "severity": known,
        "order": ORDER,
        "corners": inside + beyond,
    }


def _site_number(site: Any) -> int | None:
    try:
        return int(site)
    except TypeError, ValueError:
        return None


# How the stand-out corners are ordered, decided here alone and written in the file
# (``order``), which every page and report reads. The stronger corners: by the model's
# extra crashes ("extra", their ``standout`` place), on the site, the crash map, the tour
# deck and in every report alike. A serious crash is said at its corner but does not move
# it up (Geoff, 2026-12-19, reversing the reports' "+1 per serious crash" of 2026-12-09);
# a file written before then may still name a report order ("report"), which no reader
# takes now (``strong_how``). Those on too few crashes to be sure, on
# every page and in the report: first those on routes to school heavily used by children
# ("route": a ``school`` count, which only such a corner has), then the others; within
# each, those with a serious or fatal crash first, then the most students on modeled
# school routes, then the most extra crashes (Geoff, 2026-12-19). The city page's table
# takes the stronger corners and then the first group, so its rows and its fold are the
# list's first numbers in order, with no gap (Geoff, 2026-12-19: "one order everywhere").
# A file written before then names the order without "route"; its ``listed`` numbers
# follow the order it names, which its readers take from it. The city reports follow
# this order too, those on too few crashes among their numbered places with the others
# (Geoff, 2026-12-20: "match the site's order"); they no longer keep a separate list of
# places to watch in an order of its own.
ORDER: dict[str, Any] = {
    "strong": {"site": "extra"},
    "few": ["route", "serious", "school", "extra"],
}


def strong_how(order: Mapping[str, Any]) -> str:
    """How the stronger corners are ordered by a file's ``order`` (``ORDER``): the site's
    order, which every page and report follows."""
    return str(order["strong"]["site"])


def strong_key(how: str, *, extra: int) -> tuple[float, ...]:
    """A stronger corner's sort key by ``how`` (``strong_how``): "extra" the most extra
    crashes first (``extra``, the corner's place in that order, from 1). A side adds its
    own tie-breaks after."""
    if how != "extra":
        raise ValueError(f"no order of the stronger corners called {how!r}")
    return (extra,)


def few_key(order: Sequence[str], *, severe: int, school: int, extra: int) -> tuple[int, ...]:
    """A corner on too few crashes' sort key by ``order`` (``ORDER["few"]``'s): on a route
    to school heavily used by children ("route": any ``school``, which only such a
    corner is given), any serious or fatal crash ("serious"), its students on school
    routes ("school"), its place in order of extra crashes ("extra")."""
    parts = {
        "route": 0 if school > 0 else 1,
        "serious": 0 if severe > 0 else 1,
        "school": -int(school),
        "extra": int(extra),
    }
    return tuple(parts[k] for k in order)


def listing_key(
    order: Mapping[str, Any], *, weak: bool, extra: int, severe: int = 0, school: int = 0
) -> tuple[float, ...]:
    """A stand-out corner's place in the one numbered list's order (``ORDER``, or a file's
    ``order``): the stronger corners by ``strong_key``, then those on too few crashes to be
    sure (``weak``) by ``few_key``. ``extra`` is its place in order of extra crashes, from
    1; ``severe`` and ``school`` matter only for a weak one. The site, the crash map and
    the city reports all take it."""
    if weak:
        return (1, *few_key(order["few"], severe=severe, school=school, extra=extra))
    return (0, *strong_key(strong_how(order), extra=extra), extra)


def _listing(
    corner: Mapping[str, Any], order: Mapping[str, Any] | None = None
) -> tuple[float, ...]:
    """A stand-out corner's place in the crash map's list order (``listing_key``)."""
    return listing_key(
        order or ORDER,
        weak=bool(corner.get("weak")),
        extra=int(corner["standout"]),
        severe=int(corner.get("severe", 0)),
        school=int(corner.get("school", 0)),
    )


def write(path: Path, states: Mapping[str, Any]) -> Path:
    """Write the states beside the ranking at ``path``, whole or not at all: one corner
    a line, so two versions compare line by line."""
    out = path_for(path)
    head = {k: v for k, v in states.items() if k != "corners"}
    lines = ",\n".join(json.dumps(c, ensure_ascii=False) for c in states["corners"])
    text = json.dumps(head, ensure_ascii=False)[:-1] + ',"corners":[\n' + lines + "\n]}\n"
    draft = out.with_suffix(".json.part")
    draft.write_text(text)
    draft.replace(out)
    return out


class States:
    """A city's corner states, as ``decide`` gives them or ``load`` reads them."""

    def __init__(self, data: Mapping[str, Any]) -> None:
        self.data = data
        self.corners: list[dict[str, Any]] = list(data.get("corners", []))
        self.by_rank = {int(c["rank"]): c for c in self.corners}

    @property
    def order(self) -> dict[str, Any]:
        """How the stand-out corners are ordered (``ORDER``), as the file was written."""
        return dict(self.data.get("order") or ORDER)

    @property
    def judged(self) -> bool:
        """Whether the stand-out corners were judged for too few crashes."""
        return bool(self.data.get("judged"))

    @property
    def severity(self) -> bool:
        """Whether their serious and fatal crashes are known (read from the crash map)."""
        return bool(self.data.get("severity", self.judged))

    @property
    def has_standouts(self) -> bool:
        """Whether the ranking can say which corners stand out (it has a background)."""
        return bool(self.data.get("standouts"))

    def risky(self) -> list[dict[str, Any]]:
        """The city's corners in risky-list order."""
        return sorted((c for c in self.corners if "risky" in c), key=lambda c: c["risky"])

    def standouts(self) -> list[dict[str, Any]]:
        """The stand-out corners in order of extra crashes, those off the list too."""
        return sorted((c for c in self.corners if "standout" in c), key=lambda c: c["standout"])

    def listing(self, watched: bool = False) -> list[dict[str, Any]]:
        """The stand-out corners in the crash map's list order (``_listing``); those off
        the list (still watched or cleared) too with ``watched``, where their place
        would be."""
        held = sorted(
            (c for c in self.corners if "standout" in c), key=lambda c: _listing(c, self.order)
        )
        return held if watched else [c for c in held if c.get("listed") is not None]

    def on_risky_map(self, rank: Any) -> bool:
        """Whether the corner of ``rank`` is among the risky intersections the crash map
        shows (the first ``risky_top`` of the risky list)."""
        try:
            corner = self.by_rank.get(int(rank)) or {}
        except TypeError, ValueError:
            return False
        place = corner.get("risky")
        return place is not None and place <= int(self.data.get("risky_top") or 20)

    def on_map(self, rank: Any) -> dict[str, tuple[int, int]]:
        """Where the crash map lists the corner of ``rank``: by list (``risk``, its risky
        intersections, the first ``risky_top``; ``unusual``, its stand-out list), the
        corner's number there and how many the list holds. Nothing for a corner on
        neither."""
        try:
            corner = self.by_rank.get(int(rank)) or {}
        except TypeError, ValueError:
            return {}
        found: dict[str, tuple[int, int]] = {}
        if self.on_risky_map(rank):
            top = int(self.data.get("risky_top") or 20)
            found["risk"] = (int(corner["risky"]), min(top, len(self.risky())))
        if corner.get("listed") is not None:
            found["unusual"] = (int(corner["listed"]), len(self.listing()))
        return found

    def risky_note(self, rank: Any) -> str | None:
        """The dated change note a corner of the risky list carries wherever that list
        appears: what was changed and when, for one still watched or cleared after a
        change (Geoff, 2026-12-19: such a corner keeps its risky rank). A corner whose
        change only keeps its place (``noted``) has none here: its note is on the
        stand-out list, as before."""
        row = self.change(rank)
        return (
            changed.short(row) if row is not None and row.get("state") in changed.UNLISTED else None
        )

    def risky_notes(self) -> dict[int, str]:
        """``risky_note`` for every corner of the risky list that has one, by rank."""
        return {
            int(c["rank"]): note
            for c in self.risky()
            if (note := self.risky_note(c["rank"])) is not None
        }

    def school(self) -> dict[int, int]:
        """By intersection, the students at each weak corner kept for its school routes."""
        return {int(c["si"]): int(c["school"]) for c in self.corners if c.get("school")}

    def change(self, rank: Any) -> dict[str, Any] | None:
        """The listed change at the corner of ``rank``, if any."""
        try:
            corner = self.by_rank.get(int(rank))
        except TypeError, ValueError:
            return None
        return (corner or {}).get("change")

    def state(self, rank: Any) -> str | None:
        """``noted``, ``watching`` or ``cleared`` for a changed corner; else ``None``."""
        return (self.change(rank) or {}).get("state")


def _key(entry: Mapping[str, Any]) -> tuple[Any, ...]:
    """A map entry's or a state's corner: its intersection where known, else its streets
    and place."""
    si = entry.get("si")
    if isinstance(si, int) and not isinstance(si, bool):
        return ("si", si)
    return ("at", entry.get("n", entry.get("name")), entry.get("lat"), entry.get("lon"))


def _state_key(corner: Mapping[str, Any]) -> tuple[Any, ...]:
    return _key({"si": corner.get("si"), "n": corner.get("name"), **corner})


def risky_rows(table: pd.DataFrame, states: States) -> pd.DataFrame:
    """The ranking's corners (``ranking.read``'s table) on the risky list, in its order."""
    place = {c["rank"]: c["risky"] for c in states.risky()}
    if table.empty or "rank" not in table:
        return table.iloc[0:0]
    keep = table[table["rank"].isin(place)]
    order = keep["rank"].map(place)
    return keep.assign(_risky=order).sort_values("_risky").drop(columns="_risky")


def standout_rows(table: pd.DataFrame, states: States) -> pd.DataFrame | None:
    """``ranking.unusual``'s table as the states give it: the stand-out corners in order
    of extra crashes, each with its place on the risky list (``place``) and its extra
    crashes (``extra``); ``None`` when the ranking cannot say."""
    if not states.has_standouts:
        return None
    held = states.standouts()
    rows = table.set_index("rank", drop=False).loc[[c["rank"] for c in held]].copy()
    rows["place"] = [c["risky"] for c in held]
    rows["extra"] = pd.to_numeric(rows.expected_bike_crashes, errors="coerce") - pd.to_numeric(
        rows.background_bike_crashes, errors="coerce"
    )
    return rows.reset_index(drop=True)


def listing_rows(table: pd.DataFrame, states: States, watched: bool = False) -> pd.DataFrame | None:
    """The stand-out corners as the pages list them (``States.listing``), each row
    indexed by its place in order of extra crashes (from 0, ``ranking.unusual``'s index),
    with ``weak`` and ``school_trips`` where the corners were judged, its number on the
    list (``listed``, ``None`` off it) and its change (``change_state``, ``change``)."""
    base = standout_rows(table, states)
    if base is None:
        return None
    held = states.listing(watched)
    rows = base.loc[[c["standout"] - 1 for c in held]].copy()
    if states.judged:
        rows["weak"] = [bool(c.get("weak")) for c in held]
        rows["school_trips"] = [int(c.get("school", 0)) for c in held]
        # Unknown (no map) is NA, apart from none (SL-02).
        rows["severe"] = pd.array([c.get("severe") for c in held], dtype="Int64")
        rows["fatal"] = pd.array([c.get("fatal") for c in held], dtype="Int64")
    rows["listed"] = pd.array([c.get("listed") for c in held], dtype="Int64")
    rows["change_state"] = [(c.get("change") or {}).get("state") for c in held]
    rows["change"] = [c.get("change") for c in held]
    rows["street"] = [c.get("street") for c in held]
    return rows


def map_lists(
    states: States,
    standouts: Mapping[str, Any] | None,
    ranked: Sequence[Mapping[str, Any]] = (),
    years: tuple[int, int] | None = None,
) -> tuple[dict[str, Any] | None, list[dict[str, Any]]]:
    """The crash map's stand-out list and changed-corner marks, from the states.

    ``standouts`` is ``ranking.standouts``'s (every stand-out corner, in order of extra
    crashes) or a map's own list; ``ranked`` the risky list's ``ranking.markers``. The
    list keeps the corners the states list, in their order, numbered again: each weak
    one marked (``f``), its record (``w``) saying it has too few crashes to be sure, then
    how many were serious or fatal when any was (also ``sx``, for its list line), and
    one kept for its school routes with its students (``sd``) said too. A corner the
    states do not know is kept as it was, after the others. Each mark is ``s`` "risky"
    for a risky corner still watched or cleared (that list is the model's, which a
    change does not take a corner off: its pop-up says only what was changed and when),
    or "noted" or "watching" for a stand-out corner, with ``t`` its note; a cleared
    stand-out corner gets none."""
    marks: list[dict[str, Any]] = []
    for corner in ranked:
        row = states.change(corner.get("r"))
        note = states.risky_note(corner.get("r"))
        if row is not None and note is not None:
            marks.append(
                {
                    "lat": corner["lat"],
                    "lon": corner["lon"],
                    "n": corner.get("n", ""),
                    "s": "risky",
                    "m": str(row["month"]),
                    "t": note,
                }
            )
    if not standouts:
        return (dict(standouts) if standouts else None), marks
    known = {_state_key(c): c for c in states.standouts()}
    kept: list[tuple[tuple[float, ...] | None, dict[str, Any]]] = []
    for corner in standouts.get("c", []):
        state = known.get(_key(corner))
        if state is None:
            kept.append((None, dict(corner)))
            continue
        row = state.get("change")
        if row is not None and row.get("state") in ("noted", "watching"):
            marks.append(
                {
                    "lat": corner["lat"],
                    "lon": corner["lon"],
                    "n": corner.get("n", ""),
                    "s": row["state"],
                    "m": str(row["month"]),
                    "t": changed.note(row),
                }
            )
        if state.get("listed") is None:
            continue
        entry = {k: v for k, v in corner.items() if k not in ("f", "sd", "sx", "sn")}
        if state.get("weak"):
            said = few_crashes.severe_words(
                int(state.get("severe", 0)), int(state.get("fatal", 0)), int(corner["o"])
            )
            entry["w"] = ranking.weak_record(corner["o"], float(corner["t"]), years, said)
            entry["f"] = True
            if said:
                entry["sx"] = said
            if state.get("school"):
                entry["w"] += f" {ranking.school_words(state['school'])}."
                entry["sd"] = int(state["school"])
        if state.get("street"):
            entry["sn"] = [state["street"]["name"], *street_words(state["street"])]
        kept.append((_listing(state, states.order), entry))
    known_first = sorted(
        ((order, entry) for order, entry in kept if order is not None), key=lambda k: k[0]
    )
    listed = [entry for _, entry in known_first] + [e for order, e in kept if order is None]
    return dict(standouts) | {
        "c": [entry | {"c": n} for n, entry in enumerate(listed, start=1)]
    }, marks


# --- reading -----------------------------------------------------------------


def load(path: Path) -> States | None:
    """The corner states written beside the ranking at ``path``; ``None`` when there are
    none, and for a walking ranking, as those beside it are the biking one's. States
    decided from another ranking stop with ``StaleStates``."""
    file = path_for(path)
    try:
        held, ranked = file.stat(), path.stat()
    except FileNotFoundError:
        return None
    if ranking.walks(path):
        return None
    return _load(file, path, held.st_mtime_ns, held.st_size, ranked.st_mtime_ns, ranked.st_size)


@functools.lru_cache(maxsize=64)
def _load(file: Path, path: Path, *_stamps: int) -> States:
    data = json.loads(file.read_text())
    if data.get("format") != FORMAT:
        raise StaleStates(f"{file}: format {data.get('format')!r}; this code reads {FORMAT}")
    if (data.get("ranking") or {}).get("sha256") != digest(path):
        raise StaleStates(
            f"{file} was decided from another ranking than {path}: run the report step"
            " (python -m bike_safety_ca.report ... --ranking) again"
        )
    return States(data)


def check_inputs(
    states: States, file: Path, changes: Path, routes: Sequence[str] | None = None
) -> None:
    """Stop when the change file (``changes``) or the route studies (``routes``, when
    given) are not those the states at ``file`` were decided from."""
    notes = (states.data.get("street_notes") or {}).get("sha256")
    if notes != digest(file.parent / NOTES):
        raise StaleStates(f"{file} was decided from other street notes: run the report step again")
    held = (states.data.get("changes") or {}).get("sha256")
    if held != digest(changes):
        raise StaleStates(
            f"{file} was decided from another {changes.name} than {changes}: run the report"
            " step again"
        )
    if routes is not None and sorted(states.data.get("routes") or []) != sorted(routes):
        raise StaleStates(
            f"{file} was decided from the route studies {states.data.get('routes')}, not"
            f" {list(routes)}: run the report step again with --routes"
        )


def route_names(folders: Iterable[Path]) -> list[str]:
    """Route study folders as the file records them: their resolved paths."""
    return [str(Path(f).resolve()) for f in folders]


def schools_from(studies: Sequence[dict[str, Any]]) -> School:
    """``decide``'s ``school``: the students a school day on the route studies' modeled
    routes through each weak corner, for those heavily used by children
    (``facts.heavy_school``, as the city report counts them)."""

    def school(points: list[tuple[int, float, float]]) -> dict[int, int]:
        from bike_safety_ca.actions import facts  # it imports the site, which imports this

        uses = facts.route_use(studies, [(lat, lon) for _, lat, lon in points])
        return {
            si: facts.school_students(use)
            for (si, _, _), use in zip(points, uses, strict=True)
            if facts.heavy_school(use)
        }

    return school
