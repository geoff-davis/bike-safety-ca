"""A city's report as slides (``<city>/report/slides/``): the briefing's findings, one
idea a slide, from the same facts (``actions.facts``), for a meeting where the two-page
briefing or the full report would be too much to read. The tour deck (``site.deck``)
says how the site works; this one says what it found in the city. Every figure is the
facts file's words (``city_report.Facts``), as in the reports, so the deck never shows a
number the reports do not."""

from __future__ import annotations

import re
from collections.abc import Mapping, Sequence
from html import escape as e
from html import unescape
from pathlib import Path
from typing import Any

from bike_safety_ca.actions import facts as facts_module
from bike_safety_ca.report import ranking
from bike_safety_ca.site import build, corner_drawings, deck
from bike_safety_ca.site import city_report as cr

FOLDER = "slides"  # under the report's folder: <city>/report/slides/index.html
SHOWN = 3  # places given a slide of their own
BARRED = 4  # places compared in the bars on the second slide
BAR_ROWS = 14  # intersections drawn there, a row each, at most
STEPS = 4  # next steps on the last slide
PATTERNS = 5  # patterns in the bars
DIAGRAM = "diagram-{}.webp"  # a place's crashes as collision diagrams, in FOLDER
DIAGRAM_WINDOW = "720,480"
DIAGRAM_SIZE = (720, 480)


def diagram_view(entry: Mapping[str, Any]) -> str:
    """The crash map's address part for a place's collision diagrams: the map's own
    framing of the place (``city_report.picture``) at the zoom where crashes are drawn
    as collision diagrams (``deck.DIAGRAM_ZOOM``)."""
    first = entry["corners"][0]
    return cr.picture(entry) + cr.view(first["lat"], first["lon"], deck.DIAGRAM_ZOOM)


def shown(held: Mapping[str, Any]) -> list[Mapping[str, Any]]:
    """The places given a slide of their own: the report's first ``SHOWN``."""
    return list(held["entries"][:SHOWN])


def _slide(body: str, label: str, kind: str = "wide") -> str:
    return deck._slide(body, kind, label)


def _pair(facts: cr.Facts, entry: Mapping[str, Any], name: bool = True) -> str:
    """A place's recorded crashes, drawn as in the reports on their one scale
    (``city_report.report_scale``), a row for each intersection of a group, with the
    figure for a similar intersection in words; "" for a place with no such figure."""
    f = entry["figures"]
    typical = f.get("typical_crashes")
    if typical is None:
        return ""
    many = entry["kind"] == "corridor" and len(entry["corners"]) > 1
    who = "similar intersections" if many else "a similar intersection"
    where = f'<p class="where">{e(str(entry["place"]))}. {e(entry["name"])}</p>' if name else ""
    # A place on too few crashes has its caution in its count (``city_report._said``).
    counted = cr._said(facts, entry) + ("" if cr.few_tag(entry) else " recorded")
    drawn = "".join(cr._drawn(facts, c["figures"]) for c in cr._alone(entry))
    return (
        f'<div class="pair">{where}{drawn}<p class="said">{counted} ·'
        f" <b>{cr._estimate(facts, typical)}</b> for {who}</p></div>"
    )


def _picture(src: str, alt: str, href: str = "", said: str = "") -> str:
    img = f'<img src="{e(src)}" alt="{e(alt)}" loading="lazy">'
    if not href:
        return f"<figure>{img}</figure>"
    return (
        f'<figure><a href="{e(href)}">{img}</a>'
        f'<p class="open"><a href="{e(href)}">{e(said or "Open the crash map here")} →</a>'
        f'<span class="url">{e(href.removeprefix("https://"))}</span></p></figure>'
    )


def _map_at(facts: cr.Facts, entry: Mapping[str, Any]) -> str:
    """The crash map at a place, unescaped: ``city_report.place_link`` gives it written
    for HTML, and this page escapes each address once where it writes it (FD-01)."""
    return unescape(cr.place_link(facts, entry))


def _school(entry: Mapping[str, Any]) -> bool:
    return bool((entry.get("routes") or {}).get("heavy_children"))


