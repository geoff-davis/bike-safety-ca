"""The most common violation at a corner, for its page (``corner_parts.common``): the one
police recorded, with who committed it, in far more of the corner's bike crashes than at the
city's other intersections.

Only crashes that also involved a driver count. They are grouped by the recorded cause and
the side at fault, a driver or a cyclist, on the same terms for both. A crash with nobody at
fault, or both sides, is in no group, and one whose cause names no violation (``WORDS`` lacks
it) is in none that can be said; both still count among the corner's crashes.
"""

import json
from collections import Counter
from collections.abc import Iterable, Mapping
from html import escape as e
from pathlib import Path
from typing import Any, NamedTuple

from scipy.stats import binom

from bike_safety_ca.report import codes, keys

LEAST, CHANCE = 4, 0.01  # crashes in the group, and the chance of so many by luck
NOTES = Path("site/violation_notes.json")  # what is said of one corner's violation, sourced
DRIVER, CYCLIST = "driver", "cyclist"
SIGNALS = codes.CAUSES["12"]
PARKED = keys.MOVEMENT["parked"]

# What follows "Police recorded", by the map's cause and the side at fault. "Other hazardous
# violation", "Other than driver" and "Other / unknown" are left out: they name no violation.
_SAME = {
    codes.CAUSES["03"]: "the {} going too fast for conditions",
    codes.CAUSES["07"]: "the {} changing lanes unsafely",
    codes.CAUSES["08"]: "an improper turn by the {}",
    codes.CAUSES["09"]: "the {} not yielding the right of way",
    codes.CAUSES["10"]: "the {} not yielding to a pedestrian",
    codes.CAUSES["12"]: "the {} running a light or stop sign",
    codes.CAUSES["21"]: "the {} starting or backing up unsafely",
}
WORDS = {
    **{(cause, side): say.format(side) for cause, say in _SAME.items() for side in (DRIVER, CYCLIST)},
    (codes.CAUSES["05"], DRIVER): "the driver on the wrong side of the road",
    (codes.CAUSES["05"], CYCLIST): "the cyclist riding on the wrong side of the road",
    (codes.DOOR, DRIVER): "a driver or passenger opening a door into the cyclist’s path",
}  # fmt: skip

Group = tuple[str, str]  # the cause and the side at fault


class Violation(NamedTuple):
    """A violation said of a corner: in ``has`` of its ``crashes`` with a driver, and in the
    ``share`` of such crashes at the city's other intersections."""

    cause: str
    side: str
    has: int
    crashes: int
    share: float


def group(crash: Mapping[str, Any]) -> Group | None:
    """A crash's recorded cause and the side at fault ("" for neither or both); None for one
    that is not between a cyclist and a driver. A parked vehicle has nobody driving it, so
    it counts only when it is at fault, as when someone in it opened a door."""
    parties = crash.get("p") or []
    cyclists = [p for p in parties if p.get("k") == codes.BICYCLE]
    drivers = [
        p
        for p in parties
        if p.get("k") in (codes.CAR, codes.MOTORCYCLE, codes.OTHER)
        and (p.get("f") or p.get("m") != PARKED)
    ]
    if not cyclists or not drivers:
        return None
    sides = [
        side
        for side, held in ((DRIVER, drivers), (CYCLIST, cyclists))
        if any(p.get("f") for p in held)
    ]
    return str(crash.get("cause") or ""), sides[0] if len(sides) == 1 else ""


def tally(crashes: Iterable[Mapping[str, Any]]) -> Counter[Group]:
    """How many of the crashes with a driver are in each group."""
    return Counter(found for crash in crashes if (found := group(crash)) is not None)


def commonest(here: Counter[Group], others: Counter[Group]) -> Violation | None:
    """The largest group at a corner that is said: ``LEAST`` crashes or more, and a chance
    under ``CHANCE`` of so many at the share it has at the city's other intersections
    (``others``; one-sided binomial test). A violation the others lack is taken to be in one
    more crash than they have, so a few crashes elsewhere do not make it certain."""
    crashes, total = here.total(), others.total()
    if not total:
        return None
    found = []
    for key, has in here.items():
        if key not in WORDS or has < LEAST:
            continue
        chance = float(binom.sf(has - 1, crashes, max(others[key] / total, 1 / (total + 1))))
        if chance < CHANCE:
            found.append((-has, chance, key))
    if not found:
        return None
    has, _, key = min(found)
    return Violation(*key, -has, crashes, others[key] / total)


def note(city: str, corner: str, found: Violation, path: Path = NOTES) -> str:
    """What is said after the line at this corner, with its source, or nothing: only for the
    violation it was written about."""
    held = json.loads(path.read_text()) if path.exists() else {}
    about = held.get(city, {}).get(corner)
    if not about or (about["cause"], about["side"]) != (found.cause, found.side):
        return ""
    return f' {e(about["says"])} (<a href="{e(about["url"])}">{e(about["source"])}</a>)'


def line(found: Violation, city: str, rate: str, said: str = "") -> str:
    """The list item: ``rate`` is the city's share in words, ``said`` the corner's ``note``.
    The crashes are said to be those with a driver: the page's own count has the others too."""
    of = f"all {found.has}" if found.has == found.crashes else f"{found.has} of {found.crashes}"
    return (
        f"<li>Police recorded {WORDS[found.cause, found.side]} in {of} crashes with a driver."
        f" At {e(city)}’s other intersections it is {rate}.{said}</li>"
    )
