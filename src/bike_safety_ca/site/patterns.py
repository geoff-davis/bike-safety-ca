"""What sets a city's crashes apart from the other cities on the site, for its page
("Patterns across the city") and its report: how drivers were moving, how many of the worst
crashes were after dark, and the violations police recorded, for biking and for walking.

A city is compared with a typical one: the median of the other cities' shares. A line is said
only when the share is higher by luck too rarely, on enough crashes, and by enough to matter
(``said``). Nothing here is about signals: the records do not say which corners have one.
"""

import json
from collections import Counter
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass, field
from html import escape as e
from pathlib import Path
from statistics import median
from typing import Any, NamedTuple

from scipy.stats import binom

from bike_safety_ca.report import codes, corner_clues, keys
from bike_safety_ca.site import violations

# About 800 shares are looked at (some 20 for biking and 20 for walking in each of 22
# cities), so at one in a thousand less than one line is expected by luck.
CHANCE = 0.001
LEAST = 10  # crashes with the pattern
MORE, TIMES = 0.05, 1.25  # five points above the typical city, and a quarter as much again
ROUND = 1e-9  # so a share exactly at a bound is not lost to rounding
ENOUGH, CITIES = 20, 5  # crashes a share is taken of, and cities a typical one is taken over
LINES = 3  # said for each way of getting about
BAD = ("1", "2")  # killed, seriously hurt
MOTOR = (codes.CAR, codes.MOTORCYCLE, codes.OTHER)
NO_YIELD_WALKER = codes.CAUSES["10"]

Key = str | violations.Group  # one of ``OF``, or a violation
# What each share is taken of (``Counts.of``); a violation's is of the crashes with a driver.
OF = {"left": "moving", "right": "moving", "straight": "moving", "dark": "light",
      "driver at fault": "driver", "other at fault": "driver", "no driver": "involved"}  # fmt: skip
LINED = ("left", "right", "straight", "dark")  # said on a city's page, with the violations
SERIOUS = ("straight", "dark")  # of these, said of the crashes that killed or seriously hurt


@dataclass
class Counts:
    """A city's crashes of one kind: how many have each pattern, and of how many."""

    has: Counter[Key] = field(default_factory=Counter)
    of: Counter[str] = field(default_factory=Counter)

    def total(self, key: Key) -> int:
        return self.of[OF.get(key, "driver") if isinstance(key, str) else "driver"]

    def share(self, key: Key) -> float | None:
        """None on too few crashes to say."""
        total = self.total(key)
        return self.has[key] / total if total >= ENOUGH else None


class City(NamedTuple):
    """A city's crashes, and those of them that killed or seriously hurt someone."""

    all: Counts
    bad: Counts

    def of(self, key: Key) -> Counts:
        return self.bad if key in SERIOUS else self.all


class Found(NamedTuple):
    key: Key
    has: int
    total: int
    share: float
    typical: float
    chance: float


def _move(crash: Mapping[str, Any], driver: Mapping[str, Any], walking: bool) -> str | None:
    """How the crash's one driver was moving, None where the record does not say. A walking
    map keeps it in the crash's kind, not with the party."""
    if walking:
        said = str(crash.get("coll") or "").partition(";")[0]
        ways = {"left": "driver turning left", "right": "driver turning right",
                "straight": "driver going straight"}  # fmt: skip
        if not said.startswith(("driver ", "vehicle ")) or "unstated" in said:
            return None
        return next((way for way, words in ways.items() if said == words), "")
    move = driver.get("m")
    if move in (None, keys.NOT_STATED):
        return None
    held = {"left": "left turn", "right": "right turn", "straight": "straight"}
    return next((way for way, name in held.items() if move == keys.MOVEMENT[name]), "")


def city(crashes: Iterable[Mapping[str, Any]], walking: bool) -> City:
    rows = list(crashes)
    return City(count(rows, walking), count((r for r in rows if r.get("sv") in BAD), walking))


