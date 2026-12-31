"""A city's printable report of its priority corners, at ``<city>/report/``.

The page is written from the city's facts (``bike_safety_ca.actions.facts``) and
nothing else: every number on it is a figure the facts file holds, in that file's
words, so the page and the file can be checked against each other. No language
model writes any of it. The full report runs to several printed pages; beside it, the
two-page briefing (``briefing``) is the one to print for a meeting (#303). The check
against the city's own plan (``actions.plan_check``) is internal and never shown here.
"""

from __future__ import annotations

import contextvars
import math
import re
from collections.abc import Iterable, Mapping, Sequence
from datetime import datetime
from html import escape as e
from typing import Any
from urllib.parse import quote

import segno

from bike_safety_ca.actions import facts as facts_module
from bike_safety_ca.actions import narrative as nv
from bike_safety_ca.model.ranking import LINE_M
from bike_safety_ca.plan_items import name_key as _name_key
from bike_safety_ca.plan_items import route_id
from bike_safety_ca.report import ranking
from bike_safety_ca.report.movement import conflict_clause
from bike_safety_ca.site import crash_scale, forwarding

ZOOM = 18  # the crash map's zoom for a corner's picture: the corner and its approaches
# How wide a corridor's corners may spread on the crash map, in CSS pixels: a phone's
# map (about 390 px) less a margin, so its link shows them all.
STRETCH_PX = 330
PICTURE = (240, 180)  # a corner's picture on the page, in CSS pixels
WINDOW = "480,360"  # the browser window the picture is taken in
# The title band's map, as taken: small, so its numbers read on a phone, and just wide
# enough that the crash map keeps its desktop layout.
BAND_SIZE = (490, 326)
BAND_PLACES = 10  # how many places it numbers
KINDS = {
    "school": "schools",
    "downtown": "downtown",
    "station": "stations",
    "other": "other destinations",
}
PATTERNS = facts_module.SHOWN_PATTERNS  # listed, most widely shared first; the rest counted
# Links are full addresses on the published site, so they work in a saved PDF. The crash
# map opens on its stand-out corners, the layer every listed place comes from.
SITE = forwarding.NEW
# An email address, for the draft notice's link (as ``site.build.EMAIL``).
EMAIL = re.compile(r"[\w.+-]+@[\w-]+(\.[\w-]+)+")
CRASH_MAP = "crash-map.html?view=unusual"
RISK_MAP = "crash-map.html?view=risk"  # the map's risky intersections view
ROUTES_ZOOM = 17  # the route map's zoom at a place: its streets and crossings
# The two-page briefing beside the full report, as a page and as the PDF printed from it
# (#303), and the most places it lists: the rest are in the full report.
BRIEFING = "briefing.html"
BRIEFING_PDF = "briefing.pdf"
BRIEF_PLACES = 10
BRIEF_REFS = 1  # how many places in the plan each row of its table points to
BRIEF_RISK = 5  # how many of the model's list the briefing gives, when there is room
# The comparison every list rests on, defined once where a page's list starts.
SIMILAR = "A similar intersection is one with the same kinds of streets, traffic and surroundings."
# The site's names for its two lists (``ranking.UNUSUAL``, the risky intersections), in the
# reports' headings, so a reader can find the same list on the city page and the crash map.
LIST_NAME = ranking.UNUSUAL[:1].lower() + ranking.UNUSUAL[1:]
LIST_HEADING = f"Places to start for biking: {LIST_NAME}"
RISK_NAME = "Risky intersections"
RISK_HEADING = f"{RISK_NAME}: where the model expects the most bike crashes"
FEET_PER_M = 3.28084
# The briefing's optional parts, in the order they are added while it still prints on
# two pages: each is wrapped in a marked comment pair, and the build cuts the last one
# left until the print fits (``site.build.print_briefing``).
# The band map first (Geoff, 2026-12-15).
# The risky list before the route studies' findings: it is one of the three parts a
# briefing keeps wherever it had them (Geoff, 2026-12-19), and the findings, added to a briefing with room to spare, could
# otherwise take its place. What the crashes share comes before the findings. The
# words under each place's count (``places_table``) last (Geoff's project, 2026-12-22).
FILL = (
    "bandmap",
    "risk",
    "patterns",
    "findings",
    "placenotes",
    "helps",
)
# What could help in the city (``what_helps.briefing``) takes only room the other parts, the
# change notes and the road tags leave. It stands in for what the listed intersections' crashes
# share, and can also take the place of the longer words of the headings.
LATE = "helps"
REPLACED = "patterns"  # the part it stands in for, where it fits
# The briefing's newer labels, which give way before any part a briefing had before
# them (Geoff, 2026-12-19), in the order they go when room runs out: the count of intersections beside a count of places, then the site's list
# names in headings, then the dated change notes in the risky list (so that list fits
# where the briefing had it before them), and the road owners' tags last, since staff need
# those most. Each is marked as a part is (``fill``), only in the briefing (``_label``).
# The staff and advocate pages
# keep every one.
LABELS = ("count", "names", "changes", "roads")

# What the full report says of each place and the briefing leaves out, said once.
CHANCE_CUT = "how sure each listing is"
# Said in the briefing's closing line where a change note in its risky list was cut.
CHANGES_CUT = "changes made at each place"
MODE_WORDS = {"walk": "walking", "bike": "cycling", "both": "walking and cycling"}


class Facts:
    """The facts file, read for the page: a figure's words by its id."""

    def __init__(self, held: Mapping[str, Any]) -> None:
        self.held = held
        self.numbers: Mapping[str, Mapping[str, Any]] = held.get("numbers", {})

    def text(self, key: str | None) -> str:
        """A figure's words, as the facts file gives them; a figure the file lacks is an
        error, so the page never prints a number the file does not hold."""
        if key is None or key not in self.numbers:
            raise KeyError(f"the facts hold no figure {key!r}")
        return e(str(self.numbers[key]["text"]))

    def value(self, key: str | None) -> float:
        if key is None or key not in self.numbers:
            raise KeyError(f"the facts hold no figure {key!r}")
        return float(self.numbers[key]["value"])


def view(lat: float, lon: float, zoom: int = ZOOM) -> str:
    """The crash map's address for a corner: centred on it, close in."""
    return f"#{lat:.5f},{lon:.5f},{zoom}"


def _spread(corners: Sequence[Mapping[str, Any]]) -> tuple[float, float]:
    """How far apart a corridor's corners are, in metres north–south and east–west."""
    lats = [float(c["lat"]) for c in corners]
    lons = [float(c["lon"]) for c in corners]
    across = math.cos(math.radians(sum(lats) / len(lats)))
    return (max(lats) - min(lats)) * 111_320, (max(lons) - min(lons)) * 111_320 * across


def along(corners: Sequence[Mapping[str, Any]]) -> tuple[list[Mapping[str, Any]], str]:
    """A corridor's corners in order along the street, and that order in words: west
    to east where they spread more east–west, else north to south."""
    north, east = _spread(corners)
    if east >= north:
        return sorted(corners, key=lambda c: float(c["lon"])), "west to east"
    return sorted(corners, key=lambda c: -float(c["lat"])), "north to south"


def stretch(corners: Sequence[Mapping[str, Any]]) -> tuple[float, float, int]:
    """The crash map's centre and zoom that frame all of a corridor's corners, even on
    a phone (Geoff, 2026-12-14)."""
    lats = [float(c["lat"]) for c in corners]
    lons = [float(c["lon"]) for c in corners]
    span = max(_spread(corners))
    # Web map tiles: 156,543 m a pixel at zoom 0 on the equator, halving with each zoom
    # and shrinking with the cosine of the latitude.
    lat = (min(lats) + max(lats)) / 2
    fit = 156_543.03 * math.cos(math.radians(lat)) * STRETCH_PX / span if span else math.inf
    zoom = max(1, min(ZOOM, math.floor(math.log2(fit)) if fit < math.inf else ZOOM))
    return lat, (min(lons) + max(lons)) / 2, zoom


def cross(name: str, street: str) -> str:
    """A corridor corner by its cross streets, the corridor's street left out:
    "Perkins Street" for "Grand Avenue / Perkins Street" on Grand Avenue; the whole
    name where the street is not one of its parts."""
    parts = [p.strip() for p in name.split(" / ")]
    rest = [p for p in parts if p.casefold() != street.casefold()]
    return " / ".join(rest) if rest and len(rest) < len(parts) else name


def picture(place: Mapping[str, Any]) -> str:
    """The crash map's address options for a place's picture: the margin where it needs
    it (``area``), and ``line=`` with the cities across the line at its first corner, which
    has the map draw the city line to be read at the picture's size and name the sides
    where the line crosses the frame."""
    # The picture is centred on the first corner, so the cities across are that
    # corner's: another corner's neighbour may be out of the frame (CTM-02).
    first = (place.get("corners") or [place])[0]
    across = sorted(str(n) for n in first.get("shared_with") or [])
    options = [x for x in (area(place), "line=" + quote(";".join(across))) if x]
    return "?" + "&".join(options)


def area(place: Mapping[str, Any]) -> str:
    """The crash map's area for a place: ``area=all`` (the city and its margin) where a
    crash counted at one of its corners is beyond the city line, which the map opens
    without; else nothing."""
    corners = place.get("corners") or [place]
    return "area=all" if any(c.get("crashes_beyond_line") for c in corners) else ""


def _site(facts: Facts, path: str) -> str:
    """The whole address of a page of the city: ``site_folder`` is where the site has it."""
    folder = facts.held.get("site_folder") or facts.held["city"]["id"]
    return f"{SITE}/{folder}/{path}"


def crash_link(
    facts: Facts,
    lat: float,
    lon: float,
    page: str = CRASH_MAP,
    place: Mapping[str, Any] | None = None,
    zoom: int = ZOOM,
    corner: tuple[float, float] | None = None,
) -> str:
    """The crash map on the published site. Naming a corner (``lat``, ``lon`` at
    ``ZOOM``, or ``corner``, a corridor's first), it opens on that corner's recorded
    crashes with their collision diagrams drawn, whatever ``page``'s view, with the
    margin beyond the city line where ``place`` has crashes counted there (``area``).
    Otherwise it opens ``page`` (its view, such as the stand-out corners) framed at
    ``lat``, ``lon`` and ``zoom``. A view zoomed out from ``ZOOM`` without ``corner``
    names none (Geoff, 2026-12-16)."""
    pin = corner if corner is not None else (lat, lon) if zoom == ZOOM else None
    wide = area(place) if place is not None else ""
    if pin is not None:
        # A corner's link lands on its recorded crashes, close enough for their collision
        # diagrams, as "See this intersection's crashes" leaves it (Geoff, 2026-12-17: the
        # corner pages' button does, #413): the recorded crashes' view, whatever ``page``'s,
        # and no framing, so the map widens its area for a corner on the city line. A
        # corridor's lands on its first corner: its corners together fit only at a zoom
        # with no diagrams.
        # The corner as the map keys it (``build.as_the_map``): with no framing to fall
        # back on, a tie rounded another way would open the whole city (RD-01).
        from bike_safety_ca.site.build import as_the_map

        key = f"{as_the_map(float(pin[0]))},{as_the_map(float(pin[1]))}"
        link = f"{page.split('?', 1)[0]}?corner={key}"
        return e(_site(facts, link + (f"&{wide}" if wide else "")))
    if wide:
        page += ("&" if "?" in page else "?") + wide
    return e(_site(facts, page + view(lat, lon, zoom)))


def routes_link(facts: Facts, item: Mapping[str, Any], place: str) -> str:
    """A route study's map on the published site at an item, with ``place`` (a priority
    place's tag, or a barrier change's key) open under the item's route model; "" when
    the facts name no page for the study."""
    pages = {s["study"]: s["page"] for s in facts.held.get("route_studies", [])}
    page = pages.get(item.get("study"))
    if not page or item.get("lat") is None or item.get("lon") is None:
        return ""
    at = f"{item['lat']:.5f},{item['lon']:.5f},{ROUTES_ZOOM}"
    run = quote(str(item.get("run") or ""), safe="")
    return e(f"{_site(facts, page)}#{at},{run},{quote(place, safe=':')}")


def _linked(url: str, text: str) -> str:
    return f'<a href="{url}">{text}</a>' if url else text


def _month(month: str | None) -> str:
    """ "2024-08" as "Aug 2024"."""
    return datetime.strptime(month, "%Y-%m").strftime("%b %Y") if month else ""


def _crashes(facts: Facts, n: str) -> str:
    """One crash or several, in the facts' words."""
    return f"{facts.text(n)} bike crash{'' if facts.value(n) == 1 else 'es'}"


def _redesign(facts: Facts, record: Mapping[str, Any]) -> str:
    changes = "; ".join(
        f"{_month(c['month'])} ({'confirmed' if c['cutoff'] == 'confirmed' else 'planned date'}):"
        f' {e(c["label"])} <a href="{e(c["source"])}">Source</a>'
        for c in record["changes"]
    )
    planned = any(c["cutoff"] == "planned" for c in record["changes"])
    # What was changed and when, and no counts before and since (Geoff, 2026-12-18).
    return (
        f'<div class="redesign"><p><strong>Changed recently.</strong> {e(record["what"])}'
        f" {changes}"
        + (
            " A planned date is when the work was meant to be done, not a confirmed finish."
            if planned
            else ""
        )
        + "</p></div>"
    )


def _years(facts: Facts) -> str:
    """ "2015 into December 2026": the ranking's years, which every count covers, ending
    at the month the records reach when that is in them: "into" a last month the records
    hold only part of (CR-14), "through" one they hold in full."""
    if "city.first_year" not in facts.numbers or "city.last_year" not in facts.numbers:
        return e(str(facts.held.get("years", "")))
    last = facts.text("city.last_year")
    through = str(facts.held.get("records_through") or "")
    if through.endswith(last) and " " in through:
        return f"{facts.text('city.first_year')} {_through(facts.held)} {e(through)}"
    return f"{facts.text('city.first_year')} through {last}"


def _span(facts: Facts) -> str:
    """The years as a sentence gives them: "from 2015 into December 2026"."""
    known = "city.first_year" in facts.numbers and "city.last_year" in facts.numbers
    return f"{'from' if known else 'in'} {_years(facts)}"


def _covers(facts: Facts) -> str:
    """The years the counts cover, said once where a list starts, so no line of the list
    repeats them."""
    return f"The counts run {_span(facts)}." if _years(facts) else ""


def _feet(metres: float) -> str:
    """A distance as a reader in California expects it: "330 feet", to the nearest 10
    feet (the places are points on a map, not surveyed), or miles from half a mile."""
    feet = metres * FEET_PER_M
    if feet >= 2640:
        return facts_module.miles(metres / 1000)
    step = 10 if feet < 1000 else 100
    return f"{max(10, round(feet / step) * step):,} feet"


def _estimate(facts: Facts, key: str) -> str:
    """An estimate in the facts' words, with "fewer than 1" before one below 1: "about
    3.2", "about 53", "fewer than 1 (about 0.4)", "fewer than 0.1"."""
    return _small(facts.text(key))


def _small(text: str) -> str:
    """An estimate's words with "fewer than 1" before one they put below 1; the
    smallest, "under 0.1", is already a bound and reads "fewer than 0.1". The number in
    the words decides, not the stored value rounded a second time (RPW-04): "about 1.0"
    is never "fewer than 1 (about 1.0)"."""
    if text.startswith("under "):
        return f"fewer than {text.removeprefix('under ')}"
    shown = re.fullmatch(r"about (\d[\d,]*(?:\.\d+)?)", text)
    below = shown is not None and float(shown.group(1).replace(",", "")) < 1
    return f"fewer than 1 ({text})" if below else text


def _through(held: Mapping[str, Any]) -> str:
    """ "through" a month the records cover in full, "into" one they hold only part of."""
    return "into" if held.get("records_partial") else "through"


def order(facts: Facts) -> str:
    """How the list is ordered, said where it starts, and who counts as a child cyclist
    (CR-11): "most first" alone read as most crashes, and a place with fewer crashes can
    come first."""
    few = _few_count(facts)
    # Short plain sentences (Geoff's coordinator, 2026-12-20). The order is the site's
    # (``ranking._unusual_table``): the crashes the model expects at a corner, given its
    # record, beyond what it expects at a similar intersection, not the corner's own
    # count. The order among those on too few crashes is said where they start
    # (``few_lead``).
    first = (
        f" Places with more than {facts_module.FEW} bike crashes come first,"
        if few
        else " They are"
    )
    # Where places on too few crashes follow, "does not move it up" is said of the
    # stronger ones only: among the few, a serious crash does move a place up (R2C-08).
    line = (
        f"Places are in the same order as on the site.{first} ordered by how many more"
        " bike crashes the model expects at each than at a similar intersection, not by"
        f" their own count. {'Among them, a' if few else 'A'} serious or fatal crash is"
        " noted at its place but does not move it up."
    )
    if few:
        # As on the site (``corner_states.ORDER["few"]``; Geoff, 2026-12-20: "match the
        # site's order").
        line += (
            f" Places with {facts_module.FEW} bike crashes or fewer come last, because so"
            " few crashes can happen by chance."
        )
    # A place listed for a group of corners takes the place of its highest-ranked
    # corner, not of its own totals (RW-01).
    if any(x.get("kind") == "corridor" for x in facts.held.get("entries", [])):
        line += (
            " Some places are a group of intersections along one street. A group takes the"
            " rank of its highest-ranked intersection."
        )
    age = facts.held.get("child_max_age")
    if isinstance(age, int) and not isinstance(age, bool):
        line += f" \u201cChild cyclist\u201d means a rider aged {age} or under."
    return line


def _rounded_note() -> str:
    """Rounded figures need not add up to a total, which is taken before rounding (CR-15)."""
    return " Totals are added before rounding, so rounded figures may not add up exactly."


def _usual(facts: Facts, typical: str, many: int = 1) -> str:
    """ "A similar intersection would usually have about 1.2 over the same years.": the
    model's count for a similar intersection, or for as many as a group has, in total."""
    if many > 1:
        # Not led by a bare count ("3 similar intersections would ...").
        return (
            f"Together, {many} similar intersections would usually have"
            f" {_estimate(facts, typical)} over the same years."
        )
    return (
        f"A similar intersection would usually have {_estimate(facts, typical)} over the"
        " same years."
    )


def _says(written: str, text: str, words: str) -> bool:
    """The written passage gives every number in ``text`` in a clause that also says
    what it is (``words``): a typical count beside "typical", not an injury count."""
    wanted = set(re.findall(r"\d+(?:\.\d+)?", text.replace(",", "")))
    # The words first, as one mark: a conflict's own words can hold a comma.
    marked = re.sub(words, " \x00 ", written, flags=re.I)
    for clause in re.split(r"(?<!\d),|,(?!\d{3})|[;:]|\band\b|\bwith\b", marked):
        given = set(re.findall(r"\d+(?:\.\d+)?", clause.replace(",", "")))
        if wanted <= given and "\x00" in clause:
            return True
    return False


def _typical_given(written: str, text: str, stored: Any = None) -> bool:
    """The written passage gives the typical count as the typical count: a number of
    the same value ("3.0" for "about 3") joined to "typical" or "expected" with no
    comparison and no other measure between them ("about 0.5 would be typical", "the 3
    bike crashes that would be typical", "expected to see about 0.5"), and not followed
    by a comparison ("expected 3 fewer"): a difference or an injury count is not it."""
    nums = re.findall(r"\d+(?:\.\d+)?", text)
    if not nums:
        return False
    values = {float(nums[-1])}
    if isinstance(stored, int | float):
        values.add(round(float(stored), 2))
    # The display text as written ("under 0.1", "under 0.10") is the value itself,
    # qualifier and all.
    lead = re.escape(text[: text.rfind(nums[-1])].strip())

    def baseline(m: re.Match[str]) -> str:
        return " \u27e8T\u27e9 " if round(float(m.group(1)), 2) in values else m.group(0)

    if lead:
        written = re.sub(
            rf"(?<![\w.]){lead}\s+(\d+(?:\.\d+)?)(?!\.?\d)", baseline, written, flags=re.I
        )
    written = re.sub(r"[()\[\]]", " ", written)  # "expected 3 (modeled) trips"
    comparing = r"more|fewer|less|than|times|over|under|above|below"
    other = r"injur\w*|serious|fatal|severe|child\w*|walk\w*|people|trips?"
    word = rf"(?:(?!(?:{comparing}|{other})\b)[a-z]+\s+)"
    for m in re.finditer(r"\u27e8T\u27e9|(?<![\d.])\d+(?:\.\d+)?(?!\.?\d)", written):
        if m.group(0) != "\u27e8T\u27e9" and round(float(m.group(0)), 2) not in values:
            continue
        before, after = written[: m.start()], written[m.end() :]
        if re.match(
            rf"\s+{word}{{0,5}}?(?:typical|expected)\b"
            rf"(?!\s+(?!(?:for|at|of|in|on)\b)(?:[\w'-]+\s+){{0,3}}(?:{other}|walk\w*|corners?)\b)",
            after,
            flags=re.I,
        ):
            return True
        if re.search(
            rf"(?:typical|typically|expected|expect)\w*\s+{word}{{0,6}}?$", before, flags=re.I
        ) and not re.match(
            rf"\s+(?:(?:[a-z]+\s+)?(?:{comparing})\b"
            rf"|(?!(?:for|at|of|in|on)\b)(?:(?!crash)[\w'-]+\s+){{0,3}}(?:{other}|corners?)\b)",
            after,
            flags=re.I,
        ):
            return True
    return False


