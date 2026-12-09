"""An internal check of a city report's corners against the city's own plan.

Not published. A hand-made table of the plan's projects (``plan_id``, ``tier``,
``kind``, ``street``, ``cross_a``, ``cross_b``, ``description``) is placed on the
map from the city's intersection ranking: a spot is the intersection of
``street`` and ``cross_a``, a segment the stretch of ``street`` from ``cross_a``
to ``cross_b``. Streets are matched as the crash merge matches them
(``network.junctions.road_key``), so "N San Antonio Rd" finds "San Antonio Road".

Each corner in the report's facts is then *in plan* (within ``IN_M`` of a plan
spot or segment), *near plan* (within ``NEAR_M``) or *not in plan*; and every
plan project of the top tier that no listed corner is near is listed, with its
place among the city's stand-out corners if it is one.

``python -m bike_safety_ca.actions.plan_check FACTS PLAN --ranking CSV``
writes ``plan_check.json`` and ``plan_check.md`` beside the facts.
"""

from __future__ import annotations

import argparse
import json
import math
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import pandas as pd

from bike_safety_ca.actions.facts import metres
from bike_safety_ca.network.junctions import road_key
from bike_safety_ca.report import ranking

IN_M = 50.0
NEAR_M = 150.0
COLUMNS = ("plan_id", "tier", "kind", "street", "cross_a", "cross_b", "description")
TOP_TIER = "high"

Point = tuple[float, float]  # (lat, lon)


@dataclass
class Project:
    plan_id: str
    tier: str
    kind: str
    street: str
    description: str
    points: list[Point]  # one for a spot, the two ends for a segment; none if not found
    missing: str = ""  # why it could not be placed


def _keys(streets: Any) -> set[str]:
    return (
        {road_key(s) for s in str(streets).split(";") if s.strip()} if pd.notna(streets) else set()
    )


def intersections(table: pd.DataFrame) -> list[tuple[set[str], Point]]:
    """Each ranked intersection's street keys and place."""
    return [
        (_keys(keys), (float(lat), float(lon)))
        for keys, lat, lon in zip(table.street_keys, table.latitude, table.longitude, strict=True)
    ]


def locate(a: str, b: str, places: list[tuple[set[str], Point]]) -> Point | None:
    """Where streets ``a`` and ``b`` meet, from the ranking; ``None`` if they do not.

    Two streets can meet more than once (a loop, a split road); then the first is
    taken, and the table should name a third street to tell them apart.
    """
    want = {road_key(a), road_key(b)}
    if "" in want:
        return None
    return next((at for keys, at in places if want <= keys), None)


def read_plan(path: Path, places: list[tuple[set[str], Point]]) -> list[Project]:
    table = pd.read_csv(path, dtype=str).fillna("")
    lacking = set(COLUMNS) - set(table.columns)
    if lacking:
        raise ValueError(f"{path}: no column {', '.join(sorted(lacking))}")
    projects = []
    for row in table.itertuples():
        ends = [str(row.cross_a)] + ([str(row.cross_b)] if row.kind == "segment" else [])
        points = [locate(str(row.street), end, places) for end in ends]
        missing = [end for end, at in zip(ends, points, strict=True) if at is None]
        projects.append(
            Project(
                plan_id=str(row.plan_id),
                tier=str(row.tier),
                kind=str(row.kind),
                street=str(row.street),
                description=str(row.description),
                points=[p for p in points if p is not None] if not missing else [],
                missing=(
                    f"no intersection of {row.street} and {' or '.join(missing)} in the ranking"
                    if missing
                    else ""
                ),
            )
        )
    return projects


def distance(point: Point, project: Project) -> float:
    """Metres from ``point`` to a project: to its spot, or to the line between a segment's
    ends (a street is near enough straight between two cross streets for this)."""
    if not project.points:
        return math.inf
    if len(project.points) == 1:
        return metres(point, project.points[0])
    (a, b) = project.points[:2]
    lat0 = math.radians(point[0])

    def xy(p: Point) -> tuple[float, float]:
        return ((p[1] - point[1]) * 111_320 * math.cos(lat0), (p[0] - point[0]) * 111_320)

    (ax, ay), (bx, by) = xy(a), xy(b)
    dx, dy = bx - ax, by - ay
    length = dx * dx + dy * dy
    t = 0.0 if length == 0 else max(0.0, min(1.0, -(ax * dx + ay * dy) / length))
    return math.hypot(ax + t * dx, ay + t * dy)