def _cover(facts: cr.Facts, built: str, pictures: Mapping[str, str], draft: bool) -> str:
    held = facts.held
    city = e(held["city"]["name"])
    band = pictures.get(cr.BAND_MAP)
    label = ' <span class="draft">Draft</span>' if draft else ""
    words = (
        f'<div class="words"><p class="kicker">Bike safety findings · {city}{label}</p>'
        f"<h1>Bike safety in {city}: places to start</h1>"
        f'<p class="sub">Police records {cr._through(held)} {e(held["records_through"])}</p>'
        f'<p class="note">Made {e(built)} from the site\'s crash map and its report for'
        f" {city}.</p></div>"
    )
    figure = (
        _picture(
            f"../{band}",
            cr.BAND_ALT.format(city=held["city"]["name"]),
            cr._site(facts, cr.CRASH_MAP),
            "Open the crash map",
        )
        if band
        else ""
    )
    return _slide(words + figure, f"Bike safety in {held['city']['name']}", "cover")


def _compared(facts: cr.Facts) -> str:
    entries = facts.held["entries"]
    barred: list[Mapping[str, Any]] = []
    for x in [x for x in entries if x["figures"].get("typical_crashes") is not None][:BARRED]:
        # A long group's rows can fill the slide: no more places than have room (the
        # first always, whatever its rows).
        if barred and sum(len(cr._alone(y)) for y in [*barred, x]) > BAR_ROWS:
            break
        barred.append(x)
    rest = len(entries) - len(barred)
    more = f'<p class="note">{rest} more in the full report.</p>' if rest > 0 and barred else ""
    bars = (
        f'<div class="bars compared">{"".join(_pair(facts, x) for x in barred)}{more}</div>'
        if barred
        else ""
    )
    words = (
        f'<div class="words"><h2>{e(ranking.UNUSUAL)}</h2>'
        f"{cr._headline(facts)}"
        '<p class="note">Each place listed had more bike crashes than a similar'
        f" intersection would usually have. {cr.SIMILAR}</p></div>"
    )
    return _slide(words + bars, "Recorded and usual", "")


PER_SLIDE = 10  # places listed on one slide; a city with more lists them over more slides
PLACE_LINK = re.compile(r'href="#place-(\d+)"')


def _places(facts: cr.Facts, pictures: Mapping[str, str]) -> list[str]:
    """Every place in the report, by number, ``PER_SLIDE`` to a slide, so that each
    number the deck names is on one of its slides (Geoff, 2026-12-16). A place with a
    slide of its own links to it (``#place-N``, made the slide's number in ``page``);
    any other to the crash map at it."""
    entries = facts.held["entries"]
    busy = sum(1 for x in entries if _school(x))
    n = len(entries)
    # "The one listed place", "Both places", "All 5 places", "One of the 9 places", "4 of
    # the 9 places": never "1 of the 1"; and the routes pass through each one (review RW-03).
    if n == 1:
        who = "The one listed place"
    elif busy == n:
        who = "Both places" if n == 2 else f"All {n} places"
    elif busy == 1:
        who = f"One of the {n} places"
    else:
        who = f"{busy} of the {n} places"
    school = (
        f'<p class="note"><b>{who}</b> {"is" if busy == 1 else "are"} on'
        f" {'an estimated busy school route' if busy == 1 else 'estimated busy school routes'}:"
        " the route studies estimate that the walking or the cycling routes to school of"
        f" {facts_module.HEAVY_SCHOOL_TRIPS} or more students pass through"
        f" {'it' if busy == 1 else 'each of them'} every school day (modeled, not counted).</p>"
        if busy
        else ""
    )
    closer = {str(x["place"]) for x in shown(facts.held)}

    def row(x: Mapping[str, Any]) -> str:
        number = str(x["place"])
        href = f"#place-{number}" if number in closer else _map_at(facts, x)
        return (
            f'<li data-place="{e(number)}"><a href="{e(href)}">'
            + (
                f'<img src="../{e(pictures[x["id"]])}" alt="" loading="lazy">'
                if x["id"] in pictures
                else ""
            )
            + f'<span class="n">{e(number)}</span> {e(x["name"])}'
            + (' <span class="tag">School route</span>' if _school(x) else "")
            # Its number on the site's crash map, where that differs (R2C-07).
            + (f' <span class="tag map">{e(tag)}</span>' if (tag := cr.site_tag(x)) else "")
            # A place on too few crashes says so in the list, as on its card (``_few_tag``).
            + (f' <span class="tag few">{e(tag)}</span>' if (tag := _few_tag(x)) else "")
            + "</a>"
            # A group's weak intersections by name, with their counts and serious crashes
            # (``few_line``), under its row: most groups have no slide of their own.
            + (
                f'<p class="fewline">{e(cr.few_line(x))}</p>'
                if x["kind"] == "corridor" and cr.few_line(x)
                else ""
            )
            + "</li>"
        )

    city = e(facts.held["city"]["name"])
    chunks = [entries[k : k + PER_SLIDE] for k in range(0, n, PER_SLIDE)] or [[]]
    slides = []
    for k, chunk in enumerate(chunks):
        first = k == 0
        heading = (
            f"The places to start in {city}"
            if first
            else f"The places to start in {city}, continued"
        )
        if len(chunks) > 1 and chunk:
            heading += f": {chunk[0]['place']} to {chunk[-1]['place']}"
        rows = "".join(row(x) for x in chunk)
        # How the numbers match the site's crash map, said once (R2C-07).
        said = cr.site_numbers_said(facts).strip()
        numbers = f'<p class="note">{said}</p>' if said else ""
        notes = f"{numbers}{school}{cr.on_line_count(facts)}" if first else ""
        slides.append(
            _slide(
                f'<h2>{heading}</h2><ol class="places">{rows}</ol>{notes}',
                "The places" if first else "The places, continued",
            )
        )
    return slides


