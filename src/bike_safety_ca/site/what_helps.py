"""What could help in a city: the changes its crash patterns point to, the action first and
the evidence after, for biking, for walking, and at the intersections where one kind of crash
is unusually common. The choosing, the order and the words are here, so a city's page and its
reports say the same.

A pattern is said where it is clearly more common than in the other cities (``patterns.over``),
or where how drivers moved, or the dark, is a large part of the crashes (``COMMON``). One no change to a street
answers is not said, and patterns with the same answer make one line.
"""

from collections.abc import Callable, Iterable, Mapping, Sequence
from html import escape as e
from typing import Any, NamedTuple

from bike_safety_ca.report import codes, corner_clues, movement
from bike_safety_ca.report.corner_clues import Source
from bike_safety_ca.site import patterns, violations
from bike_safety_ca.site.patterns import Cities, Key, percent

COMMON = 0.40  # of the crashes a pattern is measured on: said even where it is typical
LINES = 3  # for each way of getting about
HEADING = "What could help in {}"
LEAD = "The crash patterns here that changes to streets could address."
LEAD_RESIDENTS = "Changes you can ask the city about. Each answers a pattern in the crashes here."
FOLD = "How we compare cities"

_D, _C = violations.DRIVER, violations.CYCLIST


def _by(code: str, side: str = _D) -> Key:
    return codes.CAUSES[code], side


class Way(NamedTuple):
    """A change to streets, and the patterns it answers."""

    action: str
    keys: tuple[Key, ...]
    source: Source | None = None


# Nothing says how a signal is timed now, so a change to one is something to look at.
BIKING = (
    Way("Separate cyclists from right-turning drivers", ("right",), corner_clues.CROSSINGS),
    Way("Slow and separate drivers turning across bike lanes", ("left", "turn", _by("08")),
        corner_clues.TURNS),
    Way("Slow drivers on the busiest streets, and separate bike lanes from traffic there",
        ("straight", _by("03")), corner_clues.LANES),
    Way("Light the intersections and streets people bike on", ("dark",), corner_clues.LIGHT),
    Way("Keep bike lanes clear of car doors", ((codes.DOOR, _D),), corner_clues.DOORS),
    Way("Build safe bike lanes and crossings on streets without them", (_by("05", _C),)),
    Way("Make it easier for cyclists and drivers to see each other at intersections",
        (_by("09"), _by("09", _C))),
    Way("Make the lights and stop signs on bike routes easier to see", (_by("12"), _by("12", _C))),
    Way("Give cyclists safer ways to turn across traffic", (_by("08", _C),)),
    Way("Make steep streets and tight corners on bike routes safer", (_by("03", _C),)),
    Way("Separate bike lanes where drivers change lanes often", (_by("07"),)),
    Way("Fix the places where cyclists must move out of a bike lane", (_by("07", _C),)),
    Way("Keep drivers on their side of the center line", (_by("05"),)),
    Way("Give people walking and people biking their own space", (_by("10", _C),)),
    Way("Make driveways and parking safer where drivers back up or pull out", (_by("21"),)),
    Way("Make it easier to see cyclists joining traffic, such as from driveways", (_by("21", _C),)),
)  # fmt: skip
WALKING = (
    Way("Look at giving people crossing a head start, and at slowing turning drivers",
        ("left", "right", "turn", _by("08")), corner_clues.TOOLBOX),
    Way("Slow drivers on the busiest streets, and make crosswalks safer there",
        ("straight", _by("03")), corner_clues.LANES),
    Way("Light the crosswalks", ("dark",), corner_clues.LIGHT),
    Way("Get drivers to stop at crosswalks, such as with raised crosswalks or flashing beacons",
        (_by("10"),)),
    Way("Make it easier for drivers to see people crossing", (_by("09"),)),
    Way("Make lights and stop signs easier to see", (_by("12"),)),
    Way("Keep drivers on their side of the center line", (_by("05"),)),
    Way("Make crossings safer where drivers change lanes often", (_by("07"),)),
    Way("Make driveways and parking safer where drivers back up or pull out", (_by("21"),)),
)  # fmt: skip
# Beside right turns, turns either way and improper turns would say much the same again.
RIGHT, AGAIN = BIKING[0].action, ("turn", _by("08"))

Where = Callable[[Key, bool], str]


