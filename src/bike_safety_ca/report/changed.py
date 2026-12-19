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
and the dated note in its pop-up; a cleared one leaves the list with no mark.
"""

from __future__ import annotations

import json
import math
import re
from collections.abc import Mapping, Sequence
from datetime import datetime
from pathlib import Path
from typing import Any

import pandas as pd

FILE = "rough_change.json"  # checks.rough_change.FILE, in the city's output folder
NEAR_M = 30.0  # a changed intersection within this of a stand-out corner is that corner
UNLISTED = ("watching", "cleared")  # states that take a corner off the numbered list
NOTE_ONLY = {"paint_only": "paint only", "ends_here": "the project ends here"}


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
    has gone (Geoff, 2026-12-18): one corner's crashes are too few to tell."""
    if row["state"] == "watching":
        return " ".join(
            [f"Changed, still watching: {_what(row)}. Off the ranked list for now."]
            + (["Still seeing crashes."] if row.get("still_seeing") else [])
            + ([serious(row)] if row.get("serious_years") else [])
        )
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


def split(
    standouts: Mapping[str, Any] | None,
    rows: Sequence[Mapping[str, Any]],
    ranked: Sequence[Mapping[str, Any]] = (),
) -> tuple[dict[str, Any] | None, list[dict[str, Any]]]:
    """The stand-out corners without those still being watched or cleared, numbered
    again, and a mark for each changed stand-out corner left on the map: ``s`` "noted"
    or "watching", ``t`` its note. A cleared corner gets no mark. Each corner of the
    risky list (``ranked``, ``ranking.markers``) that is being watched or was cleared
    has one too, ``s`` "risky": that list is the model's, which a change does not take
    a corner off, so its pop-up says only what was changed and when."""
    marks: list[dict[str, Any]] = []
    for corner in ranked if rows else ():
        row = at(rows, float(corner["lat"]), float(corner["lon"]))
        if row is not None and row.get("state") in UNLISTED:
            marks.append(
                {
                    "lat": corner["lat"],
                    "lon": corner["lon"],
                    "n": corner.get("n", ""),
                    "s": "risky",
                    "m": str(row["month"]),
                    "t": f"Changed: {_what(row)}.",
                }
            )
    if not standouts or not rows:
        return (dict(standouts) if standouts else None), marks
    kept: list[dict[str, Any]] = []
    for corner in standouts.get("c", []):
        row = at(rows, float(corner["lat"]), float(corner["lon"]))
        if row is not None and row.get("state") in ("noted", "watching"):
            marks.append(
                {
                    "lat": corner["lat"],
                    "lon": corner["lon"],
                    "n": corner.get("n", ""),
                    "s": row["state"],
                    "m": str(row["month"]),
                    "t": note(row),
                }
            )
        if row is None or row.get("state") not in UNLISTED:
            kept.append(dict(corner) | {"c": len(kept) + 1})
    return dict(standouts) | {"c": kept}, marks


def watched(lat: float, lon: float, rows: Sequence[Mapping[str, Any]]) -> bool:
    """Whether the corner at (``lat``, ``lon``) is a changed one off the numbered list:
    still being watched, or cleared."""
    row = at(rows, lat, lon)
    return row is not None and row.get("state") in UNLISTED


def unwatched(table: pd.DataFrame | None, rows: Sequence[Mapping[str, Any]]) -> pd.DataFrame | None:
    """The stand-out table without the corners still being watched or cleared, so a list numbered
    from it matches the map's numbers (``split``)."""
    if table is None or table.empty or not rows:
        return table
    where = zip(
        pd.to_numeric(table.latitude, errors="coerce"),
        pd.to_numeric(table.longitude, errors="coerce"),
        strict=True,
    )
    keep = [
        not (math.isfinite(lat) and math.isfinite(lon) and watched(lat, lon, rows))
        for lat, lon in where
    ]
    return table[keep].reset_index(drop=True)
