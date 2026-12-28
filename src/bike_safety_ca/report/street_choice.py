"""Which street a party was on, where a report gives only a compass word.

A police report says each party was heading north, south, east or west.  At an
intersection of diagonal streets the nearest direction is close to a coin flip: officers do
not use the nearest direction, they use each street's usual pair of words.  Market Street
in San Francisco runs northeast and reports call it east and west.

So a street's habit is learned from the records themselves, without knowing any party's
street beforehand (``votes``), and read near the place in question, since streets bend
(``Habits.habit``).  At an intersection the party is put on the one street whose habit has
their word (``by_habit``), then on that street's leg nearest the word (``leg``), and stays on it where
no leg is near the word.  Where the evidence does not single out a street, a named street is
taken before an unnamed way (``settled``); else nothing is chosen here and the caller keeps
the nearest street.

The rule is for places whose reports give four compass points.  ``checks.street_choice``
scores it against the street the officer wrote, where the records have one.
"""

from __future__ import annotations

from collections.abc import Callable, Mapping, Sequence
from pathlib import Path
from typing import Any

import geopandas as gpd
import numpy as np
import pandas as pd
from shapely.geometry import Point

from bike_safety_ca.report.street_match import same_street
from crash_corners import standard
from crash_corners.io import crs_tag
from crash_corners.names import StreetKeys, StreetNames

NORTH_SOUTH, EAST_WEST = "NS", "EW"
WITHIN_M = 800.0  # a street's habit at a place is read from the votes this near
LEAN = 1.2  # how far the votes must lean one way: (ns - ew) / sqrt(ns + ew + 1)
LEG_WITHIN_DEG = 75.0  # a party is put on a leg of the chosen street only this near their word
NEAREST_WITHIN_DEG = 50.0  # the nearest street is taken this near (``movement.SNAP_WITHIN_DEG``)
# A party doing one of these may have come out of a driveway or a lot: left on an unnamed way.
FROM_A_DRIVEWAY = frozenset({"entering traffic", "backing", "parking"})
WORDS = {"N": 0.0, "E": 90.0, "S": 180.0, "W": 270.0}


def key_of(raw: Any, names: StreetKeys) -> str:
    """The key of the street a name belongs to ("" for none), as intersections are named."""
    if not isinstance(raw, str) or not raw.strip():
        return ""
    return names.corridor(raw) if isinstance(names, StreetNames) else names.street_key(raw)


def axis(heading: Any) -> str | None:
    """North or south, east or west, for a heading that is one of the four compass points."""
    if heading is None or pd.isna(heading):
        return None
    return {0.0: NORTH_SOUTH, 180.0: NORTH_SOUTH, 90.0: EAST_WEST, 270.0: EAST_WEST}.get(
        float(heading) % 360
    )


def off(a: float, b: float) -> float:
    """The angle between two bearings, 0 to 180."""
    return abs((a - b + 180) % 360 - 180)


