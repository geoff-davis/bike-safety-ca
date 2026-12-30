"""The further parts of a corner's page (``corner_pages``): what its crashes share beside the
rest of the city's, its count beside similar intersections' and our estimate, how the
crashes happened, what the city's plan proposes, the route studies, and the streets and
listed corners around it. Each says nothing where its data has nothing for the corner."""

import math
import re
from collections import Counter
from collections.abc import Iterable, Mapping, Sequence
from html import escape as e
from typing import Any

import pandas as pd
from scipy.stats import hypergeom

from bike_safety_ca.report import corner_clues, ranking
from bike_safety_ca.report.corner_clues import Shared
from bike_safety_ca.report.kinds import metres
from bike_safety_ca.site import corner_history, violations

HOW = {"bike": "risky-intersections", "walk": "walking-intersections"}  # the method pages
KIND = {"bike": "bike", "walk": "pedestrian"}
FALSE_ALARMS = 0.10  # of the shares said to be well above the city's, about this many by luck
WORDS = {
    "bike": {
        "dark": "After dark",
        "left": "The other vehicle was turning left",
        "right": "The other vehicle was turning right",
        "same": "The other vehicle was going the same way",
        "cross": "The other vehicle came from the cyclist’s left or right",
        "signal": "Someone ran a light or stop sign",
        "child": "Someone 18 or under was involved",
    },
    "walk": {
        "dark": "After dark",
        "left": "The driver was turning left",
        "turn": "The driver was turning",
        "straight": "The driver was going straight",
        "signal": "Someone ran a light or stop sign",
        "child": "Someone 18 or under was involved",
    },
}


# --- what the crashes share -------------------------------------------------


def tally(rows: Iterable[Mapping[str, Any]], walking: bool) -> dict[str, tuple[int, int]]:
    """For each pattern, how many crashes had it and how many have it on record."""
    has: Counter[str] = Counter()
    known: Counter[str] = Counter()
    for row in rows:
        for key, value in (
            corner_clues.walking_flags(row) if walking else corner_clues.flags(row)
        ).items():
            if value is not None:
                known[key] += 1
                has[key] += bool(value)
    return {key: (has[key], known[key]) for key in known}


def elsewhere(
    city: Mapping[str, tuple[int, int]], here: Mapping[str, tuple[int, int]], key: str
) -> tuple[int, int]:
    """A pattern's crashes at the city's other intersections: how many had it, of how many."""
    x, n = city.get(key, (0, 0))
    a, b = here.get(key, (0, 0))
    return max(x - a, 0), max(n - b, 0)


def well_above(tests: Mapping[Any, tuple[int, int, int, int]]) -> set[Any]:
    """Which corners' patterns are well above the city's other intersections: those whose
    count would be this high by luck too rarely (Fisher's exact test, which allows for
    the rest of the city being a count too, however small), allowing for how many are
    looked at (Benjamini and Hochberg, ``FALSE_ALARMS``). ``tests``: how many had it, of
    how many, here and then elsewhere, for every pattern that could be shown and not only
    those that are."""
    chance = sorted(
        (float(hypergeom.sf(x - 1, n + total, x + others, n)), key)
        for key, (x, n, others, total) in tests.items()
    )
    last = max(
        (i for i, (p, _) in enumerate(chance, 1) if p <= FALSE_ALARMS * i / len(chance)), default=0
    )
    return {key for _, key in chance[:last]}


def _rate(share: float) -> str:
    return f"{share:.0%}" if share >= 0.01 else "under 1%"


def common(
    found: Sequence[Shared],
    mode: str,
    city: str,
    usual: Mapping[str, float],
    above: set[str],
    violation: violations.Violation | None = None,
    note: str = "",
    signal: str = "",
) -> str:
    """What a corner's crashes have in common, each beside its share at the city's other
    intersections, then its most common ``violation``, with what is said of it there
    (``note``). A violation for running a light or stop sign takes the place of the line
    that someone did: it says the same of the same crashes, and who. ``signal``: whether the
    corner has a traffic signal, in words (``corner_clues.signal_said``)."""
    items = []
    for p in found:
        if p.key == "signal" and violation is not None and violation.cause == violations.SIGNALS:
            continue
        of = f"all {p.has}" if p.has == p.known else f"{p.has} of {p.known}"
        if p.known != p.crashes:
            of += " where that is on record"
        share = usual.get(p.key)
        beside = ""
        if share is not None:
            rate = _rate(share)
            beside = (
                f" <strong>Well above {e(city)}’s other intersections ({rate}).</strong>"
                if p.key in above
                else f" At {e(city)}’s other intersections it is {rate}."
            )
        items.append(f"<li>{WORDS[mode][p.key]}: {of}.{beside}</li>")
    if violation is not None:
        items.append(violations.line(violation, city, _rate(violation.share), note))
    if not items:
        return ""
    if signal:
        items.append(f"<li>{e(signal)}</li>")
    return f'<h3>What the crashes have in common</h3><ul class="common">{"".join(items)}</ul>'


