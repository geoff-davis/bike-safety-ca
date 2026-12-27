"""Changed corners on the crash map (issue 414).

``checks.rough_change`` writes where each corner with a listed change stands. A
physical change under the watching years (four by default) puts the corner on
"Changed, still watching", flagged "Still seeing crashes" when its record since the
change would put it on the list by itself, with a dated line for a serious crash
since; once that old, its record since decides: listed again with a dated note, or
"cleared" and off the list. A note-only change (paint only, the project ends here)
keeps the corner's place with a dated note. On the map a stand-out corner that is
still being watched leaves the numbered list (the ones below it move up) and gets a
dashed grey ring with no number; one that keeps its place gets a tick by its ring
and the dated note in its pop-up; a cleared one leaves the list with no mark. Which
corner is in which state is decided once, in ``report.corner_states``; this module
reads the change file and words the notes.
"""

from __future__ import annotations

import json
import math
import re
from collections.abc import Mapping, Sequence
from datetime import datetime
from pathlib import Path
from typing import Any

FILE = "rough_change.json"  # checks.rough_change.FILE, in the city's output folder
NEAR_M = 30.0  # a changed intersection within this of a stand-out corner is that corner
WALKING_FILE = "rough_change_walking.json"  # the walking map's
UNLISTED = ("watching", "cleared")  # states that take a corner off the numbered list
NOTE_ONLY = {
    "paint_only": "paint only",
    "ends_here": "the project ends here",
    # On the walking map alone (``past_changes.NOT_WALKING``).
    "not_walking": "no change confirmed for people walking",
}


def load(path: Path) -> list[dict[str, Any]]:
    """The changed corners ``checks.rough_change`` wrote, with a place; none without it."""
    if not path.exists():
        return []
    return [r for r in json.loads(path.read_text()).get("corners", []) if r.get("at")]


def _metres(a: Sequence[float], b: Sequence[float]) -> float:
    dy = (a[0] - b[0]) * 111_195.0
    dx = (a[1] - b[1]) * 111_195.0 * math.cos(math.radians((a[0] + b[0]) / 2))
    return math.hypot(dx, dy)


def _month(text: str) -> str:
    return datetime.strptime(text, "%Y-%m").strftime("%B %Y")


# A label that names a year ("scheduled to finish Mar 2021") is dated already.
DATED = re.compile(r"\b(?:19|20)\d\d\b")


def dated(label: str, month: str) -> str:
    """A change's label with its month (``month`` already as words) after it, unless the
    label names a year itself: the date is said once."""
    return label if DATED.search(label) else f"{label}, {month}"


def _what(row: Mapping[str, Any]) -> str:
    return "; ".join(
        dated(str(c.get("label") or "a street change"), _month(str(c["month"])))
        + (f" ({NOTE_ONLY[c['note_only']]})" if c.get("note_only") in NOTE_ONLY else "")
        for c in row.get("changes", [])
    )


def note(row: Mapping[str, Any]) -> str:
    """What the map and a corner page say of a changed corner: what was changed and
    when, and no crash counts before and since, no rates and no word on how the change
    has gone (Geoff, 2026-12-18): one corner's crashes are too few to tell. A corner
    still watched is named as the city page's "Changed, still watching" names it, with
    nothing on which list it is off: it keeps its risky rank, and is off the stand-out
    list alone (2026-12-19)."""
    if row["state"] == "watching":
        return " ".join(
            [f"Changed, still watching: {_what(row)}."]
            + (["Still seeing crashes."] if row.get("still_seeing") else [])
            + ([serious(row)] if row.get("serious_years") else [])
        )
    return f"Changed: {_what(row)}."


def short(row: Mapping[str, Any]) -> str:
    """What a risky corner's pop-up says of its change: what was changed and when."""
    return f"Changed: {_what(row)}."


def serious(row: Mapping[str, Any]) -> str:
    """The dated line for fatal or severe-injury bike crashes since the change: their
    years only, no count; empty without one."""
    years = [str(y) for y in row.get("serious_years", [])]
    if not years:
        return ""
    when = years[0] if len(years) == 1 else ", ".join(years[:-1]) + " and " + years[-1]
    return f"A serious crash was recorded here in {when}."


def at(rows: Sequence[Mapping[str, Any]], lat: float, lon: float) -> Mapping[str, Any] | None:
    """The changed corner nearest (``lat``, ``lon``), within ``NEAR_M``; None if none."""
    near = sorted((_metres((lat, lon), r["at"]), i) for i, r in enumerate(rows))
    return rows[near[0][1]] if near and near[0][0] <= NEAR_M else None