def _few_tag(entry: Mapping[str, Any]) -> str:
    """A listed place's tag where it rests on too few crashes: an intersection's count
    and serious crash as its card says them ("Only 2 crashes: too few to be sure · One
    was serious"), a group's share of such intersections, so a group with stronger
    corners is not all called too few; "" for none. Said on the list, since a place past
    the deck's own slides has no other."""
    corners = entry.get("corners") or []
    few = [c for c in corners if c.get("few")]
    if not few:
        return ""
    if len(corners) == 1:
        return cr.few_tag(entry)
    if len(few) < len(corners):
        return f"{len(few)} of its {len(corners)} intersections: too few crashes to be sure"
    return "Each intersection: too few crashes to be sure"


def _linked_numbers(label: str, places: set[str]) -> str:
    """A next step's label with each listed place's number a link to it (``#place-N``).
    Only a label that names places ("Places 2 and 13"): in "5 of the 8 places" the numbers
    are counts, not places."""
    if not re.match(r"Places? \d", label):
        return label
    return re.sub(
        r"\b(\d+)\b",
        lambda m: f'<a href="#place-{m[1]}">{m[1]}</a>' if m[1] in places else m[1],
        label,
    )


def keys(page: Path, entries: Sequence[Mapping[str, Any]]) -> dict[str, str]:
    """What each place's diagrams mean, by entry id, in the tour decks' words
    (``deck.key_to``): only the marks the crash map on ``page`` draws there. None without
    a map to ask."""
    if not entries or not page.exists():
        return {}
    spots = {
        x["id"]: (float(x["corners"][0]["lat"]), float(x["corners"][0]["lon"])) for x in entries
    }
    held = corner_drawings.kinds(page, list(dict.fromkeys(spots.values())), deck.DIAGRAM_ZOOM)
    return {
        at: "Numbered circle: the crashes here, not drawn one by one."
        if held[spot]["counted"]
        else "From the directions police recorded, where they did. The drawings are sketches,"
        f" not reconstructions.{deck.key_to(deck.marks(held[spot]))}"
        for at, spot in spots.items()
        if spot in held
    }