# --- recorded and expected --------------------------------------------------


def compared(row: pd.Series | None, mode: str, years: tuple[int, int] | None, how: str = "") -> str:
    """The corner's count beside similar intersections' average and our estimate, over the
    ranking's own years, with what the estimate is and, closed, what it is based on. The
    ranking is as ``ranking.read`` gives it: a walking one under the biking names too."""
    names = [f"{which}_bike_crashes" for which in ("observed", "background", "expected")]
    if row is None or years is None or not set(names) <= set(row.index):
        return ""
    recorded, similar, ours = (float(pd.to_numeric(row[n], errors="coerce")) for n in names)
    if not all(math.isfinite(x) for x in (recorded, similar, ours)):
        return ""
    kind = KIND[mode]
    if recorded > ours:
        reads = (
            "It is lower than the count because a high count is often partly bad luck, and"
            " higher than the average because of the crashes recorded here."
            if ours > similar
            else "It is lower than the count because a high count is often partly bad luck."
        )
    else:
        reads = (
            "It is not below the count because it also uses the size of the roads, the car"
            " crashes here and the crashes along these streets."
        )
    count = float(row.get("car_crashes") or math.nan)
    cars = f"{int(count):,} crashes involving only cars" if pd.notna(count) else "car crashes"
    roads = ranking.why_lines(row, years)[0]
    also = " It also uses the shops and bus stops nearby." if mode == "walk" else ""
    return (
        '<h3>Recorded and expected</h3><table class="compared">'
        f"<caption>{kind.capitalize()} crashes, {years[0]}–{years[1]}</caption><tbody>"
        f'<tr><th scope="row">Recorded here</th><td>{int(recorded):,}</td></tr>'
        '<tr><th scope="row">Average at similar intersections</th>'
        f"<td>{ranking.shown(similar)}</td></tr>"
        f'<tr><th scope="row">Our estimate for this one</th><td>{ranking.shown(ours)}</td></tr>'
        "</tbody></table><p>The estimate is how many we would expect here over the same number"
        f" of years if nothing changed. {reads}</p>"
        '<details class="based"><summary>What the estimate is based on</summary>'
        f"<p>{e(roads.rstrip('.'))}. {int(recorded):,} {kind} crash{'' if recorded == 1 else 'es'}"
        f" and {cars} on record here. The {kind} crashes along these streets.{also}</p>"
        f"{f'<p>{how}</p>' if how else ''}</details>"
    )


# --- how the crashes happened -----------------------------------------------

DRIVER = {
    "driver going straight": "Driver going straight",
    "driver turning left": "Driver turning left",
    "driver turning right": "Driver turning right",
    "driver backing up": "Driver backing up",
}


def movements(rows: Sequence[Mapping[str, Any]]) -> str:
    """A walking crash's movements, counted by what the driver was doing."""
    said = Counter(
        DRIVER.get(str(r.get("coll") or "").partition(";")[0], "Something else, or not recorded")
        for r in rows
    )
    if len(rows) < corner_clues.LEAST:
        return ""
    order = [*DRIVER.values(), "Something else, or not recorded"]
    items = "".join(
        f"<li>{w}: {said[w]}</li>"
        for w in sorted(said, key=lambda w: (w == order[-1], -said[w], order.index(w)))
    )
    return f'<h3>How the crashes happened</h3><ul class="common">{items}</ul>'


# --- the city's plan --------------------------------------------------------


def _done(item: Mapping[str, Any], events: Sequence[Mapping[str, Any]], since: int) -> str:
    """The change we know was made here that is what the plan item asks for: the same
    street and class of bikeway, after the plan. Nothing else is said to be built."""
    from bike_safety_ca.plan_items import name_key  # it imports the site build

    want = re.search(r"Class (?:IV|I{1,3})\b", str(item.get("project") or ""))
    for event in events:
        label = str(event["label"])
        street = re.split(r" \(|:", label)[0]
        if (
            want
            and event.get("source")
            and event["start"] // 12 >= since
            and re.search(rf"{want[0]}\b", label)
            and name_key(street) == name_key(str(item["street"]))
        ):
            what = label.partition(": ")[2] or label
            when = corner_history._said_month(event["start"])
            return (
                f" <strong>Done here, {when}:</strong> {e(what)}"
                f' (<a href="{e(str(event["source"]))}">source</a>).'
            )
    return ""