# The key in ``pictures`` of the title band's map: the city's stand-out corners, as the
# crash map shows them (Geoff, 2026-12-15). Entry ids have a dot, so it never meets one.
BAND_MAP = "band"
BAND_ALT = "Map of {city}: intersections with more bike crashes than similar intersections"


def band_key(facts: Facts) -> str:
    """The band map's caption, its key: what each mark on it is, saying only those it
    has. The picture numbers only this report's places, as the report numbers them
    (``build.report_marks``); the site's other stand-out corners are circles with no
    number, and a corner the city changed that is still watched a dashed ring (Geoff,
    2026-12-19)."""
    held = facts.held
    said = [
        "Each circle is an intersection with more bike crashes than a similar one would"
        " usually have. A bigger circle has more extra crashes.",
        "A number is the place's number in this report."
        + (
            f" Only the first {BAND_PLACES} places are numbered."
            if len(held["entries"]) > BAND_PLACES
            else ""
        ),
    ]
    watched = len(held.get("changed_watching") or []) + int(held.get("changed_watching_below") or 0)
    shown = sum(len(x["corners"]) for x in held["entries"]) + watched
    if "city.standout_corners" in facts.numbers and facts.value("city.standout_corners") > shown:
        said.append("A circle with no number is one of the site's other such intersections.")
    if watched:
        said.append("A dashed grey ring is a corner the city has changed, still being watched.")
    return " ".join(said)


def _band(
    facts: Facts, text: str, code: str, pictures: Mapping[str, str] | None, cut: bool = False
) -> str:
    """The title band: its words and headline figures, the city's stand-out corners map
    beside them where there is one, and the QR code for paper."""
    picture = (pictures or {}).get(BAND_MAP)
    city = e(facts.held["city"]["name"])
    shown = (
        f'<figure class="bmap"><img src="{e(picture)}" width="{BAND_SIZE[0]}"'
        f' height="{BAND_SIZE[1]}" alt="{BAND_ALT.format(city=city)}">'
        f"<figcaption>{band_key(facts)}</figcaption></figure>"
        if picture
        else ""
    )
    # In the briefing the map is a part the build may cut to keep it to two pages.
    return f'<div class="band">{code}<div class="bt">{text}</div>{fill("bandmap", shown) if cut else shown}</div>'


def _alone(entry: Mapping[str, Any]) -> list[Mapping[str, Any]]:
    """What a place's counts are drawn for: itself, or each intersection of a group in
    order along its street, where the facts hold their own counts."""
    if entry["kind"] == "corridor" and all("figures" in c for c in entry["corners"]):
        return list(along(entry["corners"])[0])
    return [entry]


def report_scale(facts: Facts) -> crash_scale.Scale:
    """The one scale of a city's report, briefing, residents' version and slides: set by
    the most crashes at any single intersection listed (``crash_scale``)."""
    return crash_scale.scale(
        facts.value(x["figures"]["bike_crashes"])
        for entry in facts.held.get("entries", [])
        for x in _alone(entry)
    )


def _drawn(facts: Facts, figures: Mapping[str, Any]) -> str:
    """One intersection's crashes as a picture, on the report's scale."""
    typical = figures.get("typical_crashes")
    return crash_scale.picture(
        int(facts.value(figures["bike_crashes"])),
        int(facts.value(figures["severe_crashes"])),
        None if typical is None else facts.value(typical),
        report_scale(facts),
    )


def _count(facts: Facts, figures: Mapping[str, Any]) -> str:
    """The count in words: "5 bike crashes, 2 serious or fatal"."""
    n, severe = (int(facts.value(figures[k])) for k in ("bike_crashes", "severe_crashes"))
    said = crash_scale.severe_said(severe, n)
    return f"<b>{facts.text(figures['bike_crashes'])}</b> bike crash{'' if n == 1 else 'es'}" + (
        f', <b class="sev">{said}</b>' if said else ""
    )


def _said(facts: Facts, entry: Mapping[str, Any]) -> str:
    """A place's count in words, with its caution where it rests on too few crashes, each
    figure said once: "Only 2 bike crashes: too few to be sure · One was serious"."""
    f = entry["figures"]
    if not few_tag(entry):
        return _count(facts, f)
    n, severe = (int(facts.value(f[k])) for k in ("bike_crashes", "severe_crashes"))
    said = str(entry["corners"][0].get("severe_said") or "").removesuffix(".")
    said = said or crash_scale.severe_said(severe, n)
    return (
        f"Only <b>{facts.text(f['bike_crashes'])}</b> bike crash{'' if n == 1 else 'es'}:"
        ' <span class="few">too few to be sure</span>'
        + (f' · <b class="sev">{e(said)}</b>' if said else "")
    )


def _bars(facts: Facts, entry: Mapping[str, Any]) -> str:
    """A place's crashes, said once: the count and its serious or fatal ones in words, a
    picture of them on the report's one scale (``crash_scale``) and what a similar
    intersection would have. A group gives its total in words, then a row for each of its
    intersections."""
    f = entry["figures"]
    typical = f.get("typical_crashes")
    each = _alone(entry)
    group = each != [entry]
    more = []
    if facts.value(f["injury_crashes"]) != facts.value(f["bike_crashes"]):
        more.append(f"{facts.text(f['injury_crashes'])} with injuries")
    if facts.value(f["child_crashes"]):
        more.append(f"{facts.text(f['child_crashes'])} with a child cyclist")
    if typical is not None:
        who = "Similar intersections" if entry["kind"] == "corridor" else "A similar intersection"
        more.append(f"{who} would have {_estimate(facts, typical)}")
    said = (
        f'<p class="count">{_said(facts, entry)}'
        + "".join(f'<span class="also"> · {x}</span>' for x in more)
        + "</p>"
    )
    if not group:
        return f'<div class="crashes">{said}{_drawn(facts, f)}</div>'
    rows = "".join(
        f"<li><span>{e(cross(c['name'], entry['name']))}</span>{_drawn(facts, c['figures'])}"
        f"<b>{facts.text(c['figures']['bike_crashes'])}</b></li>"
        for c in each
    )
    return f'<div class="crashes">{said}<ul class="each">{rows}</ul></div>'


def _chance(entry: Mapping[str, Any]) -> str:
    """How sure it is that a place's record is more than chance, in the site's words
    (``ranking.UNLIKELY_CHANCE``): "Hard to explain by chance." For a corridor,
    said of each intersection, or of how many are each; nothing for facts from before
    the corners carried it. The briefing has one line for all (``CHANCE_CUT``)."""
    corners = [c for c in entry.get("corners") or [] if not c.get("few")]
    if not corners or not all("very_likely" in c for c in corners):
        return ""
    likely = [c for c in corners if c["very_likely"]]
    if not likely:
        return ""  # nothing is claimed about chance (``ranking.UNLIKELY_CHANCE``)
    if entry["kind"] != "corridor":
        return "Hard to explain by chance."
    if len(corners) < len(entry["corners"]):
        # The others are too few to be sure (``few_line``): said of these by name.
        named = _and([cross(c["name"], entry["name"]) for c in likely])
        return f"At {named}, hard to explain by chance."
    if len(likely) == len(corners):
        return "At each of these intersections, hard to explain by chance."
    many = "one" if len(likely) == 1 else str(len(likely))
    return f"At {many} of these intersections, hard to explain by chance."


def few_line(entry: Mapping[str, Any]) -> str:
    """What is said of a place resting on too few crashes, in place of
    anything about chance, as the site says it: "Only 2 crashes: too few to be sure. One was
    serious." For a group of intersections, each such one by its cross street. Never cut
    from the briefing, unlike the chance line (``_chance``). "" for none."""
    few = [c for c in entry.get("corners") or [] if c.get("few")]
    if not few:
        return ""
    if entry["kind"] != "corridor":
        return " ".join(str(x) for x in (few[0]["few"], few[0].get("severe_said")) if x)
    return " ".join(
        f"At {cross(c['name'], entry['name'])}: "
        + " ".join(str(x) for x in (c["few"][:1].lower() + c["few"][1:], c.get("severe_said")) if x)
        for c in few
    )


def few_tag(entry: Mapping[str, Any]) -> str:
    """A single corner's "too few to be sure" as a short tag beside its counts, with its
    serious or fatal crash as the deck's list says them: "Only 2 crashes: too few to be
    sure · One was serious", so a card read alone still says it without a sentence
    repeated at every card. A group of intersections says it of each one by name instead
    (``card_few``). "" for none."""
    corners = entry.get("corners") or []
    few = [c for c in corners if c.get("few")]
    if entry["kind"] == "corridor" or len(corners) != 1 or not few:
        return ""
    said = [str(few[0]["few"]).removesuffix(".")]
    if few[0].get("severe_said"):
        said.append(str(few[0]["severe_said"]).removesuffix("."))
    return " · ".join(said)


def card_few(entry: Mapping[str, Any]) -> str:
    """What a card says in words of the corners too few to be sure: a group's, each by
    its cross street (``few_line``); a single corner's is its tag (``few_tag``)."""
    return few_line(entry) if not few_tag(entry) else ""


def is_few(entry: Mapping[str, Any]) -> bool:
    """Whether every corner of a listed place rests on too few crashes to be sure."""
    corners = entry.get("corners") or []
    return bool(corners) and all(c.get("few") for c in corners)


def _run(places: Sequence[str]) -> str:
    """A list's places as a lead-in names them: "Place 3", "Places 3 to 10" for a run,
    else "Places 3, 5 and 9"."""
    if len(places) == 1:
        return f"Place {places[0]}"
    nums = [int(p) for p in places] if all(p.isdigit() for p in places) else []
    if len(nums) > 2 and nums == list(range(nums[0], nums[0] + len(nums))):
        return f"Places {nums[0]} to {nums[-1]}"
    return f"Places {_and(list(places))}"


def few_lead(facts: Facts, entries: Sequence[Mapping[str, Any]]) -> str:
    """The short lead-in before the first listed place that rests on too few crashes to
    be sure, inside the list (``LEAD_CLASS``): "Places 3 to 10 had only 2 bike crashes
    each: too few to be sure." and how they are ordered among themselves, as on the site (``corner_states.ORDER["few"]``). "" for none."""
    few = [x for x in entries if is_few(x)]
    if not few:
        return ""
    counts = {
        int(facts.value(x["figures"]["bike_crashes"]))
        for x in few
        if x["kind"] != "corridor" and x["figures"].get("bike_crashes") in facts.numbers
    }
    corridor = any(x["kind"] == "corridor" for x in few)
    n = next(iter(counts)) if len(counts) == 1 and not corridor else None
    many = (
        f"only {n} bike crash{'' if n == 1 else 'es'}"
        if n is not None
        else f"only {facts_module.FEW} bike crashes or fewer"
    )
    each = " at each intersection" if corridor else " each" if len(few) > 1 else ""
    line = f"{_run([str(x['place']) for x in few])} had {many}{each}: too few to be sure."
    if len(few) > 1:
        # The order of ``corner_states.ORDER["few"]``: route, serious, school, extra.
        line += (
            " Those on estimated busy school routes come first, then the others. Within each"
            " of those two groups, places with a serious or fatal crash come first. After"
            " that, places are ordered by the students on their estimated school routes,"
            " most first, then by their extra bike crashes, most first."
        )
    return f'<li class="{LEAD_CLASS}">{line}</li>'


def with_lead(facts: Facts, entries: Sequence[Mapping[str, Any]], cards: Sequence[str]) -> str:
    """The list's cards, in order, with ``few_lead`` before the first place on too few
    crashes."""
    lead = few_lead(facts, entries)
    first = next((i for i, x in enumerate(entries) if is_few(x)), None)
    return "".join((lead if i == first else "") + card for i, card in enumerate(cards))


LEAD_CLASS = "lead"


def _brief_facts(facts: Facts, entry: Mapping[str, Any]) -> str:
    """A place's short lines on its slide, where the picture already makes the
    comparison: what its crashes share, its estimated school routes and what the city's plan says."""
    out = []
    shared = entry.get("shared_conflict")
    if shared:
        kind = e(conflict_clause(str(shared["conflict"])))
        out.append(
            ("What stands out", f"In {facts.text(shared['crashes'])} of the bike crashes, {kind}.")
        )
    routes = entry.get("routes") or {}
    modes = [
        (facts.value(routes[k]), k, word)
        for k, word in (("school_walk_trips", "walking"), ("school_bike_trips", "cycling"))
        if routes.get(k)
    ]
    if modes:
        _, key, word = max(modes, key=lambda m: (m[0], m[2] == "walking"))
        out.append(
            (
                "School routes",
                f"Up to about {facts.text(routes[key])} students a school day on estimated {word}"
                " routes to school (modeled).",
            )
        )
    elif routes.get("schools"):
        out.append(
            (
                "School routes",
                f"On estimated routes to {e(_and([_school(x) for x in routes['schools']]))}.",
            )
        )
    lines = facts.held.get("plan_lines")
    if lines:
        plan = _the(lines["plan"]["plan"], True)
        if lines["entries"].get(entry["id"]):
            said = f"Named in {_the(lines['plan']['plan'])}."
        elif (lines.get("street") or {}).get(entry["id"]):
            # As the full report says it: the street, with no limits (``_in_plan``).
            said = f"{plan} {_street_named(lines, [entry['id']])}."
        elif entry["id"] in (lines.get("mentioned") or ()):
            said = f"{plan} mentions this place, but not among the projects it proposes."
        else:
            said = f"Not named in {_the(lines['plan']['plan'])}."
        out.append(("City plan", said))
    return (
        '<ul class="facts">' + "".join(f"<li><b>{k}:</b> {v}</li>" for k, v in out) + "</ul>"
        if out
        else ""
    )


def _figures(
    facts: Facts,
    entry: Mapping[str, Any],
    written: str = "",
    slots: Sequence[str] | None = None,
) -> str:
    """The counts, said and drawn once (``_bars``), then what the crashes share and whether
    they are too few to be sure. A written passage is not repeated: what the crashes share is left out where the passage
    says it, read from its slots (``slots``) or, in an older one, from its words."""
    many = len(entry["corners"]) if entry["kind"] == "corridor" else 1
    where = f"at these {many} intersections" if many > 1 else "here"
    line = ""
    shared = entry.get("shared_conflict")
    # The kind of crash as a clause of its own, whatever its words (``conflict_clause``).
    kind = e(conflict_clause(str(shared["conflict"]))) if shared else ""
    if shared:
        # "Of the bike crashes here": the sentence before it is about a similar intersection.
        line = f"In {facts.text(shared['crashes'])} of the bike crashes {where}, {kind}."
    # For a group's corners on too few crashes, that they are too few to be sure (a single
    # corner's is a tag). Plain text, a corner's cross street in it: escaped here.
    sure = e(card_few(entry))
    line = f"{line} {sure}".strip()
    if written:
        parts = []
        if shared and not (
            shared["crashes"] in slots
            if slots is not None
            else _says(
                written, facts.text(shared["crashes"]), re.escape(e(str(shared["conflict"])))
            )
        ):
            parts.append(f"In {facts.text(shared['crashes'])} of the bike crashes, {kind}.")
        line = " ".join([*parts, sure]).strip()
    return _bars(facts, entry) + _line("Pattern", line)


def _school(name: str) -> str:
    """A school as the route line names it: "Almond Elementary" for "Almond Elementary
    School"."""
    short = name.removesuffix(" School")
    return short if short.strip() else name


# The badge of a place with many students on its modeled routes to school: "estimated"
# comes first, since the trips are modeled and no child was counted there (#304).
BUSY_SCHOOL_ROUTE = "Estimated busy school route"


def _school_badge(facts: Facts, routes: Mapping[str, Any]) -> str:
    """The words "Estimated busy school route.", in bold, linking to the route map that
    shows the most of the corner's school trips where there is one."""
    shown = routes.get("school_map")
    url = routes_link(facts, shown, "") if shown else ""
    # The words themselves link to the map, with no extra phrase (Geoff, 2026-12-11).
    badge = BUSY_SCHOOL_ROUTE + "."
    return f"<strong>{f'<a href="{url}">{badge}</a>' if url else badge}</strong>"


def _by_children(facts: Facts, routes: Mapping[str, Any]) -> str:
    """The badge for a corner on an estimated busy school route, with its school-trip
    count and a link to the route map that shows the most of those trips there (Geoff,
    2026-12-11). The trips are modeled, so the badge says "estimated" before the count
    and never that children were seen there (#304)."""
    # A corridor's count is one corner's, named (RRF-03).
    at = e(routes["school_corner"]) if routes.get("school_corner") else "this intersection"
    mode = routes.get("school_mode")
    if not mode:
        # Facts from before the count was one mode's: both modes added, so trips, not
        # students (the same student can be in both), in the words they were given with.
        return (
            f"{_school_badge(facts, routes)} An estimated {facts.text(routes['school_trips'])}"
            f" walking and cycling trips to school pass through {at} each school day."
        )
    return (
        f"{_school_badge(facts, routes)} The {e(mode)} routes to school of an estimated"
        f" {facts.text(routes['school_trips'])} students pass through {at} each school day."
    )


def _shown_trips(facts: Facts, key: str | None) -> bool:
    """Whether a modeled trip count is one a report gives: ``SHOWN_TRIPS`` a day or more.
    Fewer is a family or two's routes, within the model's noise (Geoff, 2026-12-14)."""
    return bool(key) and facts.value(key) >= facts_module.SHOWN_TRIPS


def _trips(facts: Facts, place: Mapping[str, Any], corner: bool = True) -> str:
    """A place's modeled trips, as the most people on routes to one destination in one
    mode (``facts.busiest_trips``): "At least 120 people's estimated cycling routes to
    Powell Station pass through this intersection each day". Modes and destinations are
    not added up: a
    study models the same people walking and cycling, and once for each destination
    near them (Geoff, 2026-12-14). ``corner`` names a corridor's counted corner. Empty
    where the count is too small to show."""
    if not _shown_trips(facts, place.get("trips")):
        return ""
    # What the routes pass through is always named: the counted corner of a group, or
    # this intersection.
    named = corner and place.get("trips_corner")
    where = e(place["trips_corner"]) if named else "this intersection"
    mode = place.get("trips_mode")
    if not mode:
        # Facts from before the count named its mode and destination.
        kinds = place.get("destination_kinds")
        to = _and([KINDS.get(k, k) for k in kinds]) if kinds else "schools and other destinations"
        return (
            f"An estimated {facts.text(place['trips'])} walking and cycling trips in all pass"
            f" through {where} each day on estimated routes to {e(to)}."
        )
    given = place.get("trips_to") or []
    names: list[str] = [given] if isinstance(given, str) else list(given)
    # A group's members are named where few; else counted (each home goes to the
    # nearest of them, so they are added up).
    kinds = place.get("destination_kinds") or []
    plural = KINDS.get(kinds[0], "destinations") if len(kinds) == 1 else "destinations"
    to = e(_and(names)) if 0 < len(names) <= 3 else f"{len(names)} {plural}"
    return (
        f"At least {facts.text(place['trips'])} people's estimated {e(mode)} routes to {to}"
        f" pass through {where} each day."
    )


def _line(label: str, *said: str) -> str:
    """One labeled line of a place's entry, as the briefing gives them (Geoff,
    2026-12-22); nothing where there is nothing to say."""
    words = [x for x in said if x]
    if not words:
        return ""
    return (
        f'<div class="line"><b>{label}</b><div>'
        + "".join(x if x.startswith(("<p", "<ul", "<div")) else f"<p>{x}</p>" for x in words)
        + "</div></div>"
    )


