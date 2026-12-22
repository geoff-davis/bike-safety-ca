"""A city report's crash counts, all drawn on one scale (Geoff, 2026-12-22).

One dot for each crash police recorded, the serious or fatal ones first and red. Where a
single intersection in the report has more than ``DOTS_TO``, dots no longer count at a
glance, so every count in that report is a bar instead, on one scale set by the report's
largest single intersection. A report never mixes the two. A place of several
intersections has a row for each, so its total does not shrink the others.

The picture is hidden from a screen reader: the words beside it always give the count,
and how many were serious or fatal, so neither colour nor the picture is needed.
"""

from collections.abc import Iterable
from dataclasses import dataclass

# The most crashes at one intersection a report still shows as dots. Change it here.
DOTS_TO = 20


@dataclass(frozen=True)
class Scale:
    """One report's scale: the most crashes at any one intersection in it."""

    most: float

    @property
    def dots(self) -> bool:
        return self.most <= DOTS_TO


def scale(counts: Iterable[float]) -> Scale:
    """The scale for a report whose intersections have these ``counts``."""
    return Scale(max(counts, default=1) or 1)


def severe_said(severe: int, crashes: int) -> str:
    """How many of ``crashes`` were serious or fatal, in words; "" for none."""
    if not severe:
        return ""
    if crashes == 1:
        return "serious or fatal"
    return f"{severe} serious or fatal"


def picture(crashes: int, severe: int, usual: float | None, on: Scale) -> str:
    """The count as dots, or as a bar with its serious or fatal part red and a thin bar
    under it for a similar intersection (``usual``), by the report's scale."""
    severe = min(severe, crashes)
    if on.dots:
        dots = '<i class="s"></i>' * severe + "<i></i>" * (crashes - severe)
        return f'<span class="cdots" aria-hidden="true">{dots}</span>' if dots else ""

    def part(kind: str, n: float) -> str:
        return f'<i class="{kind}" style="width:{100 * n / on.most:.1f}%"></i>' if n else ""

    bar = f"<span>{part('s', severe)}{part('r', crashes - severe)}</span>"
    under = "" if usual is None else f"<span>{part('u', usual)}</span>"
    return f'<span class="cbars" aria-hidden="true">{bar}{under}</span>'