def _place(
    facts: cr.Facts,
    entry: Mapping[str, Any],
    diagrams: Mapping[str, str],
    meant: Mapping[str, str] | None = None,
) -> str:
    # What stands out and the school routes, as the briefing gives them; the plan's line
    # with each item's page (``_plan_line``), in place of its short one.
    lines = cr._brief_facts(cr.Facts({**facts.held, "plan_lines": None}), entry)
    plan = _plan_line(facts, entry)
    # A place on too few crashes says so once: with its count in the comparison, or in a
    # line of its own for a group or where there is no comparison (``few_line``).
    pair = _pair(facts, entry, name=False)
    said = "" if pair and cr.few_tag(entry) else cr.few_line(entry)
    few = f'<p class="note"><b>{e(said)}</b></p>' if said else ""
    words = (
        f'<div class="words"><p class="kicker">Place {e(str(entry["place"]))}</p>'
        f"<h2>{e(entry['name'])}</h2>"
        # Its number on the site's crash map, only where that differs (Geoff, 2026-12-20).
        + (f'<p class="note">{e(cr.site_note(entry))}</p>' if cr.site_note(entry) else "")
        + pair
        # A dated change note, as the reports give it (``city_report._change_notes``).
        + f"{few}{lines}{plan}{cr._city_lines(facts, entry)}{cr._change_notes(entry)}</div>"
    )
    src = diagrams.get(entry["id"])
    # A place of several intersections is pictured at its first (``diagram_view``): the
    # picture says which, so its crashes are not read as the place's totals (FD-04).
    corners = entry["corners"]
    one = str(corners[0].get("name") or entry["name"])
    shown = (
        f"Collision diagrams of the bike crashes at {one}, the first of this place's"
        f" {len(corners)} intersections"
        if len(corners) > 1
        else f"Collision diagrams of the bike crashes at {entry['name']}"
    )
    figure = (
        _picture(src, shown, _map_at(facts, entry), "See these crashes on the crash map")
        if src
        else ""
    )
    notes = [f"{shown}."] if len(corners) > 1 else []
    notes += [key] if (key := (meant or {}).get(entry["id"])) else []
    if figure and notes:
        figure = figure.replace(
            "</figure>", f'<figcaption class="note">{e(" ".join(notes))}</figcaption></figure>', 1
        )
    return _slide(words + figure, f"Place {entry['place']}: {entry['name']}", "place")


def _patterns(facts: cr.Facts) -> str:
    """What the listed intersections' crashes share, as bars of their share of the
    crashes; "" where the report gives no patterns (one intersection, or none found)."""
    if not cr._patterns(facts):
        return ""
    found = facts.held["patterns"]
    patterns = found[:PATTERNS]
    # The full report lists ``city_report.PATTERNS`` and only counts the rest.
    left = min(len(found), cr.PATTERNS) - len(patterns)
    more = f'<p class="note">{left} more in the full report.</p>' if left > 0 else ""
    total = facts.text("patterns.total_crashes")

    def label(p: Mapping[str, Any]) -> str:
        words = str(p["label"])
        if p.get("kind") == "conflict":
            words = cr.conflict_clause(words)
        return e(words[:1].upper() + words[1:])

    rows = "".join(
        f'<div class="pair"><p class="where">{label(p)}</p>'
        f'<div class="bar"><span class="track"><span class="seen" style="width:'
        f'{min(100.0, 100 * facts.value(p["crashes"]) / max(1.0, facts.value("patterns.total_crashes"))):.1f}%">'
        f'</span></span><span class="label"><b>{facts.text(p["crashes"])}</b> of {total}'
        f" crashes, at {facts.text(p['corners'])} intersections</span></div></div>"
        for p in patterns
    )
    return _slide(
        '<div class="words"><h2>What the crashes have in common</h2>'
        # Said first what the slide is (Geoff, 2026-12-20), not a fragment.
        '<p class="note">These are patterns shared by the bike crashes at several of the'
        f" report's {facts.text('city.listed')} intersections. The one found at the most"
        " intersections comes first.</p></div>"
        f'<div class="bars common">{rows}{more}</div>',
        "Patterns",
        "",
    )


def _where_in(plan: Mapping[str, Any], item: Mapping[str, Any]) -> str:
    """Where in the plan an item is, short, for a slide that names the plan above it:
    "page 12" (or the table's row), linked as ``city_report._plan_ref`` links it."""
    ref = cr._plan_ref(plan, item.get("page"), item.get("row"))
    name = f"{e(str(plan['plan']))}, "
    return ref.replace(f">{name}", ">", 1) if ref.startswith("<a") else ref.removeprefix(name)


PLAN_ITEMS = 2  # a place's plan items on its slide; the rest are in the full report


