"""What a listed corner's bike or pedestrian crashes share, and what is worth looking at because of it.

The one rule and the one set of words for the city pages (``site.why_here``) and the city
reports: change either here, never in a page or a report. A pattern is said when ``LEAST``
or more of a corner's crashes, and ``SHARE`` of those where it is on record, have it.
"""

import re
from collections.abc import Iterable, Mapping, Sequence
from typing import Any, NamedTuple

LEAST, SHARE = 3, 0.40


class Source(NamedTuple):
    short: str
    title: str
    url: str


class Shared(NamedTuple):
    """A pattern a corner's crashes share: ``has`` of the ``known`` crashes with it on
    record, of ``crashes`` in all."""

    key: str
    has: int
    known: int
    crashes: int


_FHWA = "https://highways.dot.gov/"
LPI = Source(
    "FHWA",
    "FHWA, Leading Pedestrian Interval",
    _FHWA + "sites/fhwa.dot.gov/files/Leading_Pedestrian_Interval_1.pdf",
)
TOOLBOX = Source(
    "FHWA",
    "FHWA pedestrian countermeasure toolbox",
    _FHWA
    + "safety/pedestrian-bicyclist/safety-countermeasures/"
    + "toolbox-countermeasures-and-their-potential",
)
LIGHT = Source("FHWA", "FHWA, Lighting", _FHWA + "safety/proven-safety-countermeasures/lighting")
YELLOW = Source(
    "FHWA",
    "FHWA, Yellow Change Intervals",
    _FHWA + "safety/proven-safety-countermeasures/yellow-change-intervals",
)
CROSSINGS = Source(
    "FHWA",
    "FHWA, Improving Intersections for Pedestrians and Bicyclists",
    _FHWA + "sites/fhwa.dot.gov/files/2022-06/fhwasa22017.pdf",
)
LANES = Source(
    "FHWA",
    "FHWA, Proven Safety Countermeasures booklet",
    _FHWA + "sites/fhwa.dot.gov/files/Proven%20Safety%20Countermeasures%20Booklet.pdf",
)
# Read 2026-12-29. "Turning Movements": a signal phase of its own takes bicyclists out of the
# way of turning drivers, and a short weave makes them turn slowly. "Forms of Separation": a
# buffer of 3 feet or more "to allow for the opening of doors".
_LANE_GUIDE = (
    "https://www.fhwa.dot.gov/environment/bicycle_pedestrian/publications/separated_bikelane_pdg/"
)
TURNS = Source(
    "FHWA",
    "FHWA, Separated Bike Lane Planning and Design Guide: turning movements",
    _LANE_GUIDE + "page10.cfm",
)
DOORS = Source(
    "FHWA",
    "FHWA, Separated Bike Lane Planning and Design Guide: forms of separation",
    _LANE_GUIDE + "page08.cfm",
)
PARKING = Source(
    "state parking rule",
    "California Driver’s Handbook",
    "https://www.dmv.ca.gov/portal/handbook/california-driver-handbook/navigating-the-roads-cont1/",
)

# The patterns, in the order that settles a tie. "child" says who is there, not what to do.
KEYS = ("dark", "left", "right", "same", "cross", "signal", "child")
# For people walking. "turn" is either turn, said only where "left" is not.
WALKING_KEYS = ("dark", "left", "turn", "signal", "child")


def flags(crash: Mapping[str, Any]) -> dict[str, bool | None]:
    """What one crash on a crash map was; None where its record does not say."""
    light, cause = crash.get("lt"), crash.get("cause") or ""
    other = (crash.get("pk") or "").partition("; ")[2]
    # Only one other vehicle's movement counts: not a pedestrian's, nor one of several's.
    vehicle = bool(other) and not re.search("^no other|^pedestrian|other parties", other)
    known = vehicle and not re.search("(?<!direction )not stated", other)
    turned = re.search("left turn|right turn|U-turn|parked|stopped", other)
    # Which way it came from is needed for these two, unless it turned or stood still.
    way = known and (bool(turned) or "direction not stated" not in other)
    moved = {
        "left": "left turn" in other,
        "right": "right turn" in other,
        "same": "same direction" in other and not turned,
        "cross": "from the cyclist's" in other and "going straight" in other,
    }
    return {
        "dark": light in ("C", "D", "E") if light and light != "-" else None,
        **{
            key: value if (way if key in ("same", "cross") else known) else None
            for key, value in moved.items()
        },
        # The map's "Other / unknown" holds recorded causes too, so it counts as another
        # cause: the share said is then never too high.
        "signal": "signals and signs" in cause if cause else None,
        "child": bool(crash.get("child")),
    }


def walking_flags(crash: Mapping[str, Any]) -> dict[str, bool | None]:
    """What one pedestrian crash on a walking map was; None where its record does not say.

    The driver's movement is the first part of ``coll``. That a driver did not yield is not
    among these: the map holds it under "Other / unknown"."""
    light, cause = crash.get("lt"), crash.get("cause") or ""
    driver = (crash.get("coll") or "").partition(";")[0]
    known = driver.startswith("driver") and "unstated" not in driver
    still = driver.startswith("vehicle ") or "parked or stopped" in driver
    return {
        "dark": light in ("C", "D", "E") if light and light != "-" else None,
        "left": "turning left" in driver if known else None,
        "turn": "turning" in driver if known else None,
        # A stopped or parked vehicle's movement is known too, and was not this.
        "straight": driver == "driver going straight" if known or still else None,
        "signal": "signals and signs" in cause if cause else None,
        "child": bool(crash.get("child")),
    }