def votes(crashes: gpd.GeoDataFrame, parties: pd.DataFrame, names: StreetKeys) -> pd.DataFrame:
    """Each piece of evidence for a street's habit: ``street`` (its key), ``ns`` (true for
    north or south), ``x``, ``y`` and ``crash_id``.

    ``crashes`` and ``parties`` are the standard tables, every road user in them.  One vote:

    - a party with a four-point heading in a crash the report does not put at an
      intersection, for the crash's own street: there is only one street to be on;
    - the word that places a crash from its cross street ("50 feet east of 5th Street",
      ``placed_toward``), for the crash's own street, once for the crash;
    - a party with a four-point heading and a street of their own in the report, for that
      street.

    A party whose own street is the crash's votes once for it, not twice.  A crash with no
    point votes all the same: it counts toward the street's habit over the whole table.  A
    second report of a crash (``duplicate_of``) has no vote: it would be the crash's own
    evidence under another id.
    """
    if "duplicate_of" in crashes:
        crashes = crashes[crashes.duplicate_of.isna()]
    crash = pd.DataFrame(
        {
            "crash_id": crashes.crash_id.to_numpy(),
            "own": [key_of(name, names) for name in crashes.street],
            "mid_block": ~crashes.at_intersection.fillna(False).to_numpy(bool),
            "x": crashes.geometry.x.to_numpy(),
            "y": crashes.geometry.y.to_numpy(),
        }
    )
    found = []
    if "placed_toward" in crashes:
        word = crashes.placed_toward.map(WORDS).map(axis).to_numpy()
        placed = crash.assign(axis=word, street=crash.own)
        found.append(placed[placed.axis.notna()])
    people = parties[["crash_id"]].assign(axis=parties.heading.map(axis).to_numpy())
    people["said"] = [key_of(name, names) for name in parties.street] if "street" in parties else ""
    people = people[people.axis.notna()].merge(crash, on="crash_id")
    along = people[people.mid_block].assign(street=lambda rows: rows.own)
    stated = people[people.said.ne("") & ~(people.mid_block & people.said.eq(people.own))]
    found += [along, stated.assign(street=stated.said)]
    out = pd.concat([part[["street", "axis", "x", "y", "crash_id"]] for part in found])
    out = out[out.street.ne("")]
    return out.assign(ns=out.axis.eq(NORTH_SOUTH)).drop(columns="axis").reset_index(drop=True)


class Habits:
    """Each street's usual pair of compass words, near a place and over the whole table."""

    def __init__(self, evidence: pd.DataFrame) -> None:
        self.streets: dict[str, tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]] = {}
        for street, rows in evidence.groupby("street", sort=False):
            self.streets[str(street)] = (
                rows.x.to_numpy(float),
                rows.y.to_numpy(float),
                rows.ns.to_numpy(bool),
                rows.crash_id.astype(str).to_numpy(),
            )
        self.known: dict[tuple[str, int, int], str | None] = {}

    @staticmethod
    def _lean(ns: int, ew: int) -> str | None:
        lean = (ns - ew) / np.sqrt(ns + ew + 1)
        return NORTH_SOUTH if lean >= LEAN else EAST_WEST if lean <= -LEAN else None

    def habit(self, street: str, x: float, y: float, without: str | None = None) -> str | None:
        """``NS``, ``EW`` or None for ``street`` at a point: from the votes within
        ``WITHIN_M`` where they lean clearly, else from every vote for the street.
        ``without`` leaves one crash's votes out (the test hides a party's own crash)."""
        if street not in self.streets:
            return None
        place = (street, round(x), round(y))
        if without is None and place in self.known:
            return self.known[place]
        xs, ys, ns, crash = self.streets[street]
        kept = crash != without if without is not None else np.ones(len(ns), dtype=bool)
        near = kept & (np.hypot(xs - x, ys - y) <= WITHIN_M)
        found = self._lean(int((near & ns).sum()), int((near & ~ns).sum()))
        if found is None:
            found = self._lean(int((kept & ns).sum()), int((kept & ~ns).sum()))
        if without is None:
            self.known[place] = found
        return found


def by_habit(word: str, streets: Sequence[str], habit: Callable[[str], str | None]) -> str | None:
    """The street a party with ``word`` (``NS`` or ``EW``) was on, of an intersection's
    named streets, or None where their habits do not single one out.

    The one street whose habit has the word.  Failing that, at an intersection of two
    named streets where one's habit is the other pair of words and the other's is not
    known, the one not known: the party was not on the street that is never called that.
    """
    habits = {street: habit(street) for street in dict.fromkeys(streets)}
    fits = [street for street, has in habits.items() if has == word]
    if len(fits) == 1:
        return fits[0]
    unknown = [street for street, has in habits.items() if has is None]
    if not fits and len(habits) == 2 and len(unknown) == 1:
        return unknown[0]
    return None