def _plan_line(facts: cr.Facts, entry: Mapping[str, Any]) -> str:
    """What the city's plan names at a place, as the full report's plan line
    (``city_report._in_plan``) says it, cut to fit a slide: the plan named once, its
    first ``PLAN_ITEMS`` items each with its page, and how many more the report gives."""
    lines = facts.held.get("plan_lines")
    if not lines:
        return ""
    plan = lines["plan"]
    named = cr._the(plan["plan"], True)
    items = cr._distinct(lines["entries"].get(entry["id"], []))
    if items:
        shown = [f"{e(cr._plan_item(i))} ({_where_in(plan, i)})" for i in items[:PLAN_ITEMS]]
        left = len(items) - len(shown)
        more = f"; {left} more in the full report" if left > 0 else ""
        return f'<p class="plan">In {cr._the(plan["plan"])}: {"; ".join(shown)}{more}.</p>'
    street = cr._distinct((lines.get("street") or {}).get(entry["id"], []))
    if street:
        return (
            f'<p class="plan">{named} {cr._street_named(lines, [entry["id"]])}'
            f" ({_where_in(plan, street[0])}).</p>"
        )
    if entry["id"] in (lines.get("mentioned") or ()):
        return (
            f'<p class="plan">{named} mentions this place, but not among the projects it'
            " proposes.</p>"
        )
    return f'<p class="plan">{named} does not name this place.</p>'


def _plan(facts: cr.Facts) -> str:
    """Whether the city's plan names each place, as dots: named (with its plan and
    page), its street named but not where along it, or not named. "" with no plan."""
    lines = facts.held.get("plan_lines")
    if not lines:
        return ""
    plan = lines["plan"]
    rows = []
    for x in facts.held["entries"][: cr.BRIEF_PLACES]:
        items = lines["entries"].get(x["id"]) or []
        street = cr._distinct((lines.get("street") or {}).get(x["id"]) or [])
        noted = x["id"] in (lines.get("mentioned") or ())
        if items:
            first = items[0]
            kind, said = "named", _where_in(plan, first)
        elif street:
            kind, said = (
                "street",
                ("Mentioned; a project on its street" if noted else "Street named")
                + f", not where along it ({_where_in(plan, street[0])})",
            )
        elif noted:
            kind, said = "none", "Mentioned, but with no project"
        else:
            kind, said = "none", "Not named"
        rows.append(
            f'<li class="{kind}"><span class="dot"></span><b>{e(str(x["place"]))}.'
            f' {e(x["name"])}</b> <span class="said">· {said}</span></li>'
        )
    # The summary counts every place in the report, the dots only the first
    # ``BRIEF_PLACES``: the rest are said in a line of their own (FD-03).
    rest = facts.held["entries"][cr.BRIEF_PLACES :]
    beyond = sum(1 for x in rest if lines["entries"].get(x["id"]))
    after = (
        f'<p class="note">Places {cr.BRIEF_PLACES + 1} to {cr.BRIEF_PLACES + len(rest)}'
        f" are in the full report: the plan lists projects at {beyond} of them.</p>"
        if rest
        else ""
    )
    draft = " (a draft)" if facts.held.get("plan_draft") else ""
    return _slide(
        f"<h2>What the city's plan{draft} says about these places</h2>"
        f'{cr.plan_summary(facts)}<ul class="dots">{"".join(rows)}</ul>{after}'
        '<p class="key"><span class="named"><span class="dot"></span>Named, with its page or'
        " table row</span>"
        '<span class="street"><span class="dot"></span>Street named</span>'
        '<span class="none"><span class="dot"></span>No project named</span></p>',
        "The city's plan",
    )