def _routes(facts: Facts, entry: Mapping[str, Any]) -> tuple[str, str]:
    """The place's estimated routes in labeled lines: a busy school route, kept in view;
    then the schools, the other routes and what the route studies found there."""
    routes = entry.get("routes") or {}
    busy: list[str] = []
    school_lines, out = [], []
    heavy = bool(routes.get("heavy_children"))
    if heavy:
        busy.append(_by_children(facts, routes))
    modes = [
        (facts.value(routes[k]), k, word)
        for k, word in (("school_walk_trips", "walking"), ("school_bike_trips", "cycling"))
        if routes.get(k)
    ]
    school = heavy or bool(modes)
    # Where only schools were studied and both counts are one corner's, the school count
    # says it: the trips are the same students by another count (Geoff, 2026-12-13).
    same = entry.get("destination_kinds") == ["school"] and entry.get("trips_corner") == routes.get(
        "school_corner"
    )
    trips = _trips(facts, entry)
    if trips and not (school and same):
        out.append(trips)
    if routes.get("schools"):
        line = f"On estimated routes to {e(_and([_school(x) for x in routes['schools']]))}."
        if modes and not heavy:
            # The mode with more: the two model the same students (a tie goes to walking).
            _, key, word = max(modes, key=lambda m: (m[0], m[2] == "walking"))
            where = (
                e(routes["school_corner"]) if routes.get("school_corner") else "this intersection"
            )
            line += (
                f" Up to about {facts.text(routes[key])} students' {word} routes to school pass"
                f" through {where} each school day."
            )
        school_lines.append(line)
    seen: set[tuple[object, ...]] = set()
    kept: list[Mapping[str, Any]] = []
    for place in routes.get("priority_places", []):
        # A study can mark one spot more than once (one tag a route), and one place is
        # matched again at each corridor corner it reaches: said once here for each
        # mode, since a walking C1 and a cycling C1 are two findings, but two cycling
        # models (a child's and an adult's) saying the same of one spot are one. Places
        # are told apart by where they are, and without a location by their tag.
        at = (place.get("lat"), place.get("lon"))
        said = (
            place.get("study"),
            place.get("mode") or place.get("run"),
            place.get("kind"),
            at if None not in at else f"tag {place.get('tag')}",
            _plain(str(place.get("why") or "")),
        )
        if said in seen:
            continue
        seen.add(said)
        kept.append(place)
    for place, studies in _across_studies(facts, kept):
        out.append(_found(_place(facts, place), place, studies))
    for barrier in _one_each(facts, routes.get("barriers", [])):
        out.append(_found(_barrier(facts, barrier), barrier))

    def told(label: str, lines: Sequence[str]) -> str:
        return _line(label, *(f'<p class="routes">{x}</p>' for x in lines))

    other = "Other routes" if busy or school_lines else "Routes"
    return told("School routes", busy), told(
        "Schools" if busy else "School routes", school_lines
    ) + told(other, out)


def _found(text: str, item: Mapping[str, Any], studies: Sequence[str] = ()) -> str:
    """A route study's finding under a corner, starting with what was found and naming
    the study after it: "A difficult crossing at ... (Los Altos schools route study)".
    ``studies``: every study that found it (``_across_studies``), named together: "(Los
    Altos schools and Downtown Los Altos route studies)"."""
    lead = f"{_study(item)} "
    if not item.get("study") or not text.startswith(lead):
        return text
    if text.startswith(lead + "estimates that "):
        # An estimate keeps who made it as its subject: "The Town schools route study
        # estimates that a bike lane ...".
        return f"The {e(str(item['study']))} route study {text[len(lead) :]}"
    named = list(dict.fromkeys(studies)) or [str(item["study"])]
    by = f"{e(named[0])} route study" if len(named) == 1 else f"{e(_and(named))} route studies"
    return f"{_finding_first(text[len(lead) :])} ({by})"


def _across_studies(
    facts: Facts, places: Sequence[Mapping[str, Any]]
) -> list[tuple[Mapping[str, Any], list[str]]]:
    """The route studies' places at one corner, a finding two studies make alike (the same
    kind, mode, spot and reasons: a difficult street both a schools and a downtown study
    flag) given once, with the larger count of people, and every study that found it.
    Each study models other trips, so the counts are never added: the larger is the
    least that use it, as each trip figure is (Geoff, 2026-12-14). Only other studies'
    findings are joined: two spots one study words alike are two places."""

    def spot(where: object) -> str:
        return re.sub(r"\s+", " ", str(where or "")).strip().lower()

    groups: list[tuple[tuple[object, ...], list[Mapping[str, Any]]]] = []
    for place in places:
        # A street a study found in several stretches (``facts._stretches``) is matched
        # by all of them, not by its first: two studies' findings are joined only where
        # they cover the same stretches, so no study is credited with one it did not find.
        spots = [spot(x.get("where")) for x in place.get("stretches") or [place]]
        key = (
            place.get("kind"),
            place.get("mode") or place.get("run"),
            tuple(sorted(spots)) if all(spots) else (),
            _plain(str(place.get("why") or "")),
        )
        # A place with no words for where it is, or from no named study, is matched with
        # none.
        twin = next(
            (
                found
                for k, found in groups
                if key[2]
                and place.get("study")
                and k == key
                and all(x.get("study") and x["study"] != place["study"] for x in found)
            ),
            None,
        )
        if twin is None:
            groups.append((key, [place]))
        else:
            twin.append(place)

    def people(place: Mapping[str, Any]) -> float:
        n = place.get("people")
        return facts.value(n) if n else 0.0

    out = []
    for _, found in groups:
        best = max(found, key=people)
        out.append((best, [str(x["study"]) for x in found if x.get("study")]))
    return out


def _study(item: Mapping[str, Any]) -> str:
    return f"The route study {e(str(item['study']))}" if item.get("study") else "The route study"


def _already(facts: Facts, item: Mapping[str, Any]) -> str:
    """Where a route study points to a crossing that OpenStreetMap already shows."""
    if not item.get("already") or not facts.held.get("osm_facilities"):
        return ""
    return (
        f" OpenStreetMap ({_as_of(facts)}) already maps {_and(_crossing(item['existing']))}"
        " there. Check on site what the finding still asks for."
    )


def _crossing(found: Mapping[str, Any]) -> list[str]:
    """What OpenStreetMap shows for crossing at a spot: its signal, stop and crosswalks."""
    return _mapped(
        {
            **found,
            "bike_lanes": [],
            "unnamed_bike_lanes": False,
            "shared_lanes": [],
            "bike_paths": [],
        }
    )


def _place(facts: Facts, place: Mapping[str, Any]) -> str:
    """A route study's priority place, in its words: a crossing or a street it flags."""
    kind = place.get("kind")
    what = {"crossing": "flags a crossing", "street": "flags a street"}.get(
        str(kind), "marks a priority place"
    )
    # A study tags each mode's places apart (a walking S1 and a cycling S1): the mode says which.
    mode = MODE_WORDS.get(str(place.get("mode")))
    if mode:
        what += f" for {mode}"
    # The study's own tag (C1, S1) means nothing off its map: it only finds the place there.
    words = str(place.get("where") or "").strip()
    where = _bracket([words] if words else [])
    if place.get("tag"):
        url = routes_link(facts, place, str(place["tag"]))
        if url:
            where = f" {_linked(url, where.strip() or 'on the route map')}"
    why = _plain(str(place.get("why") or ""))
    if kind == "crossing":
        # "at" the place, its words linked to the study's map where it has one.
        link = routes_link(facts, place, str(place["tag"])) if place.get("tag") else None
        # A study's "Crossing of Bush Street" reads "a difficult crossing of Bush Street",
        # not "a difficult crossing at Crossing of Bush Street" (CR-10).
        named = re.match(r"crossing of\s+", words, flags=re.I)
        said, word = (
            (words[named.end() :], "of") if named and words[named.end() :] else (words, "at")
        )
        at = e(said) if said else ""
        if link:
            at = _linked(link, at or "on the route map")
        return _hard_crossing(facts, place, f" {word} {at}" if said else f" {at}".rstrip(), why)
    if kind == "street":
        return _hard_street(facts, place, words, why)
    return (
        f"{_study(place)} {what}{where}"
        + (f": {e(why)}" if why else "")
        + f".{_already(facts, place)}"
    )


# A crossing reason as it reads after "people walking across Main Street face".
FACE = {"35 mph or faster": "traffic at 35 mph or faster"}


def _hard_crossing(facts: Facts, place: Mapping[str, Any], where: str, why: str) -> str:
    """A route study's priority crossing in plain words: who crosses what, and what they
    face (the findings section says what a difficult crossing is). Where OpenStreetMap maps a
    crosswalk or signal the study's own check missed (walkbike-routes #178, which checks
    only the junction's centre point), its claim of none is dropped; the
    facts keep such a crossing only while its other reasons make it priority."""
    prefix = re.match(r"crossing ([^:;]*):\s*", why)
    road = prefix.group(1).strip() if prefix else ""
    reasons = [r.strip() for r in why[prefix.end() if prefix else 0 :].split(";") if r.strip()]
    none = any(facts_module.no_crosswalk(r) for r in reasons)
    reasons = [FACE.get(r, r) for r in reasons if not facts_module.no_crosswalk(r)]
    mapped = (none or bool(reasons)) and _already(facts, place)
    who = {
        "walk": "People walking",
        "bike": "People cycling",
        "both": "People walking and cycling",
    }.get(str(place.get("mode")), "People")
    line = f"{_study(place)} finds a difficult crossing{where}"
    if reasons:
        line += f". {who} {f'across {e(road)}' if road else 'here'} face {e(_and(reasons))}"
    if mapped:
        existing = place["existing"]
        local = existing.get("beacon_crossings") == "local"
        # A local report's beacons are not OpenStreetMap's, so they get their own source.
        found = _and(_crossing({**existing, "beacon_crossings": ""} if local else existing))
        beacons = (
            f" that a local report ({e(str(existing['beacon_source']))}) says have"
            f" {_beacons(existing)} (not yet in OpenStreetMap)"
            if local
            else ""
        )
        line += (
            f", even with {found} there (OpenStreetMap, {_as_of(facts)}){beacons}"
            if reasons
            else f". OpenStreetMap ({_as_of(facts)}) maps {found} there{beacons}. Check on site"
        )
    elif none:
        line += ". The map shows no marked crosswalk there"
    return line + f".{_people(facts, place)}{'' if mapped else _already(facts, place)}"


def _people(facts: Facts, place: Mapping[str, Any]) -> str:
    """How many people's estimated routes use a priority place, where the facts say."""
    # A count under SHOWN_TRIPS is a family or two's routes: the finding is given, the
    # number is not (Geoff, 2026-12-14).
    modes = place.get("modes")
    if modes:
        said = [
            f"about {facts.text(modes[m])} people's estimated {word} routes"
            for m, word in (("walk", "walking"), ("bike", "cycling"))
            if modes.get(m) and facts.value(modes[m]) >= facts_module.SHOWN_TRIPS
        ]
        return f" It is on {_and(said)}." if said else ""
    if not place.get("people") or facts.value(place["people"]) < facts_module.SHOWN_TRIPS:
        return ""
    return f" It is on about {facts.text(place['people'])} people's estimated routes."


def _hard_street(facts: Facts, place: Mapping[str, Any], words: str, why: str) -> str:
    """A route study's priority street in plain words, parallel to a difficult crossing:
    where it is ("Main Street (First Avenue to Second Avenue)") and the study's reasons
    (the findings section says what a difficult street is)."""
    mode = MODE_WORDS.get(str(place.get("mode")))
    stretches = place.get("stretches") or []
    road, span = facts_module.street_name(words)
    named = f"{road} ({span})" if span and not span.startswith("near ") else words
    # Stretches with different spans are named by the street alone, each span listed
    # below; stretches the study labels alike keep the label ("Main Street near A").
    spans = [facts_module.street_name(str(s.get("where") or ""))[1] for s in stretches]
    if stretches and len(set(spans)) > 1:
        named = road
    named = _unnamed(named)
    # Merged stretches are linked one by one below, not by the street's name.
    url = (
        routes_link(facts, place, str(place["tag"])) if place.get("tag") and not stretches else None
    )
    at = e(named) if named else ""
    if url:
        at = _linked(url, at or "on the route map")
    reasons = [FACE.get(r.strip(), r.strip()) for r in why.split(";") if r.strip()]
    line = f"{_study(place)} finds a difficult street{f' for {mode}' if mode else ''}"
    if at:
        # An unnamed street is said after a comma: "a difficult street for cycling, the
        # street between A and B", not "a difficult street ... on the street between".
        unnamed = named.startswith(("the street between ", "an unnamed street"))
        line += (f", {at}" if unnamed else f" on {at}") if named else f" {at}"
    if stretches:
        # Each stretch by its own span where the study names one, else "map 2"; each
        # linked to where it is on the study's map.
        alike = len(set(spans)) < len(spans) or not all(spans)
        parts = []
        for i, (s, span) in enumerate(zip(stretches, spans, strict=True), start=1):
            text = f"map {i}" if alike else span
            link = routes_link(facts, s, str(s["tag"])) if s.get("tag") else None
            parts.append(_linked(link, e(text)) if link else e(text))
        # "A to B, and 2 more stretches nearby" has a comma of its own.
        between = "; " if not alike and any(", " in s for s in spans) else ", "
        line += f" ({facts.text(place['stretch_count'])} stretches: {between.join(parts)})"
    if reasons:
        # The study's own words for why, which are not sentences: given as its reasons.
        line += f". The study's reasons: {e(_and(reasons))}"
    people = _people(facts, place)
    if stretches:
        people = people.replace(" on about ", " on up to about ")
    return line + f".{people}"


# A street OpenStreetMap gives no name, as a route study labels it by its road class:
# "unnamed secondary link (North El Monte Avenue to Jay Street)".
UNNAMED = re.compile(r"unnamed [a-z_ ]+?(?: \((?P<a>.+?) to (?P<b>.+)\)| near (?P<near>.+))?")


def _unnamed(named: str) -> str:
    """An unnamed street named by the streets at its ends, without OpenStreetMap's road
    class: "the street between North El Monte Avenue and Jay Street"."""
    found = UNNAMED.fullmatch(named.strip())
    if not found:
        return named
    if found["a"]:
        return f"the street between {found['a']} and {found['b']}"
    if found["near"]:
        return f"an unnamed street near {found['near']}"
    return "an unnamed street"


# A study's street of many sections: "International Boulevard (69 sections)".
SECTIONS = re.compile(r"\s*\(\d+ sections?\)$")


def _one_each(facts: Facts, barriers: Sequence[Mapping[str, Any]]) -> list[Mapping[str, Any]]:
    """A place's barrier changes with one suggestion said once: a study can score the
    same change on one street twice, as two runs of its sections ("a protected bike lane
    on International Boulevard", 69 sections and 110). The one that helps the most
    people is kept, in the place of the first (Geoff, 2026-12-19)."""
    best: dict[tuple[object, ...], Mapping[str, Any]] = {}
    order: list[tuple[object, ...]] = []
    for b in barriers:
        # Only a change along a street is grouped by its street: two crossings of one
        # street are two places, each its own finding (RT-01).
        key = (
            (
                b.get("study"),
                b.get("mode"),
                str(b.get("treatment")),
                SECTIONS.sub("", str(b.get("label"))),
            )
            if b.get("along")
            else (b.get("study"), b.get("run"), b.get("key"), b.get("rank"), id(b))
        )
        if key not in best:
            order.append(key)
            best[key] = b
        elif facts.value(b["helped"]) > facts.value(best[key]["helped"]):
            best[key] = b
    return [best[k] for k in order]


def _barrier(facts: Facts, barrier: Mapping[str, Any]) -> str:
    """A barrier change from a route study's screen: what it would do for routes."""
    url = routes_link(facts, barrier, f"b:{barrier['key']}:{barrier['rank']}")
    mode = MODE_WORDS.get(str(barrier.get("mode")), "")
    label = _unnamed(str(barrier["label"]))
    # A study's "Crossing of Arastradero Road" is the crossing, never a place to be "on"
    # (CR-10).
    crossed = re.match(r"crossing of\s+(\S.*)", label, flags=re.I)
    where = (
        f"at the crossing of {_linked(url, e(crossed.group(1)))}"
        if crossed
        else f"{'on' if barrier.get('along') else 'at'} {_linked(url, e(label))}"
    )
    return (
        f"{_study(barrier)} estimates that a {e(str(barrier['treatment']))}"
        f" {where} would make {f'{mode} routes' if mode else 'routes'}"
        f" easier for about {facts.text(barrier['helped'])} people."
        f"{_already(facts, barrier)}"
    )


def _bracket(parts: list[str]) -> str:
    return f" ({e(', '.join(parts))})" if parts else ""


def _plain(why: str) -> str:
    """A routes study's reasons without its scoring points, such as " (+2)"."""
    return re.sub(r" \(\+\d+\)", "", why)


def _and(items: list[str]) -> str:
    return items[0] if len(items) == 1 else ", ".join(items[:-1]) + " and " + items[-1]


def _beacons(found: Mapping[str, Any]) -> str:
    """A crosswalk's flashing beacons: push-button only where that is known."""
    return "push-button flashing beacons" if found.get("beacon_button") else "flashing beacons"


def _beacon_source(found: Mapping[str, Any], gap: str) -> str:
    """Where beacons from a local report are said to come from, in brackets; nothing for
    OpenStreetMap's own."""
    if found.get("beacon_crossings") != "local":
        return ""
    return f" (local report: {e(str(found['beacon_source']))}{gap}not yet in OpenStreetMap)"


def _mapped(found: Mapping[str, Any]) -> list[str]:
    """What OpenStreetMap shows at a corner, as short phrases."""
    out = []
    if found["signal"]:
        out.append("a traffic signal")
    elif found["all_way_stop"]:
        out.append("an all-way stop")
    if found["marked_crossings"] and found.get("beacon_crossings"):
        out.append(f"marked crosswalks with {_beacons(found)}" + _beacon_source(found, "; "))
    elif found["marked_crossings"]:
        out.append("marked crosswalks")
    elif found["signal_crossings"]:
        out.append("crossings at the signal")
    roads = [e(r) for r in found["bike_lanes"]]
    if found.get("unnamed_bike_lanes"):
        roads.append("an unnamed road")
    if roads:
        out.append(f"bike lanes on {_and(roads)}")
    if found["shared_lanes"]:
        out.append(f"shared-lane markings on {e(_and(found['shared_lanes']))}")
    named = [p for p in found["bike_paths"] if p != "unnamed"]
    if named:
        out.append(f"a bike path ({e(_and(named))})")
    elif found["bike_paths"]:
        out.append("a bike path")
    return out


def _as_of(facts: Facts) -> str:
    osm = facts.held.get("osm_facilities") or {}
    day = datetime.strptime(osm["as_of"], "%Y-%m-%d")
    return f"{day.day} {day:%B %Y}"


def _existing(facts: Facts, entry: Mapping[str, Any]) -> str:
    if not facts.held.get("osm_facilities"):
        return ""
    corners = [c for c in entry["corners"] if c.get("existing")]
    if not corners:
        return ""
    within = _feet(float(facts.held["osm_facilities"]["within_m"]))
    said = [(c["name"], _mapped(c["existing"])) for c in corners]
    # One sentence of absence only for a single corner: a corridor names each corner
    # it says anything about, so a corner the map was not cut for is never covered by it.
    if entry["kind"] != "corridor" and not said[0][1]:
        return (
            f'<p class="osm">OpenStreetMap ({_as_of(facts)}) maps no signal, all-way stop,'
            f" marked crosswalk or bike lane within {within}. The map can miss them, so"
            " check on site.</p>"
        )
    lines = []
    for name, phrases in said:
        text = (
            _and(phrases)
            if phrases
            else f"no signal, all-way stop, marked crosswalk or bike lane mapped within {within}"
        )
        if entry["kind"] == "corridor":
            lines.append(f"{e(name)}: {text}")
        else:
            lines.append(text[:1].upper() + text[1:])
    return (
        f'<p class="osm">Already there, as mapped in OpenStreetMap ({_as_of(facts)}):'
        f" {'; '.join(lines)}.</p>"
    )


def _notes(entry: Mapping[str, Any]) -> str:
    """Hand-kept context for a corner from public sources, each with its source; a
    corridor's names the corner it is about."""
    corridor = entry.get("kind") == "corridor"
    return "".join(
        f'<p class="context">{e(n["corner"]) + ": " if corridor else ""}{e(n["text"])}'
        f' <a href="{e(n["source"])}">Source</a></p>'
        for n in entry.get("street_notes", [])
    )


def _written(sentences: Sequence[Mapping[str, Any]], plans: Mapping[str, Any]) -> str:
    """Checked written sentences (``actions/narrative.py``), each followed by the plan
    reference it cites: the plan's name, linked, and its page."""
    out = []
    for s in sentences:
        refs = [
            f'(<a href="{e(plans[k]["url"])}">{e(plans[k]["name"])}</a>, PDF page {plans[k]["page"]})'
            for k in s["facts"]
            if k in plans
        ]
        out.append(" ".join([e(s["text"]), *refs]))
    return " ".join(out)


def _after_heading(section: str, sentences: Sequence[Mapping[str, Any]], plans: Mapping) -> str:
    """A section with written sentences as its first paragraph, under its heading."""
    if not section or not sentences:
        return section
    return section.replace("</h2>", f'</h2><p class="written">{_written(sentences, plans)}</p>', 1)


def _city_line(facts: Facts, corner: Mapping[str, Any]) -> str:
    """A short tag for a corner on the city line (Geoff, 2026-12-11: an indication, not
    sentences): "On the boundary with" the cities across it, or "On the city boundary"
    with none named, and "just outside <city>" when the corner itself is outside the
    city (CL-01: never said to be in the neighbour). "" for a corner not on the line."""
    if not corner.get("on_city_line"):
        return ""
    names = [str(x) for x in corner.get("shared_with") or []]
    where = _boundary(_and(names) if names else "")
    parts = [where[:1].upper() + where[1:]]
    if not corner.get("in_city", True):
        parts.append(f"just outside {facts.held['city']['name']}")
    return e(" · ".join(parts))


def _boundary(across: str) -> str:
    """ "on the boundary with Oakland", or "on the city boundary" with no neighbour named."""
    return f"on the boundary with {across}" if across else "on the city boundary"


