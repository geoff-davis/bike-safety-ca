"""Where a city's crashes of one pattern were: under a line of "What could help"
(``what_helps``), the streets or intersections with the most of them.

Counted as the line itself is (``patterns.count``, one crash at a time), from the same
crashes, so a place's figure is part of the line's own."""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from html import escape as e
from typing import Any, NamedTuple

from bike_safety_ca.site import patterns

SHOWN = 3
# Fewer of a pattern's crashes than this name no place: one or two can be chance.
STREET, INTERSECTION = 5, 3


class Place(NamedTuple):
    """A street or an intersection, with which of the map's crashes were there."""

    name: str
    crashes: frozenset[int]  # their places in the map's own list
    href: str = ""
    change: str = ""  # the dated note on a street change there, if any


def matching(
    crashes: Sequence[Mapping[str, Any]],
    years: tuple[int, int] | None,
    key: patterns.Key,
    walking: bool,
) -> frozenset[int]:
    """Which of a map's crashes a pattern's figure counts: those in ``years``, and of those
    that killed or seriously hurt someone where its figure is of them (``patterns.SERIOUS``)."""
    found = set()
    for i, crash in enumerate(crashes):
        if years and not years[0] <= int(crash.get("y") or 0) <= years[1]:
            continue
        if key in patterns.SERIOUS and crash.get("sv") not in patterns.BAD:
            continue
        if patterns.count([crash], walking).has[key]:
            found.add(i)
    return frozenset(found)


def most(places: Sequence[Place], of: frozenset[int], least: int) -> list[tuple[Place, int]]:
    """The places with the most of the crashes ``of``, ``SHOWN`` at most and none with fewer
    than ``least``. Places that tie for the last spot are left out together, since no one of
    them comes first."""
    held = [(p, n) for p in places if (n := len(p.crashes & of)) >= least]
    held.sort(key=lambda x: (-x[1], x[0].name))
    if len(held) > SHOWN:
        held = [x for x in held[:SHOWN] if x[1] > held[SHOWN][1]]
    return held


def said(streets: Sequence[Place], intersections: Sequence[Place], of: frozenset[int]) -> str:
    """The line of places, as HTML: streets where any has enough of the crashes, else
    intersections; "" for neither. It says where the crashes were, not why."""
    held, word = most(streets, of, STREET), "on"
    if not held:
        held, word = most(intersections, of, INTERSECTION), "at"
    if not held:
        return ""
    parts = []
    for place, n in held:
        name = f'<a href="{e(place.href)}">{e(place.name)}</a>' if place.href else e(place.name)
        note = f" ({e(place.change.rstrip('.'))})" if place.change else ""
        parts.append(f"{n:,} {word} {name}{note}")
    joined = parts[0] if len(parts) == 1 else f"{'; '.join(parts[:-1])}; and {parts[-1]}"
    return f'<span class="sub where">These include {joined}.</span>'