def _end(
    facts: cr.Facts, briefing: str, credits: Sequence[str], links: Any, caution: str | None = None
) -> str:
    names = {x["id"]: str(x["place"]) for x in facts.held["entries"]}
    places = set(names.values())
    steps = [
        re.sub(
            r"<strong>(.*?):</strong>",
            lambda m: f"<strong>{_linked_numbers(m[1], places)}:</strong>",
            step,
            count=1,
        )
        for step in re.findall(r"<li>.*?</li>", cr._steps(facts, names, brief=True), re.S)
    ]
    more = len(steps) - STEPS
    told = (
        f'<ol class="steps">{"".join(steps[:STEPS])}</ol>'
        + (f'<p class="note">{more} more in the full report.</p>' if more > 0 else "")
        if steps
        else ""
    )
    sources = cr.sources_line(credits, links)
    return _slide(
        f'<div class="words"><h2>Suggested next steps</h2>{told}'
        '<p class="link"><a href="../index.html">The full report</a> · '
        f'<a href="../{e(briefing)}">The two-page briefing</a> · '
        f'<a href="{e(cr._site(facts, cr.CRASH_MAP))}">The crash map</a></p>'
        f'<p class="small">Places are compared with others in the city only. The next steps are'
        " questions to ask, not designs. What each place needs is for the city's engineers to"
        " decide.</p>"
        + (f'<p class="small">{e(caution)}</p>' if caution else "")
        + f'<p class="small">Sources: {sources}</p></div>',
        "Next steps",
        "end",
    )


STYLE = """
.cover .note{color:#cfe0d5}
.common .pair .where{font-size:1.5cqw;margin:0 0 .3cqw}.common{gap:1.2cqw}
.end .note{margin:0 0 1.6cqw}
.wide .inner>p:not([class]){font-size:1.4cqw;margin:.8cqw 0 0}
.cover .draft,.kicker .draft{display:inline-block;background:#fff3c4;color:#5c4400;border-radius:.4cqw;
padding:0 .6cqw;margin-left:.6cqw;letter-spacing:0}
.headline{list-style:none;padding:0;margin:0 0 1.6cqw;display:flex;gap:2cqw}
.headline li{display:flex;flex-direction:column}
.headline b{font-size:5cqw;line-height:1;color:var(--accent)}
.headline .sev b{color:#a1281f}
.headline span{font-size:1.4cqw;color:var(--muted)}
.places{columns:2;column-gap:3cqw;padding:0;margin:0 0 .6cqw;list-style:none}
.places li{break-inside:avoid;margin:0 0 .4cqw}
.places a{display:flex;align-items:center;gap:1cqw;text-decoration:none;font-size:1.35cqw}
.places img{width:4.8cqw;height:3.2cqw;flex:none;object-fit:cover;border-radius:.4cqw;border:1px solid var(--line)}
.wide .note{margin-top:.8cqw}
.places .n{font-weight:700;color:var(--accent);min-width:2cqw}
.tag{font-size:1cqw;white-space:nowrap;margin-left:auto;background:#fff;border:1px solid var(--line);border-radius:.4cqw;padding:0 .5cqw}
.tag.few{white-space:normal;max-width:15cqw;text-align:right}
.places .fewline{font-size:1.1cqw;color:var(--muted);margin:.1cqw 0 0 9cqw}
.place .words{flex:0 0 46%}
.place h2{font-size:2.6cqw;margin-bottom:1.6cqw}
.compared{gap:1cqw}.compared .cdots{gap:.25cqw}.compared .cbars{margin:0 0 .25cqw}
.compared .cbars>span{height:.6cqw}.compared .cbars>span+span{height:.2cqw;margin-top:.1cqw}
.compared .said{font-size:1.2cqw}.compared .said b{font-size:inherit}
.wide h2{margin-bottom:1.4cqw}.compared .pair .where{font-size:1.6cqw;margin:0 0 .3cqw}
.facts{list-style:none;padding:0;margin:1.2cqw 0 0;font-size:1.4cqw;line-height:1.4}
.facts li{margin:0 0 .6cqw}
p.plan{font-size:1.4cqw;line-height:1.4;margin:.6cqw 0 0}
.pair .cdots{display:flex;flex-wrap:wrap;gap:.35cqw;margin:0 0 .4cqw}
.pair .cdots i{width:1.1cqw;height:1.1cqw;border-radius:50%;background:var(--accent);flex:none}
.pair .cbars{display:block;width:36cqw;margin:0 0 .4cqw}
.pair .cbars>span{display:flex;height:.9cqw}.pair .cbars>span+span{height:.3cqw;margin-top:.15cqw}
.pair .cbars i{display:block;background:var(--accent)}.pair .cbars i.u{background:#9aa8a1}
.pair :is(.cdots,.cbars) i.s{background:#a1281f}
.pair .said{font-size:1.4cqw;margin:.2cqw 0 0}.pair .sev{color:#a1281f}
.pair i{print-color-adjust:exact;-webkit-print-color-adjust:exact}
.dots{list-style:none;padding:0;margin:1cqw 0;columns:2;column-gap:3cqw;font-size:1.4cqw}
.dots li{break-inside:avoid;margin:0 0 .7cqw}
.dot{display:inline-block;width:1.4cqw;height:1.4cqw;border-radius:50%;margin-right:.6cqw;
vertical-align:-.15cqw;border:.2cqw solid var(--c);background:var(--b)}
.named{--c:#17643a;--b:#17643a}.street{--c:#17643a;--b:#9fc5ad}.none{--c:#8a9590;--b:#fff}
.dots .said{color:var(--muted)}
.key span{margin-right:2cqw}
.steps{font-size:1.6cqw;line-height:1.4;padding-left:1.2em;margin:0 0 2cqw}
.steps li{margin:0 0 .6cqw}
@media STACKED{
  .headline b{font-size:32px}.headline span,.facts,p.plan,.dots,.places a{font-size:14px}
  .places,.dots{columns:1}.steps{font-size:15px}.tag{font-size:11px}
  .places img{width:64px;height:46px}
  .pair .cdots{gap:4px}.pair .cdots i{width:11px;height:11px}.pair .cbars{width:220px}
  .pair .cbars>span{height:10px}
  .pair .cbars>span+span{height:3px;margin-top:2px}.pair .said{font-size:14px}
  .dot{width:12px;height:12px}
  .common .pair .where,.compared .pair .where{font-size:15px}.place h2{font-size:22px}
  .tag{white-space:normal}
  .wide .inner>p:not([class]){font-size:14px}
  .places .fewline{font-size:13px;margin-left:0}.tag.few{max-width:45%}
}
""".replace("STACKED", deck.STACKED)