def _across(facts: Facts, hit: Mapping[str, Any]) -> str | None:
    """For a route finding's listed corner (entry id and corner name): the cities across
    the city line, "" when on the line with none named, None when not on the line."""
    for place in facts.held["entries"]:
        if place["id"] != hit["id"]:
            continue
        for corner in place.get("corners") or [place]:
            if corner.get("name", place.get("name")) == hit["corner"] and corner.get(
                "on_city_line"
            ):
                names = [str(x) for x in corner.get("shared_with") or []]
                return _and(names) if names else ""
    return None


def _road_tag(place: Mapping[str, Any]) -> str:
    """Who else runs a road at a corner ("On a state highway", "On a county expressway"),
    as a tag, as the site's lists say it (``build.road_owner``); "" for a city street."""
    owner = place.get("road_owner")
    return _label("roads", f' <span class="tag">{e(str(owner))}</span>') if owner else ""


def _city_lines(facts: Facts, entry: Mapping[str, Any]) -> str:
    """The city-line words for a place: its corner's, or each of a corridor's corners on the
    line, by name; then who else runs a road there, as the site's lists tag it (a
    corridor's by corner too)."""
    corners = entry.get("corners") or [entry]
    said = [(c, _city_line(facts, c)) for c in corners]
    said = [(c, x) for c, x in said if x]
    owned = [(c, str(c["road_owner"])) for c in corners if c.get("road_owner")]
    if len(corners) == 1:
        return "".join(f' <span class="tag">{x}</span>' for _, x in said) + "".join(
            _label("roads", f' <span class="tag">{e(x)}</span>') for _, x in owned
        )
    return "".join(f' <span class="tag">{x} ({e(c["name"])})</span>' for c, x in said) + "".join(
        _label("roads", f' <span class="tag">{e(x)} ({e(c["name"])})</span>') for c, x in owned
    )


def _figure(facts: Facts, entry: Mapping[str, Any], pictures: Mapping[str, str]) -> str:
    """A listed place's picture of the crash map, linked to the map there; nothing
    without one."""
    first = entry["corners"][0]
    picture = pictures.get(entry["id"])
    if not picture:
        return ""
    return (
        f'<a class="pic" href="{crash_link(facts, first["lat"], first["lon"], place=entry)}">'
        f'<img src="{e(picture)}" width="{PICTURE[0]}" height="{PICTURE[1]}"'
        # Not loaded lazily: a printed report has no scrolling to load the later ones.
        f' alt="Crash map at {e(first["name"])}"></a>'
    )


def _site_number(place: Mapping[str, Any]) -> int | None:
    """A one-corner place's number on the site's stand-out list and crash map; None for
    a group of intersections or a corner off the site's list (still watched after a
    change)."""
    if place.get("kind") == "corridor" and len(place.get("corners") or []) > 1:
        return None
    corners = place.get("corners") or [place]
    found = corners[0].get("site_number")
    return int(found) if found is not None else None


def _group_numbers(place: Mapping[str, Any]) -> list[int]:
    """A group's corners' numbers on the site's crash map, in their order along the
    street (``along``); [] for one corner or where none has one."""
    if place.get("kind") != "corridor" or len(place.get("corners") or []) < 2:
        return []
    corners, _ = along(place["corners"])
    return [int(c["site_number"]) for c in corners if c.get("site_number") is not None]


def site_differs(place: Mapping[str, Any]) -> bool:
    """Whether a place's number in the report is not the one the site's crash map
    gives it: a one-corner place numbered otherwise there, or a group, whose corners
    each have their own number there."""
    n = _site_number(place)
    return bool(_group_numbers(place)) or (n is not None and n != place.get("place"))


def site_note(place: Mapping[str, Any]) -> str:
    """ "Number 8 on the site's map." for a one-corner place numbered otherwise there,
    and for a group "On the site's map, its intersections are numbers 3, 6 and 14."
    (Geoff, 2026-12-20: no bracketed site numbers where the numbers agree); "" where
    the numbers agree or there is none."""
    if not site_differs(place):
        return ""
    group = _group_numbers(place)
    if group:
        return f"On the site's map, its intersections are numbers {_and([str(n) for n in group])}."
    return f"Number {_site_number(place)} on the site's map."


def site_tag(place: Mapping[str, Any]) -> str:
    """``site_note`` in a few words, for a row in a list of places: "Number 8 on the
    site's map", "Numbers 3, 6 and 14 on the site's map"; "" where the numbers agree."""
    if not site_differs(place):
        return ""
    group = _group_numbers(place)
    if group:
        return f"Numbers {_and([str(n) for n in group])} on the site's map"
    return f"Number {_site_number(place)} on the site's map"


def _site_line(place: Mapping[str, Any]) -> str:
    """``site_note`` for a one-corner place as a small line under its name; "" for a
    group, whose table gives each corner's number (``_corner_table``)."""
    if _group_numbers(place):
        return ""
    note = site_note(place)
    return f'<p class="site-no">{e(note)}</p>' if note else ""


# Said once where a list of places starts (``site_numbers_said``).
SITE_NUMBERS = "The numbers are the same as on the site's crash map."
SITE_NUMBERS_DIFFER = (
    "Where the site's crash map numbers a place differently, that number is given with it."
)
# The same in a briefing whose map numbers were cut to fit two pages.
SITE_NUMBERS_FULL = (
    "Where the site's crash map numbers a place differently, the full report gives that number."
)


def _entry(
    facts: Facts,
    entry: Mapping[str, Any],
    pictures: Mapping[str, str],
    written: str = "",
    slots: Sequence[str] | None = None,
) -> str:
    figure = _figure(facts, entry, pictures)
    title = f'<a href="{place_link(facts, entry)}">{e(entry["name"])}</a>'
    severe = facts.value(entry["figures"]["severe_crashes"]) > 0
    corners = _corner_table(facts, entry)
    redesigns = "".join(_redesign(facts, r) for r in entry.get("recent_redesigns", []))
    # In view: the counts and their caution, a busy school route, the plan's pages, dated
    # changes and the first step. The rest is a fold, open on paper (``details.how``).
    busy, routes = _routes(facts, entry)
    plan = _in_plan(facts, entry)
    pages = _plan_cell(facts, entry) if plan else ""
    more = (
        f"{corners}{routes}{_line('Mapped there', _existing(facts, entry))}"
        f"{_line('City plan', plan)}{_line('Notes', _notes(entry))}"
    )
    return (
        f'<li class="corner{" severe" if severe else ""}" id="{e(entry["id"])}">{figure}<div>'
        f'<h3><span class="num">{e(str(entry["place"]))}</span>'
        f' <span class="place-name">{title}</span>'
        f"{_city_lines(facts, entry)}</h3>{_site_line(entry)}{_corner_intro(entry)}"
        f"{written}{_figures(facts, entry, written, slots)}{busy}"
        # The pages alone, on screen: the fold and the print have each item in full.
        + (f'<div class="screen">{_line("City plan", pages)}</div>' if pages else "")
        + f"{_line('Changes', redesigns, _change_notes(entry))}"
        f"{_line(step_heading(facts), shown_step(facts, entry)[1])}"
        + (
            f'<details class="how more"><summary>More about this place</summary>{more}</details>'
            if more
            else ""
        )
        + "</div></li>"
    )


def place_link(facts: Facts, entry: Mapping[str, Any]) -> str:
    """The crash map at a listed place: its corner's recorded crashes, a corridor's
    first (best-ranked) corner's (``crash_link``)."""
    first = entry["corners"][0]
    if entry["kind"] == "corridor":
        lat, lon, zoom = stretch(entry["corners"])
        at = (float(first["lat"]), float(first["lon"]))
        return crash_link(facts, lat, lon, place=entry, zoom=zoom, corner=at)
    return crash_link(facts, first["lat"], first["lon"], place=entry)


def _corner_intro(entry: Mapping[str, Any]) -> str:
    """What a corridor is, said under its name and before its counts, which are "at
    these 4 intersections": "This place is 4 intersections on Milvia Street, listed below
    from north to south." Nothing for one corner."""
    if entry["kind"] != "corridor":
        return ""
    corners, words = along(entry["corners"])
    lead = f"This place is {len(corners)} intersections on {e(entry['name'])}"
    if not all("figures" in c for c in corners):
        # Facts from before the corners had their own counts: their names only.
        return f'<p class="sub">{lead}: {e(_and([c["name"] for c in corners]))}.</p>'
    return f'<p class="sub">{lead}, listed below from {words}.</p>'


def _corner_table(facts: Facts, entry: Mapping[str, Any]) -> str:
    """A corridor's corners, one row each in order along the street, each linked to the
    crash map at it, with its own counts (Geoff, 2026-12-14); nothing for one corner."""
    if entry["kind"] != "corridor":
        return ""
    corners, _ = along(entry["corners"])
    if not all("figures" in c for c in corners):
        return ""
    school = any("school_trips" in c["figures"] for c in corners)
    # Facts from before the counts were one mode's hold both modes added: trips, which
    # can count a student twice, not students.
    students = all(
        str(facts.numbers.get(c["figures"]["school_trips"], {}).get("unit", "")).startswith(
            "students"
        )
        for c in corners
        if "school_trips" in c["figures"]
    )
    # Each corner's number on the site's crash map, where any has one (Geoff, 2026-12-20).
    mapped = any(c.get("site_number") is not None for c in corners)
    # Each column's heading, which is also its line's label on a phone (``style.css``).
    heads = [
        "Bike crashes",
        "A similar intersection would have",
        "Serious or fatal",
        *(
            [
                f"{'Students on estimated school routes' if students else 'Estimated school trips'} a day"
            ]
            if school
            else []
        ),
        *(["Number on the site's map"] if mapped else []),
    ]
    rows = []
    for c in corners:
        f = c["figures"]
        link = crash_link(facts, c["lat"], c["lon"], place=entry)
        number = str(c["site_number"]) if c.get("site_number") is not None else "–"
        sev = ' class="sev"' if facts.value(f["severe_crashes"]) > 0 else ""
        trips = facts.text(f["school_trips"]) if "school_trips" in f else "–"
        cells = [
            f">{facts.text(f['bike_crashes'])}",
            f">{facts.text(f['typical_crashes'])}",
            f"{sev}>{facts.text(f['severe_crashes'])}",
            *([f">{trips}"] if school else []),
            *([f">{number}"] if mapped else []),
        ]
        rows.append(
            f'<tr><th scope="row"><a href="{link}">{e(cross(c["name"], entry["name"]))}</a></th>'
            + "".join(
                f'<td data-label="{e(h)}"{cell}</td>' for h, cell in zip(heads, cells, strict=True)
            )
            + "</tr>"
        )
    head = "".join(f'<th scope="col">{e(h)}</th>' for h in ("Cross street", *heads))
    head = f"<tr>{head}</tr>"
    return f'<table class="along"><thead>{head}</thead><tbody>{"".join(rows)}</tbody></table>'


TYPE_WORDS = {"bike": "cycling", "walk": "walking", "both": "walking and cycling"}


def _plan_ref(plan: Mapping[str, Any], page: object, row: object = "", short: bool = False) -> str:
    """The plan's name and page, linked to that page: no plan claim goes without both.
    An item from a plan's project table is cited by its ``row`` (the table and the
    row's ID) in place of a page, linked to the table. ``short``: the page or row
    alone, where the section has named the plan in full (``plan_named``)."""
    url = str(plan.get("url") or "")
    name = "" if short else f"{e(str(plan['plan']))}, "
    if row:
        return _linked(e(url), f"{name}{e(str(row))}")
    # PL-04: "#page=N" only where plan_sources.yaml says the url opens the PDF itself;
    # a plan's landing page is linked as it is.
    if plan.get("page_links"):
        url += f"#page={page}"
    return _linked(e(url), f"{name}page {e(str(page))}")


# Plan items a place gives at most; the rest are counted (Geoff, 2026-12-19).
PLAN_CAP = 3


def plan_named(facts: Facts) -> str:
    """The plan named in full, once in each section that cites it: its items there then
    give only their page or project ID (Geoff, 2026-12-19). "" without a plan."""
    lines = facts.held.get("plan_lines")
    if not lines:
        return ""
    plan = lines["plan"]
    name = _linked(e(str(plan.get("url") or "")), _the(plan["plan"]))
    return f"The city's plan here is {name}. Each item gives its page or project ID."


def _capped(
    plan: Mapping[str, Any], items: Sequence[Mapping[str, Any]], room: int = PLAN_CAP
) -> str:
    """Up to ``room`` plan items, then how many more the plan has there."""
    said = "; ".join(_plan_said(plan, m) for m in items[:room])
    more = len(items) - room
    return said + (f"; and {more} more in the plan" if more > 0 else "")


def _the_name(name: object, first: bool = False) -> str:
    """A plan by its name in a sentence: "the Berkeley Bicycle Plan (2026)", with no
    second "the" where the name has its own, and none before a plan's own title ahead of
    what it is ("Let's Bike Oakland, Oakland Bike Plan (2019)": not "the Let's Bike
    Oakland"). ``first``: it starts the sentence."""
    said = str(name)
    titled = ", " in re.sub(r"\([^)]*\)", "", said)  # a comma outside its brackets
    if not said.lower().startswith("the ") and not titled:
        said = f"the {said}"
    return said[:1].upper() + said[1:] if first else said


def _the(name: object, first: bool = False) -> str:
    """``_the_name``, escaped for the page."""
    return e(_the_name(name, first))


def _distinct(items: Sequence[Mapping[str, Any]]) -> list[Mapping[str, Any]]:
    """Plan items with the same place and use said once (the first, the nearest): a plan
    can describe one project in a table and again on its own page."""
    seen: dict[tuple, Mapping[str, Any]] = {}
    for m in items:
        # PRF-03: a segment read from either end is the same place.
        # PRF-03: "Maple Ave., Elm Rd. to Oak St." is "Maple Avenue, Oak Street to Elm
        # Road"; "Maple Court" is not "Maple Avenue".
        ends = tuple(sorted(_name_key(str(m.get(k) or "")) for k in ("cross_a", "cross_b")))
        # PRF-08: a spot at Elm Road and a stretch from Elm Road are two places.
        # OPT-01: two rows of a project table are two projects, however alike their
        # places; one row met twice is still said once.
        row = str(m.get("row") or "")
        if m.get("kind") == "spot" and (m.get("cross_a") or m.get("cross_b")):
            # One intersection named from either street ("Harrison St at Grand Av" and
            # "Grand Av at Harrison St") is one place, in any row (Geoff, 2026-12-19).
            pair = sorted(
                _name_key(str(x)) for x in (m["street"], m.get("cross_a") or m.get("cross_b"))
            )
            seen.setdefault(("spot", *pair, m["type"]), m)
            continue
        seen.setdefault((_name_key(str(m["street"])), ends, m["type"], m.get("kind"), row), m)
    return list(seen.values())


def _plan_said(plan: Mapping[str, Any], item: Mapping[str, Any]) -> str:
    """One plan item as every section gives it: where, in the plan's words; its use;
    its priority; and the plan's name and page, linked (Geoff, 2026-12-11)."""
    use = TYPE_WORDS.get(str(item.get("type")), str(item.get("type") or "use not given"))
    priority = f"priority {item['priority']}" if item.get("priority") else "no priority given"
    if item.get("row"):
        # A project table's row, in the table's words: what it proposes, when, and its
        # priority (Oakland's 2019 bike plan: "Short Term", priority "Yes" or "No").
        said = [str(item.get(k) or "") for k in ("project", "status")]
        about = ", ".join([x for x in said if x] or [use]) + f", {priority}"
        return f"{e(_plan_item(item))} ({e(about)}), {_plan_ref(plan, None, item['row'], True)}"
    return f"{e(_plan_item(item))} ({e(use)}, {e(priority)}), {_plan_ref(plan, item['page'], short=True)}"


def _plan_item(item: Mapping[str, Any]) -> str:
    """Where a plan item is, in the plan's words: "Oak, Truman to Ravenswood". The
    wording follows the item's kind (PRF-07): a segment with one end unnamed says so,
    and only a spot reads "at"."""
    street, a, b = str(item["street"]), item.get("cross_a"), item.get("cross_b")
    kind = item.get("kind") or ("segment" if b else "spot" if a else "")
    if kind == "segment":
        if a and b:
            return f"{street}, {a} to {b}"
        if a or b:
            return (
                f"{street}, from {a} (other end not given)"
                if a
                else f"{street}, to {b} (other end not given)"
            )
        return street
    if kind == "spot" and (a or b):
        return f"{street} at {a or b}"
    return street


# A place the plan names only in a resident's comment, a list of finished projects or the
# like (``plan_items.proposed``).
MENTIONED = "The city's plan mentions this place, but not among the projects it proposes."


def _street_named(lines: Mapping[str, Any], ids: Sequence[str]) -> str:
    """What the plan does at a place it proposes nothing at, where it lists a project on the
    place's street with no limits: "names this street ...", or, where it also mentions the
    place itself in another way (a resident's comment, say), both (PF-02)."""
    if any(i in (lines.get("mentioned") or ()) for i in ids):
        return (
            "mentions this place, but not among the projects it proposes. It also lists a"
            " project on this street but does not say where along it"
        )
    return "names this street but does not say where along it"


def _in_plan(facts: Facts, entry: Mapping[str, Any]) -> str:
    """What the city's own plan names at this place (``plan_items.report_lines``): each
    item with its page, or plainly that the plan does not name the place."""
    lines = facts.held.get("plan_lines")
    if not lines:
        return ""
    plan = lines["plan"]
    items = lines["entries"].get(entry["id"], [])
    if not items:
        near = (lines.get("nearest") or {}).get(entry["id"])
        street = _distinct((lines.get("street") or {}).get(entry["id"], []))
        # The nearest item takes one of the place's ``PLAN_CAP`` (RT-02).
        room = PLAN_CAP - 1 if near else PLAN_CAP
        # Where the plan names the place's street with no limits, it is not "not named"
        # (Geoff, 2026-12-14), though weaker than an item placed at the place.
        said = (
            f"The city's plan {_street_named(lines, [entry['id']])}: {_capped(plan, street, room)}."
            if street
            else MENTIONED
            if entry["id"] in (lines.get("mentioned") or ())
            else "The city's plan does not name this place."
        )
        if not near:
            return f'<p class="plan">{said}</p>'
        return (
            f'<p class="plan">{said} The nearest project in the plan is about'
            f" {_feet(near['metres'])} away: {_plan_said(plan, near)}.</p>"
        )
    return f'<p class="plan">In the city\'s plan: {_capped(plan, _distinct(items))}.</p>'


def plan_summary(facts: Facts) -> str:
    """At how many of the report's places the city's plan lists a project."""
    lines = facts.held.get("plan_lines")
    if not lines:
        return ""
    found = facts.held.get("route_findings") or {}
    risky = facts.held.get("modelled_risk") or []
    # The note only when one of the model's corners is in the main list, so left out
    # here: then there is a main list to point back to (RRF-04).
    left_out = (
        " (not counting the places listed here)" if any(x.get("listed") for x in risky) else ""
    )
    sections = [
        ("places listed here", "place listed here", [[x["id"]] for x in facts.held["entries"]]),
        (
            # The places listed here are counted there, so this leaves them out and says
            # so (CR-08): "4 of 4" beside a list of five read as a mistake (RRF-04).
            f"intersections where the model expects the most bike crashes{left_out}",
            f"intersection where the model expects the most bike crashes{left_out}",
            [[x["id"]] for x in risky if not x.get("listed")],
        ),
        (
            "route-study findings",
            "route-study finding",
            [x["plan_ids"] for x in _merged(found.get("places", []))]
            + [[route_id(x)] for x in found.get("barriers", [])],
        ),
    ]
    said = [
        _of(
            sum(1 for ids in groups if any(lines["entries"].get(i) for i in ids)),
            len(groups),
            *what,
        )
        for *what, groups in sections
        if groups
    ]
    # One count a sentence: the places listed here first, then the other lists.
    told = f"{_the(lines['plan']['plan'], True)} lists projects at {said[0]}." if said else ""
    if len(said) > 1:
        told += f" It also lists projects at {_and(said[1:])}."
    return f'<p class="plan">{told}</p>' if told else ""


def _of(n: int, total: int, what: str, one: str) -> str:
    """ "7 of the 10 places listed here", or "all 4 ..." where the plan names every one
    ("4 of the 4" read as a slip) or "none of the 5" where it names none; of a list of one (``one``, the singular), "the one
    place listed here" or "no place listed here", never "1 of the 1 places"."""
    if total == 1:
        return f"the one {one}" if n else f"no {one}"
    if n == total:
        return f"all {total} {what}"
    return f"{n} of the {total} {what}" if n else f"none of the {total} {what}"