def count(crashes: Iterable[Mapping[str, Any]], walking: bool) -> Counts:
    """A map's crashes in the city itself, at intersections and between them. How a driver
    was moving is counted where the crash was between one driver and one person."""
    found = Counts()
    who = codes.PEDESTRIAN if walking else codes.BICYCLE
    for crash in crashes:
        if not crash.get("la") or crash.get("eg"):
            continue
        parties = crash.get("p") or []
        found.of["all"] += 1
        drivers = [
            p
            for p in parties
            if p.get("k") in MOTOR and (p.get("f") or p.get("m") != violations.PARKED)
        ]
        if parties:  # else nobody is on record, and a driver may have been there
            found.of["involved"] += 1
            found.has["no driver"] += not drivers
        # The dark is of every crash, with a driver or not.
        if crash.get("lt") not in (None, "", "-"):
            found.of["light"] += 1
            found.has["dark"] += crash["lt"] in ("C", "D", "E")
        people = [p for p in parties if p.get("k") == who]
        if not drivers or not people:
            continue
        found.of["driver"] += 1
        blamed = [any(p.get("f") for p in side) for side in (drivers, people)]
        if blamed[0] != blamed[1]:
            side = violations.DRIVER if blamed[0] else violations.CYCLIST
            found.has["driver at fault" if blamed[0] else "other at fault"] += 1
            # The walking maps have no violation to say of a pedestrian. A driver "not
            # yielding to a pedestrian" in a bike crash is how some agencies code a cyclist
            # in a crosswalk, so it is not compared between cities.
            cause = str(crash.get("cause") or "")
            if not (walking and side == violations.CYCLIST) and (
                walking or cause != NO_YIELD_WALKER
            ):
                found.has[cause, side] += 1
        if len(parties) == 2 and (way := _move(crash, drivers[0], walking)) is not None:
            found.of["moving"] += 1
            if way:
                found.has[way] += 1
    return found


def typical(others: Iterable[Counts], key: Key) -> float | None:
    """The median share of the other cities with enough crashes; None with too few cities."""
    shares = [s for c in others if (s := c.share(key)) is not None]
    return median(shares) if len(shares) >= CITIES else None


def said(here: City, others: Sequence[City]) -> list[Found]:
    """What is said of a city, the least likely by luck first, ``LINES`` at most."""
    found = []
    looked_at: list[Key] = [*LINED, *violations.WORDS]
    for key in looked_at:
        mine = here.of(key)
        share, usual = mine.share(key), typical([c.of(key) for c in others], key)
        if share is None or usual is None:
            continue
        has, total = mine.has[key], mine.total(key)
        # One more crash than none, so a violation others never record is no certainty.
        chance = float(binom.sf(has - 1, total, max(usual, 1 / (total + 1))))
        gap = share - usual >= MORE - ROUND and share >= TIMES * usual - ROUND
        if has >= LEAST and chance < CHANCE and gap:
            found.append(Found(key, has, total, share, usual, chance))
    found.sort(key=lambda f: (f.chance, str(f.key)))
    turns = {f.key for f in found} & {"left", "right"}
    if turns:  # an improper turn says the same again
        found = [f for f in found if f.key != (codes.CAUSES["08"], violations.DRIVER)]
    return found[:LINES]


# What follows "The driver was", of all the crashes or of the worst (``SERIOUS``).
MOVES = {"left": "turning left", "right": "turning right", "straight": "going straight"}
WHO = {False: "bike", True: "pedestrian"}
HURT = " that killed or seriously hurt someone"  # the worst injury in the crash, whoever's
_TURNS = "how drivers turn across cyclists’ path"
# What is worth looking at, where a corner's own list (``corner_clues``) has no words for a
# whole city. None names a signal: the records do not say which corners have one.
LOOK: dict[tuple[bool, Key], str] = {
    (False, "straight"): "drivers’ speeds, and separated bike lanes, on the busiest streets",
    (True, "right"): "how drivers turn right across the crosswalk",
    (True, "straight"): "drivers’ speeds, and safer crosswalks, on the busiest streets",
    (False, (codes.DOOR, violations.DRIVER)): "bike lanes that keep cyclists clear of car doors",
    (False, (codes.CAUSES["05"], violations.CYCLIST)): "streets without a safe bike lane or crossing,"
    " which can lead cyclists to ride on the wrong side",
    (False, (codes.CAUSES["08"], violations.DRIVER)): _TURNS,
    (False, (codes.CAUSES["09"], violations.DRIVER)): "sight lines, and how fast drivers turn, at intersections",
    (False, (codes.CAUSES["09"], violations.CYCLIST)): "how well cyclists and drivers can see each other where"
    " bike routes cross busy streets",
    (False, (codes.CAUSES["12"], violations.CYCLIST)): "how easy the lights and stop signs on bike routes are to see",
    (True, (codes.CAUSES["10"], violations.DRIVER)): "crosswalks where drivers do not stop, for changes such as"
    " raised crosswalks or flashing beacons",
}  # fmt: skip

