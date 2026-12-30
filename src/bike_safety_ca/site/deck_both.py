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

from bike_safety_ca.site import build, corner_pages, deck, what_helps
from bike_safety_ca.site.patterns import percent

e = html.escape
HELPS_AT = "what-could-help"  # the section of the city's page (``what_helps.section``)
Pair = tuple[str, float, float]  # a corner, its crashes and a similar corner's


def whole(usual: float) -> str:
    """A usual count as a slide gives it, in whole crashes."""
    return "under 1" if usual < 0.5 else f"{math.floor(usual + 0.5)}"


def two(
    head: str, walk: str, bike: str, note: str = "", walking_leads: bool = True, more: str = ""
) -> str:
    """Walking beside biking, the one that leads in the city first; ``more`` goes under both."""
    sides = [
        f'<div class="col"><p class="mode w">Walking</p>{walk}</div>',
        f'<div class="col"><p class="mode b">Biking</p>{bike}</div>',
    ]
    return (
        f'<div class="words"><h2>{head}</h2></div><div class="two">'
        + "".join(sides if walking_leads else sides[::-1])
        + f"</div>{more}"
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


def share_bar(share: float) -> str:
    return f'<span class="part"><i style="width:{share:.1%}"></i></span>'


def help_row(walking: bool, line: what_helps.Line) -> str:
    """One thing that could help, in the city page's own words, with its share drawn."""
    return (
        f'<div class="help"><div><p class="big">{percent(line.found.share)}</p>'
        f"{share_bar(line.found.share)}</div><div>"
        f'<p class="mode {"w" if walking else "b"}">{"Walking" if walking else "Biking"}</p>'
        f'<p class="do">{e(line.action)}</p><p class="what">{e(line.evidence(walking))}</p>'
        "</div></div>"
    )


def in_common(point: corner_pages.Point) -> str:
    """What a corner's crashes share, counted as its own page counts it."""
    of = f"all {point.has}" if point.has == point.known else f"{point.has} of {point.known}"
    where = "" if point.known == point.crashes else " where that is on record"
    return f"{e(point.label)}: {of}{where}"


def looked_at(point: corner_pages.Point) -> str:
    # The street corner of the page's own words: a deck says "intersection" throughout.
    said = point.look.replace("the corner", "the intersection")
    return e(said[0].upper() + said[1:])


# What a share counts, short enough for the label of its bar: the line above it says whose
# turn, light or age (``corner_parts.WORDS``).
COUNTED = {
    "dark": "after dark",
    "left": "turning left",
    "right": "turning right",
    "turn": "turning",
    "straight": "going straight",
    "same": "going the same way",
    "cross": "from the left or right",
    "signal": "ran a light or stop sign",
    "child": "with someone 18 or under",
}


def common_bars(point: corner_pages.Point, name: str) -> str:
    """The share drawn, beside the city's other intersections where it is well above them."""
    counted = COUNTED[point.key]
    rows = [("seen", point.has / point.known, counted)]
    if point.elsewhere is not None:
        rows = [("seen", point.has / point.known, f"{counted} here")]
        rows.append(("usual", point.elsewhere, f"at {name}’s other intersections"))
    return (
        '<div class="bars share">'
        + "".join(
            f'<div class="bar"><span class="track"><span class="{kind}" style="width:{share:.0%}">'
            f'</span></span><span class="label"><b>{share:.0%}</b> {where}</span></div>'
            for kind, share, where in rows
        )
        + "</div>"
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
    walks_first = found.walking_leads
    walk, bike = found.walk_corners, found.corners

    def in_order[T](walking: T, biking: T) -> tuple[T, T]:
        return (walking, biking) if walks_first else (biking, walking)

    tiles = "".join(
        f'<a href="{e(on(shot)[0])}"><img src="{e(at(src))}" width="{w}" height="{h}"'
        f' alt="Map of {name}, {mode}" loading="lazy"><span>{name}, {mode}</span></a>'
        for shots, mode in in_order(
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
                    walks_first,
                    f'<p class="caution">{e(found.caution)}</p>' if found.caution else "",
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
        w = [(c.name, float(c.crashes), deck.usual_of(c.usual)) for c in walk[: deck.SHOWN]]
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
                    "Stand-out intersections: more crashes than similar ones",
                    bars(w, top) + deck._open(on(deck.WALK_STAND_OUT), "Open the walking map")
                    if w
                    else no_walk,
                    bars(b, top) + deck._open(on(deck.STAND_OUT), "Open the biking map")
                    if b
                    else no_bike,
                    f"Top intersections{span} against what a similar one would usually have. Something"
                    " there may be causing the crashes, or more people may walk or ride there.",
                    walks_first,
                ),
                "wide",
                "Stand-out intersections",
            )
        )
    page, address = to(f"index.html#{HELPS_AT}")
    helps = (page, address.replace("index.html", ""))
    if found.helps:
        out.append(
            deck._slide(
                f'<div class="words"><h2>{e(what_helps.HEADING.format(city.name))}</h2></div>'
                f'<div class="helps">{"".join(help_row(*x) for x in found.helps)}</div>'
                + deck._open(helps, f"More on the {name} page"),
                "wide",
                "What could help",
            )
        )
    close = found.up_close
    if close:
        shown = [
            (side, mode)
            for side, mode in in_order((close.walk, "Walking"), (close.bike, "Biking"))
            if side
        ]
        sketched = deck.DIAGRAMS in has and found.alike is not None
        cols = []
        for side, mode in shown:
            kind = "pedestrian" if mode == "Walking" else "bike"
            drawn = sketched and side.corner is not None and side.corner == found.alike
            visual = (
                f'<figure><a href="{e(on(deck.DIAGRAMS)[0])}"><img src="{e(at(deck.DIAGRAMS))}"'
                f' width="{deck.CLOSE_WINDOW[0]}" height="{deck.CLOSE_WINDOW[1]}"'
                f' alt="{e(f"Collision diagrams at {side.name}")}" loading="lazy"></a></figure>'
                if drawn
                else common_bars(side.point, name)
            )
            head = f'<p class="mode {mode[0].lower()}">{mode}</p>' + (
                f'<p class="where">{e(side.name)}</p>' if len(shown) == 2 and not close.one else ""
            )
            head += (
                deck.on_line(side.boundary, side.across)
                + f'<div class="count"><p class="big">{side.seen}</p><p class="what">{kind}'
                f" crash{'' if side.seen == 1 else 'es'}, where"
                f" {deck.about(whole(side.usual))} is usual</p></div>"
            )
            # A bar follows the words it draws.
            common = f'<p class="tell"><b>In common:</b> {in_common(side.point)}.</p>'
            look = f'<p class="tell"><b>Worth looking at:</b> {looked_at(side.point)}.</p>' + (
                "" if close.one else deck._open(to(side.page), "Open its page")
            )
            if len(shown) == 2:
                cols.append(f"{head}{common}{visual}{look}")
            else:
                cols += (
                    [f"{head}{common}{look}", visual]
                    if drawn
                    else [head, f"{common}{visual}{look}"]
                )
        first = shown[0][0]
        title = (
            "Two intersections up close"
            if len(shown) == 2 and not close.one
            else f"Up close: {e(first.name)}"
        )
        out.append(
            deck._slide(
                f'<div class="words"><h2>{title}</h2></div>'
                f'<div class="two close{"" if len(shown) == 2 else " lone"}">'
                + "".join(f'<div class="col">{col}</div>' for col in cols)
                + "</div>"
                + (deck._open(to(first.page), "Open its page") if close.one else "")
                + (
                    '<p class="note">The drawings are sketches from police reports, not'
                    f" reconstructions.{deck.key(found)}</p>"
                    if sketched and close.bike and close.bike.corner == found.alike
                    else ""
                ),
                "wide",
                "Intersections up close",
            )
        )
    if {deck.WALK_RISKY, deck.RISKY} & has:
        out.append(
            deck._slide(
                two(
                    "Risky intersections: where the most crashes are expected",
                    pic(deck.WALK_RISKY, f"Risky intersections for walking in {city.name}")
                    if found.walk_risky
                    else f'<p class="what">{name} has too few pedestrian crashes at intersections to rank them.</p>',
                    pic(deck.RISKY, f"Risky intersections for biking in {city.name}")
                    if found.risky
                    else no_bike,
                    "An estimate from crash records and the size of the roads and, for walking, the"
                    " shops and bus stops nearby. It is for comparing places, not a verdict.",
                    walks_first,
                ),
                "wide tall",
                "Risky intersections",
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
        modes = "Walking and biking" if walks_first else "Biking and walking"
        head = f"outes to {s.places} {e(s.noun)}"
        out.append(
            deck._slide(
                two(
                    f"{modes} r{head}",
                    way("Walking", deck.ROUTES_WALK),
                    way("Biking", deck.ROUTES_BIKE),
                    said,
                    walks_first,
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
    if (walk and walks_first) or (walk and not found.close):
        c = deck._inside_first(walk)[0]
        cards.append(
            (
                1,
                "Which intersections first?",
                f"{e(c.name)}: {c.crashes} pedestrian crashes where {deck.about(whole(deck.usual_of(c.usual)))} is usual"
                + deck.line_said(c.boundary, c.across),
                "walking",
                thumb(deck.WALK_STAND_OUT, f"Stand-out intersections for walking in {city.name}"),
            )
        )
    elif found.close:
        b_ = found.close
        cards.append(
            (
                1,
                "Which intersections first?",
                f"{e(b_.name)}: {b_.recorded} bike crashes where {deck.about(whole(b_.usual))} is usual"
                + deck.line_said(b_.boundary, b_.across),
                "biking",
                thumb(deck.STAND_OUT, f"Stand-out intersections for biking in {city.name}"),
            )
        )
    if found.helps:
        walking, line = found.helps[0]
        cards.append(
            (
                2,
                "What could help?",
                f"{e(line.action)}. {e(line.evidence(walking))}",
                "walking" if walking else "biking",
                f'<a class="thumb part-of" href="{e(helps[0])}">'
                f"<strong>{percent(line.found.share)}</strong>{share_bar(line.found.share)}</a>",
            )
        )
    elif close and (
        side := next(s for s in in_order(close.walk, close.bike) + (close.bike, close.walk) if s)
    ):
        cards.append(
            (
                2,
                "What do the crashes have in common?",
                f"{e(side.name)}: {in_common(side.point)}"
                + deck.line_said(side.boundary, side.across),
                "walking" if side == close.walk else "biking",
                thumb(deck.DIAGRAMS, f"Collision diagrams at {side.name}")
                if side.corner is not None and side.corner == found.alike
                else "",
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
                f"{f'{modes} routes' if both else 'Routes'} to {s.places} {e(s.noun)},"
                " with the crossings to look at first",
                modes.lower() if both else "",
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
    out.append(
        deck._slide(
            f'<div class="words"><h2>{deck._asked(len(cards))} for {name}</h2>'
            + deck._cards(
                [
                    deck._card(n, ask, say, f"{city.name}, {mode}" if mode else city.name, shot)
                    for n, ask, say, mode, shot in cards
                ]
            )
            + deck.foot(site, city, found)
            + "</div>",
            "cover end",
            "Use it to",
        )
    )
    return out
