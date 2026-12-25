"""The crash map page's short keys for the standard crash table's words.

The page holds thousands of crashes, so it carries a letter for each movement, light and
direction and a digit for each severity, and looks the wording up in ``codes``.  The keys
are the ones California's records use, but they are the page's own: they are made from the
standard table's words, whatever codes a place's records had.
"""

from __future__ import annotations

from crash_corners import standard

MOVEMENT = dict(zip(standard.MOVEMENTS, "ABCDEFGHIJKLMNOPQR", strict=True))
NOT_STATED = "-"  # a movement the record does not give
LIGHT = dict(zip(standard.LIGHT, "ABCDE", strict=True))
SEVERITY = {
    standard.FATAL: "1",
    standard.SERIOUS: "2",
    standard.MINOR: "3",
    standard.POSSIBLE: "4",
    standard.NONE: "0",
}
# Someone hurt and the degree not known (``standard.INJURY``): only for a place whose records
# have that as a severity of their own (``Place.severity``); elsewhere the page says not stated.
INJURED = "5"


def compass(heading: float, points: int = 4) -> str:
    """The compass point nearest a heading in degrees clockwise from north, of 4 or 8."""
    if points == 8:
        return ("N", "NE", "E", "SE", "S", "SW", "W", "NW")[int((heading % 360 + 22.5) // 45) % 8]
    return "NESW"[int((heading % 360 + 45) // 90) % 4]