def leg(street: str, legs: Sequence[tuple[float, str | None]], heading: float) -> float | None:
    """The direction of travel along ``street`` nearest ``heading``, if one is within
    ``LEG_WITHIN_DEG``.  ``legs`` are the directions of travel into the place with each
    one's street."""
    ways = [(off(way, heading), way) for way, name in legs if name == street]
    if not ways:
        return None
    apart, way = min(ways)
    return way if apart <= LEG_WITHIN_DEG else None


def at_corner(
    heading: float,
    legs: Sequence[tuple[float, str | None]],
    said: str,
    habit: Callable[[str], str | None],
) -> tuple[float | None, str]:
    """A party's direction of travel into an intersection, and what decided it.

    ``legs`` are the directions of travel into the intersection, with each one's street.
    ``said`` is the key here of the street the report gives the party, however the report
    writes it (``street_match.same_street``; "" for none).  In order:
    that street, if it is one of the streets there (``"report"``); the street the habits
    single out (``"habit"``); else nothing (``None, ""``), and the caller keeps the nearest
    street.  A street none of whose legs is within ``LEG_WITHIN_DEG`` of the heading
    decides nothing.
    """
    word = axis(heading)
    if word is None:
        return None, ""
    named = [name for _, name in legs if name]
    if said and said in named:
        way = leg(said, legs, heading)
        if way is not None:
            return way, "report"
    chosen = by_habit(word, named, habit)
    if chosen is not None:
        way = leg(chosen, legs, heading)
        if way is not None:
            return way, "habit"
    return None, ""


def settled(
    heading: float,
    legs: Sequence[tuple[float, str | None]],
    said: str,
    habit: Callable[[str], str | None],
    doing: str | None,
) -> tuple[float | None, str, str | None]:
    """``at_corner`` and two rules for what it leaves to the nearest street, with the key of
    the street decided on.

    A tie goes to the first way by the leg's bearing out of the intersection, whatever the
    order of ``legs``.

    ``"ended"``: the habits single out a street, but no way into the intersection along it is
    near the word, mostly because it ends there or is one-way.  The party stays on it, going
    the way along it nearest the word, which is then most often out of the intersection.
    Where it is the street the report gives them, that is what decided it: ``"report"``.

    ``"named"``: the nearest way has no name (a driveway, an alley), or no way is near enough
    to be taken.  The party is put on the nearest named street within ``LEG_WITHIN_DEG``,
    unless ``doing``, the recorded movement, is one of ``FROM_A_DRIVEWAY``.
    """
    way, how = at_corner(heading, legs, said, habit)
    word = axis(heading)
    if way is not None or word is None or not legs:
        return way, how, dict(legs).get(way) if way is not None else None
    legs = sorted(legs, key=lambda leg: (leg[0] + 180) % 360)
    picked = by_habit(word, [name for _, name in legs if name], habit)
    if picked is not None:
        along = [w for w, name in legs if name == picked]
        both = along + [(w + 180) % 360 for w in along]
        return (
            min(both, key=lambda w: off(w, heading)),
            "report" if picked == said else "ended",
            picked,
        )
    apart, nearest = min(((off(w, heading), name) for w, name in legs), key=lambda leg: leg[0])
    if (nearest and apart <= NEAREST_WITHIN_DEG) or doing in FROM_A_DRIVEWAY:
        return None, "", None
    named = [(w, name) for w, name in legs if name and off(w, heading) <= LEG_WITHIN_DEG]
    if not named:
        return None, "", None
    way, street = min(named, key=lambda leg: off(leg[0], heading))
    return way, "named", street


def mid_block(
    heading: float, ways: Sequence[tuple[float, str | None]], streets: Sequence[str]
) -> float | None:
    """A party's direction of travel away from intersections: along the first of
    ``streets`` (the party's own in the report, then the crash's) that is among the streets
    near the point and has one of its two directions within ``LEG_WITHIN_DEG``."""
    if axis(heading) is None:
        return None
    named = {name for _, name in ways if name}
    for street in streets:
        way = leg(street, ways, heading) if street and street in named else None
        if way is not None:
            return way
    return None