def planned(
    lines: Mapping[str, Any] | None, key: str, events: Sequence[Mapping[str, Any]] = ()
) -> str:
    """What the city's plan lists at the corner, each item with where the plan has it;
    "" where it lists none, also where it only names the street. An item among the
    street changes the page lists (``events``) says it was done; no other is said to be."""
    from bike_safety_ca.plan_items import proposed  # these import the site build
    from bike_safety_ca.site import city_report

    if not lines or not lines["plan"].get("url"):
        return ""
    plan = lines["plan"]
    held = city_report._distinct([m for m in lines["entries"].get(key, []) if proposed(m)])
    if not held:
        return ""
    name = city_report._linked(e(str(plan["url"])), city_report._the(plan["plan"]))
    year = re.search(r"\b20\d\d\b", str(plan["plan"]))
    since = int(year[0]) if year else 0
    lead = f"What {name} lists at this intersection:"
    done = [_done(m, events, since) if since else "" for m in held]
    order = sorted(range(len(held)), key=lambda i: not done[i])
    cap = city_report.PLAN_CAP
    items = "".join(
        f"<li>{city_report._plan_said(plan, held[i])}.{done[i]}</li>" for i in order[:cap]
    )
    more = len(held) - cap
    if more > 0:
        items += f"<li>{more} more in the plan</li>"
    rest = [i for i in order if not done[i]]
    check = (
        ""
        if not rest
        else "<p>We haven’t checked whether the rest has been built.</p>"
        if len(rest) < len(held)
        else "<p>We haven’t checked whether this has been built.</p>"
    )
    words = (
        f'<p class="sub">Any timing or priority is the plan’s own, from {since}.</p>'
        if since
        else ""
    )
    return f'<h2>In the city’s plan</h2><p>{lead}</p><ul class="common">{items}</ul>{check}{words}'


# --- the streets around it --------------------------------------------------

WIDE, TALL, REACH = 640, 400, 480.0  # the drawing, and the metres from its middle to its side
ROADS = {"S": (1.2, "#d5dade"), "L": (3, "#d5dade"), "T": (4.5, "#c3cacf"), "M": (6.5, "#a7b0b6")}


def around(
    streets: Mapping[str, Any],
    labels: Sequence[Sequence[Any]],
    corner: Mapping[str, Any],
    others: Sequence[Mapping[str, Any]],
    opens: str,
) -> str:
    """A small drawing of the streets around the corner, from the crash map's own streets,
    with the other intersections that have a page, linking to the map."""
    lat0, lon0 = float(corner["lat"]), float(corner["lon"])
    scale = WIDE / 2 / REACH
    north, east = 111_320.0, 111_320.0 * math.cos(math.radians(lat0))

    def at(lat: float, lon: float) -> tuple[float, float]:
        return (
            WIDE / 2 + (lon - lon0) * east * scale,
            TALL / 2 - (lat - lat0) * north * scale,
        )

    def seen(x: float, y: float, room: float = 0) -> bool:
        return -room <= x <= WIDE + room and -room <= y <= TALL + room

    drawn = []
    for kind, (width, colour) in ROADS.items():
        path = []
        y = x = 0
        for line in streets.get(kind) or []:
            points = []
            for i in range(0, len(line) - 1, 2):
                y, x = y + line[i], x + line[i + 1]
                points.append(at(y / 1e5, x / 1e5))
            for a, b in zip(points, points[1:], strict=False):
                if (
                    max(a[0], b[0]) < 0
                    or min(a[0], b[0]) > WIDE
                    or max(a[1], b[1]) < 0
                    or min(a[1], b[1]) > TALL
                ):
                    continue
                path.append(f"M{a[0]:.0f},{a[1]:.0f}L{b[0]:.0f},{b[1]:.0f}")
        if path:
            d = "".join(path)
            drawn.append(f'<path d="{d}" stroke="{colour}" stroke-width="{width}"/>')
    names = _names(labels, at, seen)
    dots = "".join(
        f'<circle cx="{x:.0f}" cy="{y:.0f}" r="7" class="other"/>'
        for x, y in (at(float(o["lat"]), float(o["lon"])) for o in others)
        if seen(x, y)
    )
    title = f"The streets around {corner['name']}"
    return (
        f'<figure class="around"><a href="{e(opens)}"><svg viewBox="0 0 {WIDE} {TALL}" role="img"'
        f' aria-label="{e(title)}"><g fill="none" stroke-linecap="round">{"".join(drawn)}</g>'
        f'{names}{dots}<circle cx="{WIDE // 2}" cy="{TALL // 2}" r="13" class="here"/></svg></a>'
        "<figcaption>This intersection is the large dot"
        + (". Small dots are others with a page here" if dots else "")
        + ". Select the drawing to open the full map.</figcaption></figure>"
    )


