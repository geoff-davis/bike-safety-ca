"""Corners where one kind of crash stands out (Highway Safety Manual's "excess
proportion" screen, Geoff 2026-12-14).

The city's report lists them (``actions.facts.crash_kinds``) and its crash map marks
them (``for_map``); both count the same crashes with the same test, so they agree.
"""

from __future__ import annotations

import math
from collections import Counter
from collections.abc import Iterable, Mapping, Sequence
from typing import Any

import pandas as pd

from bike_safety_ca.report import movement, ranking

# A corner with at least LEAST bike crashes, MATCH or more of one conflict, whose share
# of that conflict the rest of the city's corners make unlikely, with the false discovery
# rate over every pair tested held to FDR.
LEAST = 4
MATCH = 3
FDR = 0.10
TOP = 10  # the most such corners a report lists and its map marks, strongest evidence first
SITE_M = 15.0  # the crash map's intersection and the ranked corner must be this close


def metres(a: tuple[float, float], b: tuple[float, float]) -> float:
    """Distance between two (lat, lon) points, near enough at a city's scale."""
    lat = math.radians((a[0] + b[0]) / 2)
    dy = (a[0] - b[0]) * 111_320
    dx = (a[1] - b[1]) * 111_320 * math.cos(lat)
    return math.hypot(dx, dy)


def tallies(
    crashes: Iterable[Mapping[str, Any]],
    corners: Iterable[int],
    years: tuple[int, int] | None,
) -> dict[int, list[str]]:
    """Each corner's crash kinds (``movement.conflict``; empty kinds left out), from the
    crash map's crashes (``si``, ``pk``, ``y``) at ``corners`` in ``years``. A corner with
    crashes but no kind is kept, empty."""
    wanted = set(corners)
    out: dict[int, list[str]] = {}
    for crash in crashes:
        site = crash.get("si")
        if site is None or int(site) not in wanted:
            continue
        if years is not None and not years[0] <= int(crash.get("y", 0)) <= years[1]:
            continue
        kind = movement.conflict(str(crash.get("pk") or ""))
        out.setdefault(int(site), [])
        if kind:
            out[int(site)].append(kind)
    return out


def excess(
    found: Mapping[int, Sequence[str]],
    least: int = LEAST,
    match: int = MATCH,
    fdr: float = FDR,
) -> list[tuple[float, int, str, int, int, float]]:
    """Corners where one kind of crash stands out: ``found`` gives each corner's crash
    kinds (empty kinds left out). Each (corner, kind) with at least ``match`` of the kind
    at a corner of ``least`` crashes or more is tested: the chance of that many or more
    if the corner shared the mix of the city's other corners (binomial upper tail, the
    corner itself left out of the baseline). The pairs kept hold the false discovery
    rate to ``fdr`` (Benjamini-Hochberg) over every pair at a tested corner. Each is
    (chance, corner, kind, crashes of the kind, crashes there, the others' share),
    strongest evidence first, at most one per corner."""
    from scipy.stats import binom

    city: Counter[str] = Counter(k for kinds in found.values() for k in kinds)
    total = sum(city.values())
    tests, pairs = [], 0
    for site, kinds in found.items():
        n = len(kinds)
        if n < least:
            continue
        here = Counter(kinds)
        # Every kind the city has could have stood out here, seen at the corner or not
        # (SCR-01): the rate is held over all of them, not only those found there.
        pairs += len(city)
        for kind, x in here.items():
            if x < match or total <= n:
                continue
            share = (city[kind] - x) / (total - n)
            # A kind seen nowhere else is still possible there: a floor, not a certainty.
            chance = float(binom.sf(x - 1, n, max(share, 0.5 / (total - n))))
            tests.append((chance, site, kind, x, n, share))
    tests.sort()
    cut = max((i for i, t in enumerate(tests, 1) if t[0] <= fdr * i / max(pairs, 1)), default=0)
    out, seen = [], set()
    for t in tests[:cut]:
        if t[1] not in seen:
            seen.add(t[1])
            out.append(t)
    return out


def for_map(
    rows: Sequence[Mapping[str, Any]],
    sites: Sequence[Mapping[str, Any]],
    table: pd.DataFrame,
    years: tuple[int, int] | None,
    n: int = TOP,
) -> list[dict[str, Any]]:
    """The corners of ``table`` (the ranking's corners in the city, ``ranking._in_city``)
    where one kind of crash stands out, for the crash map, in the report's order: each
    with its place, name, position, kind, crashes of the kind, crashes there and the
    share of the kind at the city's other corners, and the crashes counted (``ix``, their
    places in ``rows``). ``rows`` and ``sites`` are the map's
    crashes and intersections; a corner whose intersection on the map is not at it is
    left out of the count, as the report refuses such a map."""
    if table.empty or not {"intersection", "latitude", "longitude"} <= set(table):
        return []  # a ranking with no corners, or none placed
    at = {int(s["i"]): (float(s["lat"]), float(s["lon"])) for s in sites}
    corners = {
        int(r.intersection): r
        for _, r in table.iterrows()
        if int(r.intersection) in at
        and metres(at[int(r.intersection)], (float(r.latitude), float(r.longitude))) <= SITE_M
    }
    out = []
    for place, (_, site, kind, x, total, share) in enumerate(
        excess(tallies(rows, corners, years))[:n], 1
    ):
        row = corners[site]
        out.append(
            {
                "c": place,
                "si": site,
                "n": ranking.label(row),
                "lat": round(float(row.latitude), 6),
                "lon": round(float(row.longitude), 6),
                "k": kind,
                "x": x,
                "of": total,
                "sh": round(share, 3),
                # Shown as the report shows it (``facts.crash_kinds``): rounded once, from the share.
                "pc": round(100 * share),
                "y": f"{years[0]}–{years[1]}" if years else "",
                # The crashes counted, by their place in ``rows``: the map picks them out.
                "ix": [
                    i
                    for i, r in enumerate(rows)
                    if r.get("si") is not None
                    and int(r["si"]) == site
                    and (years is None or years[0] <= int(r.get("y", 0)) <= years[1])
                    and movement.conflict(str(r.get("pk") or "")) == kind
                ],
            }
        )
    return out
