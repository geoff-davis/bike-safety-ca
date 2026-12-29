"""The slides of a city's deck where the site has its walking map: walking beside biking.

``deck.slides`` calls this in place of its own biking slides. Every figure and word is one
the city's page, its maps or its corner pages already hold (``deck.add_walking``), so a
slide cannot say what they do not. A city short of something says less: a ranking on one
side only leaves a line on the other, and a slide with neither side is left out."""

from __future__ import annotations

import html
import math
import posixpath
import re
from collections.abc import Sequence

from bike_safety_ca.report import movement
from bike_safety_ca.site import build, deck

e = html.escape
Pair = tuple[str, float, float]  # a corner, its crashes and a similar corner's


def whole(usual: float) -> str:
    """A usual count as a slide gives it, in whole crashes."""
    return "under 1" if usual < 0.5 else f"{math.floor(usual + 0.5)}"


def usual_of(said: str) -> float:
    """The number in a walking list's "about 4.1"."""
    at = re.search(r"\d+(?:\.\d+)?", said)
    return float(at[0]) if at else 0.0


def two(head: str, walk: str, bike: str, note: str = "") -> str:
    return (
        f'<div class="words"><h2>{head}</h2></div><div class="two">'
        f'<div class="col"><p class="mode w">Walking</p>{walk}</div>'
        f'<div class="col"><p class="mode b">Biking</p>{bike}</div></div>'
        + (f'<p class="note">{note}</p>' if note else "")
    )


def bars(rows: Sequence[Pair], top: float) -> str:
    def bar(kind: str, value: float, said: str, word: str) -> str:
        return (
            f'<div class="bar"><span class="track"><span class="{kind}"'
            f' style="width:{100 * value / top:.1f}%"></span></span>'
            f'<span class="label"><b>{said}</b> {word}</span></div>'
        )

    return (
        '<div class="bars">'
        + "".join(
            f'<div class="pair"><p class="where">{e(name)}</p>'
            + bar("seen", seen, f"{seen:.0f}", "recorded")
            + bar("usual", usual, whole(usual), "usual")
            + "</div>"
            for name, seen, usual in rows
        )
        + "</div>"
    )


def bad(kind: str, count: int, fatal: int, serious: int, since: str) -> str:
    were = [
        f"{n:,} {'was' if n == 1 else 'were'} {w}"
        for n, w in ((fatal, "fatal"), (serious, "serious"))
        if n
    ]
    return (
        f'<p class="big">{count:,}</p><p class="what">{kind} crash{"" if count == 1 else "es"}'
        f"{since}{': ' + ' and '.join(were) if were else ''}</p>"
    )


def on_paper(
    words: tuple[str, str, str], mode: str, named: bool, link: str, on_line: bool = False
) -> str:
    """A side of a corner's page, in the page's own words."""
    said = re.sub(r"</?a\b[^>]*>", "", words[2])  # its links are on the page itself
    name = f'<p class="where">{e(words[0])}</p>' if named else ""
    return (
        f'<div class="paper"><p class="mode {mode[0].lower()}">{mode}</p>{name}'
        f"{deck.on_line(on_line)}{said}{link}</div>"
    )