_SIGNS = "how easy lights and stop signs are to see"
_SPEED = "drivers’ speeds on the busiest streets"
# The rest, in either kind of crash.
VIOLATIONS: dict[violations.Group, str] = {
    (codes.CAUSES["03"], violations.DRIVER): _SPEED,
    (codes.CAUSES["03"], violations.CYCLIST): "steep streets and tight corners on bike routes",
    (codes.CAUSES["05"], violations.DRIVER): "streets where drivers cross the center line",
    (codes.CAUSES["05"], violations.CYCLIST): "streets without a safe bike lane or crossing",
    (codes.CAUSES["07"], violations.DRIVER): "streets where drivers change lanes often",
    (codes.CAUSES["07"], violations.CYCLIST): "streets where cyclists must move out of a bike lane",
    (codes.CAUSES["08"], violations.DRIVER): "how drivers turn at intersections",
    (codes.CAUSES["08"], violations.CYCLIST): "how cyclists turn across traffic, and safer ways to",
    (codes.CAUSES["09"], violations.DRIVER): "sight lines, and how fast drivers turn, at intersections",
    (codes.CAUSES["09"], violations.CYCLIST): "sight lines where bike routes cross busy streets",
    (codes.CAUSES["10"], violations.DRIVER): "crosswalks where drivers do not stop",
    (codes.CAUSES["10"], violations.CYCLIST): "where people walking and biking share space",
    (codes.CAUSES["12"], violations.DRIVER): _SIGNS,
    (codes.CAUSES["12"], violations.CYCLIST): _SIGNS,
    (codes.CAUSES["21"], violations.DRIVER): "driveways and parking where drivers back up or pull out",
    (codes.CAUSES["21"], violations.CYCLIST): "where cyclists join traffic, such as from driveways",
    (codes.DOOR, violations.DRIVER): "how close parked cars are to people passing",
}  # fmt: skip


def percent(share: float) -> str:
    return f"{share:.0%}" if share >= 0.01 else "under 1%"


def _look(key: Key, walking: bool) -> str:
    if words := LOOK.get((walking, key)):
        return f" Worth looking at: {words}."
    if isinstance(key, tuple):
        return f" Worth looking at: {VIOLATIONS[key]}."
    known = corner_clues.walking_look if walking else corner_clues.look
    found = known(key)
    if found is None:
        return ""
    words, source = found
    link = f' (<a href="{e(source.url)}">{e(source.short)}</a>)' if source else ""
    return f" Worth looking at: {words}{link}."


def sentence(found: Found, walking: bool) -> str:
    """The line for a pattern, its share here and in a typical city."""
    share, usual = percent(found.share), percent(found.typical)
    crashes = f"{WHO[walking]} crashes"
    if isinstance(found.key, tuple):
        what = (
            f"Police recorded {violations.WORDS[found.key]} in {share} of {crashes} with a driver"
        )
    elif found.key == "dark":
        what = f"It was dark in {share} of the {crashes}{HURT}"
    elif found.key in SERIOUS:
        what = f"The driver was {MOVES[found.key]} in {share} of the {crashes} with a driver{HURT}"
    else:
        what = f"The driver was {MOVES[found.key]} in {share} of {crashes} with a driver"
    return f"{what}. In a typical city here it is {usual}.{_look(found.key, walking)}"


