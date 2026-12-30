"""A city's pedestrian crashes, read from its walking map: the totals its page puts beside
the bike ones, and the intersections with more of them than similar intersections have.

Everything comes from the map the site publishes, so the page and the map cannot differ.
What a corner's crashes share and what is worth looking at are ``report.corner_clues``'.
"""

import json
import re
from collections import defaultdict
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from typing import Any

from bike_safety_ca.report import corner_clues
from bike_safety_ca.report.corner_clues import Shared, Source

SAY = {
    "dark": "{} after dark",
    "left": "the driver was turning left in {}",
    "turn": "the driver was turning in {}",
    "signal": "someone ran a light or stop sign in {}",
    "child": "{} involved someone 18 or under",
}
_USUAL = re.compile(r"would usually have ((?:about|under) [\d.,]+) over those years")
_YEARS = re.compile(r"(\d{4})(?:–(\d{4}))?")


@dataclass(frozen=True)
class Corner:
    number: int  # its place in the walking map's list
    name: str
    lat: float
    lon: float
    crashes: int
    fatal: int
    serious: int  # without the fatal ones
    words: str  # the map's own sentence on its record against similar intersections
    usual: str  # "about 4.1": what similar intersections average
    few: bool  # too few crashes to be sure
    beyond_chance: bool
    shared: tuple[Shared, ...] = ()
    changed: bool = False  # a street change is on record here, which the map describes
    change: str = ""  # its dated words
    # The cities across the city line, none named or not; ``None`` for a corner inside the city.
    across: tuple[str, ...] | None = None

    @property
    def boundary(self) -> bool:
        """On the city line, by the biking list's rule (``model.ranking.LINE_M``)."""
        return self.across is not None


@dataclass(frozen=True)
class Risky:
    """An intersection of the walking map's risky list, where the walking model expects the
    most pedestrian crashes."""

    number: int  # its place in the walking map's risky list
    site: int | None  # the intersection's number, which the city's bike ranking has too
    name: str
    lat: float
    lon: float
    crashes: int
    words: str  # the map's own sentences: the roads, the record and the estimate
    change: str = ""  # the map's dated note on a street change here
    shared: tuple[Shared, ...] = ()  # what its crashes share, as ``Corner.shared``
    few: bool = False  # what a corner of the other list can be: too few crashes to suggest from


@dataclass(frozen=True)
class Walking:
    years: tuple[int, int] | None  # those the list is of; None without a list
    crashes: int | None = 0  # inside the city; None where the map's crashes cannot be read
    fatal: int = 0
    serious: int = 0
    corners: tuple[Corner, ...] = ()
    notes: tuple[str, ...] = ()  # what the map tells its reader first
    risky: tuple[Risky, ...] = ()  # none where the city has too few crashes for the model

    @property
    def ranked(self) -> bool:
        """Whether the city has enough pedestrian crashes for its intersections to be compared."""
        return self.years is not None


def held(page: str, name: str) -> Any:
    """What a crash map's script holds under ``name``; None without it."""
    at = re.search(rf"\bconst\s+{name}\s*=\s*", page)
    if at is None:
        return None
    try:
        return json.JSONDecoder().raw_decode(page, at.end())[0]
    except ValueError:
        return None


def _span(said: object) -> tuple[int, int] | None:
    at = _YEARS.fullmatch(said) if isinstance(said, str) else None
    return (int(at[1]), int(at[2] or at[1])) if at else None


def severities(page: str) -> tuple[int, int, int]:
    """How many crashes the city had, by its crash map or walking map, and how many of them
    were fatal and serious. The map says so itself (``movement.in_town``), by the rule of
    the city's summary: recorded in the city and placed inside its outline, where the map
    shows it. A map drawn
    before it did is counted, without the crashes it marks as just outside (``eg``)."""
    town = held(page, "TOWN")
    if isinstance(town, dict):
        return sum(town.values()), town.get("1", 0), town.get("2", 0)
    crashes = held(page, "DATA") or []
    inside = [c["sv"] for c in crashes if c.get("la") and not c.get("eg")]
    return len(inside), inside.count("1"), inside.count("2")