def slides(
    site: build.Site, city: build.City, found: deck.Facts, taken: Sequence[str], base: str = ""
) -> list[str]:
    foot = found.foot
    assert foot is not None
    has, name = set(taken), e(city.name)
    host = re.sub(r"^https?://", "", site.url).rstrip("/") if site.url else ""

    def at(path: str) -> str:
        return posixpath.normpath(base + path) if base else path

    def to(rel: str) -> tuple[str, str]:
        shown = f"{host}/{city.id}/{rel.removesuffix('index.html')}" if host else ""
        return at("../" + rel), shown

    seen = {**deck.views(found), **deck.walking_views(found)}

    def on(shot: str) -> tuple[str, str]:
        page = build.WALKING_MAP if shot in deck.walking_views(found) else "crash-map.html"
        return to(page + (seen[shot][0] if shot in seen else ""))

    def pic(shot: str, alt: str, src: str = "", size: tuple[int, int] = deck.WINDOW) -> str:
        """The picture with its link, or the link alone where none was taken."""
        if shot in has:
            return deck._picture(at(src or shot), size, alt, on(shot))
        return deck._open(on(shot))

    def thumb(shot: str, alt: str) -> str:
        return deck._thumb(at(shot), on(shot)[0], alt) if shot in has else ""

    out: list[str] = []
    walk, bike = found.walk_corners, found.corners
    tiles = "".join(
        f'<a href="{e(on(shot)[0])}"><img src="{e(at(src))}" width="{w}" height="{h}"'
        f' alt="Map of {name}, {mode}" loading="lazy"><span>{name}, {mode}</span></a>'
        for shots, mode in (
            ((deck.WALK_STAND_OUT, deck.WALK_ALL), "walking"),
            ((deck.STAND_OUT, deck.CRASH_SHOT), "biking"),
        )
        for shot in [next((s for s in shots if s in has), "")]
        if shot
        for src, (w, h) in [
            ("../crash-map.webp", build.CITY_MAP)
            if shot == deck.CRASH_SHOT
            else (shot, deck.walking_views(found).get(shot, ("", deck.WINDOW))[1])
        ]
    )
    out.append(
        deck._slide(
            '<div class="words"><p class="kicker">A quick tour of bikesafetyca.org</p>'
            f"<h1>What the maps show for {name}</h1>"
            '<p class="sub">Walking and biking · free · built from public crash records</p></div>'
            + (f'<div class="collage one">{tiles}</div>' if tiles else ""),
            "cover",
            "Cover",
        )
    )
    since = f", {e(found.period)}" if found.period else ""
    if foot.crashes is not None and found.cyclist:
        years = f" since {found.first}" if found.first else ""
        out.append(
            deck._slide(
                two(
                    "Every walking and biking crash police recorded",
                    bad("pedestrian", foot.crashes, foot.fatal, foot.serious, years or since)
                    + pic(
                        deck.WALK_ALL,
                        f"Map of pedestrian crashes in {city.name}",
                        "",
                        build.CITY_MAP,
                    ),
                    bad("bike", found.cyclist, found.fatal, found.serious, years or since)
                    + pic(
                        deck.CRASH_SHOT,
                        f"Map of bike crashes in {city.name}",
                        "../crash-map.webp",
                        build.CITY_MAP,
                    ),
                    "Switch between walking and biking with one button. Filter by year, age and"
                    " time of day. A crash between a cyclist and a person walking is in both counts.",
                ),
                "wide",
                "The crash maps",
            )
        )
    unranked = (
        f'<p class="what">{name} has too few pedestrian crashes at intersections to say which of'
        " them stand out.</p>"
    )
    no_walk = (
        unranked
        if not foot.ranked
        else '<p class="what">No intersection has enough to be sure.</p>'
    )
    no_bike = '<p class="what">No intersection has enough to be sure.</p>'
    if walk or bike:
        w = [(c.name, float(c.crashes), usual_of(c.usual)) for c in walk[: deck.SHOWN]]
        b = [(c.name, float(c.recorded), c.usual) for c in bike[: deck.SHOWN]]
        top = max(max(seen_, usual) for _, seen_, usual in w + b)
        # Each list has its own years; only those shown are dated.
        spans = [
            (mode, f"{over[0]}–{over[1]}")
            for mode, rows, over in (
                ("walking", w, foot.years),
                ("biking", b, found.ranked_years),
            )
            if rows and over
        ]
        if len({span for _, span in spans}) == 1:
            span = f", {spans[0][1]},"
        else:
            span = f" ({', '.join(f'{mode} {years}' for mode, years in spans)})" if spans else ""
        out.append(
            deck._slide(
                two(
                    "Stand-out corners: more crashes than similar corners",
                    bars(w, top) + deck._open(on(deck.WALK_STAND_OUT), "Open the walking map")
                    if w
                    else no_walk,
                    bars(b, top) + deck._open(on(deck.STAND_OUT), "Open the biking map")
                    if b
                    else no_bike,
                    f"Top corners{span} against what a similar corner would usually have. Something"
                    " there may be causing the crashes, or more people may walk or ride there.",
                ),
                "wide",
                "Stand-out corners",
            )
        )
    close = found.up_close
    if close and (close.walk or close.bike):
        sides = [
            on_paper(
                side,
                mode,
                not close.one,
                "" if close.one else deck._open(to(side[1]), "Open this page"),
                close.on_line if mode == "Biking" else close.walk_line,
            )
            for side, mode in ((close.walk, "Walking"), (close.bike, "Biking"))
            if side
        ]
        first = close.walk or close.bike
        assert first is not None
        out.append(
            deck._slide(
                '<div class="words"><h2>A page for each top corner'
                + (f": {e(first[0])}" if close.one else "")
                + f'</h2></div><div class="two papers">{"".join(sides)}</div>'
                + (deck._open(to(first[1]), "Open this page") if close.one else ""),
                "wide",
                "One corner up close",
            )
        )
    a, w_shared = found.alike, found.walk_shared
    drawn = a is not None and a.pattern is not None and deck.DIAGRAMS in has
    if w_shared or drawn:
        sides = []
        if w_shared:
            sides.append(
                '<div class="col"><p class="mode w">Walking</p>'
                f'<p class="where">{e(w_shared.corner.name)}</p>'
                f'<p class="big">{w_shared.has} of {w_shared.known}</p><p class="what">'
                f"{e(w_shared.label[0].lower() + w_shared.label[1:])}"
                f"{'' if w_shared.known == w_shared.crashes else ', of the crashes where that is on record'}</p>"
                f"{deck.on_line(w_shared.corner.boundary, w_shared.corner.across)}"
                '<div class="bars share">'
                + "".join(
                    f'<div class="bar"><span class="track"><span class="{kind}" style="width:{share:.0%}">'
                    f'</span></span><span class="label"><b>{share:.0%}</b> {where}</span></div>'
                    for kind, share, where in (
                        ("seen", w_shared.here, "here"),
                        ("usual", w_shared.elsewhere, f"at {name}’s other corners"),
                    )
                )
                + "</div>"
                + deck._open(to(w_shared.page), "Open this corner’s page")
                + "</div>"
            )
        if drawn and a is not None and a.pattern is not None:
            sides.append(
                f'<div class="col"><p class="mode b">Biking</p><p class="where">{e(a.name)}</p>'
                f'<p class="big">{a.pattern[0]} of {a.pattern[1]}</p>'
                f'<p class="what">{e(movement.plain_at_corner(a.pattern[2]))}'
                f"{deck.worst(found)}</p>{deck.on_line(a.boundary, a.across)}"
                + pic(deck.DIAGRAMS, f"Collision diagrams at {a.name}", "", deck.CLOSE_WINDOW)
                + "</div>"
            )
        out.append(
            deck._slide(
                '<div class="words"><h2>How the crashes happened</h2></div>'
                f'<div class="two{"" if len(sides) == 2 else " lone"}">{"".join(sides)}</div>'
                '<p class="note">From the directions police recorded, where they did.'
                + (
                    " The biking map’s drawings are sketches, not reconstructions."
                    + deck.key(found)
                    if drawn
                    else ""
                )
                + "</p>",
                "wide",
                "How the crashes happened",
            )
        )
    if {deck.WALK_RISKY, deck.RISKY} & has:
        out.append(
            deck._slide(
                two(
                    "Risky corners: where the most crashes are expected",
                    pic(deck.WALK_RISKY, f"Risky corners for walking in {city.name}")
                    if found.walk_risky
                    else f'<p class="what">{name} has too few pedestrian crashes at intersections to rank them.</p>',
                    pic(deck.RISKY, f"Risky corners for biking in {city.name}")
                    if found.risky
                    else no_bike,
                    "An estimate from crash records and the size of the roads and, for walking, the"
                    " shops and bus stops nearby. It is for comparing places, not a verdict.",
                ),
                "wide tall",
                "Risky corners",
            )
        )
    s = found.study
    route = f"{deck.ROUTES_SHOT}{s.slug}" if s else ""
    # Pictured in walking and in biking; else the map as it opens, whose mode is not said.
    both = {deck.ROUTES_WALK, deck.ROUTES_BIKE} <= has
    on_routes = to(f"routes-{s.slug}/map.html") if s else ("", "")
    if s is not None and route in has:

        def way(mode: str, shot: str) -> str:
            href, shown = on_routes
            tag = f"#{mode.lower()}" if both else ""
            alt = f"{mode} routes".strip().capitalize()
            alt += f" to {s.noun} in {city.name}" if s else ""
            return deck._picture(
                at(shot),
                deck.WINDOW if both else build.CITY_MAP,
                alt,
                (href + tag, shown + tag if shown else ""),
            )

        said = (
            "The darker the street, the more people would use it. The map marks the streets and"
            " crossings to look at first. Modeled trips, not counts of people."
        )
        head = f"outes to {s.places} {e(s.noun)}"
        out.append(
            deck._slide(
                two(
                    f"Walking and biking r{head}",
                    way("Walking", deck.ROUTES_WALK),
                    way("Biking", deck.ROUTES_BIKE),
                    said,
                )
                if both
                else f'<div class="words"><h2>R{head}</h2></div><div class="two lone"><div class="col">'
                f'{way("", f"../routes-{s.slug}/map.webp")}</div></div><p class="note">{said}</p>',
                "wide tall",
                "Routes",
            )
        )
    old = deck.bike_slides(site, city, found, taken, base)
    out += [
        slide.replace(
            "Police reports miss many bike injuries", "Biking: police reports miss many injuries"
        )
        for slide in old
        if deck._labelled(slide, "Bike injuries treated in hospital")
    ]
    cards: list[tuple[int, str, str, str, str]] = []  # by question, as the site's deck picks them
    if walk:
        c = deck._inside_first(walk)[0]
        cards.append(
            (
                1,
                "Which corners first?",
                f"{e(c.name)}: {c.crashes} pedestrian crashes where {deck.about(whole(usual_of(c.usual)))} is usual"
                + deck.line_said(c.boundary, c.across),
                "walking",
                thumb(deck.WALK_STAND_OUT, f"Stand-out corners for walking in {city.name}"),
            )
        )
    elif found.close:
        b_ = found.close
        cards.append(
            (
                1,
                "Which corners first?",
                f"{e(b_.name)}: {b_.recorded} bike crashes where {deck.about(whole(b_.usual))} is usual"
                + deck.line_said(b_.boundary, b_.across),
                "biking",
                thumb(deck.STAND_OUT, f"Stand-out corners for biking in {city.name}"),
            )
        )
    if a is not None and a.pattern:
        cards.append(
            (
                2,
                "What do the crashes have in common?",
                f"{e(a.name)}: {a.pattern[0]} of {a.pattern[1]}, {e(movement.plain_at_corner(a.pattern[2]))}"
                + deck.line_said(a.boundary, a.across),
                "biking",
                thumb(deck.DIAGRAMS, f"Collision diagrams at {a.name}"),
            )
        )
    young = deck._one_in(found.child, found.cyclist) if found.child_label else ""
    if s is not None and route in has:
        cards.append(
            (
                3,
                "Where would students cross?"
                if s.noun == "schools"
                else "Where would people cross?",
                f"{'Walking and biking routes' if both else 'Routes'} to {s.places} {e(s.noun)},"
                " with the crossings to look at first",
                "walking and biking" if both else "",
                deck._thumb(
                    at(f"../routes-{s.slug}/map.webp"), on_routes[0], f"Routes in {city.name}"
                ),
            )
        )
    elif young:
        cards.append(
            (
                3,
                "Who is at risk?",
                f"{young}{' of' if young.endswith('%') else ''} bike crashes involved a rider {e(found.child_label)}",
                "biking",
                deck._thumb(
                    at("../crash-map.webp"), on(deck.CRASH_SHOT)[0], f"Bike crashes in {city.name}"
                )
                if deck.CRASH_SHOT in has
                else "",
            )
        )
    tail = old[-1][old[-1].index('<p class="evidence">') :]
    out.append(
        deck._slide(
            f'<div class="words"><h2>{deck._asked(len(cards))} for {name}</h2>'
            + deck._cards(
                [
                    deck._card(n, ask, say, f"{city.name}, {mode}" if mode else city.name, shot)
                    for n, ask, say, mode, shot in cards
                ]
            )
            + tail.replace(e(build.OSM_CREDIT), e(build.OSM_WALKING)).removesuffix(
                "</div></section>"
            ),
            "cover end",
            "Use it to",
        )
    )
    return out