class Line(NamedTuple):
    """One thing that could help: the action, and the pattern it answers."""

    action: str
    found: patterns.Found
    source: Source | None
    serious: int  # crashes of the pattern that killed or seriously hurt someone
    stands_out: bool
    crashes: int  # of its severity, those whose report leaves the pattern unsaid too

    def evidence(self, walking: bool) -> str:
        """The pattern in a sentence or two: its share here and in a typical city where it sets
        the city apart, else how many of the crashes have it, with no other city's figure."""
        key, share = self.found.key, percent(self.found.share)
        counted = f"{self.found.has:,} of the {self.found.total:,}"
        crashes = f"{patterns.WHO[walking]} crashes"
        # Fewer than all the crashes of the severity: which they are is said with the count.
        known = ""
        if self.found.total < self.crashes:
            how = "how light it was" if key == "dark" else "how the driver was moving"
            known = f" where the report says {how}"
        after = ""
        if isinstance(key, tuple):  # said only where it stands out (``choose``)
            said = f"Police recorded {violations.WORDS[key]} in {share} of {crashes}"
            if key == _by("05", _C):
                after = (
                    " Riding on the wrong side can point to streets without a safe bike lane or"
                    " crossing."
                )
        else:
            what = "It was dark" if key == "dark" else f"A driver was {patterns.MOVES[key]}"
            if key not in patterns.SERIOUS:
                of = f"{share} of {crashes}" + ("" if self.stands_out else f" ({counted}{known})")
            elif not self.stands_out:
                of = f"{counted} {crashes}{patterns.HURT} ({share}){known and f',{known}'}"
            # In words, so a line further down still shows what most of the worst crashes were.
            elif round(100 * self.found.share) > 50:
                of = f"most of the {crashes}{patterns.HURT} ({share})"
            else:
                of = f"{share} of the {crashes}{patterns.HURT}"
            said = f"{what} in {of}"
        if not self.stands_out or self.found.typical is None:
            return f"{said}.{after}"
        return f"{said}. In a typical city here it is {percent(self.found.typical)}.{after}"


def choose(cities: Cities, id: str, walking: bool) -> list[Line]:
    """What could help with one city's biking or walking crashes, ``LINES`` at most: first
    what answers the patterns that set the city apart, then those that are only common. In
    each, the pattern in the most crashes that killed or seriously hurt someone is first, then
    the one in the most crashes."""
    here = cities.get(id, {}).get(walking)
    if here is None:
        return []
    others = [held[walking] for other, held in cities.items() if other != id and walking in held]
    found: list[Line] = []
    for way in WALKING if walking else BIKING:
        held = [f for key in way.keys if (f := patterns.find(here, others, key)) is not None]
        over = [f for f in held if patterns.over(f)]
        # A turn one way says more than turns either way, and how the driver was moving more
        # than the violation police named.
        over.sort(key=lambda f: (isinstance(f.key, tuple), f.key == "turn", f.chance))
        # A violation is said only where it stands out: one that is common everywhere, not
        # yielding to a pedestrian, is what the lines on turning and going straight answer.
        large = [
            f for f in held if not isinstance(f.key, tuple) and f.share >= COMMON - patterns.ROUND
        ]
        large.sort(key=lambda f: -f.share)
        if best := (over or large)[:1]:
            found.append(
                Line(
                    way.action,
                    best[0],
                    way.source,
                    here.bad.has[best[0].key],
                    bool(over),
                    here.of(best[0].key).of["all"],
                )
            )
    right = [line for line in found if not walking and line.action == RIGHT]
    again = [line for line in found if not walking and line.found.key in AGAIN]
    if right and again:  # the one that sets the city apart, else right turns
        drop = right if again[0].stands_out and not right[0].stands_out else again
        found = [line for line in found if line not in drop]
    found.sort(key=lambda x: (not x.stands_out, -x.serious, -here.all.has[x.found.key], x.action))
    return found[:LINES]


# An intersection's name and where it is.
Place = tuple[str, tuple[float, float] | None]


class Corner(NamedTuple):
    """An intersection where one kind of crash is unusually common: how many of its
    bike crashes with ``of`` on record are of the kind, and what to look at there."""

    name: str
    href: str
    what: str
    has: int
    known: int
    of: str
    look: str
    source: Source | None
    at: tuple[float, float] | None = None  # where it is: two can have one name

    def evidence(self) -> str:
        share = f"all {self.known}" if self.has == self.known else f"{self.has} of the {self.known}"
        return f"{self.what} in {share} bike crashes{self.of}."


# The kinds of crash that point to a change (``movement.conflict``), by the pattern the
# intersection's own page counts them under (``corner_clues``).
TURNS = {
    f"{codes.CAR} left turn": ("left", "A driver was turning left"),
    f"{codes.CAR} right turn": ("right", "A driver was turning right"),
    f"{codes.CAR} going straight, crossing": (
        "cross",
        "A driver went straight through from the cross street",
    ),
}