def _names(labels: Sequence[Sequence[Any]], at: Any, seen: Any) -> str:
    """The larger streets' names, each once, where none covers another or the middle."""
    kept: list[tuple[float, float, float]] = [(WIDE / 2, TALL / 2, 40)]
    said: set[str] = set()
    out: list[str] = []
    order = {"M": 0, "T": 1, "L": 2}
    near = [(order[n[4]], *at(n[1], n[2]), n[0], n[3]) for n in labels if n[4] in order]
    near.sort(key=lambda n: (n[0], math.hypot(n[1] - WIDE / 2, n[2] - TALL / 2)))
    for _, x, y, name, angle in near:
        half = len(name) * 4.2
        if name in said or not seen(x, y, -half * 0.8) or len(out) >= 7:
            continue
        if any(math.hypot(x - a, y - b) < max(half, r) + 14 for a, b, r in kept):
            continue
        said.add(name)
        kept.append((x, y, half))
        turn = (angle + 90) % 180 - 90
        out.append(
            f'<text x="{x:.0f}" y="{y:.0f}" transform="rotate({turn:.0f} {x:.0f} {y:.0f})">'
            f"{e(name)}</text>"
        )
    return "".join(out)


# --- the route studies ------------------------------------------------------


def routes(use: Any, studies: Sequence[Mapping[str, Any]], corner: Mapping[str, Any]) -> str:
    """What the city's route studies estimate at the corner, with each study's map opened
    on it; "" where no study's routes reach it. ``use``: ``facts.route_use``'s for the
    corner; ``studies``: ``build.study_links``'."""
    from bike_safety_ca.site import route_links  # it imports the site build

    if use is None or not use.destinations:
        return ""
    said = []
    counts = {
        mode: n.removeprefix("up to about ").removesuffix(" students a school day")
        for mode in ("walk", "bike")
        if (n := route_links.count(use.people(mode, schools_only=True)))
    }
    # The study sends the same students once on foot and once by bike: never both.
    ways = [f"{n} if they {verb}" for verb, n in counts.items()]
    if ways:
        said.append(
            "Estimated students on routes to school through here each school day: up to about"
            f" {', or '.join(ways)}."
        )
    links = []
    for study in studies:
        modes = {
            mode
            for (folder, _), people in use.destinations.items()
            if folder == study["export"]
            for mode in people
        }
        links += [
            f'<li><a href="../../{e(study["folder"])}/map.html#{word},'
            f'{corner["lat"]:.5f},{corner["lon"]:.5f},{route_links.ZOOM}">'
            f"{e(study['label'])}: {word} routes here</a></li>"
            for mode, word in route_links.MODE_WORDS.items()
            if mode in modes
        ]
    named = set()
    for place in use.priority:
        word = route_links.MODE_WORDS.get(str(place.get("mode")))
        if word is None or (word, place["study"]) in named:
            continue
        named.add((word, place["study"]))
        said.append(
            f"The {place['study']} study has a place here among those to look at first for"
            f" {word}. Its map says why."
        )
    text = "".join(f"<p>{e(s)}</p>" for s in said)
    return f"<h2>Routes through here</h2>{text}<ul>{''.join(links)}</ul>" if links else ""


# --- other listed corners on its streets -------------------------------------

NEARBY, WITHIN = 4, 1610.0  # how many, and within how many metres (a mile)