def _plan_note(facts: Facts, ids: Sequence[str], mode: object = None) -> str:
    """A short plan reference after a route-study finding: the plan items there, each
    with its page, or that the plan names none (and the nearest project, if one is near).
    ``mode``: the finding's (walk or bike); where every item there is for the other
    mode only, the finding is near the plan's project of that kind, not one for it
    (Geoff, 2026-12-14)."""
    lines = facts.held.get("plan_lines")
    if not lines:
        return ""
    plan = lines["plan"]
    items = _distinct([m for i in ids for m in lines["entries"].get(i, [])])
    if items:
        # The plan is named once, in the count above the list; two items at most.
        said = "; ".join(_plan_said(plan, m) for m in items[:2]) + (
            f"; and {len(items) - 2} more in the plan" if len(items) > 2 else ""
        )
        other = {"walk": "bike", "bike": "walk"}.get(str(mode))
        if other and all(m.get("type") == other for m in items):
            # Said of where it is, not of a street: a crossing's item can be on the cross
            # street, or within the match distance on another (STF-01).
            kind = "a cycling project" if other == "bike" else "a walking project"
            if len(items) > 1:
                kind = kind.removeprefix("a ") + "s"
            return f' <span class="plan">Near {kind} in the city\'s plan: {said}.</span>'
        return f' <span class="plan">In the city\'s plan: {said}.</span>'
    street = _distinct([m for i in ids for m in (lines.get("street") or {}).get(i, [])])
    if street:
        said = "; ".join(_plan_said(plan, m) for m in street[:2]) + (
            f"; and {len(street) - 2} more in the plan" if len(street) > 2 else ""
        )
        return f' <span class="plan">The city\'s plan {_street_named(lines, ids)}: {said}.</span>'
    said = (
        "The city's plan mentions it, but not among the projects it proposes."
        if any(i in (lines.get("mentioned") or ()) for i in ids)
        else "The city's plan does not name it."
    )
    near = [n for i in ids if (n := (lines.get("nearest") or {}).get(i))]
    if near:
        m = min(near, key=lambda n: n["metres"])
        return (
            f' <span class="plan">{said} The nearest'
            f" project in the plan is about {_feet(m['metres'])} away: {_plan_said(plan, m)}.</span>"
        )
    return f' <span class="plan">{said}</span>'


def _also(risky: Sequence[Mapping[str, Any]], names: Mapping[str, str]) -> str:
    """Which of the model's list are on the main list above, by place number: "None of
    the intersections below is on that list.", "Place 3 is on both lists." or "Places 3
    and 5 are on both lists." (Geoff, 2026-12-20). The risky list does not leave out the
    main list's places (``facts.modelled_risk``)."""
    places: list[str] = []
    unnamed = 0
    for r in risky:
        if not r["listed"]:
            continue
        name = names.get(str(r.get("entry")))
        if name is None:
            unnamed += 1
        elif name not in places:
            places.append(name)
    said = []
    if len(places) == 1:
        said.append(f"Place {e(places[0])} is on both lists.")
    elif places:
        said.append(f"Places {e(_and(places))} are on both lists.")
    if unnamed:
        other = " other" if places else ""
        said.append(
            f"1{other} intersection below is also on that list."
            if unnamed == 1
            else f"{unnamed}{other} intersections below are also on that list."
        )
    return " ".join(said) or "None of the intersections below is on that list."


def _per_ten(facts: Facts, r: Mapping[str, Any]) -> str:
    """A risky corner's estimate as the site's risky list gives it, per ``ranking.PER``
    years ("about 8.0 per 10 years"), where that reads differently from its estimate over
    the record's years; "" where the two are one figure or the facts lack it."""
    per = r.get("expected")
    if (
        r.get("typical_crashes") is None
        or not per
        or per not in facts.numbers
        or r.get("per") != f"per {ranking.PER} years"
        or facts.text(per) == facts.text(r["typical_crashes"])
    ):
        return ""
    return f"{facts.text(per)} {e(str(r['per']))}"


def _risk_estimate(facts: Facts, r: Mapping[str, Any]) -> str:
    """ "The model's estimate for this intersection is about 9.6.": over the record's years, as
    the count beside it. Why the site's figures differ is said once for the list
    (``_per_said``); "" without an estimate."""
    if r.get("typical_crashes") is None:
        return ""
    return f" The model's estimate for this intersection is {facts.text(r['typical_crashes'])}."


def _per_said(facts: Facts, risky: Iterable[Mapping[str, Any]]) -> str:
    """Why the site's risky list has other figures than this one, where it has."""
    if not any(_per_ten(facts, r) for r in risky):
        return ""
    return (
        " Each figure covers the same years as the count beside it. The site's risky list"
        f" gives them per {ranking.PER} years instead."
    )


def _risk(facts: Facts, names: Mapping[str, str]) -> str:
    """The intersections where the model expects the most bike crashes, set against the
    main list above."""
    risky = facts.held.get("modelled_risk") or []
    if not risky:
        return ""
    rows = []
    for r in risky:
        # The name in bold, so the list is easy to scan.
        link = f'<a href="{crash_link(facts, r["lat"], r["lon"], RISK_MAP, place=r)}">{e(r["name"])}</a>'
        line = f"<strong>{link}</strong>"
        if r["listed"] and names.get(str(r.get("entry"))):
            line += f" (place {e(names[str(r['entry'])])} above)"
        elif r["listed"]:
            line += " (also listed above)"
        # The model's estimate for this intersection takes in its own record, unlike the
        # figure for a similar intersection given above, which leaves it out: never both
        # said in the same words (CR-01).
        line += f": police recorded {_crashes(facts, r['bike_crashes'])}."
        line += _risk_estimate(facts, r)
        if r["standout"] and not r["listed"]:
            # Off the report's list (past its places, or still watched after a change),
            # but met the list's rule. One on too few crashes keeps that caution (R2C-09).
            few = facts.value(r["bike_crashes"]) <= facts_module.FEW
            line += " It also had more bike crashes than similar intersections" + (
                ", but too few to be sure."
                if few
                else ", which is hard to explain by chance."
                if r.get("very_likely")
                else "."
            )
            line += (
                " The city rebuilt it recently, so it is watched rather than ranked."
                if r.get("change_note")
                else " It is not one of the places in this report."
            )
        if r.get("city_line"):
            line += f" {e(r['city_line'])}"
        line += _road_tag(r)
        # Still watched or cleared after a change: what was changed, and when.
        changed = _plain_change(r["change_note"]) if r.get("change_note") else ""
        # A corner listed above has its plan line there.
        plan = "" if r["listed"] else _in_plan(facts, r)
        if plan:
            plan = f'<details class="how more"><summary>City plan</summary>{plan}</details>'
        rows.append(f"<li>{line}{changed}{plan}</li>")
    method = METHODS
    return (
        f'<section class="risk"><h2>{RISK_HEADING}</h2>'
        # Geoff's wording (2026-12-20), but over the record's years: the estimate is for
        # the years the counts cover (``facts.modelled_risk``), not the years ahead.
        "<p>These are the intersections where the model expects the most bike crashes in"
        " the years the crash counts cover, whether or not many were recorded there. The"
        " estimate comes from the kind of intersection it is and from its own crash record."
        " This is a different question from the main list above, which shows where there"
        " have been more bike crashes than at similar intersections."
        f" {_also(risky, names)} {_covers(facts)}{_per_said(facts, risky)}</p>"
        + (_plan_para(facts) if not all(r["listed"] for r in risky) else "")
        + f'<ol class="risk">{"".join(rows)}</ol>'
        f'<p class="how">How the model works: <a href="{e(method)}">'
        f"{e(method.removeprefix('https://'))}</a></p></section>"
    )


def _plan_para(facts: Facts) -> str:
    """``plan_named`` as a paragraph of its own; "" without a plan."""
    named = plan_named(facts)
    return f'<p class="plan">{named}</p>' if named else ""


# The changes on one street shown before a fold, newest first.
CHANGES_SHOWN = 3


def _street_changes(item: Mapping[str, Any]) -> str:
    """The dated changes on record on a listed street, or at a place on one
    (``actions.changes_on``), newest first, each with its source; "" with none."""
    changes = item.get("changes") or []
    if not changes:
        return ""
    first, rest = changes[:CHANGES_SHOWN], changes[CHANGES_SHOWN:]
    more = (
        f'<details class="how more"><summary>{len(rest)} earlier'
        f" change{'' if len(rest) == 1 else 's'} on record</summary>"
        f'<p class="change-note">{_changed_what({"changes": rest})}.</p></details>'
        if rest
        else ""
    )
    return (
        f'<p class="change-note"><strong>Street change{"" if len(changes) == 1 else "s"} on'
        f" record.</strong> {_changed_what({'changes': first})}.</p>{more}"
    )


def _street_list(facts: Facts) -> str:
    """The streets the corridor model expects the most bike crashes on, intersections and
    the stretches between them together. Where the model fell back on either part (too
    few crashes, or a fit that failed), that part's figure is its recorded count, and
    the page says so without giving a reason (``streets_method``; SCR-03). A street's
    length is its length in the city (``checks.corridors``), a divided street's two sides
    counted once, and the page says so."""
    found = facts.held.get("streets_to_study") or []
    if not found:
        return ""
    method = facts.held.get("streets_method") or {}
    fitted = bool(method.get("corners")) and bool(method.get("between"))
    rows = [
        # Miles, and kilometres only from a facts file made before it gave miles.
        f"<li><strong>{e(s['name'])}</strong> ({facts.text(s.get('miles') or s['km'])} in the"
        f" city): police recorded {_crashes(facts, s['past'])} on it. The street model"
        f"{chr(39) + 's estimate is' if fitted else ' gives'} {facts.text(s['expected'])}, with"
        f" {facts.text(s['between'])} of them between intersections.{_street_changes(s)}</li>"
        for s in found
    ]
    # What the section is first, then why, then how the figures are made (Geoff,
    # 2026-12-20: plain words, details after).
    if fitted:
        what = (
            "These are the streets where the site's street model expects the most bike"
            " crashes in the city, at intersections and between them."
        )
        how = (
            " The model's estimate for a street starts from its length and its car crashes."
            " It is then moved partway toward the street's own bike crash count."
        )
    else:
        none = bool(method) and not method.get("corners") and not method.get("between")
        what = (
            "These are the streets with the most bike crashes recorded by police in the city,"
            " at intersections and between them."
            if none
            else "These are the streets with the highest figures from the site's street"
            " model, at intersections and between them."
        )
        parts = [
            name
            for name, ok in (
                ("at intersections", method.get("corners")),
                ("between intersections", method.get("between")),
            )
            if not ok
        ]
        # Said even where the lead says the counts are recorded: each street's line
        # gives its figure as the street model's.
        how = (
            f" Its figures {' and '.join(parts)} are the bike crashes police recorded"
            " there, not estimates."
            if method
            else " Whether its figures are estimates or recorded counts was not given."
        )
    # The counts are of all the years, so a street's change is not read as already in them.
    since = (
        " Where a street has a change on record, it is given with its date. The crash counts"
        " cover the years before it as well as any since."
        if any(s.get("changes") for s in found)
        else ""
    )
    return (
        '<section class="streets"><h2>Streets to study</h2>'
        f"<p>{what} Each may suit a safety study of the whole street rather than a change at"
        " one intersection. The intersection lists above leave out crashes between"
        f" intersections, such as at driveways or from opening car doors.{how} A street's"
        " length is its length in the city, with the two sides of a divided street counted"
        f" once. {_covers(facts)}{since}</p>"
        f'<ol class="streets">{"".join(rows)}</ol></section>'
    )


def _streets(where: str) -> set[str]:
    return {x.strip() for x in re.split(r",| and ", where) if x.strip()}


def _one_crossing(a: Mapping[str, Any], b: Mapping[str, Any]) -> bool:
    """The same crossing found twice by one study, once for walking and once for
    cycling: the same words, or within 35 m sharing a street name."""
    if a.get("kind") != "crossing" or b.get("kind") != "crossing":
        return False
    if a.get("study") != b.get("study") or a.get("mode") == b.get("mode"):
        return False
    if a.get("where") == b.get("where"):
        return True
    near = all(k in x for x in (a, b) for k in ("lat", "lon")) and (
        facts_module.metres((a["lat"], a["lon"]), (b["lat"], b["lon"])) <= 35
    )
    return near and bool(_streets(str(a.get("where") or "")) & _streets(str(b.get("where") or "")))


def _merged(places: Sequence[Mapping[str, Any]]) -> list[dict[str, Any]]:
    """The route studies' places with a crossing found for both walking and cycling
    given once, with each mode's people and the reasons of both."""
    out: list[dict[str, Any]] = []
    for p in places:
        twin = next(
            (q for q in out if "modes" not in q and _one_crossing(q, p)),
            None,
        )
        if twin is None:
            out.append({**p, "plan_ids": [route_id(p)]})
            continue
        walk, bike = (twin, p) if twin.get("mode") == "walk" else (p, twin)
        why = [str(walk.get("why") or ""), str(bike.get("why") or "")]
        # The two can lie a little apart, so each can be beside a change the other is not.
        changes = [*twin.get("changes", [])]
        changes += [c for c in p.get("changes", []) if c not in changes]
        if changes:
            twin["changes"] = sorted(changes, key=lambda c: c["month"], reverse=True)
        prefix = re.match(r"crossing [^:;]*:\s*", why[0])
        reasons: list[str] = []
        for w in why:
            m = re.match(r"crossing [^:;]*:\s*", w)
            reasons += [r.strip() for r in w[m.end() if m else 0 :].split(";") if r.strip()]
        twin.update(
            {
                "plan_ids": [*twin["plan_ids"], route_id(p)],
                "mode": "both",
                "modes": {"walk": walk.get("people"), "bike": bike.get("people")},
                "why": (prefix.group(0) if prefix else "") + "; ".join(dict.fromkeys(reasons)),
                "near": [
                    *twin.get("near", []),
                    *[h for h in p.get("near", []) if h not in twin.get("near", [])],
                ],
            }
        )
    return out


# Under a study's heading a line starts with the finding, not the study's verb:
# "A difficult crossing at ..." rather than "Finds a difficult crossing at ...".
LEADS = (
    ("estimates that ", "the study estimates that "),
    ("finds that ", ""),
    ("finds ", ""),
    ("flags a crossing", "a flagged crossing"),
    ("flags a street", "a flagged street"),
    ("marks a priority place", "a priority place"),
)


def _finding_first(text: str) -> str:
    """A finding's words without the study's verb, starting with a capital."""
    for verb, noun in LEADS:
        if text.startswith(verb):
            text = noun + text[len(verb) :]
            break
    return text[:1].upper() + text[1:]


def _findings(facts: Facts, names: Mapping[str, str]) -> str:
    """City-wide, what the route studies rank first, each naming the listed places it
    reaches."""
    lists = _finding_lists(facts, names)
    if not lists:
        return ""
    found = facts.held["route_findings"]
    return (
        '<section class="findings"><h2>What the route studies found</h2>'
        '<details class="how"><summary>How these findings were chosen</summary>'
        f"<p>{e(found['rule'])} How a study scores a crossing or a street is explained under"
        " the limits, at the end.</p></details>"
        "<p>These findings come from estimated routes. They are not designs. What a street"
        " needs is for the city's engineers to decide.</p>"
        f"{_plan_para(facts)}{lists}</section>"
    )


def scoring(facts: Facts, names: Mapping[str, str]) -> str:
    """How the route studies score a crossing and a street, folded at the end of the
    report and printed open there (Geoff, 2026-12-22); nothing without their findings."""
    if not _finding_lists(facts, names, plans=False):
        return ""
    return (
        '<details class="how scoring"><summary>How the route studies score crossings and'
        " streets</summary>"
        "<p>A difficult crossing is one that scores 3 or more points in the study. Traffic"
        " scores 1 to 4 points, by vehicles a day. Having 4 or more lanes scores 1 point. A"
        " speed limit of 35 mph or more scores 1 point. For walking, a crossing with no"
        " marked crosswalk on the map scores 1 point. A traffic signal cuts the total to a"
        " quarter.</p>"
        "<p>A difficult street is one that scores 3 or more points along it. For cycling,"
        " high traffic stress scores 3 points and very high scores 5. For walking, a street"
        " with no known sidewalk scores points by how much traffic it carries, and 1 more at"
        " 35 mph or faster.</p></details>"
    )


# The findings a study shows before its fold in the full report.
FINDINGS_SHOWN = 2


def _finding_lists(facts: Facts, names: Mapping[str, str], plans: bool = True) -> str:
    """The route studies' findings, listed under each study's name, each naming the
    listed places it reaches and, with ``plans``, what the city's plan says there."""
    found = facts.held.get("route_findings") or {}
    corridors = {x["id"] for x in facts.held["entries"] if x["kind"] == "corridor"}
    items = [(_place(facts, x), x) for x in _merged(found.get("places", []))]
    items += [
        (_barrier(facts, x), {**x, "plan_ids": [route_id(x)]}) for x in found.get("barriers", [])
    ]
    if not items:
        return ""
    # Grouped under each study's name, so each line starts with what it found.
    groups: dict[str, list[str]] = {}
    for text, item in items:
        lead = f"{_study(item)} "
        if item.get("study") and text.startswith(lead):
            text = _finding_first(text[len(lead) :])
        near = []
        for hit in item.get("near", []):
            said = names.get(hit["id"])
            # A corridor's corner is named, so the reader can tell which of them it is.
            if said and hit["id"] in corridors:
                said += f" ({e(hit['corner'])})"
            # Geoff, 2026-12-11: a corner on the city line is pointed out everywhere.
            across = _across(facts, hit)
            if said and across is not None:
                said += f", {_boundary(e(across))}"
            if said and said not in near:
                near.append(said)
        groups.setdefault(str(item.get("study") or ""), []).append(
            f"<li>{text}"
            + (f' <span class="at">At {_and(near)}.</span>' if near else "")
            + (_plan_note(facts, item["plan_ids"], item.get("mode")) if plans else "")
            # The briefing, which gives no plans here either, leaves these to the full report.
            + (_street_changes(item) if plans else "")
            + "</li>"
        )

    def listed(study: str, rows: Sequence[str]) -> str:
        # The full report keeps each study's first in view; the rest open below them.
        first = FINDINGS_SHOWN if plans else len(rows)
        rest = rows[first:]
        about = f" about {e(study)}" if study else ""
        return (
            (f"<h3>{e(study)}</h3>" if study else "")
            + f'<ul class="findings">{"".join(rows[:first])}</ul>'
            + (
                f'<details class="how more"><summary>{len(rest)} more'
                f" finding{'' if len(rest) == 1 else 's'}{about}</summary>"
                f'<ul class="findings">{"".join(rest)}</ul></details>'
                if rest
                else ""
            )
        )

    return "".join(listed(study, rows) for study, rows in groups.items())


def _patterns(facts: Facts, partial: bool = False) -> str:
    """What the listed intersections' crashes have in common. ``partial``: the page shows
    only some of the listed places (the briefing past ``BRIEF_PLACES``), so the counts are
    said of the full report's intersections, which they are taken over (WF-02)."""
    patterns = facts.held.get("patterns", [])
    if not patterns:
        return ""
    # With one corner listed, a pattern "shared" is only that corner's crashes again.
    if "city.listed" in facts.numbers and facts.value("city.listed") <= 1:
        return ""
    more = len(patterns) > PATTERNS
    total = facts.text("patterns.total_crashes")
    which = "in the full report" if partial else "listed"
    # How many intersections the counts are of: a place can be a group of them, so the
    # number is given beside the number of places.
    listed = int(facts.value("city.listed")) if "city.listed" in facts.numbers else 0
    places = int(facts.value("city.listed_places")) if "city.listed_places" in facts.numbers else 0
    of = (
        f"the {facts.text('city.listed')} intersections" if listed else f"the intersections {which}"
    )

    def label(p: Mapping[str, Any]) -> str:
        words = str(p["label"])
        if p.get("kind") == "conflict":
            words = conflict_clause(words)
        return e(words[:1].upper() + words[1:])

    # The intersections first, as the list is in their order; then the crashes (Geoff,
    # 2026-12-13: led by the crashes, the order looked random).
    rows = "".join(
        f"<li><strong>{label(p)}</strong>: at {facts.text(p['corners'])} of {of},"
        f" in {facts.text(p['crashes'])} of the {total} bike crashes ({facts.text(p['share'])}).</li>"
        for p in patterns[:PATTERNS]
    )
    if more:
        left = facts.value("patterns.left")
        rows += (
            f"<li>{facts.text('patterns.left')} more"
            f" {'pattern was' if left == 1 else 'patterns were'} found."
            f" {'It is' if left == 1 else 'They are'} not listed here.</li>"
        )
    # What the section is, first (Geoff, 2026-12-20: plain words, details after).
    said = ["These are patterns shared by the bike crashes at several of the listed intersections."]
    if partial:
        said.append(
            "These figures cover every place in the full report, not only the places shown here."
        )
    # The rule the facts keep patterns by (``facts.patterns``).
    least = min(facts_module.CORRIDOR, math.ceil(listed / 2)) if listed else 0
    if listed and places and places != listed:
        said.append(
            f"The {facts.text('city.listed_places')} places {which} are"
            f" {facts.text('city.listed')} intersections, because some places are a group of"
            " intersections."
        )
        said.append(f"Each pattern below was found at {least} or more of them.")
    elif listed:
        said.append(
            f"Each pattern below was found at {least} or more of the"
            f" {facts.text('city.listed')} intersections {which}."
        )
    else:
        said.append(
            f"Each pattern below was found at {facts_module.CORRIDOR} or more of the"
            f" intersections {which}, or at half of them where that is fewer."
        )
    # (Where two are found at as many intersections, the one with more crashes comes
    # first: left to the order itself, so the intro stays short.)
    said.append("The one found at the most intersections comes first.")
    return (
        '<section class="patterns"><h2>What the crashes at'
        f" {'the full report' + chr(39) + 's' if partial else 'these'} intersections have in"
        " common</h2>"
        f"<p>{' '.join(said)}</p>"
        f'<ul class="patterns">{rows}</ul></section>'
    )