def corner(
    name: str, href: str, kind: str, crashes: Sequence[Mapping[str, Any]], control: str = ""
) -> Corner | None:
    """The line of an intersection the crash map marks for ``kind``, counted as its own page
    counts (``corner_clues.flags``), from its ``crashes``; None for a kind that points to no
    change to the street."""
    if kind == movement.ALONE_SHARED:
        # A crash of two cyclists has its people on record and no pattern (``movement.pattern``).
        known = [
            str(c.get("pk") or "").endswith(movement.NO_OTHER)
            for c in crashes
            if c.get("pk") or c.get("p")
        ]
        what = "No other person or vehicle was involved"
        of = "" if len(known) == len(crashes) else " where the report says who was involved"
        look: tuple[str, Source | None] | None = ("the pavement, including any rail tracks", None)
    elif kind in TURNS:
        key, what = TURNS[kind]
        flags = [corner_clues.flags(c)[key] for c in crashes]
        known = [bool(f) for f in flags if f is not None]
        of = " with a movement on record"
        if key == "cross":  # a turn or a stop shows that none did
            of = " where the report shows whether one did"
        look = corner_clues.look(key, control)
    else:
        return None
    if look is None or not any(known):
        return None
    return Corner(name, href, what, sum(known), len(known), of, *look)


def _source(source: Source | None) -> str:
    return f' (<a href="{e(source.url)}">{e(source.short)}</a>)' if source else ""


def _typical(count: int, where: str = "this site") -> str:
    return f"A typical city is the middle one of the other {count} cities on {where}."


def _fold(typical: str, said: Iterable[tuple[bool, Line]], kind: str = "how-compared") -> str:
    """How the lines are measured, chosen and put in order."""
    lines = list(said)
    if not lines:
        return ""
    keys = {line.found.key for _, line in lines}
    notes = [
        typical,
        "Lines are for patterns clearly more common here than in a typical city, and for darkness"
        f" or a driver’s movement in {percent(COMMON)} or more of the crashes, even where that is"
        " typical.",
        "Patterns more common here come first. Within each group, first is the pattern in the"
        " most crashes that killed or seriously hurt someone, then the one in the most crashes.",
        "A line with no figure for a typical city is for a pattern that is common here, but not"
        " clearly more common than in the other cities."
        if any(not line.stands_out for _, line in lines)
        else "",
        "Shares for how a driver was moving are of crashes with one driver and one other person,"
        " where the police report says how the driver was moving."
        if keys & {*patterns.MOVES}
        else "",
        "Shares for the dark are of crashes where the report says how light it was."
        if "dark" in keys
        else "",
        "Shares for violations are of crashes with a driver, and a violation is the police"
        " officer’s judgment."
        if any(isinstance(k, tuple) for k in keys)
        else "",
        "We do not know how each traffic signal is timed now, so some may already give people"
        " walking a head start."
        if any("head start" in line.action for _, line in lines)
        else "",
    ]  # fmt: skip
    return (
        f'<details class="{kind}"><summary>{FOLD}</summary>'
        f"<p>{' '.join(n for n in notes if n)}</p></details>"
    )


def _short_fold(typical: str, said: Iterable[tuple[bool, Line]]) -> str:
    """``_fold`` for the city's page, as short bullets."""
    lines = list(said)
    if not lines:
        return ""
    keys = {line.found.key for _, line in lines}
    notes = [
        typical,
        "We list a pattern that is clearly more common here than in a typical city. We also list"
        f" darkness, or a driver’s movement, in {percent(COMMON)} or more of the crashes.",
        "Patterns more common here come first, then those in the most serious and fatal crashes.",
        "No figure for a typical city means the pattern is common here, but not clearly more"
        " common than elsewhere."
        if any(not line.stands_out for _, line in lines)
        else "",
        "A driver’s movement: of crashes with one driver and one other person, where the report"
        " says how the driver was moving."
        if keys & {*patterns.MOVES}
        else "",
        "Darkness: of crashes where the report says how light it was." if "dark" in keys else "",
        "Violations: of crashes with a driver. A violation is the police officer’s judgment."
        if any(isinstance(k, tuple) for k in keys)
        else "",
        "Some signals may already give people walking a head start. We do not know how each is"
        " timed now."
        if any("head start" in line.action for _, line in lines)
        else "",
    ]  # fmt: skip
    return (
        f'<details class="how-compared"><summary>{FOLD}</summary><ul>'
        f"{''.join(f'<li>{n}</li>' for n in notes if n)}</ul></details>"
    )


def _ways(cities: Cities, id: str, walking_first: bool = False) -> list[tuple[bool, list[Line]]]:
    """The lines for biking and then walking, or the other way with ``walking_first``."""
    return [
        (walking, choose(cities, id, walking)) for walking in (walking_first, not walking_first)
    ]