def how_bad(fatal: int, serious: int) -> str:
    """ ", 26 fatal and 133 serious", to follow a count of crashes; nothing for neither."""
    said = [f"{n:,} {word}" for n, word in ((fatal, "fatal"), (serious, "serious")) if n]
    return f", {' and '.join(said)}" if said else ""


def read(page: str) -> Walking:
    """What a walking map holds. Its list's figures are taken as the map gives them."""
    crashes: list[Mapping[str, Any]] = held(page, "DATA") or []
    unusual = held(page, "UNUSUAL")
    listed = unusual if isinstance(unusual, dict) else {}
    years = _span(listed.get("y"))
    by: dict[int, list[Mapping[str, Any]]] = defaultdict(list)
    for crash in crashes:
        if crash.get("si") is not None and (
            years is None or years[0] <= int(crash.get("y") or 0) <= years[1]
        ):
            by[crash["si"]].append(crash)
    noted = {
        (c["lat"], c["lon"], c["n"]) for c in held(page, "CHANGED") or [] if c.get("s") == "noted"
    }
    changes = {
        (c["lat"], c["lon"], c["n"]): str(c.get("t") or "") for c in held(page, "CHANGED") or []
    }
    risky = tuple(
        Risky(
            number=c["c"],
            site=c.get("si"),
            name=c["n"],
            lat=c["lat"],
            lon=c["lon"],
            crashes=c["o"],
            words=c["w"],
            change=changes.get((c["lat"], c["lon"], c["n"]), ""),
            shared=_shared(by[c["si"]], c["o"]) if c.get("si") is not None else (),
        )
        for c in held(page, "RANKED") or []
    )
    corners = []
    for c in listed.get("c") or []:
        usual = _USUAL.search(c["w"])
        if usual is None:
            raise ValueError(f"walking map: no usual count for {c['n']}: {c['w']}")
        here = by[c["si"]]
        corners.append(
            Corner(
                number=c["c"],
                name=c["n"],
                lat=c["lat"],
                lon=c["lon"],
                crashes=c["o"],
                fatal=sum(x["sv"] == "1" for x in here),
                serious=sum(x["sv"] == "2" for x in here),
                words=c["w"],
                usual=usual[1],
                few=bool(c.get("f")),
                beyond_chance="Hard to explain by chance" in c["w"],
                shared=tuple(corner_clues.shared(here, walking=True)),
                changed=(c["lat"], c["lon"], c["n"]) in noted,
                change=changes.get((c["lat"], c["lon"], c["n"]), ""),
                # An empty list is a corner on the line with no neighbour named.
                across=tuple(c["l"]) if c.get("l") is not None else None,
            )
        )
    inside, fatal, serious = severities(page)
    return Walking(
        years=years,
        crashes=inside if isinstance(held(page, "DATA"), list) else None,
        fatal=fatal,
        serious=serious,
        corners=tuple(corners),
        notes=tuple(n for n in held(page, "REPORTING") or [] if isinstance(n, str)),
        risky=risky,
    )


def _shared(crashes: Sequence[Mapping[str, Any]], recorded: int) -> tuple[Shared, ...]:
    """What a risky intersection's crashes share, where the map holds just the crashes its
    list counts there."""
    return tuple(corner_clues.shared(crashes, walking=True)) if len(crashes) == recorded else ()


def look(corner: Corner | Risky, control: str = "") -> list[tuple[str, Source | None]]:
    """What is worth looking at for each pattern said; nothing from too few crashes."""
    if corner.few:
        return []
    ways = (
        corner_clues.walking_look(p.key, control) for p in corner_clues.strongest(corner.shared)
    )
    return [way for way in ways if way]