def _places(numbers: list[str]) -> str:
    """ "place 3", "places 1, 3 to 6 and 8": three or more numbers in a row given as a run,
    so a step for 17 places is not a list of 17 numbers."""
    return f"place{'' if len(numbers) == 1 else 's'} {_and(_runs(numbers))}"


def _runs(numbers: list[str]) -> list[str]:
    """Place numbers with each run of three or more in a row as "3 to 6"; as given where
    any is not a whole number or they are not in rising order."""
    if not all(n.isdigit() for n in numbers):
        return list(numbers)
    nums = [int(n) for n in numbers]
    if nums != sorted(set(nums)):
        return list(numbers)
    out: list[list[int]] = []
    for n in nums:
        if out and n == out[-1][-1] + 1:
            out[-1].append(n)
        else:
            out.append([n])
    said: list[str] = []
    for run in out:
        said += [f"{run[0]} to {run[-1]}"] if len(run) > 2 else [str(x) for x in run]
    return said


# A step's words on the page, after the places it covers ("Places 2 and 13: ask the city
# ..."): for one place, and for several. The facts keep their own words (``facts.STEPS``),
# each of which reads on its own, so a written narrative made from them stays valid (#304).
STEP_WORDS = {
    "corridor_study": (
        "ask the city for a safety study of the whole street (a corridor safety study).",
        "ask the city for a safety study of the whole street (a corridor safety study).",
    ),
    "srts_funding": (
        # "place": a group of intersections along one street can be on the list too.
        "bring this place to the schools' Safe Routes to School team. Include it in"
        " the city's next Safe Routes to School or Active Transportation Program application.",
        "bring these places to the schools' Safe Routes to School team. Include them"
        " in the city's next Safe Routes to School or Active Transportation Program"
        " application.",
    ),
    "safety_study": (
        "ask the city for a traffic safety study of this intersection.",
        "ask the city for a traffic safety study of each intersection.",
    ),
    "severe_crash_review": (
        "ask city staff to review the police reports of the serious or fatal crashes there.",
        "ask city staff to review the police reports of the serious or fatal crashes at each.",
    ),
    "pattern_review": (
        "ask city staff to look at the kind of crash that repeats there.",
        "ask city staff to look at the kind of crash that repeats at each.",
    ),
    "plan_check": (
        "compare the list with the city's adopted active transportation plan and capital"
        " improvement program. Ask how each place is covered.",
    )
    * 2,
    "walk_audit": (
        "ask city staff to include the difficult crossings in the next Safe Routes to School"
        " walk audit. Ask whether each is already in the city's adopted plans.",
    )
    * 2,
    "few_recheck": (
        "look at it again when new crash records arrive. It rests on too few crashes to be sure.",
        "look at them again when new crash records arrive. Each rests on too few crashes to be"
        " sure.",
    ),
    "risk_review": (
        "consider them for a safety review to prevent further crashes. This could be in the"
        " city's Local Road Safety Plan or another review of the whole street network (a"
        " systemic review).",
    )
    * 2,
    "city_line": (
        "ask who is responsible for the other side of the boundary. A change there may need"
        " work from both sides.",
    )
    * 2,
}


# The steps that name the city's adopted plans, as shown where its plan is a draft
# (``draft: true`` in plan_sources.yaml, as the facts' ``plan_draft``), so a proposal
# is not called adopted.
DRAFT_STEPS = {
    "plan_check": (
        "compare the list with the city's draft active transportation plan and capital"
        " improvement program. Ask how each place is covered, and whether the plan has been"
        " adopted."
    ),
    "walk_audit": (
        "ask city staff to include the difficult crossings in the next Safe Routes to School"
        " walk audit. Ask whether each is already in the city's plans, adopted or draft."
    ),
}

# What a step is for when it is for a whole section of the report, by the section's
# heading: the label a step starts with.
STEP_SECTIONS = {
    "city": "All places",
    "route_findings": "Route-study findings",
    "modelled_risk": f"{RISK_NAME}, where the model expects the most bike crashes",
}
# The briefing's words for that step before it took the site's list name (``LABELS``).
RISK_STEP_BEFORE = "Intersections where the model expects the most bike crashes"
RISK_HEADING_BEFORE = "Where the model expects the most bike crashes"
LIST_HEADING_BEFORE = "Places to start"
IN_FULL = " (in the full report)"


def _steps(facts: Facts, names: Mapping[str, str], brief: bool = False) -> str:
    """The next steps, each led by the places it covers: "Places 2 and 13: ask the city
    for ...". ``brief``: the two-page briefing, where the route studies' findings and the
    model's list may have been cut to fit, so a step for one of them says it is in the full
    report."""
    steps = facts.held.get("next_steps", [])
    if not steps:
        return ""
    shown = {name: words[0] for name, words in STEP_WORDS.items()}
    several = {name: words[1] for name, words in STEP_WORDS.items()}
    if facts.held.get("plan_draft"):
        shown |= DRAFT_STEPS
        several |= DRAFT_STEPS
    named = facts.held.get("plan_name")
    if named:
        # The city's own plan by its name, not always "active transportation plan": a
        # bicycle plan or a Vision Zero plan is not one (Geoff, 2026-12-14).
        draft = bool(facts.held.get("plan_draft"))
        aside = ", a draft," if draft and "draft" not in str(named).lower() else ""
        # The plan's name in a sentence of its own: a name with its own commas ("Let's
        # Bike Oakland, Oakland Bike Plan (2019)") between commas did not read.
        shown["plan_check"] = several["plan_check"] = (
            f"compare the list with the city's plan{aside} and with its capital improvement"
            " program. Ask how each place is covered"
            + (", and whether the plan has been adopted." if draft else ".")
            + f" The plan is {_the_name(named)}."
        )
    far = IN_FULL if brief else ""

    def what(ids: Sequence[str]) -> tuple[str, int]:
        """The label, and how many places it covers (0 for a section). More than
        ``NAMED`` places are counted, not numbered: each place gives its own first step
        (Geoff, 2026-12-22)."""
        listed = [names[f] for f in ids if f in names]
        if len(listed) > NAMED:
            all_ = "All" if len(listed) == len(names) else f"{len(listed)} of the {len(names)}"
            return f"{all_} places", len(listed)
        if listed:
            label = _places(listed)
            return label[:1].upper() + label[1:], len(listed)
        found = [STEP_SECTIONS[f] + (far if f != "city" else "") for f in ids if f in STEP_SECTIONS]
        return (_and(found) if found else ""), 0

    rows = []
    for s in steps:
        label, n = what(s["for"])
        words = (shown if n == 1 else several).get(s["step"])
        if label and words:
            said = e(label)
            new = e(STEP_SECTIONS["modelled_risk"])
            if new in said:  # the site's list name, a label in the briefing
                said = said.replace(new, _label("names", new, e(RISK_STEP_BEFORE)))
            rows.append(f"<li><strong>{said}:</strong> {e(words)}</li>")
        else:
            # A step this page has no words for, or one for nothing named: the facts'
            # own words, which read on their own.
            rows.append(f"<li>{e(s['text'])}</li>")
    return f'<section class="steps"><h2>Suggested next steps</h2><ol>{"".join(rows)}</ol></section>'


# Which of the steps a place was given comes first for it (Geoff, 2026-12-22): the first of
# these the facts assign to it. Looking at what happened comes before a study, a study
# before a funding application, and waiting for new records comes last. Two steps are never
# a place's first: ``city_line`` (who else to ask, not what to do) and ``risk_review``
# (for the model's list, not a listed place). A place with none of these has the step the
# report gives to every place, ``plan_check``. Each with its words in the opening table.
FIRST_STEPS = {
    "severe_crash_review": "Review the police reports of its serious or fatal crashes",
    "pattern_review": "Look at the kind of crash that repeats",
    "corridor_study": "Ask for a safety study of the whole street",
    "safety_study": "Ask for a traffic safety study",
    "srts_funding": "Bring it to the Safe Routes to School team",
    "walk_audit": "Include its difficult crossings in a walk audit",
    "few_recheck": "Look again when new crash records arrive",
    "plan_check": "Compare it with the city's plans",
}


# The same steps in a word or two, for the briefing's table, with a key under it.
SHORT_STEPS = {
    "severe_crash_review": "Crash reports",
    "pattern_review": "Crash pattern",
    "corridor_study": "Street study",
    "safety_study": "Safety study",
    "srts_funding": "Safe Routes",
    "walk_audit": "Walk audit",
    "few_recheck": "New records",
    "plan_check": "City plans",
}


def _steps_key(facts: Facts, entries: Sequence[Mapping[str, Any]]) -> str:
    """What each short step in the briefing's table means, those it uses only."""
    used = {shown_step(facts, x)[0] for x in entries}
    said = "; ".join(
        f"<b>{SHORT_STEPS[k]}</b>: {words[:1].lower()}{words[1:]}"
        for k, words in FIRST_STEPS.items()
        if k in used
    )
    return f" {step_heading(facts)}s. {said}." if said else ""


def first_step(facts: Facts, entry: Mapping[str, Any], after: str = "") -> tuple[str, str]:
    """A place's first step, by ``FIRST_STEPS``' fixed order: its name and its words; two
    empty strings where the facts assign none. ``after``: a step to pass over."""
    given = {s["step"]: s["for"] for s in facts.held.get("next_steps", [])}
    for step, words in FIRST_STEPS.items():
        if step == after:
            continue
        if entry["id"] in given.get(step, ()) or (step == "plan_check" and step in given):
            return step, words
    return "", ""


# The one first step said once above the table when most of a report's places share it
# (Geoff, 2026-12-22: 19 of San Francisco's 25). No other step gives way: past Safe Routes
# to School, say, the next is often only "look again when new crash records arrive".
SHARED_STEP = "severe_crash_review"


def step_shared(facts: Facts) -> bool:
    """Whether more than half of the report's places start with ``SHARED_STEP``. Asked of
    the whole list, so the briefing's first places and every entry agree with it."""
    entries = facts.held["entries"]
    starts = sum(first_step(facts, x)[0] == SHARED_STEP for x in entries)
    return len(entries) > 1 and 2 * starts > len(entries)


def shown_step(facts: Facts, entry: Mapping[str, Any]) -> tuple[str, str]:
    """The step a place's row and entry show: its first, or the one after ``SHARED_STEP``
    where that is said once for them all. A place with no other step keeps it."""
    first = first_step(facts, entry)
    if first[0] != SHARED_STEP or not step_shared(facts):
        return first
    after = first_step(facts, entry, after=SHARED_STEP)
    return after if after[0] else first


def step_heading(facts: Facts) -> str:
    """What the step in a row and an entry is called."""
    return "Next step" if step_shared(facts) else "First step"


def _shared_said(facts: Facts, entries: Sequence[Mapping[str, Any]], detail: bool) -> str:
    """The step most places share, said once above the table of ``entries``. ``detail``: the
    report's, whose cards and not the table have each place's next step."""
    if not step_shared(facts):
        return ""
    starts = sum(first_step(facts, x)[0] == SHARED_STEP for x in entries)
    if not starts:
        return ""
    many = f"{starts} of the {len(entries)} places" if starts < len(entries) else "every place"
    return (
        f'<p class="sub shared-step">At {many} below, the first step is to review the police'
        " reports of the serious or fatal crashes there;"
        f" {'each entry' if detail else 'the table'} shows what to do next.</p>"
    )


def _students(facts: Facts, entry: Mapping[str, Any]) -> str:
    """The students a day on a place's estimated school routes, by its busier mode; ""
    where there are none to show (the facts hold no count under ``SHOWN_TRIPS``)."""
    routes = entry.get("routes") or {}
    kept = [routes[k] for k in ("school_walk_trips", "school_bike_trips") if routes.get(k)]
    return f"about {facts.text(max(kept, key=facts.value))}" if kept else ""


def _plan_cell(facts: Facts, entry: Mapping[str, Any], most: int = PLAN_CAP) -> str:
    """Where the city's plan names a place, briefly: each page or table row once, linked,
    the first ``most``."""
    lines = facts.held.get("plan_lines")
    if not lines:
        return ""
    items = _distinct(lines["entries"].get(entry["id"], []))
    street = _distinct((lines.get("street") or {}).get(entry["id"], []))
    refs = list(dict.fromkeys((x.get("page"), str(x.get("row") or "")) for x in items or street))
    if not refs:
        return "No project" if entry["id"] in (lines.get("mentioned") or ()) else "Not named"
    # A project table's rows are one link to that table, its name said once: "proposed
    # bikeway projects, ID 82 and 83".
    tables: dict[str, list[str]] = {}
    pages = []
    for page, row in refs[:most]:
        table, found, number = row.rpartition(", ID ")
        if found:
            tables.setdefault(table, []).append(number)
        else:
            pages.append(_plan_ref(lines["plan"], page, row, short=True))
    said = [
        _plan_ref(lines["plan"], None, f"{table}, ID {_and(numbers)}", short=True)
        for table, numbers in tables.items()
    ]
    more = f" and {len(refs) - most} more" if len(refs) > most else ""
    noted = entry["id"] in (lines.get("mentioned") or ())
    where = "" if items else "Project on its street: " if noted else "Street only: "
    return where + ", ".join([*said, *pages]) + more


def places_table(
    facts: Facts,
    entries: Sequence[Mapping[str, Any]],
    detail: bool = True,
    plans: bool = True,
) -> str:
    """The report's opening table (Geoff, 2026-12-22): every place in ``entries`` with its
    number, name and crashes, and in the briefing, which has no card for each place, students
    a day, city plan page and first step (``shown_step``). A column with nothing in it is
    left out. On a phone each row is a stack of labeled lines (``style.css``). ``detail``:
    the report's table, whose names link to the place's card on this page. The briefing's
    names link to the crash map, and its rows also have what a card would say: what the
    crashes share, a dated change note and a map number that differs. ``plans``: with
    where the city's plan names each place."""
    if not entries:
        return ""

    def beside(x: Mapping[str, Any]) -> str:
        """The briefing's extra words under a place's count."""
        shared = x.get("shared_conflict")
        said = [site_note(x)]
        if shared:
            kind = conflict_clause(str(shared["conflict"]))
            said.insert(0, f"In {facts.text(shared['crashes'])}, {kind}.")
        words = " ".join(e(y) for y in said if y)
        few = card_few(x)  # a caution, never cut to fit
        return (
            (f'<span class="shares">{e(few)}</span>' if few else "")
            + (fill("placenotes", f'<span class="shares">{words}</span>') if words else "")
            + _change_notes(x)
        )

    rows = [
        (
            x,
            # On the report's own card for the place, right after the table.
            "" if detail else _students(facts, x),
            _plan_cell(facts, x, BRIEF_REFS) if plans and not detail else "",
            "" if detail else SHORT_STEPS.get(shown_step(facts, x)[0], ""),
        )
        for x in entries
    ]
    # The key says the students are modeled.
    heads = ("Students a day", "City plan", step_heading(facts))
    used = [any(row[i + 1] for row in rows) for i in range(3)]
    head = "".join(
        f'<th scope="col" class="{k}">{h}</th>'
        for h, k, on in zip(heads, ("kids", "plan", "step"), used, strict=True)
        if on
    )
    out = []
    for x, *cells in rows:
        many = f" at {len(x['corners'])} intersections" if len(x["corners"]) > 1 else ""
        to = f"#{e(x['id'])}" if detail else place_link(facts, x)
        out.append(
            f'<tr><td class="n"><span class="num">{e(str(x["place"]))}</span></td>'
            f'<th scope="row"><a href="{to}">{e(x["name"])}</a>{_city_lines(facts, x)}</th>'
            f'<td class="crash" data-label="Crashes">'
            + "".join(_drawn(facts, c["figures"]) for c in _alone(x))
            + f'<span class="said">{_said(facts, x)}{many}</span>'
            + ("" if detail else beside(x))
            + "</td>"
            + "".join(
                f'<td class="{k}" data-label="{h}">{c or "None shown"}</td>'
                for k, h, c, on in zip(("kids", "plan", "step"), heads, cells, used, strict=True)
                if on
            )
            + "</tr>"
        )
    drawn = report_scale(facts)
    brief_key = (
        " Students a day are modeled, on estimated school routes." if used[0] else ""
    ) + _steps_key(facts, entries)
    key = (
        "Each dot is one crash; red ones were serious or fatal."
        if drawn.dots
        else "Bars are on one scale; the red part was serious or fatal. The thin gray bar is what"
        " a similar intersection would have."
    )
    return (
        _shared_said(facts, entries, detail)
        + '<table class="places"><thead><tr><th scope="col">No.</th><th scope="col">Place</th>'
        f'<th scope="col">Bike crashes</th>{head}</tr></thead><tbody>{"".join(out)}</tbody>'
        f'</table><p class="sub places-key">{key}{"" if detail else brief_key}</p>'
    )


# The crash model's methods page, the site's and not the city's: what the model is, and
# how it was tested.
METHODS = f"{SITE}/methods/risky-intersections.html"
# Why the site picks places as it does, and why to trust it: the page, and the report's
# short version of it, beside the model's list.
APPROACH = f"{SITE}/methods/approach.html"
# Under the limits' heading, "How the list was made", which it explains; it sat under
# the risky list's heading, a list it is not about.
CHOSEN = (
    '<p class="how"><strong>How these places were chosen.</strong> Road agencies check'
    " their streets for car crashes by comparing each location with similar ones, an"
    " approach Federal Highway Administration guidance describes. This report applies it"
    " to bike crashes: rather than only counting the crashes at each intersection, it"
    " compares each one with what is usual for similar intersections. The method was tested"
    " in 37 California cities on years of records it had not been given, and it pointed to"
    " where later bike crashes happened better than past crash counts alone did. It uses"
    " public police records and OpenStreetMap street maps. Police records miss many crashes,"
    " and neither source may show recent changes to a street. The data, the code and the"
    " tests are public, and anyone can check each intersection's crashes on the crash map."
    " The report shows where to look first. What to change is for the city's engineers and"
    " the people who ride there to decide."
    f' More: <a href="{APPROACH}">{APPROACH.removeprefix("https://")}</a></p>'
)


NOTE_ONLY_WORDS = {"paint_only": "paint only", "ends_here": "the project ends here"}


def _changed_what(line: Mapping[str, Any]) -> str:
    """The confirmed changes at a corner, dated once (``changed.dated``), each with its
    source."""
    from bike_safety_ca.report import changed

    return "; ".join(
        e(changed.dated(c["label"] or "a street change", _month(c["month"])))
        + (f" ({NOTE_ONLY_WORDS[c['note_only']]})" if c.get("note_only") in NOTE_ONLY_WORDS else "")
        + (f' <a href="{e(c["source"])}">Source</a>' if c.get("source") else "")
        for c in line.get("changes", [])
    )


# Readers get what was changed and when, and no crash counts before and since, no rates
# and no word on how a change has gone (Geoff, 2026-12-18): one corner's crashes are too
# few to tell, and the pooled checks so far show no clear effect. ``checks.rough_change``
# still decides which changed corners stay on the list, and the checks still run as tools.


def _change_note(line: Mapping[str, Any], corner: str = "") -> str:
    """The dated note under a ranked corner with a listed change (issue 414)."""
    if line.get("state") != "noted":
        return ""
    return _plain_change(line, corner)


def _plain_change(line: Mapping[str, Any], corner: str = "") -> str:
    return (
        # "Changed." with a full stop: the change's own words often hold a colon
        # ("Changed: Harrison St (...): bike lanes").
        f'<p class="change-note"><strong>Changed{f" at {e(corner)}" if corner else ""}'
        f".</strong> {_changed_what(line)}.</p>"
    )


def _change_notes(entry: Mapping[str, Any]) -> str:
    spots = entry.get("corners", [])
    return "".join(
        _change_note(s["change_note"], s["name"] if len(spots) > 1 else "")
        for s in spots
        if s.get("change_note")
    )