def _parts(
    held: Iterable[tuple[bool, list[Line]]],
    corners: Sequence[Corner],
    places: Mapping[Place, str] | None = None,
    where: Where = lambda key, walking: "",
) -> str:
    """The lines for biking and for walking, then the intersections; ``places``: the numbers
    of those a report lists. ``where``: the streets or intersections named under a line, as
    HTML (``pattern_places``), which only the city's page has."""
    parts = [
        f"<h3>{'Walking' if walking else 'Biking'}</h3><ul>"
        + "".join(
            f"<li><strong>{e(x.action)}.</strong> {e(x.evidence(walking))}{_source(x.source)}"
            f"{where(x.found.key, walking)}</li>"
            for x in lines
        )
        + "</ul>"
        for walking, lines in held
        if lines
    ]

    def named(c: Corner) -> str:
        place = (places or {}).get((c.name, c.at))
        return f'<a href="{e(c.href)}">{e(c.name)}</a>' + (f" (place {e(place)})" if place else "")

    if corners:
        parts.append(
            f"<h3>{'One intersection' if len(corners) == 1 else f'{len(corners)} intersections'}"
            f" with a pattern of {'its' if len(corners) == 1 else 'their'} own</h3><ul>"
            + "".join(
                f"<li><strong>{named(c)}.</strong> {e(c.evidence())}"
                f" Worth looking at: {e(c.look)}{_source(c.source)}.</li>"
                for c in corners
            )
            + "</ul>"
        )
    return "".join(parts)


def section(
    cities: Cities,
    id: str,
    name: str,
    corners: Sequence[Corner] = (),
    walking_first: bool = False,
    where: Where = lambda key, walking: "",
) -> str:
    """The section of the city's page, biking first or, with ``walking_first``, walking; nothing where there is nothing to say. The two
    sections it replaced were linked to, at ``#patterns`` and ``#kinds``."""
    held = _ways(cities, id, walking_first)
    if not (parts := _parts(held, corners, where=where)):
        return ""
    return (
        '<section class="what-helps"><span id="patterns"></span><span id="kinds"></span>'
        f'<h2 id="what-could-help">{e(HEADING.format(name))}</h2><p>{LEAD}</p>{parts}'
        + _short_fold(_typical(len(cities) - 1), [(w, line) for w, lines in held for line in lines])
        + "</section>"
    )


def report(
    cities: Cities,
    id: str,
    name: str,
    corners: Sequence[Corner] = (),
    places: Mapping[Place, str] | None = None,
    residents: bool = False,
    table: bool = False,
) -> str:
    """The same section for the city's full report, or for its ``residents``' report.
    ``table``: the report has the comparison with other cities at its end
    (``patterns.report``), so the section points there. Biking is first, as
    these are the city's reports on biking."""
    held = _ways(cities, id)
    if not (parts := _parts(held, corners, places)):
        return ""
    lines = [(w, line) for w, found in held for line in found]
    every = (
        f'<p class="sub">More figures, beside a typical city’s, are in <a href="#{patterns.TABLE}">'
        f"How {e(name)}’s crashes compare</a>, at the end of this report.</p>"
        if lines and table
        else ""
    )
    said = (
        f'<section class="what-helps"><h2 id="what-could-help">{e(HEADING.format(name))}</h2>'
        f"<p>{LEAD_RESIDENTS if residents else LEAD}</p>{parts}{every}"
        # Open on paper, as the report's other folds are.
        + _fold(_typical(len(cities) - 1, "bikesafetyca.org"), lines, "how")
        + "</section>"
    )
    return said.replace("’", "'")  # the reports' apostrophes are straight


def briefing(cities: Cities, id: str, name: str) -> str:
    """The first line for each of biking and walking, for the two-page briefing."""
    firsts = [(walking, lines[0]) for walking, lines in _ways(cities, id) if lines]
    if not firsts:
        return ""
    compared = any(x.stands_out for _, x in firsts)  # else no line speaks of a typical city
    typical = _typical(len(cities) - 1, "bikesafetyca.org") + " " if compared else ""
    return (
        f'<section class="what-helps"><h2>{e(HEADING.format(name))}</h2><ul>'
        + "".join(
            f"<li><strong>{'Walking' if walking else 'Biking'}: {e(x.action[0].lower())}"
            f"{e(x.action[1:])}.</strong> {e(x.evidence(walking))}</li>"
            for walking, x in firsts
        )
        + f'</ul><p class="sub">{typical}The full report has more.</p></section>'
    ).replace("’", "'")
