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


def controls(city: str, path: Path = SIGNS) -> dict[str, str]:
    """ "signal" or "stops" for each corner of a city, by name, where the street map shows it
    and nobody has found the map doubtful there."""
    held = json.loads(path.read_text()) if path.exists() else {}
    doubtful = held.get("doubtful", {}).get(city, {})
    return {k: v for k, v in held.get("corners", {}).get(city, {}).items() if k not in doubtful}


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


def why(found: Sequence[Shared], students: int = 0, say: Mapping[str, str] = SAY) -> str:
    """What the corner's crashes share, and the students biking through it. ``say`` has the
    words for each pattern (``walking_corners.SAY`` for pedestrian crashes)."""
    said = "; ".join(say[p.key].format(_of(p)) for p in corner_clues.strongest(found))
    said = f"{said[0].upper()}{said[1:]}." if said else ""
    if students >= STUDENTS:
        said += f" An estimated {students:,} students a day bike through."
    return said.strip()


def look(found: Sequence[Shared], control: str = "") -> list[tuple[str, Source | None]]:
    """What is worth looking at for each pattern said."""
    ways = (corner_clues.look(p.key, control) for p in corner_clues.strongest(found))
    return [way for way in ways if way]
