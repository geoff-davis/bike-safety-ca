"""An internal check of a city report's corners against the city's own plan.

Not published. The plan's items, as ``plan_items extract`` read them from the plan
(``data/plans/<city>_plan_items.json``: ``id``, ``priority``, ``kind``, ``street``,
``cross_a``, ``cross_b``, ``page``), are placed on the map from the city's
intersection ranking: a spot is the intersection of ``street`` and ``cross_a``, a
segment the stretch of ``street`` from ``cross_a`` to ``cross_b``; an area is not
placed. Streets are matched as the crash merge matches them
(``network.junctions.road_key``), so "N San Antonio Rd" finds "San Antonio Road".

Each corner in the report's facts is then *in plan* (within ``IN_M`` of a plan
spot or segment), *near plan* (within ``NEAR_M``) or *not in plan*; and every
plan project of the top tier that no listed corner is near is listed, with its
place among the city's stand-out corners if it is one.

``python -m bike_safety_ca.actions.plan_check FACTS ITEMS --ranking CSV``
writes ``plan_check.json`` and ``plan_check.md`` beside the facts.
"""

from __future__ import annotations

import argparse
import functools
import json
import math
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import pandas as pd

from bike_safety_ca.actions.facts import metres
from bike_safety_ca.network.junctions import road_key, street_key
from bike_safety_ca.report import corner_states, ranking

IN_M = 50.0
NEAR_M = 150.0
# An item of the top tier: its priority, as the plan words it, begins so ("High",
# "high priority").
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
    page: int | None = None  # the plan's page it is on


def project_of(item: dict[str, Any], places: list[tuple[set[str], Point]]) -> Project:
    """A plan item placed on the map, or with why it could not be (``missing``)."""
    street = str(item.get("street", ""))
    project = Project(
        plan_id=str(item.get("id", "")),
        tier=str(item.get("priority", "")),
        kind=str(item.get("kind", "")),
        street=street,
        description=str(item.get("table", "")),
        points=[],
        page=item["page"] if isinstance(item.get("page"), int) else None,
    )
    if project.kind == "area":
        project.missing = "an area, not a spot or a stretch"
        return project
    ends = [str(item.get("cross_a", ""))]
    if project.kind == "segment":
        ends.append(str(item.get("cross_b", "")))
    points = [locate(street, end, places) for end in ends]
    missing = [end or "(unnamed)" for end, at in zip(ends, points, strict=True) if at is None]
    if missing:
        project.missing = f"no intersection of {street} and {' or '.join(missing)}"
    else:
        project.points = [p for p in points if p is not None]
    return project


def _keys(streets: Any) -> set[str]:
    """A junction's streets as the ranking names them ("27TH STREET"), with their types:
    ``locate`` matches a name to them by ``road_key`` and, where both give one, type."""
    return {s.strip() for s in str(streets).split(";") if s.strip()} if pd.notna(streets) else set()


@functools.cache
def _parts(name: str) -> tuple[str, str]:
    """A street name's ``road_key`` and its type in full ("AVENUE"), or "" for none."""
    key = road_key(name)
    return key, street_key(name).removeprefix(key).strip()


def _fits(name: str, key: str, strict: bool) -> bool:
    """Whether a plan's street name may be the junction street ``key``: the same
    ``road_key`` and, ``strict``, the same type where both give one."""
    (n, a), (k, b) = _parts(name), _parts(key)
    if n != k:
        return False
    return not strict or not a or not b or a == b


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
    want = {_parts(a)[0], _parts(b)[0]}
    if "" in want:
        return None
    # A junction whose streets have the types the plan gives is taken first, so a
    # plan's "26th Ave" at "E 27th St" is Oakland's 26th Avenue, not its 26th Street;
    # then one by name alone, since plans often give a street the wrong type ("Kains
    # Street" for Kains Avenue). Each name is its own street of the junction either
    # way: "Broadway Ter" at "Broadway" is not met by a corner of Broadway alone.
    for strict in (True, False):
        for keys, at in places:
            if want <= {_parts(k)[0] for k in keys} and any(
                _fits(a, x, strict) and _fits(b, y, strict) for x in keys for y in keys if x != y
            ):
                return at
    return None


