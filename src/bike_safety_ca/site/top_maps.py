"""The numbered map beside each of a city page's two lists of intersections.

The picture is the city's own crash map, photographed at a framing worked out here from
the listed places, so the pins can be put on it by arithmetic and need no script: they
show in print and with scripts off.
"""

import math
from collections.abc import Sequence
from dataclasses import dataclass
from html import escape as e

SIZE = (900, 600)
WINDOW = "900,600"
TILE = 256
CLOSEST, WIDEST = 15.0, 8.0
# Room kept clear at each side, in the picture's pixels, so a pin is never cut off.
ROOM = 80
# The least distance between two pins: they are 28 px across, and the picture is at its
# narrowest about 340 px wide on a phone.
APART = 78


@dataclass(frozen=True)
class Place:
    """A listed intersection: its number on the page's list, its name, where it is, and
    the link its name carries."""

    number: int
    name: str
    lat: float
    lon: float
    href: str = ""


@dataclass(frozen=True)
class Frame:
    """What a picture shows: its middle and the crash map's zoom (quarter steps)."""

    lat: float
    lon: float
    zoom: float

    @property
    def view(self) -> str:
        """The crash map's address for this framing: all its crashes, none of its marks."""
        return f"?view=crashes&marks=#{self.lat:.6f},{self.lon:.6f},{self.zoom:g}"


def _world(lat: float, lon: float) -> tuple[float, float]:
    """Web Mercator, as fractions of the world's width."""
    s = math.sin(math.radians(lat))
    return (lon + 180) / 360, 0.5 - math.log((1 + s) / (1 - s)) / (4 * math.pi)


def frame(places: Sequence[Place]) -> Frame | None:
    """The closest framing that holds every place with room around it; None for none."""
    if not places:
        return None
    xs, ys = zip(*(_world(p.lat, p.lon) for p in places), strict=True)
    x, y = (min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2
    spans = ((max(xs) - min(xs), SIZE[0]), (max(ys) - min(ys), SIZE[1]))
    fits = [math.log2((side - 2 * ROOM) / (span * TILE)) for span, side in spans if span > 0]
    zoom = math.floor(min([CLOSEST, *fits]) * 4) / 4
    lat = math.degrees(2 * math.atan(math.exp(math.pi * (1 - 2 * y))) - math.pi / 2)
    return Frame(round(lat, 6), round(x * 360 - 180, 6), max(WIDEST, zoom))


def spots(places: Sequence[Place], held: Frame) -> list[tuple[float, float]]:
    """Where each place falls on the picture, in its pixels."""
    scale = TILE * 2**held.zoom
    x0, y0 = _world(held.lat, held.lon)
    out = []
    for p in places:
        x, y = _world(p.lat, p.lon)
        out.append((SIZE[0] / 2 + (x - x0) * scale, SIZE[1] / 2 + (y - y0) * scale))
    return out


def spread(at: Sequence[tuple[float, float]]) -> list[tuple[float, float]]:
    """``at`` with pins that would overlap moved apart, inside the picture."""
    moved = [list(p) for p in at]
    edge = APART / 2
    for _ in range(200):
        still = True
        for i in range(len(moved)):
            for j in range(i):
                dx, dy = moved[i][0] - moved[j][0], moved[i][1] - moved[j][1]
                gap = math.hypot(dx, dy)
                if gap >= APART - 0.5:
                    continue
                still = False
                if gap < 1e-6:
                    dx, dy, gap = 1.0, 0.0, 1.0
                push = (
                    APART - math.hypot(moved[i][0] - moved[j][0], moved[i][1] - moved[j][1])
                ) / 2
                for k, sign in ((i, 1), (j, -1)):
                    moved[k][0] += sign * push * dx / gap
                    moved[k][1] += sign * push * dy / gap
        for p in moved:
            p[0] = min(max(p[0], edge), SIZE[0] - edge)
            p[1] = min(max(p[1], edge), SIZE[1] - edge)
        if still:
            break
    return [(p[0], p[1]) for p in moved]


def html(places: Sequence[Place], picture: str, says: str) -> str:
    """The picture with a numbered pin for each place; a pin moved off a crowded spot
    keeps a line to it. The pins repeat the list's own links, so they are left out of
    the reading order and the tab order. "" with no place."""
    held = frame(places)
    if held is None:
        return ""
    true = spots(places, held)
    shown = spread(true)
    lines = "".join(
        f'<line x1="{a:.0f}" y1="{b:.0f}" x2="{c:.0f}" y2="{d:.0f}"/>'
        f'<circle cx="{a:.0f}" cy="{b:.0f}" r="7"/>'
        for (a, b), (c, d) in zip(true, shown, strict=True)
        if math.hypot(a - c, b - d) > 4
    )
    pins = "".join(
        f'<a href="{e(p.href)}" tabindex="-1" title="{e(p.name)}"'
        f' style="left:{100 * x / SIZE[0]:.2f}%;top:{100 * y / SIZE[1]:.2f}%">{p.number}</a>'
        if p.href
        else f'<span title="{e(p.name)}"'
        f' style="left:{100 * x / SIZE[0]:.2f}%;top:{100 * y / SIZE[1]:.2f}%">{p.number}</span>'
        for p, (x, y) in zip(places, shown, strict=True)
    )
    return (
        f'<div class="pinmap"><img src="{e(picture)}" width="{SIZE[0]}" height="{SIZE[1]}"'
        f' alt="{e(says)}">'
        + (
            f'<svg viewBox="0 0 {SIZE[0]} {SIZE[1]}" aria-hidden="true">{lines}</svg>'
            if lines
            else ""
        )
        + f'<div class="pins" aria-hidden="true">{pins}</div></div>'
    )