HIGHWAY_PATROL, NO_AGENCY = "CHP", "none"  # in place of a code, as ``agencies`` groups them


def agencies(codes: pd.Series) -> pd.Series:
    """The agency each report's code stands for: every Highway Patrol office (a code that
    starts with 9) is one agency, and a report with no code is of ``NO_AGENCY``."""
    code = codes.astype("string").str.strip()
    group = code.mask(code.str.startswith("9", na=False), HIGHWAY_PATROL)
    return group.fillna(NO_AGENCY).replace("", NO_AGENCY)


def reporting(folder: Path, crs: str) -> dict[str, str]:
    """The agency that wrote each report in the merged crash table, by ``crash_id``."""
    wrote = pd.read_parquet(
        folder / f"crashes_merged_{crs_tag(crs)}.parquet",
        columns=["merged_id", "reporting_agency"],
    )
    return dict(zip(wrote.merged_id.astype(str), agencies(wrote.reporting_agency), strict=True))


def by_agency(evidence: pd.DataFrame, agency: dict[str, str]) -> pd.DataFrame:
    """``votes`` with each street's key made one agency's: ``<agency>|<street>``."""
    wrote = evidence.crash_id.astype(str).map(agency).fillna(NO_AGENCY)
    return evidence.assign(street=wrote + "|" + evidence.street)


class Chooser:
    """The direction of travel of each party on the crash map, and what decided it.

    A street's habit is learned from the reports of one agency and read for that agency's
    reports alone, with the crash's own votes left out, as ``checks.street_choice`` tests it.
    ``agency`` is the agency of each crash by ``crash_id`` (see ``agencies``)."""

    def __init__(self, evidence: pd.DataFrame, agency: dict[str, str], names: StreetKeys) -> None:
        self.habits = Habits(by_agency(evidence, agency))
        self.agency, self.names = agency, names

    def choose(
        self,
        crash: Any,
        ways: Sequence[tuple[float, str | None]],
        corner: Point | None,
        mapped: Mapping[str, Sequence[str]],
        party: Any,
    ) -> tuple[float | None, str]:
        """The direction of travel (None: not settled) and what decided it, ``"report"``,
        ``"habit"``, ``"ended"`` or ``"named"`` (``settled``).  ``ways`` are the directions of travel at the crash with each one's
        street, and ``corner`` is the intersection's point (None away from one): a habit is
        read near it, as the check does.  ``mapped``: the names the map writes for those
        streets (``Bearings.names_at``)."""
        if axis(party.heading) is None:
            return None, ""
        heading, there = float(party.heading), [name for _, name in ways]

        def here(raw: Any) -> str:
            return same_street(raw, key_of(raw, self.names), there, self.names, mapped)

        said = here(getattr(party, "street", None))
        if corner is None:
            way = mid_block(heading, ways, [said, here(crash.street)])
            return way, "" if way is None else "report"
        wrote, at = self.agency.get(str(crash.crash_id), NO_AGENCY), corner
        doing = getattr(party, "movement", None)
        way, how, _ = settled(
            heading,
            ways,
            said,
            lambda name: self.habits.habit(
                f"{wrote}|{name}", at.x, at.y, without=str(crash.crash_id)
            ),
            None if pd.isna(doing) else str(doing),
        )
        return way, how


def chooser(folder: Path, crs: str, names: StreetKeys) -> Chooser | None:
    """The ``Chooser`` for the crash tables in ``folder``, learned from every crash in them;
    None for tables made before the merge step kept each party's street."""
    if not (folder / f"{standard.PARTIES}.parquet").exists():
        return None
    crashes, parties = standard.read(folder, crs)
    if "street" not in parties:
        return None
    return Chooser(votes(crashes, parties, names), reporting(folder, crs), names)