Cities = Mapping[str, Mapping[bool, City]]  # by the city's id, then walking or not


def lines(cities: Cities, id: str, walking: bool) -> list[str]:
    """What is said of one city's biking or walking crashes."""
    here = cities.get(id, {}).get(walking)
    if here is None:
        return []
    others = [held[walking] for other, held in cities.items() if other != id and walking in held]
    return [sentence(found, walking) for found in said(here, others)]


def alone(cities: Cities, id: str, name: str) -> str:
    """The bike crashes no driver was in, said of a city by itself and not ranked: police
    reports miss most of them, some cities' more than others'."""
    here = cities.get(id, {}).get(False)
    share = here.all.share("no driver") if here is not None else None
    if share is None:
        return ""
    return f"In {percent(share)} of {name}’s bike crashes, no driver was involved."


def section(cities: Cities, id: str, name: str, caution: str = "") -> str:
    """The section "Patterns across the city" of its page; nothing for a site of too few cities to
    have a typical one. ``caution``: the city's missing reports, in words."""
    if len(cities) <= CITIES or id not in cities:
        return ""
    held = {walking: lines(cities, id, walking) for walking in (False, True)}
    parts = [
        f"<h3>{'Walking' if walking else 'Biking'}</h3><ul>"
        + "".join(f"<li>{line}</li>" for line in found)
        + "</ul>"
        for walking, found in held.items()
        if found
    ]
    modes = [m for m, w in (("biking", False), ("walking", True)) if w in cities[id]]
    none = [m for m, w in (("biking", False), ("walking", True)) if w in cities[id] and not held[w]]
    if none:
        parts.append(
            f"<p>In {e(name)}’s {' and '.join(none)} crashes, no pattern we checked is clearly more"
            " common than in the other cities here.</p>"
        )
    police = any("Police recorded" in line for found in held.values() for line in found)
    notes = [
        f"A typical city is the middle one of the other {len(cities) - 1} cities on this site.",
        "Shares for how the driver was moving are of crashes with one driver and one other"
        " person. They, and shares for the dark, leave out crashes where the police report does"
        " not say."
        if any("driver was" in line or "It was dark" in line for f in held.values() for line in f)
        else "",
        "Violations are the police officer’s judgment." if police else "",
        e(caution),
    ]  # fmt: skip
    return (
        '<section class="city-patterns"><h2 id="patterns">Patterns across the city</h2>'
        f"<p>How {e(name)}’s {' and '.join(modes)} crashes compare with a typical city’s here.</p>"
        + "".join(parts)
        + (f"<p>{e(said_alone)}</p>" if (said_alone := alone(cities, id, name)) else "")
        + f'<p class="sub">{" ".join(n for n in notes if n)}</p></section>'
    )


TOTALS = Path("site/city_totals.json")  # ``checks.city_totals``
AGES = 0.75  # of the drivers with an age on record, before older drivers are said
TOP = 3  # violations of each side in the report's table
Share = tuple[int, int]  # how many, of how many


def totals(path: Path = TOTALS) -> dict[str, Any]:
    return json.loads(path.read_text()) if path.exists() else {}


def _cells(here: Share, others: Iterable[Share]) -> str:
    """A city's share and the typical one; a dash for either on too few."""
    has, total = here
    shares = [h / n for h, n in others if n >= ENOUGH]
    mine = (
        f"{percent(has / total)} <small>({has:,} of {total:,})</small>" if total >= ENOUGH else "–"
    )
    usual = percent(median(shares)) if len(shares) >= CITIES else "–"
    return f'<td class="n">{mine}</td><td class="n">{usual}</td>'


def _row(label: str, pairs: Iterable[tuple[Share, list[Share]]]) -> str:
    return f'<tr><th scope="row">{e(label)}</th>{"".join(_cells(*p) for p in pairs)}</tr>'


