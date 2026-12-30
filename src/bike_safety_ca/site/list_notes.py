"""The lines a city page puts over a list of intersections, or under one of a route study's
places, to say what to do next: which place is the first not yet changed, who decides on
the road, and what the study found would help there."""

import math
from collections.abc import Mapping, Sequence
from typing import Any, NamedTuple

from bike_safety_ca.site import route_links
from bike_safety_ca.site.city_streets import Site, plain

STATE, COUNTY = "a state highway", "a county expressway"
# A route study's changes (its Barriers result), as the study describes what it tried.
CHANGES = {
    "signal": "A signal or crossing beacon",
    "crosswalk": "A marked crosswalk",
    "sidewalk": "A sidewalk",
    "bike_lane": "A protected bike lane",
}
NEAR_M = 40  # a study's place is an intersection's own within this many metres of it


class Row(NamedTuple):
    """One row of a list, as these lines need it."""

    number: int
    name: str
    changed: bool  # a street change is on record there
    owner: str = ""  # ``build.road_owner``: who else runs a road there


def _numbers(numbers: Sequence[int]) -> str:
    """ "Number 3 is", "Numbers 1, 2 and 5 are"."""
    if len(numbers) == 1:
        return f"Number {numbers[0]} is"
    return f"Numbers {', '.join(map(str, numbers[:-1]))} and {numbers[-1]} are"


def first_unchanged(rows: Sequence[Row]) -> str:
    """Where the first places of a list have had a street change already, which is the first
    that has none on record; "" where that is the first of all."""
    done = next((i for i, row in enumerate(rows) if not row.changed), len(rows))
    if not done:
        return ""
    if done == len(rows):
        return "Every intersection shown here has a street change on record."
    first = "The first" if done == 1 else f"The first {done}"
    row = rows[done]
    return (
        f"{first} on this list already {'has' if done == 1 else 'have'} a street change on"
        f" record. The first without one is number {row.number}, {row.name}."
    )


def who_decides(rows: Sequence[Row]) -> str:
    """Who decides on the roads of a list that the city does not run, by the rows that are
    on one; "" for none. The county expressways we know are all Santa Clara County's."""
    on = {kind: [r.number for r in rows if kind in r.owner] for kind in (STATE, COUNTY)}
    said = []
    if on[STATE]:
        said.append(f"{_numbers(on[STATE])} on {STATE}, where Caltrans decides on changes.")
    if on[COUNTY]:
        said.append(f"{_numbers(on[COUNTY])} on {COUNTY}, where Santa Clara County decides.")
    return " ".join(said)


def found_to_help(place: Mapping[str, Any], study: Mapping[str, Any], students: bool) -> str:
    """What the study found would help at one of its priority places: the change it tried
    at that very place, for that way of getting about; "" where the place's name is on
    either list twice, as it could be another place. ``students``: the study counts
    students, whose number is said; the figures of the others read as far more people."""

    def key(entry: Mapping[str, Any]) -> tuple[str, str]:
        return str(entry.get("mode", "")), str(entry.get("where", "")).casefold()

    here = key(place)
    tried = [c for c in study.get("changes", []) if key(c) == here]
    if len(tried) != 1 or sum(key(p) == here for p in study.get("priority", [])) != 1:
        return ""
    n, what = float(tried[0].get("people_helped") or 0), CHANGES.get(tried[0].get("change", ""))
    if what is None or not route_links.count(n):
        return ""
    whom = f" about {route_links.rounded(n):,} students" if students else ""
    return f"{what} here would help{whom}, by the study's estimate."


def _way(street: str) -> str:
    """The compass word a street's name starts with, "" for none."""
    return street[: len(street) - len(plain(street))].strip().casefold()


def site_of(place: Mapping[str, Any], sites: Mapping[int, Site]) -> int | None:
    """The number of the intersection a study's crossing is: the nearest one, within
    ``NEAR_M``, if it has every street the study names there; ``None`` for a stretch of
    street, or where that is not certain."""
    at, where = place.get("at"), str(place.get("where", ""))
    if not str(place.get("tag", "")).startswith("C") or not at or " near " in where:
        return None
    lat, lon = at

    def metres(site: Site) -> float:
        across = (site.lon - lon) * math.cos(math.radians(lat))
        return math.hypot(site.lat - lat, across) * 111_195

    if not sites:
        return None
    number = min(sites, key=lambda n: metres(sites[n]))
    if metres(sites[number]) > NEAR_M:
        return None
    ways: dict[str, set[str]] = {}
    for street in sites[number].streets.split(" / "):
        ways.setdefault(plain(street), set()).add(_way(street))
    named = [s for part in where.split(", ") for s in part.split(" and ")]

    def there(street: str) -> bool:
        """The street, whose compass word one of the two names can leave out."""
        held = ways.get(plain(street), set())
        return bool(held) and (not _way(street) or "" in held or _way(street) in held)

    return number if len({plain(s) for s in named}) > 1 and all(map(there, named)) else None


def crashes_here(n: int, years: tuple[int, int] | None, walking: bool) -> str:
    """ "3 pedestrian crashes on record here in 2015–2026."; "" for none."""
    if not n or years is None:
        return ""
    kind = "pedestrian" if walking else "bike"
    said = f"{n} {kind} crash{'' if n == 1 else 'es'} on record here"
    return f"{said} in {years[0]}–{years[1]}."