def check(
    facts: dict[str, Any], projects: list[Project], standouts: pd.DataFrame
) -> dict[str, Any]:
    corners = []
    for entry in facts["entries"]:
        for corner in entry["corners"]:
            at = (corner["lat"], corner["lon"])
            nearest = min(projects, key=lambda p: distance(at, p), default=None)
            gap = distance(at, nearest) if nearest else math.inf
            corners.append(
                {
                    "entry": entry["id"],
                    "name": corner["name"],
                    "tag": "in plan"
                    if gap <= IN_M
                    else "near plan"
                    if gap <= NEAR_M
                    else "not in plan",
                    "nearest": None
                    if nearest is None or math.isinf(gap)
                    else {"plan_id": nearest.plan_id, "tier": nearest.tier, "metres": round(gap)},
                }
            )
    places = [(c["lat"], c["lon"]) for e in facts["entries"] for c in e["corners"]]
    marks = [
        (ranking.named(streets), (float(lat), float(lon)))
        for streets, lat, lon in zip(
            standouts.streets, standouts.latitude, standouts.longitude, strict=True
        )
    ]
    unflagged = []
    for project in projects:
        if project.tier.strip().lower() != TOP_TIER or not project.points:
            continue
        if any(distance(p, project) <= NEAR_M for p in places):
            continue
        standing = [
            {"place": n, "name": name}
            for n, (name, at) in enumerate(marks, start=1)
            if distance(at, project) <= NEAR_M
        ]
        unflagged.append(
            {
                "plan_id": project.plan_id,
                "street": project.street,
                "kind": project.kind,
                "description": project.description,
                "standout_corners_near": standing,
            }
        )
    redesigned = [
        {
            "entry": entry["id"],
            "corner": r["corner"],
            "what": r["what"],
            "crash_months": r["crash_months"],
            "changes": [f"{c['month']} ({c['cutoff']})" for c in r["changes"]],
        }
        for entry in facts["entries"]
        for r in entry.get("recent_redesigns", [])
    ]
    return {
        "city": facts["city"],
        "redesigned": redesigned,
        "rule": f"in plan: within {IN_M:g} m of a plan project; near plan: within {NEAR_M:g} m",
        "corners": corners,
        "top_tier_not_flagged": unflagged,
        "not_placed": [{"plan_id": p.plan_id, "why": p.missing} for p in projects if p.missing],
    }


def summary(found: dict[str, Any]) -> str:
    lines = [f"# Plan check: {found['city']['name']} (internal, not for publishing)", ""]
    lines += [f"Rule: {found['rule']}.", "", "## Report corners", ""]
    for c in found["corners"]:
        near = c["nearest"]
        said = f" (nearest {near['plan_id']}, {near['tier']}, {near['metres']} m)" if near else ""
        lines.append(f"- {c['entry']} {c['name']}: **{c['tag']}**{said}")
    lines += ["", "## Top-tier plan projects no listed corner is near", ""]
    for p in found["top_tier_not_flagged"]:
        standing = ", ".join(
            f"stand-out #{s['place']} {s['name']}" for s in p["standout_corners_near"]
        )
        lines.append(
            f"- {p['plan_id']} {p['street']} ({p['kind']}): {p['description']}"
            + (f" — near {standing}" if standing else " — no stand-out corner near")
        )
    if found.get("redesigned"):
        lines += ["", "## Listed corners the city has redesigned", ""]
        lines += [
            f"- {r['entry']} {r['corner']}: {r['what']} Changes from {', '.join(r['changes'])};"
            f" crashes recorded in {', '.join(r['crash_months'])}."
            for r in found["redesigned"]
        ]
    if found["not_placed"]:
        lines += ["", "## Plan rows not placed", ""]
        lines += [f"- {p['plan_id']}: {p['why']}" for p in found["not_placed"]]
    return "\n".join(lines) + "\n"


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("facts", type=Path, help="the city's facts.json")
    parser.add_argument("plan", type=Path, help="the hand-made table of the plan's projects")
    parser.add_argument("--ranking", type=Path, required=True, help="intersection_ranking.csv")
    args = parser.parse_args(argv)
    facts = json.loads(args.facts.read_text())
    table = pd.read_csv(args.ranking)
    projects = read_plan(args.plan, intersections(table))
    standouts = ranking.unusual(args.ranking)
    found = check(facts, projects, standouts if standouts is not None else table.head(0))
    (args.facts.parent / "plan_check.json").write_text(json.dumps(found, indent=1) + "\n")
    (args.facts.parent / "plan_check.md").write_text(summary(found))
    print(f"wrote {args.facts.parent / 'plan_check.md'}")


if __name__ == "__main__":
    main()
