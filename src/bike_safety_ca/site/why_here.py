"""The words for why a stand-out corner is on a city page's list, and what is worth looking
at there. What its crashes share, the bar for saying so and the remedies are
``report.corner_clues``', which the city reports use too.
"""

import json
import re
from collections import defaultdict
from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Any

from bike_safety_ca.report import corner_clues
from bike_safety_ca.report.corner_clues import Shared, Source

STUDENTS = 50  # fewer a day than this are not said
SIGNALS = Path("site/signals.json")  # the street map's, by ``site.signals``
SIGNAL_LISTS = Path("site/signal_lists.json")  # and the cities' own, kept apart from it
SIGNS = Path("site/street_signs.json")  # written by ``site.street_signs``
_DATA = re.compile(r"\bconst\s+DATA\s*=\s*")
SAY = {
    "dark": "{} after dark",
    "left": "the other vehicle was turning left in {}",
    "right": "the other vehicle was turning right in {}",
    "same": "the other vehicle was going the same way in {}",
    "cross": "the other vehicle came from the cyclist’s left or right, across their path, in {}",
    "signal": "someone ran a light or stop sign in {}",
    "child": "{} involved someone 18 or under",
}
# Said once above the list, where any corner on it has no "Worth looking at".
UNSUGGESTED = "Where nothing is suggested, start with the police reports and a visit."


def patterns(page: str, years: tuple[int, int] | None = None) -> dict[int, list[Shared]]:
    """What each intersection's crashes on a crash map share, by its number there: those in
    ``years``, which its count is of, where the ranking says them."""
    at = _DATA.search(page)
    held = json.JSONDecoder().raw_decode(page[at.end() :])[0] if at else []
    by: dict[int, list[Mapping[str, Any]]] = defaultdict(list)
    for crash in held:
        inside = years is None or years[0] <= int(crash.get("y") or 0) <= years[1]
        if crash.get("si") is not None and inside:
            by[crash["si"]].append(crash)
    return {si: corner_clues.shared(crashes) for si, crashes in by.items()}


def settle(mapped: str, listed: str, doubtful: bool = False, complete: bool = False) -> str:
    """Whether a corner has a signal, from the street map and the city's own list: "signal",
    "none", "unsure" where they differ, or "" where they do not settle it. ``doubtful``:
    somebody has doubted the street map there, so that the list must agree. ``complete``: the
    list is known to be good enough to say, with the street map, that there is no signal."""
    if listed == "signal":  # a city lists its own signals, which the map can lack
        return "signal"
    if mapped == "signal":
        return "unsure" if listed == "none" else "" if doubtful else "signal"
    return corner_clues.NO_SIGNAL if complete and mapped == listed == "none" else ""


def controls(
    city: str, path: Path = SIGNS, signals: Path = SIGNALS, lists: Path = SIGNAL_LISTS
) -> dict[str, str]:
    """ "signal", "none" (no signal) or "stops", or "none+stops", for each corner of a city,
    by name. "stops" is from the street map (``SIGNS``), where nobody has found it doubtful;
    "signal" from there, from its signals (``SIGNALS``) or from the city's own list
    (``SIGNAL_LISTS``), which are only put together here. A corner they differ on, or that is
    to be left out, has no signal and no lack of one."""
    signs, street, own = (json.loads(p.read_text()) if p.exists() else {} for p in (path, signals, lists))  # fmt: skip
    doubtful = signs.get("doubtful", {}).get(city, {})
    found = {k: v for k, v in signs.get("corners", {}).get(city, {}).items() if k not in doubtful}
    mapped, listed = (held.get("corners", {}).get(city, {}) for held in (street, own))
    complete = bool(own.get("cities", {}).get(city, {}).get("complete"))
    left_out = own.get("leave_out", {}).get(city, [])
    for name in mapped.keys() | listed.keys() | set(left_out):
        before = found.get(name)
        state = settle(mapped.get(name, ""), listed.get(name, ""), name in doubtful, complete)
        if name in left_out:
            state = "unsure"
        if state == "signal":
            found[name] = "signal"
        elif state and before == "signal":
            del found[name]
        elif state == corner_clues.NO_SIGNAL:
            found[name] = f"{state}+stops" if before else state
    return found


def signal_credit(city: str, lists: Path = SIGNAL_LISTS) -> str:
    """Who to credit for what a page of the city says of a traffic signal: the street map
    and, where we use it, the city's own list."""
    held = json.loads(lists.read_text()).get("cities", {}) if lists.exists() else {}
    own = held.get(city, {}).get("credit")
    return f"Traffic signals: © OpenStreetMap contributors (ODbL){f'; {own}' if own else ''}."


def _of(p: Shared) -> str:
    said = f"all {p.has}" if p.has == p.known else f"{p.has} of the {p.known}"
    if p.known != p.crashes:
        # A movement can be on record without the way the vehicle came from, which "same" and
        # "cross" need: those are of the crashes where that is known.
        said += {
            "dark": " with the light on record",
            "signal": " with a cause on record",
            "same": " where that is known",
            "cross": " where that is known",
        }.get(p.key, " with a movement on record")
    return said + (" were" if p.key == "dark" else "")


def count(crashes: int, severe: int, fatal: int, similar: str, kind: str = "bike") -> str:
    """The main reason a corner is listed: "9 bike crashes, 1 serious, where similar
    corners average about 1.7." (``severe`` counts the fatal ones too.)"""
    said = f"{crashes} {kind} crash{'' if crashes == 1 else 'es'}"
    said += "".join(
        f", {n} {word}" for n, word in ((fatal, "fatal"), (severe - fatal, "serious")) if n > 0
    )
    return f"{said}, where similar corners average {similar}."


def why(found: Sequence[Shared], say: Mapping[str, str] = SAY) -> str:
    """What the corner's crashes share. ``say`` has the
    words for each pattern (``walking_corners.SAY`` for pedestrian crashes)."""
    said = "; ".join(say[p.key].format(_of(p)) for p in corner_clues.strongest(found))
    return f"{said[0].upper()}{said[1:]}." if said else ""


def school(students: float, walking: bool) -> str:
    """How many students a school route study has going through a corner in one mode, from
    ``STUDENTS`` a day, as finely as its model can say; "" for fewer."""
    if round(students) < STUDENTS:
        return ""
    from bike_safety_ca.site import route_links  # it imports the site build, which imports this

    return (
        f"An estimated {route_links.rounded(students):,} students a school day"
        f" would {'walk' if walking else 'bike'} through on the way to school."
    )


def look(found: Sequence[Shared], control: str = "") -> list[tuple[str, Source | None]]:
    """What is worth looking at for each pattern said."""
    ways = (corner_clues.look(p.key, control) for p in corner_clues.strongest(found))
    return [way for way in ways if way]