def read_plan(
    path: Path, places: list[tuple[set[str], Point]], city: str
) -> tuple[list[Project], dict[str, Any]]:
    """The items in ``path`` (a ``plan_items`` file), each placed if it can be, and the
    plan document they were read from (``plan``, ``url``, ``pdf_sha256``).

    Items read from another city's plan are refused: placed at this city's corners of
    the same name they would read as this city's plan."""
    held = json.loads(path.read_text())
    items = held.get("items") if isinstance(held, dict) else None
    if not isinstance(items, list):
        raise ValueError(f"{path}: not a plan items file (no list of items)")
    if held.get("city") != city:
        raise ValueError(f"{path} holds items for {held.get('city')!r}, not {city!r}")
    document = {k: held.get(k) for k in ("plan", "url", "pdf_sha256")}
    return [project_of(item, places) for item in items if isinstance(item, dict)], document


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
    facts: dict[str, Any],
    projects: list[Project],
    standouts: pd.DataFrame,
    document: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """The check of the facts' corners against the plan's ``projects``; ``document``,
    the plan the projects' pages are in, is kept with them."""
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
                    else {
                        "plan_id": nearest.plan_id,
                        "tier": nearest.tier,
                        "metres": round(gap),
                        "page": nearest.page,
                    },
                }
            )
    places = [(c["lat"], c["lon"]) for e in facts["entries"] for c in e["corners"]]
    # Each stand-out corner by the number the site gives it (``listed``, the city's corner
    # states: ``None`` for one off the list after a change); a table without the numbers
    # is numbered in its own order.
    numbers = (
        [None if pd.isna(n) else int(n) for n in standouts["listed"]]
        if "listed" in standouts
        else list(range(1, len(standouts) + 1))
    )
    marks = [
        (ranking.named(streets), (float(lat), float(lon)), number)
        for streets, lat, lon, number in zip(
            standouts.streets, standouts.latitude, standouts.longitude, numbers, strict=True
        )
    ]
    unflagged = []
    for project in projects:
        if not project.tier.strip().lower().startswith(TOP_TIER) or not project.points:
            continue
        if any(distance(p, project) <= NEAR_M for p in places):
            continue
        standing = [
            {"place": n, "name": name} for name, at, n in marks if distance(at, project) <= NEAR_M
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
        "plan": document or {},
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
            f"stand-out #{s['place']} {s['name']}"
            if s["place"] is not None
            else f"changed stand-out {s['name']} (off the list)"
            for s in p["standout_corners_near"]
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
    parser.add_argument("plan", type=Path, help="the city's plan items (plan_items.json)")
    parser.add_argument("--ranking", type=Path, required=True, help="intersection_ranking.csv")
    args = parser.parse_args(argv)
    facts = json.loads(args.facts.read_text())
    table = pd.read_csv(args.ranking)
    city = facts["city"]["id"] if isinstance(facts.get("city"), dict) else facts.get("city")
    try:
        projects, document = read_plan(args.plan, intersections(table), str(city))
    except ValueError as err:
        raise SystemExit(str(err)) from err
    # Numbered as the site numbers them (the city's corner states), where they are written.
    held = corner_states.load(args.ranking)
    standouts = (
        corner_states.listing_rows(ranking.read(args.ranking), held, watched=True)
        if held is not None
        else ranking.unusual(args.ranking)
    )
    found = check(facts, projects, standouts if standouts is not None else table.head(0), document)
    (args.facts.parent / "plan_check.json").write_text(json.dumps(found, indent=1) + "\n")
    (args.facts.parent / "plan_check.md").write_text(summary(found))
    print(f"wrote {args.facts.parent / 'plan_check.md'}")


if __name__ == "__main__":
    main()