def enough(count: int, known: int) -> bool:
    """Whether a pattern is said: the bar for every page and report."""
    return count >= LEAST and count >= SHARE * known


def shared(crashes: Sequence[Mapping[str, Any]], walking: bool = False) -> list[Shared]:
    """The patterns a corner's crashes share, the commonest first: its bike crashes, or
    with ``walking`` its pedestrian crashes."""
    held = [walking_flags(crash) if walking else flags(crash) for crash in crashes]
    found: list[Shared] = []
    for key in WALKING_KEYS if walking else KEYS:
        if key == "turn" and any(p.key == "left" for p in found):
            continue  # its turns were mostly left ones, which is said
        known = [bool(f[key]) for f in held if f[key] is not None]
        if enough(sum(known), len(known)):
            found.append(Shared(key, sum(known), len(known), len(held)))
    return sorted(found, key=lambda p: -p.has / p.known)


def strongest(found: Sequence[Shared]) -> list[Shared]:
    """Those said in the open: the two strongest, and children."""
    return [p for p in found if p.key != "child"][:2] + [p for p in found if p.key == "child"]


def signal_there(metres: Sequence[float]) -> bool:
    """Whether the street map's traffic signals at these distances from a corner's middle
    are the corner's own: one at its middle, or one on each of several approaches. Only a
    signal's presence is ever said: a missing one may be a gap in the map."""
    near = [m for m in metres if m <= 30]
    return bool(near) and (min(near) <= 6 or len(near) >= 3)


def stops_there(stops: Sequence[float], signals: Sequence[float]) -> bool:
    """Whether the street map has stop signs on three or more approaches, and no signal
    anywhere near."""
    return sum(m <= 15 for m in stops) >= 3 and not signals


NO_SIGNAL = "none"  # a corner a source with every signal shows none at
SLOWER = ("slower turns, such as a tighter corner or a raised crosswalk", None)
SIGNAL_SAID = {
    "signal": "This intersection has a traffic signal.",
    NO_SIGNAL: "This intersection has no traffic signal.",
}


def signal_said(keys: Iterable[str], control: str, walking: bool) -> str:
    """Whether the corner has a signal, in words, where that changes what is worth looking
    at for any of the patterns ``keys``; else nothing."""
    find = walking_look if walking else look
    kind = control.partition("+")[0]
    if kind not in SIGNAL_SAID or all(find(key, kind) == find(key) for key in keys):
        return ""
    return SIGNAL_SAID[kind]


def walking_look(key: str, control: str = "") -> tuple[str, Source | None] | None:
    """What is worth looking at for people walking, as ``look`` for people biking."""
    signal, none = control == "signal", control.startswith(NO_SIGNAL)
    if key == "left":
        if signal:
            return (
                "the signal’s timing: a head start for people walking,"
                " or a separate phase for left turns",
                TOOLBOX,
            )
        if none:
            return SLOWER
        return "how drivers turn left across the crosswalk", None
    if key == "turn":
        if signal:
            return "a head start for people walking", LPI
        if none:
            return SLOWER
        return "how drivers turn across the crosswalk", None
    if key == "straight" and none:
        return (
            "making drivers stop or slow for the crosswalk, such as with a flashing beacon or a"
            " raised crosswalk",
            None,
        )
    if key == "dark":
        return "lighting at the crosswalk", LIGHT
    return look(key, control) if key == "signal" else None


def look(key: str, control: str = "") -> tuple[str, Source | None] | None:
    """What is worth looking at for a pattern, and its source; None for one that points to
    nothing. ``control`` is "signal", ``NO_SIGNAL`` or "stops" (or both of these) where a
    source shows it, else ""."""
    signal = control == "signal"
    if key == "left":
        if signal:
            return (
                "keeping drivers from turning while people on bikes cross,"
                " such as with a bicycle signal",
                CROSSINGS,
            )
        return "how drivers turn left across cyclists’ path", None
    if key == "signal":
        if signal:
            return "the signal’s timing, such as the length of the yellow", YELLOW
        if control.endswith("stops"):
            return "whether drivers and cyclists can see the stop signs in time", None
        return "how easy the light or stop sign is to see", None
    if key == "right" and signal:
        return (
            "a separate signal phase for bikes and turning drivers, or a barrier that prevents"
            " the turn; separating cyclists from right-turning drivers",
            CROSSINGS,
        )
    ways: dict[str, tuple[str, Source | None]] = {
        "dark": ("lighting at the intersection", LIGHT),
        "right": ("separating cyclists from right-turning drivers", CROSSINGS),
        "same": ("a separated bike lane", LANES),
        "cross": ("sight lines, such as cars parked near the corner", PARKING),
    }
    return ways.get(key)