def _count_word(n: int) -> str:
    words = ("zero", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine")
    return words[n] if 0 <= n < len(words) else str(n)


def _watch_flags(row: Mapping[str, Any]) -> str:
    """The watching rule's flag and the dated line for a serious crash since the change
    (Geoff, 2026-12-18), with no counts."""
    from bike_safety_ca.report import changed

    still = " <strong>Still seeing crashes.</strong>" if row.get("still_seeing") else ""
    line = changed.serious(row)
    return still + (f" {e(line)}" if line else "")


def _few_said(row: Mapping[str, Any]) -> str:
    """A watched corner's "too few to be sure" and its serious crashes, for one resting on
    too few crashes (the city page names it among the watched)."""
    said = " ".join(str(x) for x in (row.get("few"), row.get("severe_said")) if x)
    return f" {e(said)}" if said else ""


def _watched_cell(row: Mapping[str, Any]) -> str:
    """A watched corner's cell: what was built and when, then, after a full stop, its
    "too few to be sure" and the watching rule's flags where it has any."""
    more = _few_said(row) + _watch_flags(row)
    return _changed_what(row) + (f".{more}" if more else "")


def _changed_watching(held: Mapping[str, Any]) -> str:
    """Listed corners the city has changed that are off the ranked list for now, with
    what was changed and when (issue 414); those on too few crashes to be sure too, as
    the city page names them; and how many more the report
    leaves out below its cut (``changed_watching_below``), which the city page names."""
    rows = held.get("changed_watching") or []
    below = int(held.get("changed_watching_below") or 0)
    if not rows and not below:
        return ""
    body = "".join(
        f"<tr><td>{e(row['name'])}</td><td>{_watched_cell(row)}</td></tr>" for row in rows
    )
    years = next((r.get("watch_years") for r in rows if r.get("watch_years")), None)
    span = f"for {_count_word(int(years))} years after the change" if years else "for now"
    then = f"After the {_count_word(int(years))} years" if years else "After that time"
    few = (
        # Its count, not a ranking it may or may not have had before (R2C-09).
        " One marked <strong>too few to be sure</strong> had only"
        f" {facts_module.FEW} bike crashes or fewer. It is named here, as on the city's page."
        if any(r.get("few") for r in rows)
        else ""
    )
    places = len(held.get("entries") or [])
    page = _site(Facts(held), "index.html") if below else ""
    more = (
        f"<p>{below} more {'intersection' if below == 1 else 'intersections'} the city has"
        f" rebuilt {'is' if below == 1 else 'are'} still watched but would have ranked below"
        f" the {places} place{'' if places == 1 else 's'} in this report, so"
        f" {'it is' if below == 1 else 'they are'} not named here. The city's page names"
        f' every one: <a href="{e(page)}#watching">'
        f"{e(page.removesuffix('index.html').removeprefix('https://'))}</a>.</p>"
        if below
        else ""
    )
    table = (
        '<table class="changed"><thead><tr><th>Intersection</th>'
        f"<th>What was built, and when</th></tr></thead><tbody>{body}</tbody></table>"
        if rows
        else ""
    )
    return (
        '<section class="changed-watching"><h2>Changed, still watching</h2>'
        # What the section is first, in short sentences (Geoff, 2026-12-20).
        # What happens next before the flag and the counts left out (Geoff's coordinator,
        # 2026-12-20: order of ideas), each rule as before.
        f"<p>These are intersections the city has rebuilt. They are off the ranked list {span},"
        " so the list does not keep naming places the city has already worked on. That does"
        f" not mean they are fixed. {then}, each one is ranked again on its crashes since the"
        " change, or leaves the list if they do not stand out. One with no usable record"
        " since the change yet stays here until it has one. A corner marked"
        " <strong>Still seeing crashes</strong> has had enough bike crashes since the"
        " change to be listed on those alone. No crash counts from before and since the"
        " change are given, because a few years of crashes at one corner can rise or fall by"
        f" chance.{few}</p>"
        f"{table}{more}</section>"
    )


def _methods(words: str) -> str:
    return f'<a href="{e(METHODS)}">{words}</a>'


def _recorded(facts: Facts) -> str:
    """What the counts are, and what they miss: the first of a report's limits."""
    return (
        f"<li>The counts are bike crashes recorded by police {_span(facts)}. Many crashes are"
        " never reported to police, minor ones above all.</li>"
    )


def _limits(facts: Facts, steps: bool = True) -> str:
    """The full report's limits; ``steps`` False for a page with no next steps (residents')."""
    held = facts.held
    heavy = (
        f"<li>{BUSY_SCHOOL_ROUTE}: the route studies estimate that the walking routes to"
        f" school of {facts_module.HEAVY_SCHOOL_TRIPS} or more students pass through the"
        " intersection each school day, or the cycling routes of"
        f" {facts_module.HEAVY_SCHOOL_TRIPS} or more. These routes are modeled, not counted."
        " Each trip figure is the largest number of people on routes to one destination by"
        " one way of traveling, so it is a minimum and no one is counted twice. Walking and"
        " cycling figures are never added together, because they describe the same students,"
        " and figures for two destinations are not added where the same homes are counted"
        " for both. A group of destinations, such as transit stations, counts as one"
        " destination where each home is matched to the nearest of them. The same rule is"
        " used for every listed intersection, including in the opening paragraph.</li>"
        if held.get("route_studies")
        else ""
    )
    # Said once here, not at each corner (Geoff, 2026-12-11).
    line = (
        f"<li>On the boundary: the intersection is within {_feet(LINE_M)} of the city limit,"
        " on either side. Crashes on both sides are counted.</li>"
        if on_line_count(facts)
        else ""
    )
    asked = (
        "<li>The suggested next steps are questions to ask, not designs. What each place"
        " needs is for the city's engineers to decide.</li>"
        if steps
        else ""
    )
    return (
        '<section class="limits"><h2>How the list was made, and its limits</h2>'
        # In view: what the counts miss, and that the steps are questions. The rest folds.
        f"<ul>{_recorded(facts)}{asked}</ul>"
        '<details class="how"><summary>How the list was made, and the other limits</summary>'
        f"<p>{e(held['rule'])}</p>{CHOSEN}"
        f"<ul>{line}"
        # "Compared with others in the city only" is the rule's own first sentences.
        "<li>The figure for a similar intersection comes from the crash model. It is the"
        " number of bike crashes usually recorded at an intersection with the same kinds of"
        " streets, traffic and surroundings. An intersection can have a few more crashes"
        " than that by chance. The list keeps intersections that the model"
        " puts well above that figure, though some may still be there by chance."
        + (
            f" But {facts_module.FEW} bike crashes or fewer at one intersection are too few to"
            " be sure, whatever the model says, even where one was serious or fatal. Such"
            " intersections are marked."
            if _few_count(facts)
            else ""
        )
        + f" {_methods('How the model works and how it was tested')}.</li>"
        # Moved here from the risky list's opening (Geoff, 2026-12-20).
        + (
            "<li>The figure in the list of risky intersections is the model's estimate for"
            " the intersection itself, and includes its own crashes. The main list's figure"
            " is for a similar intersection, and leaves that intersection's own crashes"
            " out.</li>"
            if facts.held.get("modelled_risk")
            else ""
        )
        + heavy
        + (
            "<li>What is already at an intersection comes from OpenStreetMap as of"
            f" {_as_of(facts)}. It is a volunteer map and can be incomplete or out of date."
            " Check on site or in recent aerial imagery before proposing a crossing or bike"
            " lane.</li>"
            if held.get("osm_facilities")
            else ""
        )
        + "</ul></details></section>"
    )


def _corners_in(facts: Facts) -> str:
    """ " (28 intersections)" after a count of places that groups some intersections on
    one street as one place, so the count is not read as one of intersections; "" where
    every place is one intersection."""
    if "city.listed" not in facts.numbers or "city.listed_places" not in facts.numbers:
        return ""
    corners = facts.value("city.listed")
    if corners == facts.value("city.listed_places"):
        return ""
    return _label("count", f" ({facts.text('city.listed')} intersections)")


def _headline(facts: Facts, partial: bool = False) -> str:
    """Two or three figures for the top of the first page, from the facts. ``partial``:
    the page shows only some of the listed places, so the count names the full report."""
    # (figure, words for several, words for one, marked as severity)
    where = " in the full report" if partial else " listed"
    figures = [
        (
            "city.listed_places",
            f"places{where}{_corners_in(facts)}",
            f"place{where}{_corners_in(facts)}",
            False,
        ),
        ("city.listed_bike_crashes", "bike crashes at them", "bike crash at them", False),
        ("city.listed_severe_crashes", "serious or fatal", "serious or fatal", True),
    ]
    # One place: its crashes are "at it", not "at them".
    one_place = (
        facts.value("city.listed_places") == 1 if "city.listed_places" in facts.numbers else False
    )
    if one_place:
        figures[1] = ("city.listed_bike_crashes", "bike crashes at it", "bike crash at it", False)
    tiles = [
        f"<li{' class="sev"' if severe else ''}><b>{facts.text(key)}</b>"
        f"<span>{one if facts.value(key) == 1 else many}</span></li>"
        for key, many, one, severe in figures
        if key in facts.numbers
    ]
    return f'<ul class="headline">{"".join(tiles)}</ul>' if tiles else ""


def _shared(facts: Facts) -> str:
    """ "Of the 16 bike crashes, 10 involved a child cyclist.": the largest pattern, when
    it covers most of the crashes or clearly more than any other ("" otherwise). Counts
    are in digits, as everywhere on the page."""
    patterns = [p for p in facts.held.get("patterns", []) if p.get("kind") != "severity"]
    if not patterns or "patterns.total_crashes" not in facts.numbers:
        return ""
    ranked = sorted(patterns, key=lambda p: facts.value(p["crashes"]), reverse=True)
    top, n = ranked[0], facts.value(ranked[0]["crashes"])
    total = facts.value("patterns.total_crashes")
    runner_up = facts.value(ranked[1]["crashes"]) if len(ranked) > 1 else 0
    if not (n > total / 2 or (n >= 3 and n >= 1.5 * runner_up)):
        return ""
    label, kind = str(top["label"]), top.get("kind")
    count, of = facts.text(top["crashes"]), facts.text("patterns.total_crashes")
    every = n == total and n > 1
    if kind == "conflict":
        # A kind of crash as a clause of its own, whatever its words (``conflict_clause``).
        share = f"all {of}" if every else f"{count} of the {of}"
        return f"In {share} bike crashes, {e(conflict_clause(label))}."
    if kind == "type":
        one = f"was a {label}" if label.endswith("crash") else f"was {label}"
        what = one if n == 1 else f"were {label}{'es' if label.endswith('crash') else 's'}"
    elif kind == "hour":
        what = f"happened from {label}"
    elif kind == "light":
        what = f"happened {label}"
    else:
        what = f"involved a {label}"
    if every:
        return f"All {of} bike crashes {e(what)}."
    return f"Of the {of} bike crashes, {count} {e(what)}."


def _summary(
    facts: Facts, partial: bool = False, introduced: bool = False, short: bool = False
) -> str:
    """The opening paragraph, from the facts alone: what the listed places are and why
    they matter (the crashes police recorded against what similar intersections would
    usually have), how many of them rest on too few crashes to be sure, the ones on
    children's routes to school and the largest shared pattern. ``partial``: the page shows only some of the
    places (the briefing past ``BRIEF_PLACES``), so they are "in the full report".
    It starts with what the list is and what a similar intersection is (``SIMILAR``),
    said once on the page here, so the list's own start need not repeat them
    (``_listed_rule``); ``introduced``: the page has said both already (the residents'
    opening), so it starts with the counts. ``short``: over the table of places, which
    gives each one's facts, only what the places are and why they matter (Geoff,
    2026-12-22): no names, and the definition of a similar intersection is under "How
    this list was made"."""
    held = facts.held
    entries = held.get("entries", [])
    if not entries or "city.listed_bike_crashes" not in facts.numbers:
        return ""
    city = e(str(held["city"]["name"]))
    one = len(entries) == 1
    corners = all(x.get("kind") == "corner" for x in entries)
    noun = "intersection" if corners else "place"
    at = (
        f"this {noun}{_corners_in(facts)}"
        if one
        else f"these {len(entries)} {noun}s{_corners_in(facts)}"
    )
    crashes = facts.value("city.listed_bike_crashes")
    lines = [
        f"Police recorded {_crashes(facts, 'city.listed_bike_crashes')} at {at} in {city}"
        f" {_span(facts)}."
    ]
    # What the list is, first (Geoff, 2026-12-20: high level up front).
    which = f"in {city} where police recorded more bike crashes than at similar intersections."
    listed = (
        f"one {noun}{_corners_in(facts)}" if one else f"{len(entries)} {noun}s{_corners_in(facts)}"
    )
    if partial and not one:
        # The page shows only some of them: the count is of all the full report lists.
        lines = [
            f"The full report lists {listed} {which}" + ("" if short else f" {SIMILAR}"),
            f"Police recorded {_crashes(facts, 'city.listed_bike_crashes')} at them"
            f" {_span(facts)}.",
        ]
    elif not introduced:
        lines = [
            f"This report lists {listed} {which}" + ("" if short else f" {SIMILAR}"),
            f"Police recorded {_crashes(facts, 'city.listed_bike_crashes')} at"
            f" {'it' if one else 'them'} {_span(facts)}.",
        ]
    if "city.listed_severe_crashes" in facts.numbers:
        severe = facts.value("city.listed_severe_crashes")
        if crashes == 1:
            lines.append(f"It was {'' if severe else 'not '}serious or fatal.")
        elif severe == 0:
            lines.append("None was serious or fatal.")
        else:
            lines.append(
                f"Of those, {facts.text('city.listed_severe_crashes')}"
                f" {'was' if severe == 1 else 'were'} serious or fatal."
            )
    # The figure for similar intersections is the sum over the listed places, over the
    # same years as their crash count, so it is said as a total.
    given = nv.writer_input(held, {})["numbers"].get("city.listed_typical_crashes")
    if given:
        usual = e(_small(str(given["text"])))
        # The site's crash model named where its figure is first given.
        lines.append(
            f"By the site's crash model, a similar intersection would usually have {usual}"
            " over the same years."
            if one and corners
            else "By the site's crash model, similar intersections would usually have"
            f" {usual} bike crashes in total over the same years."
        )
    if short:
        n, severe = (
            facts.value(k) if k in facts.numbers else 0
            for k in ("city.listed_bike_crashes", "city.listed_severe_crashes")
        )
        usual = (
            f" Similar intersections would usually have {e(str(given['text']))} in total."
            if given
            else ""
        )
        lines = [
            *([] if introduced else [lines[0]]),
            f"Police recorded {_crashes(facts, 'city.listed_bike_crashes')} at"
            f" {'it' if one else 'them'} {_span(facts)}."
            + (
                ""
                if not severe
                else " It was serious or fatal."
                if n == 1
                else f" Of those, {facts.text('city.listed_severe_crashes')}"
                f" {'was' if severe == 1 else 'were'} serious or fatal."
            )
            + usual,
        ]
        return " ".join(x for x in [*lines, _few_said_all(facts)] if x)
    lines.append(_few_said_all(facts))
    kids = [x for x in entries if x["id"] in set(nv.children_first(held))]
    names = e(_and([str(x["name"]) for x in kids])) if kids else ""

    def routes(through: str) -> str:
        # Modeled trips, not children seen there: "estimated" comes before the number (#304).
        return (
            "The walking or cycling routes to school of an estimated"
            f" {facts_module.HEAVY_SCHOOL_TRIPS} or more students pass through {through} every"
            " school day. These routes are modeled, not counted."
        )

    if kids and one:
        lines.append(f"It is on an estimated busy school route. {routes('it')}")
    elif kids and len(kids) == len(entries):
        # The noun said, as a sentence on too few crashes ("They are listed after the
        # others.") can come just before.
        every = "Both" if len(entries) == 2 else f"All {len(entries)}"
        lines.append(
            f"{every} {noun}s are on estimated busy school routes. {routes('each of them')}"
        )
    elif len(kids) == 1:
        # "One of the 3 intersections", not "One of them": "them" could read as the
        # places with too few crashes, named just before (review RW-01).
        lines.append(
            f"One of the {len(entries)} {noun}s, {names}, is on an estimated busy school route."
            f" {routes('it')}"
        )
    elif kids:
        # A long list of names is cut to the first few, counted: the places list marks
        # each one (Geoff, 2026-12-19: 17 names in one sentence did not read). The count
        # does not open the sentence ("Of the 10 places, 6 are ...").
        first = e(_and([str(x["name"]) for x in kids[:NAMED]]))
        of = f"Of the {len(entries)} {noun}s, {len(kids)} are on estimated busy school routes"
        lines.append(f"{of}: {names}." if len(kids) <= NAMED + 1 else f"{of}, among them {first}.")
        lines[-1] += f" {routes('each of them')}"
    elif held.get("route_studies"):
        # Said once here and once in the limits, not at each place (Geoff, 2026-12-19).
        lines.append("The route figures in this report are estimates: modeled, not counted.")
    lines.append(_shared(facts))
    return " ".join(x for x in lines if x)


def _few_count(facts: Facts) -> int:
    """How many of the listed intersections rest on too few crashes to be sure (the
    facts' ``city.listed_few``; else counted from the corners)."""
    if "city.listed_few" in facts.numbers:
        return int(facts.value("city.listed_few"))
    return sum(
        bool(c.get("few")) for x in facts.held.get("entries", []) for c in x.get("corners") or []
    )


def _few_said_all(facts: Facts) -> str:
    """The opening's word on the listed intersections that rest on too few crashes to be
    sure, so the list is not all read as strong evidence: "At 8 of the 10 intersections,
    police recorded only 2 bike crashes or fewer each: too few to be sure. They are listed
    after the others." Nothing where none does."""
    few = _few_count(facts)
    if not few:
        return ""
    entries = facts.held.get("entries", [])
    total = int(facts.value("city.listed")) if "city.listed" in facts.numbers else few
    counts = _few_crashes(facts)
    many = (
        f"only {counts[0]} bike crash{'' if counts[0] == 1 else 'es'}"
        if counts and len(set(counts)) == 1
        else f"only {facts_module.FEW} bike crashes or fewer"
    )
    if total == 1:
        return f"It had {many}: too few to be sure."
    # Not led by a bare count: "At 8 of the 10 intersections, police recorded ...".
    if few == total:
        return (
            f"{'Both' if total == 2 else f'All {total}'} intersections had {many} each: too"
            " few to be sure."
        )
    # "Listed after the others" only where it is so: a group of intersections on one
    # street takes its best corner's place, so one of them can be listed earlier.
    flags = [_few_place(x) for x in entries]
    after = all(f in ("all", "none") for f in flags) and flags == sorted(
        flags, key=lambda f: f == "all"
    )
    them = (" It is" if few == 1 else " They are") + " listed after the others." if after else ""
    return (
        f"At {few} of the {total} intersections, police recorded {many}"
        f"{'' if few == 1 else ' each'}: too few to be sure.{them}"
    )


def _few_place(entry: Mapping[str, Any]) -> str:
    """Whether "all", "some" or "none" of a place's corners rest on too few crashes."""
    few = [bool(c.get("few")) for c in entry.get("corners") or []]
    return "all" if few and all(few) else "some" if any(few) else "none"


def _few_crashes(facts: Facts) -> list[int]:
    """The bike crashes at each listed intersection that rests on too few to be sure."""
    found = []
    for x in facts.held.get("entries", []):
        for c in x.get("corners") or []:
            if not c.get("few"):
                continue
            f = c.get("figures") or (x["figures"] if len(x["corners"]) == 1 else {})
            if f.get("bike_crashes") in facts.numbers:
                found.append(int(facts.value(f["bike_crashes"])))
    return found


def on_line_count(facts: Facts) -> str:
    """A paragraph of its own, after the opening whichever wrote it (CL-03): how many of the
    listed places have a corner on the city's boundary, and the neighbours named across it,
    not tied to any one place (CL-02); "" for none (Geoff, 2026-12-11)."""
    entries = facts.held.get("entries", [])
    on = [x for x in entries if any(c.get("on_city_line") for c in x.get("corners") or [x])]
    if not on:
        return ""
    # CL-02: only the cities across the line at every place counted, so "with" holds
    # for each of them; none shared by all, and the count goes without names.
    across = sorted(
        set.intersection(
            *(
                {str(n) for c in x.get("corners") or [x] for n in c.get("shared_with") or []}
                for x in on
            )
        )
    )
    where = _boundary(e(_and(across)) if across else "")
    if len(across) == 1:
        both = "both cities"
    elif across:
        both = "each of these cities"
    else:
        both = "both sides of it"
    count = (
        "The place listed is"
        if len(entries) == 1
        else f"Of the {len(entries)} places, {len(on)} {'are' if len(on) != 1 else 'is'}"
    )
    change = "Changes there" if len(on) != 1 else "A change there"
    return f'<p class="line">{count} {where}. {change} may need work from {both}.</p>'


def _defined(told: Mapping[str, Any], lead: str) -> bool:
    """Whether the opening, ``lead``, is the template's (``_summary``), which says what
    the list is and what a similar intersection is; a written one may not."""
    return bool(lead) and not told.get("summary")


def _lead_paragraph(facts: Facts, told: Mapping[str, Any], partial: bool = False) -> str:
    """The opening paragraph: the checked written one where there is one, else the
    template's (``_summary``); "" when the facts give neither."""
    if told.get("summary"):
        return f'<p class="lead written">{_written(told["summary"], told.get("plans", {}))}</p>'
    opening = _summary(facts, partial, short=True)
    return f'<p class="lead">{opening}</p>' if opening else ""


def sources_line(
    credits: Sequence[str], links: Mapping[str, Sequence[tuple[str, str]]] | None = None
) -> str:
    """The Sources line: each credit, then where to find it (``links``, by credit: the
    site's ``SOURCE_LINKS``), its address written out so a printed copy can be followed."""
    said = []
    for credit in credits:
        where = ", ".join(
            f'<a href="{e(url)}">{e(_bare(url))}</a>' for _, url in (links or {}).get(credit, ())
        )
        said.append(e(credit) + (f" ({where})" if where else ""))
    return " · ".join(said)


def _bare(url: str) -> str:
    """An address as it is read aloud or printed: no scheme, ``www.`` or closing slash."""
    return re.sub(r"^https?://(www\.)?", "", url).rstrip("/")


# A report's code opens the city's page on the site: the report itself is private, with no
# public address.
CITY_CODE = "City page, with the crash map"


def qr(url: str, caption: str) -> str:
    """On paper only, at the top right of a report's band: a QR code for ``url`` with
    ``caption`` and the address written out under it, for a phone to open the page the
    reader would otherwise type. Hidden on screen, where the page is already open or a
    link away."""
    code = segno.make(url, error="m").svg_inline(border=2, omitsize=True, dark="#000", light="#fff")
    # The address breaks only after a slash, never at a hyphen in a city's name.
    written = "/<wbr>".join(f'<span class="nowrap">{e(p)}</span>' for p in _bare(url).split("/"))
    return (
        f'<figure class="qr" role="img" aria-label="QR code for {e(_bare(url))}">{code}'
        f"<figcaption>{e(caption)}<br>{written}</figcaption></figure>"
    )


def write_to(contact: str) -> str:
    """A sentence asking readers to write to ``contact``, with a link, when it is an email
    address; else nothing."""
    if not EMAIL.fullmatch(contact):
        return ""
    return f' Write to <a href="mailto:{e(contact)}">{e(contact)}</a>.'


def draft_note(contact: str | None) -> str:
    """While the reports are drafts (``contact`` given, even empty): a notice under the
    opening band asking readers what is unclear, missing or wrong, with the address to
    write to when ``contact`` is an email address (the site's ``contact``)."""
    if contact is None:
        return ""
    return (
        '<p class="warn draft-note"><span><strong>Draft for comment.</strong> This report is'
        f" new and may change. Tell us what is unclear, missing or wrong.{write_to(contact)}"
        "</span></p>"
    )


def body(
    held: Mapping[str, Any],
    built: str,
    pictures: Mapping[str, str] | None = None,
    has_routes: bool = False,
    credits: Sequence[str] | None = None,
    narrative: Mapping[str, Any] | None = None,
    briefing_link: str = "",
    draft: str | None = None,
    links: Mapping[str, Sequence[tuple[str, str]]] | None = None,
) -> str:
    """The report's page body from the city's facts. ``pictures`` maps an entry's id to
    its picture's address beside the page; ``has_routes``: the city has a routes study,
    so the page points to the route studies' sources. ``credits``: the sources to list, by
    default the facts file's. ``narrative``: checked written passages
    (``actions.narrative.load``); each part missing from it keeps the template's words.
    ``briefing_link``: the two-page briefing's address beside the page, offered at the top
    on screen only, so the report's own print is as before. ``draft``: while the reports
    are drafts, the address to send comments to (``draft_note``). ``links``: where to find
    each credited source (``sources_line``)."""
    facts = Facts(held)
    told = narrative or {}
    plans = told.get("plans", {})
    lines = told.get("corners", {})
    summary = _lead_paragraph(facts, told)
    said = _defined(told, summary)
    city = e(held["city"]["name"])
    entries = held["entries"]
    names = {x["id"]: str(x["place"]) for x in entries}
    short = (
        f'<p class="sub briefing-link screen">For a meeting, <a href="{e(briefing_link)}">print the'
        " two-page briefing</a>. This full report has each place's details.</p>"
        if briefing_link
        else ""
    )
    spots = {x["id"]: f"place {x['place']}" for x in entries}
    printed = _site(facts, CRASH_MAP)
    left_line = _left_line(held)
    listed = with_lead(
        facts,
        entries,
        [
            _entry(
                facts,
                x,
                pictures or {},
                f'<p class="written">{_written([lines[x["id"]]], plans)}</p>'
                if x["id"] in lines
                else "",
                lines[x["id"]].get("slots") if x["id"] in lines else None,
            )
            for x in entries
        ],
    )
    sources = sources_line(held.get("credits", []) if credits is None else credits, links)
    return (
        '<div class="report">'
        + _band(
            facts,
            '<p class="kicker">Bike safety report</p>'
            f"<h1>Bike safety in {city}: places to start</h1>"
            f'<p class="sub">Records {_through(held)} {e(held["records_through"])} · made'
            f' {e(built)} · Source: <a href="{e(SITE)}">{forwarding.NEW_HOST}</a></p>'
            f"{_headline(facts)}",
            qr(_site(facts, ""), CITY_CODE),
            pictures,
        )
        + f"{draft_note(draft)}{short}"
        + _key(summary + on_line_count(facts) + children_said(facts) + plan_summary(facts))
        + held.get("helps", {}).get("staff", "")
        + _after_heading(_steps(facts, names), told.get("next_steps", []), plans)
        # Its heading says biking: the section above is on walking too.
        + f"<h2>{LIST_HEADING}</h2>"
        + places_table(facts, entries)
        + f'<p class="map-address">Every place listed here is on the crash map:'
        f' <a href="{e(printed)}">{e(printed.removeprefix("https://"))}</a><br>'
        "How the crash model works and how it was tested:"
        f" {_methods(e(METHODS.removeprefix('https://')))}</p>"
        f'<details class="how"><summary>How this list was made</summary>'
        f"<p>{_listed_rule(facts, said)}"
        # The opening names the model where it gives its figure; the methods link is
        # under it (``map-address``).
        + (
            ""
            if said
            else " The figure for a similar intersection comes from the site's crash model"
            f" ({_methods('how it works and how it was tested')})."
        )
        + f"{_rounded_note()}</p></details>"
        f'{_plan_para(facts)}<ol class="corners">{listed}</ol>'
        f"{left_line}"
        f"{_risk(facts, names)}"
        f"{_street_list(facts)}"
        f"{_after_heading(_findings(facts, spots), told.get('routes', []), plans)}"
        f"{_changed_watching(held)}"
        f"{_limits(facts)}{scoring(facts, spots)}"
        # Reference for ``what_helps.report``, which points to it.
        f"{held.get('compared', '')}"
        f'<section class="credits"><h2>Sources</h2><p>{sources}</p>'
        + (
            "<p>The route studies' sources are listed in full on"
            f' <a href="{e(_site(facts, "index.html"))}">'
            "the city's page</a>.</p>"
            if has_routes
            else ""
        )
        + "</section></div>"
    )


# The most names a sentence lists before it counts the rest: a list one longer is given
# whole, since "and 1 more" says no less than the name.
NAMED = 3


def _left_line(held: Mapping[str, Any]) -> str:
    """The stand-out intersections below the list's cut: the stronger ones named, those
    resting on too few crashes counted, so a long list of them is not set out as the
    stronger ones' equals (WF-01). One left out because the city changed it lately is not
    said to rank below (CS-08)."""
    entries = held.get("entries", [])
    out = [x for x in held.get("left_out", []) if not x.get("watching")]
    left = [x for x in out if not x.get("weak")]
    few = len(out) - len(left)
    places = f"the {len(entries)} place{'' if len(entries) == 1 else 's'} listed"
    said = (
        f"{'These intersections' if len(left) > 1 else 'This intersection'} also had more"
        f" bike crashes than similar intersections, but ranked below {places}: "
        + e(_and([str(x["name"]) for x in left]))
        + "."
        if left
        else ""
    )
    if few:
        said += (
            f" {few} more {'intersection' if few == 1 else 'intersections'} with only"
            f" {facts_module.FEW} bike crashes or fewer, too few to be sure, ranked below"
            f" {'them' if left else places}. The site's list names"
            f" {'it' if few == 1 else 'them'}."
        )
    return f'<p class="sub">{said.strip()}</p>' if said else ""


def children_said(facts: Facts) -> str:
    """How many of the listed places' crashes had a child cyclist, where that is a third or
    more, and which places are ones for the schools' Safe Routes to School team: by number,
    as the residents' report has no list of next steps and a long one here is counted."""
    entries = facts.held["entries"]
    figures = [x["figures"] for x in entries]
    total = sum(int(facts.value(f["bike_crashes"])) for f in figures)
    child = sum(int(facts.value(f["child_crashes"])) for f in figures)
    if not total or 3 * child < total:
        return ""
    for_team = {
        k
        for s in facts.held.get("next_steps") or []
        if s.get("step") == "srts_funding"
        for k in s["for"]
    }
    places = [str(x["place"]) for x in entries if x["id"] in for_team]
    team = ""
    if len(places) == 1:
        team = (
            f" Place {places[0]} is on an estimated busy school route: bring it to the schools'"
            " Safe Routes to School team."
        )
    elif places:
        team = (
            f" Places {_and(_runs(places))} are on estimated busy school routes: bring them to"
            " the schools' Safe Routes to School team."
        )
    return (
        f"<p>A child was cycling in {child:,} of the {total:,} bike crashes at these"
        f" intersections ({round(100 * child / total)}%).{team}</p>"
    )


def _key(text: str) -> str:
    """The report's opening findings, set apart before the detail; "" without any."""
    return f'<section class="key"><h2>What this report finds</h2>{text}</section>' if text else ""


def _listed_rule(facts: Facts, said: bool = False) -> str:
    """What the list is, what a similar intersection is, how the list is ordered and the
    years its counts cover, each said once where the list starts. ``said``: the opening
    above (``_summary``) has said what the list is and what a similar intersection is,
    so the list starts with its order."""
    city = e(facts.held["city"]["name"])
    what = (
        ""
        if said
        else f"These are the places in {city} where police recorded more bike crashes than"
        f" at similar intersections. {SIMILAR} "
    )
    return (
        f"{what}{order(facts)} {_covers(facts)}".rstrip()
        + " Each place name links to the crash map there."
        + site_numbers_said(facts)
    )


def site_numbers_said(facts: Facts) -> str:
    """Where any listed place has a number on the site's crash map, one sentence after
    a space: that the numbers are the site's, or, where any differs, that the place
    says its own; else nothing. Said where each report's list starts (the residents'
    report has its own start)."""
    places = facts.held.get("entries", [])
    if not any(_site_number(p) is not None or _group_numbers(p) for p in places):
        return ""
    if any(site_differs(p) for p in places):
        return f" {SITE_NUMBERS_DIFFER}"
    return f" {SITE_NUMBERS}"


def fill(part: str, text: str) -> str:
    """One of the briefing's optional parts (``FILL``), marked so the build can cut it."""
    return f"<!--fill:{part}-->{text}<!--/fill:{part}-->" if text else ""


def instead(part: str, text: str) -> str:
    """What the briefing says in place of its optional ``part`` once that is cut: shown
    only then (``unfill`` keeps it, ``settle`` drops it while the part is kept)."""
    return f"<!--else:{part}-->{text}<!--/else:{part}-->" if text else ""


# Set while the briefing is built, so the shared pieces (``_corners_in``, ``_road_tag``)
# mark their labels there and nowhere else.
_MARKING: contextvars.ContextVar[bool] = contextvars.ContextVar("marking", default=False)


def _label(part: str, text: str, plain: str = "") -> str:
    """One of the briefing's newer labels (``LABELS``), marked to be cut as a part is,
    with what is said once it is cut (``plain``, the words the briefing had before); on
    any other page, ``text`` alone."""
    if not _MARKING.get() or not text:
        return text
    return fill(part, text) + instead(part, plain)


def unfill(page: str, part: str | None = None) -> str:
    """The briefing without its optional ``part`` (every copy of it), or without any,
    with what is said in its place (``instead``) left in, unmarked."""
    name = re.escape(part) if part else r"[a-z]+"
    page = re.sub(rf"<!--fill:({name})-->.*?<!--/fill:\1-->", "", page, flags=re.S)
    return re.sub(rf"<!--else:({name})-->(.*?)<!--/else:\1-->", r"\2", page, flags=re.S)


def settle(page: str) -> str:
    """The briefing without what is said in place of a part it still has (``instead``)."""
    for part in filled(page):
        page = re.sub(rf"<!--else:{part}-->.*?<!--/else:{part}-->", "", page, flags=re.S)
    return page


def filled(page: str) -> list[str]:
    """The optional parts in the briefing, in the order they are added (``FILL``), then
    its newer labels still in it (``LABELS``), in the order they give way."""
    marked = dict.fromkeys((*FILL, *LABELS))
    return [part for part in marked if f"<!--fill:{part}-->" in page]


def bare(page: str) -> str:
    """The briefing with every part and label it holds shown, unmarked: what it says
    with nothing cut."""
    return re.sub(r"<!--/?fill:[a-z]+-->", "", settle(page))


def plain(page: str) -> str:
    """The briefing as it always fits, for the screen: without its optional parts
    (``FILL``), with its labels kept."""
    for part in FILL:
        page = unfill(page, part)
    return settle(page)


def _brief_findings(facts: Facts, names: Mapping[str, str]) -> str:
    """The route studies' findings without the full report's scoring rules or plan notes."""
    lists = _finding_lists(facts, names, plans=False)
    if not lists:
        return ""
    return (
        '<section class="findings"><h2>What the route studies found</h2>'
        f"<p>{e(facts.held['route_findings']['rule'])} These findings come from estimated"
        " routes. They are not designs. The full report says how each is scored.</p>"
        f"{lists}</section>"
    )


def _brief_risk(facts: Facts, names: Mapping[str, str]) -> str:
    """The intersections where the model expects the most bike crashes, the first
    ``BRIEF_RISK``, each with the model's estimate for the intersection itself (never in
    the words of the figure for a similar intersection, CR-01)."""
    risky = (facts.held.get("modelled_risk") or [])[:BRIEF_RISK]
    if not risky:
        return ""
    rows = []
    for r in risky:
        link = f'<a href="{crash_link(facts, r["lat"], r["lon"], RISK_MAP, place=r)}">{e(r["name"])}</a>'
        line = f"<strong>{link}</strong>"
        numbered = r["listed"] and names.get(str(r.get("entry")))
        if numbered:
            # Not "above": past BRIEF_PLACES the place is in the full report only.
            line += f" (place {e(names[str(r['entry'])])})"
        line += f": police recorded {_crashes(facts, r['bike_crashes'])}."
        line += _risk_estimate(facts, r)
        if (r["listed"] or r["standout"]) and not numbered:
            line += " It also had more bike crashes than similar intersections."
        if r.get("city_line"):  # BF-02: as the full report says it
            line += f" {e(r['city_line'])}"
        line += _road_tag(r)
        if r.get("change_note"):  # as the full report says it; gives way in print
            line += _label("changes", _plain_change(r["change_note"]))
        rows.append(f"<li>{line}</li>")
    # The site's list gives its figures per ten years: said once, not at each line, to
    # keep the two pages.
    per = _per_said(facts, risky)
    return (
        f'<section class="risk"><h2>{_label("names", RISK_HEADING, RISK_HEADING_BEFORE)}</h2>'
        "<p>These are the intersections where the model expects the most bike crashes. Its"
        " figure for each comes from the kind of intersection it is and its own crashes, so"
        " it is not the figure for a similar intersection given above"
        # Why the site's figures differ goes with its list's name.
        f" ({_methods('how the model works')}).{_label('names', per)}</p>"
        f'<ol class="risk">{"".join(rows)}</ol></section>'
    )


def _brief_limits(facts: Facts) -> str:
    """The full report's limits, cut to what a reader of two pages must not miss."""
    return (
        '<section class="limits"><h2>Limits</h2><ul>'
        f"{_recorded(facts)}"
        "<li>Places are compared with others in the city only. The figure for a similar"
        " intersection comes from the site's crash model"
        f" ({_methods('how it works and how it was tested')}).</li>"
        "<li>The suggested next steps are questions to ask, not designs. What each place"
        " needs is for the city's engineers to decide.</li></ul></section>"
    )


def briefing(
    held: Mapping[str, Any],
    built: str,
    credits: Sequence[str] | None = None,
    narrative: Mapping[str, Any] | None = None,
    notes: Sequence[str] = (),
    draft: str | None = None,
    pictures: Mapping[str, str] | None = None,
    details: bool = True,
    links: Mapping[str, Sequence[tuple[str, str]]] | None = None,
) -> str:
    """The two-page briefing (#303): the full report's opening, its places with their
    counts (at most ``BRIEF_PLACES``), its next steps, the limits a reader must see and
    the sources, with the full report and the crash map named for the rest. ``notes``:
    the city's warnings of falls in police reporting, if given (the site's build gives
    none: it puts the one caution block every report carries in the page,
    ``build.with_caution``). ``draft``: as for ``body``. Where there is room, it also has the parts
    in ``FILL``, each marked (``fill``): the route studies' findings
    and the model's riskiest corners, which the next steps name; the map at the
    top (from ``pictures``, as for ``body``); each place's page in the city's plan (only
    with ``details``); and what
    the crashes share. The build cuts them, last first, until it prints on two pages.
    ``links``: as for ``body``. The newer labels (``LABELS``) are marked as parts are, so
    the build can cut them, in their order, before any part."""
    token = _MARKING.set(True)
    try:
        return _briefing(held, built, credits, narrative, notes, draft, pictures, details, links)
    finally:
        _MARKING.reset(token)


def _briefing(
    held: Mapping[str, Any],
    built: str,
    credits: Sequence[str] | None = None,
    narrative: Mapping[str, Any] | None = None,
    notes: Sequence[str] = (),
    draft: str | None = None,
    pictures: Mapping[str, str] | None = None,
    details: bool = True,
    links: Mapping[str, Sequence[tuple[str, str]]] | None = None,
) -> str:
    """``briefing``'s page, with its labels marked."""

    facts = Facts(held)
    told = narrative or {}
    city = e(held["city"]["name"])
    entries = held["entries"]
    names = {x["id"]: str(x["place"]) for x in entries}
    # The findings name places as the full report's do: "place 2".
    spots = {x["id"]: f"place {x['place']}" for x in entries}
    shown, rest = entries[:BRIEF_PLACES], len(entries) - BRIEF_PLACES
    more = (
        f'<p class="sub">{rest} more place{"" if rest == 1 else "s"} in the full report.</p>'
        if rest > 0
        else ""
    )
    cut = f" {CHANCE_CUT}," if any(_chance(x) for x in shown) else ""
    # A change note cut from the risky list stays findable in the full report, said only
    # where one was cut: inside the risky list's part, so it goes when that list does.
    noted = any(r.get("change_note") for r in (held.get("modelled_risk") or [])[:BRIEF_RISK])
    cut += fill("risk", instead("changes", f" {CHANGES_CUT},")) if noted else ""
    lead = _lead_paragraph(facts, told, rest > 0)
    reporting = "".join(f'<p class="reporting">{e(note)}</p>' for note in notes)
    # The full report is private, so its name is given and no address (a public one would
    # open nothing); the crash map is on the site.
    printed = _site(facts, CRASH_MAP)
    sources = sources_line(held.get("credits", []) if credits is None else credits, links)
    # The map numbers may be cut to fit (``placenotes``): then the full report has them.
    rule = _listed_rule(facts, _defined(told, lead)).replace(
        SITE_NUMBERS_DIFFER,
        fill("placenotes", SITE_NUMBERS_DIFFER) + instead("placenotes", SITE_NUMBERS_FULL),
    )
    return (
        '<div class="report briefing">'
        + _band(
            facts,
            '<p class="kicker">Bike safety briefing · two pages</p>'
            f"<h1>Bike safety in {city}: places to start</h1>"
            f'<p class="sub">Records {_through(held)} {e(held["records_through"])} · made'
            f' {e(built)} · Source: <a href="{e(SITE)}">{forwarding.NEW_HOST}</a></p>'
            f"{_headline(facts, rest > 0)}",
            qr(_site(facts, ""), CITY_CODE),
            pictures,
            cut=True,
        )
        + f"{draft_note(draft)}"
        # On screen, the full report a click away, as it offers this briefing; on paper
        # its address is at the end.
        '<p class="sub briefing-link screen">For each place in detail, with its picture, the'
        " city's plans and the estimated walking and cycling routes,"
        ' <a href="index.html">read the full report</a>.</p>'
        + _key(lead + on_line_count(facts))
        + f"{reporting}"
        f"<h2>{_label('names', LIST_HEADING, LIST_HEADING_BEFORE)}</h2>"
        f'<details class="how"><summary>How this list was made</summary>'
        f"<p>{rule}</p></details>"
        # The table in place of the cards, which left no room for both on two pages
        # (Geoff, 2026-12-22): the full report has each place's picture and details.
         + places_table(facts, shown, detail=False, plans=details) + f"{more}"
        f"{fill('helps', held.get('helps', {}).get('briefing', ''))}"
        f"{fill('patterns', _patterns(facts, rest > 0))}"
        f"{fill('findings', _brief_findings(facts, spots))}"
        f"{fill('risk', _brief_risk(facts, names))}"
        f"{_steps(facts, names, brief=True)}{_brief_limits(facts)}"
        f'<p class="map-address">Each place\'s details,{cut} estimated routes and plans'
        " are in the full report.<br>"
        f'The crash map: <a href="{e(printed)}">{e(printed.removeprefix("https://"))}</a></p>'
        f'<section class="credits"><h2>Sources</h2><p>{sources}</p></section></div>'
    )