def page(
    site: build.Site,
    held: Mapping[str, Any],
    pictures: Mapping[str, str],
    diagrams: Mapping[str, str],
    briefing: str,
    credits: Sequence[str],
    draft: bool = False,
    links: Any = None,
    caution: str | None = None,
    said: Mapping[str, str] | None = None,
) -> str:
    """The report's findings as a deck, three folders below the site's root. ``pictures``:
    the report's, by entry id and ``city_report.BAND_MAP``, beside the report's page;
    ``diagrams``: the collision diagrams by entry id, beside this page; ``briefing``: the
    briefing's file name in the report's folder; ``draft``: the reports are drafts;
    ``said``: what each place's diagrams mean (``keys``)."""
    facts = cr.Facts(held)
    city = str(held["city"]["name"])
    slides = [
        _cover(facts, site.built, pictures, draft),
        _compared(facts),
        *_places(facts, pictures),
        *(_place(facts, x, diagrams, said) for x in shown(held)),
        _patterns(facts),
        _plan(facts),
        _end(facts, briefing, credits, links, caution),
    ]
    title = f"Bike safety in {city}: places to start (slides)"
    described = (
        f"The places to start on bike safety in {city}, as a short slide deck: the crashes,"
        " the places, what they share and what the city's plan says."
    )
    return deck._page(site, title, described, _numbered(slides), "../../../", "Report", STYLE)


def _numbered(slides: Sequence[str]) -> str:
    """The slides, each ``#place-N`` link made the number of the slide that shows place
    N (the deck goes to a slide by its number): its own slide where it has one, else
    the slide that lists it."""
    kept = [s for s in slides if s]
    own: dict[str, int] = {}
    listed: dict[str, int] = {}
    for at, s in enumerate(kept, start=1):
        if (m := re.search(r'aria-label="Place (\d+):', s)) is not None:
            own[m[1]] = at
        for n in re.findall(r'<li data-place="(\d+)"', s):
            listed[n] = at

    def to(m: re.Match[str]) -> str:
        at = own.get(m[1]) or listed.get(m[1])
        if at is None:
            raise ValueError(f"the deck links place {m[1]}, which none of its slides shows")
        return f'href="#{at}"'

    return "".join(PLACE_LINK.sub(to, s) for s in kept)