def _table(cities: Cities, more: Mapping[str, Any], id: str, name: str, walking: bool) -> str:
    here = cities[id][walking]
    rest = [held[walking] for other, held in cities.items() if other != id and walking in held]
    mode, person = ("walk", "Pedestrian") if walking else ("bike", "Cyclist")

    def row(label: str, key: Key) -> str:
        def share(counts: Counts) -> Share:
            return counts.has[key], counts.total(key)

        return _row(label, [(share(here[n]), [share(c[n]) for c in rest]) for n in (0, 1)])

    def left(kind: str) -> tuple[Share, list[Share]]:
        shares = {i: (m[mode][kind]["has"], m[mode][kind]["total"]) for i, m in more.items()}
        return shares.pop(id), list(shares.values())

    rows = [
        row("Driver turning left", "left"),
        row("Driver turning right", "right"),
        row("Driver going straight", "straight"),
        row("After dark (with or without a driver)", "dark"),
        row("Driver at fault", "driver at fault"),
        row(f"{person} at fault", "other at fault"),
    ]
    if id in more:
        rows.append(_row("Hit-and-run", [left("hit_run"), left("hit_run_serious")]))
    for side in (violations.DRIVER,) if walking else (violations.DRIVER, violations.CYCLIST):
        top = sorted(
            (k for k in violations.WORDS if k[1] == side and here.all.has[k]),
            key=lambda k: (-here.all.has[k], k),
        )
        for key in top[:TOP]:
            words = violations.WORDS[key]
            rows.append(row(f"Violation: {words}", key))
    return (
        f"<h3>{'Walking' if walking else 'Biking'}</h3>"
        '<table class="compared"><thead><tr><th rowspan="2" scope="col">Share of crashes</th>'
        '<th colspan="2" scope="colgroup">All crashes</th>'
        '<th colspan="2" scope="colgroup">Killed or seriously hurt</th></tr><tr>'
        + f'<th scope="col">{e(name)}</th><th scope="col">Typical city</th>' * 2
        + f"</tr></thead><tbody>{''.join(rows)}</tbody></table>"
    )


def older(more: Mapping[str, Any], id: str, name: str) -> str:
    """How often drivers of 65 or more were in the city's crashes, beside the drivers on its
    streets at the same hours; nothing where too few drivers' ages are on record."""
    said = []
    for mode, who in (("bike", "bike"), ("walk", "pedestrian")):
        held = more.get(id, {}).get(mode, {}).get("older")
        if not held or held["usual"] is None or held["matched"] < ENOUGH:
            continue
        if held["known"] >= AGES * held["drivers"]:
            said.append(
                f"{percent(held['has'] / held['matched'])} of the drivers in {who} crashes"
                f" ({held['has']:,} of {held['matched']:,}), against {percent(held['usual'])}"
            )
    if not said:
        return ""
    return (
        f"<p>Drivers aged 65 or older were {'; and '.join(said)} of the drivers on {e(name)}’s"
        " streets at the same hours. The second figure is taken from drivers not at fault in"
        " two-car crashes. Drivers whose age is not on record, such as many who left the scene,"
        " are left out. Two-car crashes also happen on freeways and wide roads, so part of the"
        " difference may be where people drive.</p>"
    )


def report(cities: Cities, more: Mapping[str, Any], id: str, name: str, caution: str = "") -> str:
    """The city beside a typical one, for its report: every measure, not only what is said
    on its page."""
    if len(cities) <= CITIES or id not in cities:
        return ""
    said_alone = alone(cities, id, name)
    return (
        f'<section class="city-compared"><h2>How {e(name)}’s crashes compare</h2>'
        f"<p>A typical city is the middle one of the other {len(cities) - 1} cities on"
        " bikesafetyca.org. A difference can be chance where the numbers are small.</p>"
        + "".join(_table(cities, more, id, name, w) for w in (False, True) if w in cities[id])
        + older(more, id, name)
        + (f"<p>{e(said_alone)}</p>" if said_alone else "")
        + '<p class="sub">Movements are from crashes of one driver and one person where the'
        " report says how the driver was moving; fault and violations are from crashes with a"
        " driver, and are the police officer’s judgment. Riding on the wrong side can point to"
        " streets without a safe bike lane or crossing. A dash marks fewer than"
        f" {ENOUGH} crashes.{' ' + e(caution) if caution else ''}</p></section>"
    )
