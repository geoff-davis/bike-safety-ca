"""California's street naming rules, for ``crash_corners.names``.

The crash merge, the placing of crashes at intersections, the crash map's streets table
and the corridor forecast all take their keys from the one instance, ``CALIFORNIA``.
"""

from __future__ import annotations

from crash_corners.names import StreetNames

CALIFORNIA = StreetNames(
    read_accents=False,
    aliases=(
        # El Camino Real is State Route 82 where this was written.  Elsewhere the
        # two names simply become one label on both sides of every comparison.
        (r"\bEL CAMINO( REAL)?\b", "RT 82"),
        # One spelling per state route.
        (
            r"\b(?:SR|RT|RTE|US|I|HWY|HIGHWAY|ROUTE|STATE ROUTE|INTERSTATE)[ -]*(\d{1,3})\b",
            r"RT \1",
        ),
    ),
    route_labels={"82": "El Camino Real"},
    labels=((r"EL CAMINO( REAL)?|ECR", "El Camino Real"),),
)
corridor = CALIFORNIA.corridor