def along(corner: Mapping[str, Any], others: Sequence[Mapping[str, Any]]) -> str:
    """The nearest other intersections with a page that share one of the corner's streets."""
    from bike_safety_ca.plan_items import name_key  # it imports the site build

    def streets(c: Mapping[str, Any]) -> set[str]:
        return {name_key(s) for s in str(c["name"]).split(" / ")}

    mine, here = streets(corner), (float(corner["lat"]), float(corner["lon"]))
    near = sorted(
        (gap, str(o["name"]), str(o["slug"]))
        for o in others
        if o["slug"] != corner["slug"]
        and mine & streets(o)
        and (gap := metres(here, (float(o["lat"]), float(o["lon"])))) <= WITHIN
    )[:NEARBY]
    items = "".join(
        f'<li><a href="../{e(slug)}/index.html">{e(name)}</a>, {_far(gap)}</li>'
        for gap, name, slug in near
    )
    return (
        f"<h3>Other intersections with a page along these streets</h3><ul>{items}</ul>"
        if items
        else ""
    )


def _far(gap: float) -> str:
    miles = gap / 1609.344
    return (
        f"{miles:.1f} miles away"
        if miles >= 0.15
        else f"about {round(gap * 3.28084, -1):.0f} feet away"
    )


# --- the crash diagrams -----------------------------------------------------


def diagrams(drawn: Mapping[str, Any], years: tuple[int, int]) -> str:
    """The biking map's own collision diagrams at a corner, in one drawing: ``drawn`` is
    the map's scale (``k``), the bearings and half widths of the roads that meet (``w``),
    and what the map draws there for the crashes of ``years`` (``marks``: each piece's place
    and picture), with how many crashes that is (``drawn``), how many it leaves out for
    room at a busy corner (``once``) and how many cannot be drawn
    (``aside``); ``many`` says that some drawing stands for several crashes.  A map drawn
    before crashes were grouped gives each crash's place, whether it could be drawn, and its
    picture (``g``) instead."""
    if "marks" in drawn:
        held = [(x, y, svg) for x, y, svg in drawn["marks"]]
        shown, once, left_out = drawn["drawn"], drawn["once"], drawn["aside"]
    else:
        held = [(x, y, svg) for x, y, planned_, _, svg in drawn["g"] if planned_]
        shown, once, left_out = len(held), 0, len(drawn["g"]) - len(held)
    if not held:
        return ""
    room, least = 110, 230
    left = min(-least, *(x - room for x, _, _ in held))
    right = max(least, *(x + room for x, _, _ in held))
    top = min(-least, *(y - room for _, y, _ in held))
    bottom = max(least, *(y + room for _, y, _ in held))
    far = 2 * max(right - left, bottom - top)
    arms = "".join(
        f'<path d="M0,0L{far * math.sin(math.radians(b)):.0f},{-far * math.cos(math.radians(b)):.0f}"'
        f' stroke-width="{2 * h * drawn["k"]:.0f}"/>'
        for b, h in drawn["w"]
    )
    lines = "".join(
        f'<path d="M0,0L{far * math.sin(math.radians(b)):.0f},{-far * math.cos(math.radians(b)):.0f}"/>'
        for b, _ in drawn["w"]
    )
    marks = "".join(
        f'<g transform="translate({x},{y})">{re.sub(r"</?svg[^>]*>|<circle class=.hit.[^>]*>", "", svg)}</g>'
        for x, y, svg in held
    )
    counted = (
        " A number on a dot is that many crashes with the same reported movements, drawn once"
        " with heavier arrows."
        if drawn.get("many")
        else ""
    )
    rest = (
        f" {once} more {'is' if once == 1 else 'are'} left out to keep the drawing readable, as a busy"
        " intersection shows only the drawings that repeat most: the crash map lists them."
        if once
        else ""
    ) + (
        f" {left_out} more {'is' if left_out == 1 else 'are'} not drawn, because the recorded"
        " movements don’t show how the paths met."
        if left_out
        else ""
    )
    said = f"{shown} bike crash{'' if shown == 1 else 'es'} drawn where the reported paths met"
    return (
        '<h3>How the crashes happened</h3><figure class="diagrams">'
        f'<svg viewBox="{left} {top} {right - left} {bottom - top}" role="img" aria-label="{said}">'
        f'<g fill="none" stroke="#d3dade">{arms}</g><g fill="none" stroke="#fff" stroke-width="2.5"'
        f' stroke-dasharray="12 10">{lines}</g>{marks}</svg>'
        '<figcaption><span class="cyclist">Red</span> is the cyclist’s path and'
        ' <span class="driver">blue</span> a car or truck’s. The dot is where they met: darker'
        f" is a worse injury, and a ring means after dark.{counted} Crashes of {years[0]}–{years[1]}."
        " These are sketches from the directions"
        f" police recorded, not reconstructions.{rest}</figcaption></figure>"
    )
