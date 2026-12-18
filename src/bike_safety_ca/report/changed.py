"""Changed corners on the crash map (issue 414).

``checks.rough_change`` writes where each corner with a listed change stands: a
change under two years old, or one with fewer bike crashes a year since, puts the
corner on "Changed, still watching"; any other keeps its place with a dated note.
On the map a stand-out corner that is still being watched leaves the numbered list
(the ones below it move up) and gets a dashed grey ring with no number; one that
keeps its place gets a tick by its ring and the dated note in its pop-up.
"""

from __future__ import annotations

import json
import math
from collections.abc import Mapping, Sequence
from datetime import datetime
from pathlib import Path
from typing import Any

import pandas as pd

FILE = "rough_change.json"  # checks.rough_change.FILE, in the city's output folder
NEAR_M = 30.0  # a changed intersection within this of a stand-out corner is that corner
TOO_SOON_MONTHS = 24  # checks.rough_change.TOO_SOON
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


def _what(row: Mapping[str, Any]) -> str:
    return "; ".join(
        f"{c.get('label') or 'a street change'}, {_month(str(c['month']))}"
        + (f" ({NOTE_ONLY[c['note_only']]})" if c.get("note_only") in NOTE_ONLY else "")
        for c in row.get("changes", [])
    )


def _rates(row: Mapping[str, Any]) -> tuple[float | None, float | None]:
    rate = row.get("rate") or {}
    key = "share" if row.get("by_share") else "per_year"
    return (rate.get("before") or {}).get(key), (rate.get("since") or {}).get(key)


def figures(row: Mapping[str, Any]) -> str:
    """The figures the corner's standing was decided on, over the same months, as a
    sentence, or "" without both."""
    before, since = _rates(row)
    if before is None or since is None:
        return ""
    floor = "at least " if row.get("flagged_since") else ""
    if row.get("by_share"):
        rate = row.get("rate") or {}
        a, b = ((rate.get(k) or {}).get("per_year") for k in ("before", "since"))
        # Over the months used, flagged years already out: no "at least" (SE-02).
        also = (
            f" Bike crashes a year over the months used, for reference: {a:g} before, {b:g} since."
            if a is not None and b is not None
            else ""
        )
        # The share decides only where the rule compared it (SE-01).
        decides = ", which decides" if row.get("reason") in DECIDED else ""
        return (
            f"Share of the police's bike crashes in the city{decides}:"
            f" {before / 10:.2g}% before, {since / 10:.2g}% since.{also}"
        )
    return f"Bike crashes a year: {before:g} before, {floor}{since:g} since."


def history(rows: Sequence[Mapping[str, Any]], latest: str) -> str:
    """Bike crashes a year around each earlier change at a corner, up to the latest
    change, which sets the clock; "" with none."""
    said = []
    for h in rows:
        before = (h.get("before") or {}).get("per_year")
        since = (h.get("since") or {}).get("per_year")
        if before is None or since is None:
            continue
        said.append(
            f"Before the {_month(str(h['month']))} change, about {before:g} bike crashes a"
            f" year; from it until {_month(latest)}, about {since:g}."
        )
    return " ".join(said)


def check_from(month: str) -> str:
    """The month a change made in ``month`` is old enough to read."""
    year, number = (int(x) for x in month.split("-"))
    later = year * 12 + number - 1 + TOO_SOON_MONTHS
    return _month(f"{later // 12}-{later % 12 + 1:02d}")


UNMEASURED = (
    " Too little usable police record before or since the change to tell; it stays on the list."
)
DECIDED = ("fewer", "no_lower")  # the reasons the rule compared the corner's figures


def _unmeasured(row: Mapping[str, Any]) -> str:
    """The plain reason a changed corner could not be measured, or nothing."""
    return UNMEASURED if row.get("reason") == "unmeasured" else ""


def note(row: Mapping[str, Any], rates: bool = True) -> str:
    """What the map says of a changed corner, in plain words. Without ``rates`` the
    figures, earlier changes and direction are left out, for a page that gives the
    corner's crash history itself, counted over other months (CC-08)."""
    if not rates:
        # The standing only: no figures, and no direction, which the ranking's months
        # might give one way and the page's history the other.
        if row["state"] == "watching":
            soon = (
                f" Too soon to tell; check again from {check_from(str(row['month']))}."
                if row["reason"] == "too_soon"
                else ""
            )
            return (
                f"Changed, still watching: {_what(row)}.{soon} Off the ranked list for now;"
                " not called fixed."
            )
        return f"Changed: {_what(row)}.{_unmeasured(row)}"
    shown = figures(row)
    if row["state"] == "watching":
        if row["reason"] == "too_soon":
            return (
                f"Changed, still watching: {_what(row)}. Too soon to tell; check again from"
                f" {check_from(str(row['month']))}. Off the ranked list for now."
                f" {history(row.get('history') or [], str(row['month']))}"
            )
        lower = "Lower share" if row.get("by_share") else "Fewer"
        so_far = (
            f"{lower} so far"
            if row.get("word") == "fewer"
            else f"{lower} so far, but too few crashes to tell"
        )
        return (
            f"Changed, still watching: {_what(row)}. {shown} {so_far}."
            f" {history(row.get('history') or [], str(row['month']))}"
            " Off the ranked list for now; not called fixed."
        ).replace("  ", " ")
    return f"Changed: {_what(row)}.{_unmeasured(row)} {shown} {history(row.get('history') or [], str(row['month']))}".strip().replace(
        "  ", " "
    )


def at(rows: Sequence[Mapping[str, Any]], lat: float, lon: float) -> Mapping[str, Any] | None:
    """The changed corner nearest (``lat``, ``lon``), within ``NEAR_M``; None if none."""
    near = sorted((_metres((lat, lon), r["at"]), i) for i, r in enumerate(rows))
    return rows[near[0][1]] if near and near[0][0] <= NEAR_M else None


def split(
    standouts: Mapping[str, Any] | None, rows: Sequence[Mapping[str, Any]]
) -> tuple[dict[str, Any] | None, list[dict[str, Any]]]:
    """The stand-out corners without those still being watched, numbered again, and a
    mark for each changed stand-out corner: ``s`` "noted" or "watching", ``t`` its note."""
    if not standouts or not rows:
        return (dict(standouts) if standouts else None), []
    kept: list[dict[str, Any]] = []
    marks: list[dict[str, Any]] = []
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
        if row is None or row.get("state") != "watching":
            kept.append(dict(corner) | {"c": len(kept) + 1})
    return dict(standouts) | {"c": kept}, marks


def watched(lat: float, lon: float, rows: Sequence[Mapping[str, Any]]) -> bool:
    """Whether the corner at (``lat``, ``lon``) is a changed one still being watched."""
    row = at(rows, lat, lon)
    return row is not None and row.get("state") == "watching"


def unwatched(table: pd.DataFrame | None, rows: Sequence[Mapping[str, Any]]) -> pd.DataFrame | None:
    """The stand-out table without the corners still being watched, so a list numbered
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
