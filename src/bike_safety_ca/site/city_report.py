"""A city's printable report of its priority corners, at ``<city>/report/``.

The page is written from the city's facts (``bike_safety_ca.actions.facts``) and
nothing else: every number on it is a figure the facts file holds, in that file's
words, so the page and the file can be checked against each other. No language
model writes any of it. The full report runs to several printed pages; beside it, the
two-page briefing (``briefing``) is the one to print for a meeting (#303). The check
against the city's own plan (``actions.plan_check``) is internal and never shown here.
"""

from __future__ import annotations

import math
import re
from collections.abc import Mapping, Sequence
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

ZOOM = 18  # the crash map's zoom for a corner's picture: the corner and its approaches
# How wide a corridor's corners may spread on the crash map, in CSS pixels: a phone's
# map (about 390 px) less a margin, so its link shows them all.
STRETCH_PX = 330
PICTURE = (240, 180)  # a corner's picture on the page, in CSS pixels
WINDOW = "480,360"  # the browser window the picture is taken in
KINDS = {
    "school": "schools",
    "downtown": "downtown",
    "station": "stations",
    "other": "other destinations",
}
PATTERNS = facts_module.SHOWN_PATTERNS  # listed, most widely shared first; the rest counted
# Links are full addresses on the published site, so they work in a saved PDF. The crash
# map opens on its stand-out corners, the layer every listed place comes from.
SITE = "https://bikesafetyca.org"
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
BRIEF_RISK = 5  # the model's riskiest corners the briefing lists, when there is room
# The briefing's optional parts, in the order they are added while it still prints on
# two pages: each is wrapped in a marked comment pair, and the build cuts the last one
# left until the print fits (``site.build.print_briefing``).
FILL = ("watch", "findings", "risk", "details", "pictures", "patterns")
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
    return f"{SITE}/{facts.held['city']['id']}/{path}"


def crash_link(
    facts: Facts,
    lat: float,
    lon: float,
    page: str = CRASH_MAP,
    place: Mapping[str, Any] | None = None,
    zoom: int = ZOOM,
) -> str:
    """The crash map on the published site, at a place, with stand-out corners shown
    (or with ``page``'s view, such as the risky intersections), and with the margin
    beyond the city line where ``place`` has crashes counted there (``area``)."""
    wide = area(place) if place is not None else ""
    if wide:
        page += ("&" if "?" in page else "?") + wide
    return e(_site(facts, page) + view(lat, lon, zoom))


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


def _period(period: Mapping[str, Any]) -> str:
    start, end = period.get("from"), period.get("before")
    if start and end:
        return f"{_month(start)} to before {_month(end)}"
    if end:
        return f"before {_month(end)}"
    return f"from {_month(start)}"


def _counted(period: Mapping[str, Any]) -> str:
    """Which months a period's count covers, when not all of it."""
    covered = str(period.get("covered", ""))
    found = re.fullmatch(r"(\d{4}-\d{2}) to (\d{4}-\d{2}) only", covered)
    if found:
        return f" (records {_month(found.group(1))} to {_month(found.group(2))})"
    if covered == "unknown":
        return " (months covered unknown)"
    return ""


def _crashes(facts: Facts, n: str) -> str:
    """One crash or several, in the facts' words."""
    return f"{facts.text(n)} bike crash{'' if facts.value(n) == 1 else 'es'}"


def _redesign(facts: Facts, record: Mapping[str, Any]) -> str:
    changes = "; ".join(
        f"{_month(c['month'])} ({'confirmed' if c['cutoff'] == 'confirmed' else 'planned date'}):"
        f' {e(c["label"])} <a href="{e(c["source"])}">Source</a>'
        for c in record["changes"]
    )
    periods = []
    for period in record["periods"]:
        if period.get("covered") == "none" or "crashes" not in period:
            periods.append(f"{_period(period)}: no records")
        else:
            periods.append(
                f"{_period(period)}: {_crashes(facts, period['crashes'])}{_counted(period)}"
            )
    planned = any(c["cutoff"] == "planned" for c in record["changes"])
    return (
        f'<div class="redesign"><p><strong>Changed recently.</strong> {e(record["what"])}'
        f" {changes}</p><p>Recorded at {e(record['corner'])}: "
        + "; ".join(periods)
        + ". Too few crashes to tell whether the changes made a difference."
        + (
            " A planned date is when the work was meant to be done, not a confirmed finish."
            if planned
            else ""
        )
        + f"</p>{_since(record)}</div>"
    )


def _years(facts: Facts) -> str:
    """ "2015–Nov 2026": the ranking's years, which every corner's count covers, ending at
    the month the records reach when that is in them."""
    if "city.first_year" not in facts.numbers or "city.last_year" not in facts.numbers:
        return e(str(facts.held.get("years", "")))
    last = facts.text("city.last_year")
    through = str(facts.held.get("records_through") or "")
    end = f"{through.split()[0][:3]} {last}" if through.endswith(last) and " " in through else last
    # A last month the records hold only part of says so wherever the years are given,
    # so a line copied on its own does not read as a whole month (CR-14).
    if end != last and facts.held.get("records_partial"):
        end = f"part of {end}"
    return f"{facts.text('city.first_year')}–{e(end)}"


def _through(held: Mapping[str, Any]) -> str:
    """ "through" a month the records cover in full, "into" one they hold only part of."""
    return "into" if held.get("records_partial") else "through"


def order(facts: Facts) -> str:
    """How the list is ordered, said where it starts, and who counts as a child cyclist
    (CR-11): "most first" alone read as most crashes, and a place with fewer crashes can
    come first."""
    weight = f"{facts_module.SEVERE_WEIGHT:g}"
    line = (
        "They are in order of their extra bike crashes (recorded minus typical), plus"
        f" {'one' if weight == '1' else weight} for each serious or fatal crash, so a place"
        " with fewer crashes can come before one with more."
    )
    # A place listed for a group of corners takes the place of its highest-ranked
    # corner, not of its own totals (RW-01).
    if any(x.get("kind") == "corridor" for x in facts.held.get("entries", [])):
        line += " A group of corners along one street is placed by its highest-ranked corner."
    age = facts.held.get("child_max_age")
    if isinstance(age, int) and not isinstance(age, bool):
        line += f" A child cyclist is one aged {age} or under."
    return line


def _rounded_note() -> str:
    """Rounded figures need not add up to a total, which is taken before rounding (CR-15)."""
    return " Totals are added before rounding, so the rounded figures may not add up exactly."


def _lead(facts: Facts, crashes: str, typical: str | None, like: str, more: str = "") -> str:
    """ "6 bike crashes in 2015–Nov 2026; a corner like this would typically see about
    1.2": the count recorded and the model's typical count over the same years. ``more``
    follows the count (", 1 with a child cyclist")."""
    line = f"{_crashes(facts, crashes)} in {_years(facts)}{more}"
    if typical is not None:
        line += f"; {like} would typically see {facts.text(typical)}"
    return line


def _since(record: Mapping[str, Any]) -> str:
    """The crashes recorded since the first change, one a line: month, severity, kind."""
    since = record.get("since")
    if since is None:  # the records do not reach the first change
        return ""
    first = _month(since["from"])
    if not since["crashes"]:
        # Only where the records' months are known to reach the period.
        return f"<p>No bike crash recorded there since {first}.</p>" if since["known"] else ""
    rows = "".join(
        f"<li>{_month(c['month'])}: {e(c['severity'])}"
        + (f", {e(c['kind'])}" if c["kind"] else "")
        + "</li>"
        for c in since["crashes"]
    )
    return f'<p>Recorded since {first}:</p><ul class="since">{rows}</ul>{_after_all(record)}'


def _after_all(record: Mapping[str, Any]) -> str:
    """Whether every crash since came after the last change too, said plainly when there
    was more than one change; a planned last change counts from when it was likely done
    by, if the sources say, else from its planned month."""
    changes, crashes = record.get("changes", []), record["since"]["crashes"]
    if len(changes) < 2:
        return ""
    last = changes[-1]
    end = last.get("likely_done_by") or last["month"]
    # After a stated finish month means the month after it; a planned month alone is
    # when the change starts, so a crash in it counts as after.
    if not all(
        c["month"] > end if last.get("likely_done_by") else c["month"] >= end for c in crashes
    ):
        return ""
    who = "It" if len(crashes) == 1 else "Both" if len(crashes) == 2 else "All of them"
    what = "both changes" if len(changes) == 2 else "every change"
    if last["cutoff"] != "planned":
        return f"<p>{who} came after {what}.</p>"
    # A planned last change is not known to be done, so the crashes are placed against
    # its dates only, never said to come after it (CR-04).
    were = "was" if len(crashes) == 1 else "were"
    if last.get("likely_done_by"):
        line = (
            f"{who} {were} recorded after {_month(end)}, by when the last change was likely"
            " finished; its finish is not confirmed"
        )
    else:
        line = (
            f"{who} {were} recorded in or after {_month(end)}, the last change's planned"
            " date; when it was finished is not confirmed"
        )
    return f"<p>{line}.</p>"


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


def _figures(
    facts: Facts,
    entry: Mapping[str, Any],
    written: str = "",
    slots: Sequence[str] | None = None,
) -> str:
    """The counts as figures and the lead line; under a written passage, only what the
    passage leaves out of the lead: the typical count and the shared conflict. A
    passage written with slots gives a figure only through its slot (``slots``), whose
    label says what it counts; an older passage is read for it."""
    f = entry["figures"]
    # The counts as a row of figures, the most severe marked; the words follow.
    stats = [
        f"<li><b>{facts.text(f['bike_crashes'])}</b>"
        f" bike crash{'' if facts.value(f['bike_crashes']) == 1 else 'es'}</li>",
        f"<li><b>{facts.text(f['injury_crashes'])}</b> with injuries</li>",
    ]
    if facts.value(f["severe_crashes"]):
        stats.append(
            f'<li class="sev"><b>{facts.text(f["severe_crashes"])}</b> serious or fatal</li>'
        )
    if facts.value(f["child_crashes"]):
        stats.append(f"<li><b>{facts.text(f['child_crashes'])}</b> with a child cyclist</li>")
    # One lead: the count over the ranking's years, and what the model expects there.
    like = "corners like these together" if entry["kind"] == "corridor" else "a corner like this"
    line = _lead(facts, f["bike_crashes"], f.get("typical_crashes"), like) + "."
    shared = entry.get("shared_conflict")
    if shared:
        line += f" {facts.text(shared['crashes'])} of them involved a {e(shared['conflict'])}."
    if written:
        typical = f.get("typical_crashes")
        parts = []
        if typical is not None and not (
            typical in slots
            if slots is not None
            else _typical_given(written, facts.text(typical), facts.value(typical))
        ):
            parts.append(
                f"{like[0].upper()}{like[1:]} would typically see {facts.text(typical)}"
                f" in {_years(facts)}."
            )
        if shared and not (
            shared["crashes"] in slots
            if slots is not None
            else _says(
                written, facts.text(shared["crashes"]), re.escape(e(str(shared["conflict"])))
            )
        ):
            parts.append(
                f"{facts.text(shared['crashes'])} of the bike crashes involved a"
                f" {e(shared['conflict'])}."
            )
        line = " ".join(parts)
    return f'<ul class="stats">{"".join(stats)}</ul>' + (f"<p>{line}</p>" if line else "")


def _school(name: str) -> str:
    """A school as the route line names it: "Almond Elementary" for "Almond Elementary
    School"."""
    short = name.removesuffix(" School")
    return short if short.strip() else name


def _school_badge(facts: Facts, routes: Mapping[str, Any]) -> str:
    """The words "High estimated school travel.", in bold, linking to the route map that
    shows the most of the corner's school trips where there is one."""
    shown = routes.get("school_map")
    url = routes_link(facts, shown, "") if shown else ""
    # The words themselves link to the map, with no extra phrase (Geoff, 2026-12-11).
    badge = "High estimated school travel."
    return f"<strong>{f'<a href="{url}">{badge}</a>' if url else badge}</strong>"


def _by_children(facts: Facts, routes: Mapping[str, Any]) -> str:
    """The badge for a corner with high estimated school travel, with its school-trip
    count and a link to the route map that shows the most of those trips there (Geoff,
    2026-12-11). The trips are modeled, so the badge says "estimated" before the count
    and never that children were seen there (#304)."""
    # A corridor's count is one corner's, named (RRF-03).
    at = f" at {e(routes['school_corner'])}" if routes.get("school_corner") else ""
    return (
        f"{_school_badge(facts, routes)} An estimated {facts.text(routes['school_trips'])}"
        f" walking and cycling trips to school a school day{at} (modeled, not counted)."
    )


def _shown_trips(facts: Facts, key: str | None) -> bool:
    """Whether a modeled trip count is one a report gives: ``SHOWN_TRIPS`` a day or more.
    Fewer is a family or two's routes, within the model's noise (Geoff, 2026-12-14)."""
    return bool(key) and facts.value(key) >= facts_module.SHOWN_TRIPS


def _trips_once(
    facts: Facts,
    place: Mapping[str, Any],
    routes: Mapping[str, Any],
    schools: bool = True,
    by_total: bool = False,
) -> str | None:
    """A place's modeled trips said once, school trips as a part of all of them, where
    both are counted at the same corner and the school count is one the facts hold:
    "236 trips in all ..., 232 of them to school", rather than a sentence for each that
    reads as one figure said twice (Geoff, 2026-12-13). The school-travel badge leads it
    when it applies; ``schools`` adds the schools those routes go to. None where the
    two cannot be put together, so the caller says each on its own."""
    kinds = place.get("destination_kinds") or []
    if not _shown_trips(facts, place.get("trips")) or "school" not in kinds:
        return None
    modes = [
        (routes[k], word)
        for k, word in (("school_walk_trips", "walking"), ("school_bike_trips", "cycling"))
        if routes.get(k)
    ]
    if not modes:
        return None
    # A corridor counts each at a corner it names, not always the same one (RRF-03): put
    # together only when both are one corner's, and the school count is within the total.
    if place.get("trips_corner") != routes.get("school_corner"):
        return None
    if any(facts.value(k) > facts.value(place["trips"]) for k, _ in modes) or (
        routes.get("school_trips")
        and facts.value(routes["school_trips"]) > facts.value(place["trips"])
    ):
        return None
    badge = f"{_school_badge(facts, routes)} " if routes.get("heavy_children") else ""
    # A corridor's schools are its corners' together, not the counted corner's
    # (``facts._school_facts``), so they are said apart, by ``_routes`` (TO-02).
    named = routes.get("schools") if schools and place.get("kind") != "corridor" else None
    on = f", on routes to {e(_and([_school(x) for x in named]))}" if named else ""
    if kinds == ["school"] and by_total:
        # A list ordered by the trips in all (the places to watch) shows that figure, the
        # one it is ordered by, alone: the school count is the same trips by another count
        # (Geoff, 2026-12-13).
        return (
            f"{badge}An estimated {facts.text(place['trips'])} walking and cycling trips in all"
            " pass through each day on modeled routes to schools (modeled, not counted)."
        )
    if kinds == ["school"]:
        # Where schools are all that was studied, the trips in all are the school trips
        # by another count ("92 in all, 90 to school"): the school figure alone.
        at = f" {e(routes['school_corner'])}" if routes.get("school_corner") else ""
        split = " and ".join(f"{facts.text(k)} {word}" for k, word in modes)
        # The total and its parts where both modes are counted; else the one mode's count
        # (which is the total), or the two without a total the facts hold.
        if routes.get("school_trips") and len(modes) > 1:
            said, then = facts.text(routes["school_trips"]), f", {split}"
        else:
            said, then = split, ""
        return (
            f"{badge}An estimated {said} trips to school pass through{at} each school"
            f" day{then}{on} (modeled, not counted)."
        )
    if routes.get("school_trips"):
        school = routes["school_trips"]
        split = " and ".join(f"{facts.text(k)} {word}" for k, word in modes)
        part = f"{facts.text(school)} of them to school" + (f" ({split})" if len(modes) > 1 else "")
    elif len(modes) == 1:
        school, word = modes[0]
        part = f"{facts.text(school)} of them {word} trips to school"
    else:
        return None  # two modes without their sum in the facts: never printed from here
    to = _and([KINDS.get(k, k) for k in kinds])
    where = f" {e(place['trips_corner'])}" if place.get("trips_corner") else ""
    return (
        badge + f"An estimated {facts.text(place['trips'])} walking and cycling trips in all pass"
        f" through{where} each day on modeled routes to {e(to)}, {part}{on} (modeled, not counted)."
    )


def _routes(facts: Facts, entry: Mapping[str, Any]) -> str:
    routes = entry.get("routes") or {}
    out = []
    once = _trips_once(facts, entry, routes)
    if once:
        out.append(once)
        if entry.get("kind") == "corridor" and routes.get("schools"):
            # The corridor's schools are its corners' together, so said of them all (TO-02).
            out.append(
                f"Its corners are on routes to {e(_and([_school(x) for x in routes['schools']]))}."
            )
    elif routes.get("heavy_children"):
        out.append(_by_children(facts, routes))
    if _shown_trips(facts, entry.get("trips")) and not once:
        # The destinations studied there, as for a place to watch (CR-02); older facts
        # without them keep the general words.
        kinds = entry.get("destination_kinds")
        to = _and([KINDS.get(k, k) for k in kinds]) if kinds else "schools and other destinations"
        # A corridor's count is its busiest corner's, named (RRF-03).
        where = f" {e(entry['trips_corner'])}" if entry.get("trips_corner") else ""
        out.append(
            f"An estimated {facts.text(entry['trips'])} walking and cycling trips in all pass"
            f" through{where} each day on modeled routes to {e(to)} (modeled, not counted)."
        )
    if routes.get("schools") and not once:
        line = f"On routes to {e(_and([_school(x) for x in routes['schools']]))}."
        trips = [
            f"{facts.text(routes[k])} {mode}"
            for k, mode in (("school_walk_trips", "walking"), ("school_bike_trips", "cycling"))
            if routes.get(k)
        ]
        if trips:
            where = f" {e(routes['school_corner'])}" if routes.get("school_corner") else ""
            line += (
                f" An estimated {' and '.join(trips)} trips to school pass through{where} each"
                " school day (modeled, not counted)."
            )
        out.append(line)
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
    for place in kept:
        out.append(_found(_place(facts, place), place))
    for barrier in routes.get("barriers", []):
        out.append(_found(_barrier(facts, barrier), barrier))
    return "".join(f'<p class="routes">{line}</p>' for line in out)


def _found(text: str, item: Mapping[str, Any]) -> str:
    """A route study's finding under a corner, starting with what was found and naming
    the study after it: "A hard crossing at ... (Los Altos schools route study)"."""
    lead = f"{_study(item)} "
    if not item.get("study") or not text.startswith(lead):
        return text
    return f"{_finding_first(text[len(lead) :])} ({e(str(item['study']))} route study)"


def _study(item: Mapping[str, Any]) -> str:
    return f"The route study {e(str(item['study']))}" if item.get("study") else "The route study"


def _already(facts: Facts, item: Mapping[str, Any]) -> str:
    """Where a route study points to a crossing that OpenStreetMap already shows."""
    if not item.get("already") or not facts.held.get("osm_facilities"):
        return ""
    return (
        f" OpenStreetMap ({_as_of(facts)}) already maps {_and(_crossing(item['existing']))}"
        " there: check on site what the finding still asks for."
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
        # A study's "Crossing of Bush Street" reads "a hard crossing of Bush Street", not
        # "a hard crossing at Crossing of Bush Street" (CR-10).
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
    face (the findings section says what a hard crossing is). Where OpenStreetMap maps a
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
        "walk": "people walking",
        "bike": "people cycling",
        "both": "people walking and cycling",
    }.get(str(place.get("mode")), "people")
    line = f"{_study(place)} finds a hard crossing{where}"
    if reasons:
        line += f": {who} {f'across {e(road)}' if road else 'here'} face {e(_and(reasons))}"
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
            else f". OpenStreetMap ({_as_of(facts)}) maps {found} there{beacons}: check on site"
        )
    elif none:
        line += f"{'; and' if reasons else ':'} no marked crosswalk on the map"
    return line + f".{_people(facts, place)}{'' if mapped else _already(facts, place)}"


def _people(facts: Facts, place: Mapping[str, Any]) -> str:
    """How many people's modeled routes use a priority place, where the facts say."""
    # A count under SHOWN_TRIPS is a family or two's routes: the finding is given, the
    # number is not (Geoff, 2026-12-14).
    modes = place.get("modes")
    if modes:
        said = [
            f"about {facts.text(modes[m])} people's modeled {word} routes"
            for m, word in (("walk", "walking"), ("bike", "cycling"))
            if modes.get(m) and facts.value(modes[m]) >= facts_module.SHOWN_TRIPS
        ]
        return f" It is on {_and(said)}." if said else ""
    if not place.get("people") or facts.value(place["people"]) < facts_module.SHOWN_TRIPS:
        return ""
    return f" It is on about {facts.text(place['people'])} people's modeled routes."


def _hard_street(facts: Facts, place: Mapping[str, Any], words: str, why: str) -> str:
    """A route study's priority street in plain words, parallel to a hard crossing: where
    it is ("Main Street (First Avenue to Second Avenue)") and what people face along it
    (the findings section says what a hard street is)."""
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
    line = f"{_study(place)} finds a hard street{f' for {mode}' if mode else ''}"
    if at:
        line += f" on {at}" if named else f" {at}"
    if stretches:
        # Each stretch by its own span where the study names one, else "map 2"; each
        # linked to where it is on the study's map.
        alike = len(set(spans)) < len(spans) or not all(spans)
        parts = []
        for i, (s, span) in enumerate(zip(stretches, spans, strict=True), start=1):
            text = f"map {i}" if alike else span
            link = routes_link(facts, s, str(s["tag"])) if s.get("tag") else None
            parts.append(_linked(link, e(text)) if link else e(text))
        line += f" ({facts.text(place['stretch_count'])} stretches: {', '.join(parts)})"
    if reasons:
        line += f": {e(_and(reasons))}"
    people = _people(facts, place)
    if stretches:
        people = people.replace(" on about ", " on up to about ")
    return line + f".{people}"


# A street OpenStreetMap gives no name, as a route study labels it by its road class:
# "unnamed secondary link (North El Monte Avenue to Jay Street)".
UNNAMED = re.compile(r"unnamed [a-z_ ]+?(?: \((?P<a>.+?) to (?P<b>.+)\)| near (?P<near>.+))?")


def _unnamed(named: str) -> str:
    """An unnamed street named by the streets at its ends, without OpenStreetMap's road
    class: "the unnamed street between North El Monte Avenue and Jay Street"."""
    found = UNNAMED.fullmatch(named.strip())
    if not found:
        return named
    if found["a"]:
        return f"the unnamed street between {found['a']} and {found['b']}"
    if found["near"]:
        return f"an unnamed street near {found['near']}"
    return "an unnamed street"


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
        f"{_study(barrier)} finds that a {e(str(barrier['treatment']))}"
        f" {where} would make modeled {mode} routes"
        f" easier for about {facts.text(barrier['helped'])} people.{_already(facts, barrier)}"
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
    within = f"{facts.held['osm_facilities']['within_m']:g} m"
    said = [(c["name"], _mapped(c["existing"])) for c in corners]
    # One sentence of absence only for a single corner: a corridor names each corner
    # it says anything about, so a corner the map was not cut for is never covered by it.
    if entry["kind"] != "corridor" and not said[0][1]:
        return (
            f'<p class="osm">OpenStreetMap ({_as_of(facts)}) maps no signal, all-way stop,'
            f" marked crosswalk or bike lane within {within}. The map can miss them:"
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
    sentences): "City line", the cities across it, and "just outside <city>" when the
    corner itself is outside the city (CL-01: never said to be in the neighbour). ""
    for a corner not on the line."""
    if not corner.get("on_city_line"):
        return ""
    names = [str(x) for x in corner.get("shared_with") or []]
    parts = ["City line", *([_and(names)] if names else [])]
    if not corner.get("in_city", True):
        parts.append(f"just outside {facts.held['city']['name']}")
    return e(" · ".join(parts))


def _across(facts: Facts, hit: Mapping[str, Any]) -> str | None:
    """For a route finding's listed corner (entry id and corner name): the cities across
    the city line, "" when on the line with none named, None when not on the line."""
    for place in [*facts.held["entries"], *facts.held.get("watch", [])]:
        if place["id"] != hit["id"]:
            continue
        for corner in place.get("corners") or [place]:
            if corner.get("name", place.get("name")) == hit["corner"] and corner.get(
                "on_city_line"
            ):
                names = [str(x) for x in corner.get("shared_with") or []]
                return _and(names) if names else ""
    return None


def _city_lines(facts: Facts, entry: Mapping[str, Any]) -> str:
    """The city-line words for a place: its corner's, or each of a corridor's corners on the
    line, by name."""
    corners = entry.get("corners") or [entry]
    said = [(c, _city_line(facts, c)) for c in corners]
    said = [(c, x) for c, x in said if x]
    if len(corners) == 1:
        return "".join(f' <span class="tag">{x}</span>' for _, x in said)
    return "".join(f' <span class="tag">{x} ({e(c["name"])})</span>' for c, x in said)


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
    return (
        f'<li class="corner{" severe" if severe else ""}" id="{e(entry["id"])}">{figure}<div>'
        f'<h3><span class="num">{e(str(entry["place"]))}</span> {title}'
        f"{_city_lines(facts, entry)}</h3>"
        f"{written}{_figures(facts, entry, written, slots)}{corners}{_routes(facts, entry)}"
        f"{_existing(facts, entry)}{_in_plan(facts, entry)}{redesigns}{_notes(entry)}</div></li>"
    )


def place_link(facts: Facts, entry: Mapping[str, Any]) -> str:
    """The crash map at a listed place: at its corner, or framing a corridor's corners."""
    if entry["kind"] == "corridor":
        lat, lon, zoom = stretch(entry["corners"])
        return crash_link(facts, lat, lon, place=entry, zoom=zoom)
    first = entry["corners"][0]
    return crash_link(facts, first["lat"], first["lon"], place=entry)


def _corner_table(facts: Facts, entry: Mapping[str, Any]) -> str:
    """A corridor's corners, one row each in order along the street, each linked to the
    crash map at it, with its own counts (Geoff, 2026-12-14); nothing for one corner."""
    if entry["kind"] != "corridor":
        return ""
    corners, words = along(entry["corners"])
    if not all("figures" in c for c in corners):
        # Facts from before the corners had their own counts: their names only.
        return f'<p class="sub">Corners: {e(_and([c["name"] for c in corners]))}.</p>'
    school = any("school_trips" in c["figures"] for c in corners)
    rows = []
    for c in corners:
        f = c["figures"]
        link = crash_link(facts, c["lat"], c["lon"], place=entry)
        sev = ' class="sev"' if facts.value(f["severe_crashes"]) > 0 else ""
        trips = facts.text(f["school_trips"]) if "school_trips" in f else "–"
        rows.append(
            f'<tr><th scope="row"><a href="{link}">{e(cross(c["name"], entry["name"]))}</a></th>'
            f"<td>{facts.text(f['bike_crashes'])}</td><td>{facts.text(f['typical_crashes'])}</td>"
            f"<td{sev}>{facts.text(f['severe_crashes'])}</td>"
            + (f"<td>{trips}</td>" if school else "")
            + "</tr>"
        )
    head = (
        '<tr><th scope="col">At</th><th scope="col">Bike crashes</th>'
        '<th scope="col">Typical</th><th scope="col">Serious or fatal</th>'
        + ('<th scope="col">School trips a day</th>' if school else "")
        + "</tr>"
    )
    return (
        f'<p class="sub">{len(corners)} corners, {words}.</p>'
        f'<table class="along"><thead>{head}</thead><tbody>{"".join(rows)}</tbody></table>'
    )


def _brief_corners(entry: Mapping[str, Any]) -> str:
    """A corridor's corners in the briefing, one line: by cross street, along it."""
    if entry["kind"] != "corridor":
        return ""
    corners, words = along(entry["corners"])
    names = _and([cross(c["name"], entry["name"]) for c in corners])
    return f'<p class="sub">Corners at {e(names)} ({words}).</p>'


TYPE_WORDS = {"bike": "cycling", "walk": "walking", "both": "walking and cycling"}


def _plan_ref(plan: Mapping[str, Any], page: object) -> str:
    """The plan's name and page, linked to that page: no plan claim goes without both."""
    url = str(plan.get("url") or "")
    # PL-04: "#page=N" only where plan_sources.yaml says the url opens the PDF itself;
    # a plan's landing page is linked as it is.
    if plan.get("page_links"):
        url += f"#page={page}"
    return _linked(e(url), f"{e(str(plan['plan']))}, p.{e(str(page))}")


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
        seen.setdefault((_name_key(str(m["street"])), ends, m["type"], m.get("kind")), m)
    return list(seen.values())


def _plan_said(plan: Mapping[str, Any], item: Mapping[str, Any]) -> str:
    """One plan item as every section gives it: where, in the plan's words; its use;
    its priority; and the plan's name and page, linked (Geoff, 2026-12-11)."""
    use = TYPE_WORDS.get(str(item.get("type")), str(item.get("type") or "use not given"))
    priority = f"priority {item['priority']}" if item.get("priority") else "no priority given"
    return f"{e(_plan_item(item))} ({e(use)}, {e(priority)}): {_plan_ref(plan, item['page'])}"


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
        # Where the plan names the place's street with no limits, it is not "not named"
        # (Geoff, 2026-12-14), though weaker than an item placed at the place.
        said = (
            f"{e(str(plan['plan']))} names this street but does not say where along it:"
            f" {'; '.join(_plan_said(plan, m) for m in street)}."
            if street
            else f"Not named in {e(str(plan['plan']))}."
        )
        if not near:
            return f'<p class="plan">{said}</p>'
        # Rounded to 10 m: the places are points on a map, not surveyed.
        metres = max(10, round(near["metres"] / 10) * 10)
        return (
            f'<p class="plan">{said} Nearest plan item, about'
            f" {metres} m away: {_plan_said(plan, near)}.</p>"
        )
    listed = [_plan_said(plan, item) for item in _distinct(items)]
    return f'<p class="plan">In the city\'s plan: {"; ".join(listed)}.</p>'


def plan_summary(facts: Facts) -> str:
    """How many of the report's places the city's plan names."""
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
        ("places listed here", [[x["id"]] for x in facts.held["entries"]]),
        ("places to watch", [[x["id"]] for x in facts.held.get("watch", [])]),
        (
            # The places listed here are counted there, so this leaves them out and says
            # so (CR-08): "4 of 4" beside a list of five read as a mistake. It names the
            # main list only, since a place to watch is still counted here (RRF-04).
            f"corners where the model expects the most bike crashes{left_out}",
            [[x["id"]] for x in risky if not x.get("listed")],
        ),
        (
            "route-study findings",
            [x["plan_ids"] for x in _merged(found.get("places", []))]
            + [[route_id(x)] for x in found.get("barriers", [])],
        ),
    ]
    said = [
        f"{sum(1 for ids in groups if any(lines['entries'].get(i) for i in ids))} of"
        f" {len(groups)} {what}"
        for what, groups in sections
        if groups
    ]
    return f'<p class="plan">Named in {e(str(lines["plan"]["plan"]))}: {_and(said)}.</p>'


def _plan_note(facts: Facts, ids: Sequence[str], mode: object = None) -> str:
    """A short plan reference after a route-study finding: the plan items there, each
    with its page, or that the plan names none (and the nearest item, if one is near).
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
            f"; and {len(items) - 2} more" if len(items) > 2 else ""
        )
        other = {"walk": "bike", "bike": "walk"}.get(str(mode))
        if other and all(m.get("type") == other for m in items):
            # Said of where it is, not of a street: a crossing's item can be on the cross
            # street, or within the match distance on another (STF-01).
            kind = "a cycling project" if other == "bike" else "a walking project"
            if len(items) > 1:
                kind = kind.removeprefix("a ") + "s"
            return f' <span class="plan">(Near {kind} in the city\'s plan: {said})</span>'
        return f' <span class="plan">(In the city\'s plan: {said})</span>'
    street = _distinct([m for i in ids for m in (lines.get("street") or {}).get(i, [])])
    if street:
        said = "; ".join(_plan_said(plan, m) for m in street[:2]) + (
            f"; and {len(street) - 2} more" if len(street) > 2 else ""
        )
        return (
            f' <span class="plan">({e(str(plan["plan"]))} names this street but not where'
            f" along it: {said})</span>"
        )
    near = [n for i in ids if (n := (lines.get("nearest") or {}).get(i))]
    if near:
        m = min(near, key=lambda n: n["metres"])
        metres = max(10, round(m["metres"] / 10) * 10)
        return (
            f' <span class="plan">(Not named in {e(str(plan["plan"]))}; nearest item, about'
            f" {metres} m away: {_plan_said(plan, m)})</span>"
        )
    return f' <span class="plan">(Not named in {e(str(lines["plan"]["plan"]))})</span>'


def _watch(facts: Facts) -> str:
    watch = facts.held.get("watch", [])
    if not watch:
        return ""
    rows = []
    for w in watch:
        kid = (
            f", {facts.text(w['child_crashes'])} with a child cyclist"
            if facts.value(w["child_crashes"])
            else ""
        )
        line = (
            # The name in bold, so the list is easy to scan (Geoff, 2026-12-11).
            f'<strong><a href="{crash_link(facts, w["lat"], w["lon"], place=w)}">{e(w["name"])}</a></strong>:'
            f" {_lead(facts, w['bike_crashes'], w.get('typical_crashes'), 'a corner like this', kid)}"
        )
        kids = w.get("routes", {})
        # The schools are left out here, to keep each place to watch short; the trips in
        # all, which the list is ordered by, are always shown.
        once = _trips_once(facts, w, kids, schools=False, by_total=True)
        if once:
            line += f". {once.removesuffix('.')}"
        elif _shown_trips(facts, w.get("trips")):
            kinds = _and([KINDS.get(k, k) for k in w["destination_kinds"]])
            line += (
                f". An estimated {facts.text(w['trips'])} walking and cycling trips in all pass through"
                f" each day on modeled routes to {e(kinds)} (modeled, not counted)"
            )
        if _city_line(facts, w):
            line += f' <span class="tag">{_city_line(facts, w)}</span>'
        said = _mapped(w["existing"]) if w.get("existing") else []
        if said:
            line += f". Mapped there: {_and(said)}"
        found = [_found(_place(facts, x), x) for x in w.get("priority_places", [])]
        found += [_found(_barrier(facts, x), x) for x in w.get("barriers", [])]
        rows.append(
            f'<li class="{"heavy" if kids.get("heavy_children") else ""}">'
            + f"{line}."
            # After the corner's name, so it is read as this corner's and not the last one's.
            + (f" {_by_children(facts, kids)}" if kids.get("heavy_children") and not once else "")
            + "".join(f'<span class="routes"> {x}</span>' for x in found)
            + _in_plan(facts, w)
            + "</li>"
        )
    return (
        '<section class="watch"><h2>Places to watch</h2>'
        f"<p>{e(facts.held['watch_rule'])} Too few crashes to be sure about any of them;"
        " worth a look where many people walk and cycle.</p>"
        f'<ol class="watch">{"".join(rows)}</ol></section>'
    )


def _risk(facts: Facts, names: Mapping[str, str]) -> str:
    """The model's riskiest intersections, set against the stand-out corners above."""
    risky = facts.held.get("modelled_risk") or []
    if not risky:
        return ""
    rows = []
    for r in risky:
        # The name in bold, as in the places to watch, so the list is easy to scan.
        link = f'<a href="{crash_link(facts, r["lat"], r["lon"], RISK_MAP, place=r)}">{e(r["name"])}</a>'
        line = f"<strong>{link}</strong>: "
        # The model's estimate for this corner takes in its own record, unlike the
        # typical count given for the corners above, which leaves it out: never both
        # called "typical" (CR-01).
        line += f"{_crashes(facts, r['bike_crashes'])} in {_years(facts)}"
        if r.get("typical_crashes") is not None:
            line += f"; the model estimates {facts.text(r['typical_crashes'])} for it"
        if r["listed"] and names.get(str(r.get("entry"))):
            line += f" (listed above as place {e(names[str(r['entry'])])})"
        elif r["listed"]:
            line += " (also listed above)"
        elif r["standout"]:
            line += " (also a stand-out corner)"
        line += "."
        if r.get("city_line"):
            line += f" {e(r['city_line'])}"
        # A corner listed above has its plan line there.
        rows.append(f"<li>{line}{'' if r['listed'] else _in_plan(facts, r)}</li>")
    both = facts.value("risk.standout")
    overlap = (
        "None of them is also a stand-out corner."
        if not both
        else f"{facts.text('risk.standout')} of them {'is' if both == 1 else 'are'} also"
        " a stand-out corner."
    )
    method = METHODS
    return (
        '<section class="risk"><h2>Where the model expects the most bike crashes</h2>'
        "<p>The site's crash model estimates how many bike crashes a corner like each"
        " intersection would have, from its car crashes and the bike crashes along its"
        " streets, moved part of the way toward its own record. These are mostly busy"
        " corners: car crashes and nearby bike crashes stand in for traffic."
        " The figure beside each is that estimate for the corner itself, over the same years,"
        " its own record included. It is not the typical count given for the corners above,"
        " which is for a corner like each and leaves its own record out, so a corner in both"
        " lists has two different figures."
        " The corners above are a different list: they had more bike crashes than the model"
        " expects for corners like them, which can point to how the corner is laid out."
        f" {overlap}</p>"
        f'<ol class="risk">{"".join(rows)}</ol>'
        f'<p class="how">How the model works: <a href="{e(method)}">'
        f"{e(method.removeprefix('https://'))}</a></p></section>"
    )


def _kinds(facts: Facts, names: Mapping[str, str]) -> str:
    """Corners where one kind of crash stands out against the rest of the city."""
    found = facts.held.get("crash_kinds") or []
    if not found:
        return ""
    rows = []
    for k in found:
        link = f'<a href="{crash_link(facts, k["lat"], k["lon"], place=k)}">{e(k["name"])}</a>'
        line = (
            f"<strong>{link}</strong>: "
            + (
                f"all {_crashes(facts, k['of'])}"
                if facts.value(k["crashes"]) == facts.value(k["of"])
                else f"{facts.text(k['crashes'])} of the {_crashes(facts, k['of'])}"
            )
            + " with the movements recorded were one kind"
            f" ({e(k['kind'])}), against {facts.text(k['city_share'])} at the city's"
            " other corners"
        )
        if k["listed"] and names.get(str(k.get("entry"))):
            line += f" (listed above as place {e(names[str(k['entry'])])})"
        elif k["listed"]:
            line += " (also listed above)"
        rows.append(f"<li>{line}.</li>")
    return (
        '<section class="kinds"><h2>Corners where one kind of crash stands out</h2>'
        f"<p>At these corners one kind of bike crash, in {_years(facts)}, makes up far more"
        " of the crashes than at the city's other corners: more than chance would give,"
        " allowing for how many corners were looked at. Such a pattern often points to"
        " the fix, as right turns across the cyclist point to turn treatments and falls"
        " to the street's surface or rails. A corner can be here without having more"
        " crashes than corners like it, so this list is not ranked against the one above."
        "</p>"
        f'<ol class="kinds">{"".join(rows)}</ol></section>'
    )


def _street_list(facts: Facts) -> str:
    """The streets the corridor model expects the most bike crashes on, corners and
    the stretches between them together. Where the model fell back on either part (too
    few crashes, or a fit that failed), that part's figure is its recorded count, and
    the page says so without giving a reason (``streets_method``; SCR-03)."""
    found = facts.held.get("streets_to_study") or []
    if not found:
        return ""
    method = facts.held.get("streets_method") or {}
    fitted = bool(method.get("corners")) and bool(method.get("between"))
    rows = [
        f"<li><strong>{e(s['name'])}</strong> ({facts.text(s['km'])}):"
        f" {_crashes(facts, s['past'])} recorded on it; the street model"
        f" {'estimates' if fitted else 'gives'} {facts.text(s['expected'])} for it,"
        f" {facts.text(s['between'])} of them between corners.</li>"
        for s in found
    ]
    if fitted:
        how = (
            "The site's street model counts both, from each street's length and car"
            " crashes, moved part of the way toward its own record, so its estimate for a"
            " street takes in that street's own crashes."
        )
    else:
        parts = [
            name
            for name, ok in (
                ("at corners", method.get("corners")),
                ("between corners", method.get("between")),
            )
            if not ok
        ]
        how = "The site's street model counts both. " + (
            f"Its figures {' and '.join(parts)} are the bike crashes recorded there,"
            " not a fitted estimate."
            if method
            else "Whether its figures are fitted or recorded counts was not given."
        )
    if fitted:
        lead = "These streets are where it expects the most bike crashes in the city"
    elif method and not method.get("corners") and not method.get("between"):
        lead = "These streets had the most recorded bike crashes in the city"
    else:
        lead = "The list puts first the streets with the highest of these figures"
    return (
        '<section class="streets"><h2>Streets to study</h2>'
        "<p>The corner lists above leave out crashes between corners, such as at"
        f" driveways or from opening car doors. {how} {lead}; each is a candidate for a corridor safety study rather than a fix at one corner.</p>"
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
# "A hard crossing at ..." rather than "Finds a hard crossing at ...".
LEADS = (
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
        f"<p>{e(found['rule'])} A hard crossing is one where the study counts 3 or more"
        " danger points: 1 to 4 for the traffic (by vehicles a day), 1 for 4 or more lanes, 1"
        " for a speed limit of 35 mph or more and, for walking, 1 where no marked crosswalk"
        " is mapped; a signal cuts the points to a quarter. A hard street is one where the"
        " study counts 3 or more danger points along it: for cycling, 3 for high and 5 for"
        " very high traffic stress; for walking, points for no known sidewalk by the"
        " street's traffic, and 1 more for 35 mph or faster. These are the studies' findings"
        " from modeled routes, not"
        " designs: what a street needs is for the city's engineers to decide.</p>"
        f"{lists}</section>"
    )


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
                said += f" (on the city line{' with ' + e(across) if across else ''})"
            if said and said not in near:
                near.append(said)
        groups.setdefault(str(item.get("study") or ""), []).append(
            f"<li>{text}"
            + (f' <span class="at">(at {_and(near)})</span>' if near else "")
            + (_plan_note(facts, item["plan_ids"], item.get("mode")) if plans else "")
            + "</li>"
        )
    return "".join(
        (f"<h3>{e(study)}</h3>" if study else "") + f'<ul class="findings">{"".join(rows)}</ul>'
        for study, rows in groups.items()
    )


def _patterns(facts: Facts, partial: bool = False) -> str:
    """The patterns the listed corners' crashes share. ``partial``: the page shows only
    some of the listed places (the briefing past ``BRIEF_PLACES``), so the counts are
    said of the full report's corners, which they are taken over (WF-02)."""
    patterns = facts.held.get("patterns", [])
    if not patterns:
        return ""
    # With one corner listed, a pattern "shared" is only that corner's crashes again.
    if "city.listed" in facts.numbers and facts.value("city.listed") <= 1:
        return ""
    more = len(patterns) > PATTERNS
    total = facts.text("patterns.total_crashes")
    of = "the full report's corners" if partial else "the listed corners"
    # The corners first, as the list is in their order; then the crashes (Geoff,
    # 2026-12-13: led by the crashes, the order looked random).
    rows = "".join(
        f"<li><strong>{e(p['label'][:1].upper() + p['label'][1:])}</strong>:"
        f" at {facts.text(p['corners'])} of {of};"
        f" {facts.text(p['crashes'])} of the {total} bike crashes ({facts.text(p['share'])}).</li>"
        for p in patterns[:PATTERNS]
    )
    if more:
        left = facts.value("patterns.left")
        rows += (
            f"<li>{facts.text('patterns.left')} more"
            f" {'pattern was' if left == 1 else 'patterns were'} found but not"
            " listed here.</li>"
        )
    where = (
        "the corners in the full report, these and the rest,"
        if partial
        else "the corners listed above,"
    )
    return (
        '<section class="patterns"><h2>What the crashes at'
        f" {'the full report' + chr(39) + 's' if partial else 'these'} corners share</h2>"
        f"<p>Across the bike crashes at {where} each pattern is shared by"
        " at least three of the corners, or half of them. They are in order of how many"
        " corners share each, then of how many crashes.</p>"
        f'<ul class="patterns">{rows}</ul></section>'
    )


def _places(numbers: list[str]) -> str:
    return f"place{'' if len(numbers) == 1 else 's'} {_and(numbers)}"


# A step's words as the page shows them, where they differ from the facts file's. The
# facts keep their words, so a written narrative made from them stays valid (#304).
SHOWN_STEPS = {
    "watch_visit": (
        "Ask for an early site visit at the places to watch with high estimated school travel."
    ),
}


# The steps that name the city's adopted plans, as shown where its plan is a draft
# (``draft: true`` in plan_sources.yaml, as the facts' ``plan_draft``), so a proposal
# is not called adopted.
DRAFT_STEPS = {
    "plan_check": (
        "Check the list against the city's draft active transportation plan and capital"
        " improvement program, ask how each corner is covered, and ask whether the plan has"
        " been adopted."
    ),
    "walk_audit": (
        "Ask city staff to include the hard crossings the route studies found in the next"
        " Safe Routes to School walk audit, and to say whether each is already in the"
        " city's plans, adopted or draft."
    ),
}


def _steps(facts: Facts, names: Mapping[str, str]) -> str:
    steps = facts.held.get("next_steps", [])
    if not steps:
        return ""
    shown = {**SHOWN_STEPS, **DRAFT_STEPS} if facts.held.get("plan_draft") else dict(SHOWN_STEPS)
    named = facts.held.get("plan_name")
    if named:
        # The city's own plan by its name, not always "active transportation plan": a
        # bicycle plan or a Vision Zero plan is not one (Geoff, 2026-12-14).
        shown["plan_check"] = f"Check the list against the city's plan, the {named}" + (
            ("" if "draft" in str(named).lower() else ", a draft,")
            + " and its capital improvement program, ask how each corner is"
            " covered, and ask whether the plan has been adopted."
            if facts.held.get("plan_draft")
            else ", and its capital improvement program, and ask how each corner is covered."
        )
    watched = {w["id"]: str(w["place"]) for w in facts.held.get("watch", [])}
    sections = {
        "route_findings": "the route studies' findings",
        "watch": "places to watch",
        "modelled_risk": "the model's riskiest corners",
    }

    def what(ids: Sequence[str]) -> str:
        # A step can be for listed places and places to watch both (the city line's).
        listed = [names[f] for f in ids if f in names]
        held = [watched[f] for f in ids if f in watched]
        said = [_places(listed)] if listed else []
        if held:
            said.append(f"place{'' if len(held) == 1 else 's'} to watch {_and(held)}")
        if said:
            return ", and ".join(said) if len(listed) > 1 else " and ".join(said)
        found = [sections[f] for f in ids if f in sections]
        return _and(found) if found else ""

    rows = "".join(
        f"<li>{e(shown.get(s['step'], s['text']))}"
        + (f' <span class="sub">({e(what(s["for"]))})</span>' if what(s["for"]) else "")
        + "</li>"
        for s in steps
    )
    return f'<section class="steps"><h2>Next steps</h2><ol>{rows}</ol></section>'


# The crash model's methods page, the site's and not the city's: what the model is, and
# how it was tested.
METHODS = f"{SITE}/methods/risky-intersections.html"


def _methods(words: str) -> str:
    return f'<a href="{e(METHODS)}">{words}</a>'


def _limits(facts: Facts) -> str:
    held = facts.held
    heavy = (
        f"<li>High estimated school travel: {facts_module.HEAVY_SCHOOL_TRIPS} or more potential"
        " walking and cycling trips to school a school day through the corner, on the route"
        " studies' modeled routes (modeled, not counted). Stand-out corners"
        f"{' and places to watch are' if held.get('watch') else ' are'} judged by this one"
        " rule, in the opening paragraph too.</li>"
        if held.get("route_studies")
        else ""
    )
    # Said once here, not at each corner (Geoff, 2026-12-11).
    line = (
        f"<li>City line: a corner within {LINE_M:g} m of the city limit, inside it or just"
        " outside. Its crashes on both sides of the line are counted.</li>"
        if on_line_count(facts)
        else ""
    )
    return (
        '<section class="limits"><h2>How the list was made, and its limits</h2>'
        f"<p>{e(held['rule'])}</p>"
        f"<ul><li>Police-recorded bike crashes, {e(held['years'])}, records"
        f" {_through(held)} {e(held['records_through'])}. Many crashes, minor ones above all, never reach a"
        " police report.</li>"
        f"{line}"
        "<li>Places are compared with others in the city only. The list says nothing"
        " about how this city compares with another.</li>"
        "<li>A corner's typical count comes from the crash model: what a corner with the"
        " same road types, traffic and surroundings usually records. A few crashes more"
        " can happen by chance; the list keeps corners where chance is an unlikely"
        f" explanation. {_methods('How the model works and how it was tested')}.</li>"
        + heavy
        + "<li>The steps are where to start asking, not designs: what a corner needs is for"
        " the city's engineers to decide.</li>"
        + (
            "<li>What is already at a corner comes from OpenStreetMap as of"
            f" {_as_of(facts)}, a volunteer map that can be incomplete or out of date. Check"
            " on site or in recent aerial imagery before proposing a crossing or bike"
            " lane.</li>"
            if held.get("osm_facilities")
            else ""
        )
        + "</ul></section>"
    )


def _headline(facts: Facts, partial: bool = False) -> str:
    """Two or three figures for the top of the first page, from the facts. ``partial``:
    the page shows only some of the listed places, so the count names the full report."""
    # (figure, words for several, words for one, marked as severity)
    where = " in the full report" if partial else " listed"
    figures = [
        ("city.listed_places", f"places{where}", f"place{where}", False),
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


WORDS = "zero one two three four five six seven eight nine ten".split()


def _opening(n: int | float, text: str) -> str:
    """A count that opens a sentence, in words up to ten ("Three")."""
    return WORDS[int(n)].capitalize() if n == int(n) and 0 <= n <= 10 else text


def _shared(facts: Facts) -> str:
    """ "10 of the 16 crashes involved a child cyclist.": the largest pattern, when it
    covers most of the crashes or clearly more than any other ("" otherwise)."""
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
    if kind == "type":
        what = f"were {label}{'es' if label.endswith('crash') else 's'}"
    elif kind in ("hour",):
        what = f"happened from {label}"
    elif kind == "light":
        what = f"happened {label}"
    else:
        what = f"involved a {label}"
    count, of = facts.text(top["crashes"]), facts.text("patterns.total_crashes")
    if _opening(n, count) == count:  # no digits to open a sentence with
        return f"Of the {of} crashes, {count} {e(what)}."
    return f"{_opening(n, count)} of the {of} crashes {e(what)}."


def _summary(facts: Facts) -> str:
    """The opening paragraph, from the facts alone: what the listed places are and why
    they matter (their crashes against a typical count), the ones on children's routes to
    school, the largest shared pattern, and how many places to watch follow."""
    held = facts.held
    entries = held.get("entries", [])
    if not entries or "city.listed_bike_crashes" not in facts.numbers:
        return ""
    city = e(str(held["city"]["name"]))
    one = len(entries) == 1
    corners = all(x.get("kind") == "corner" for x in entries)
    noun = "corner" if corners else "place"
    severe = (
        facts.value("city.listed_severe_crashes")
        if "city.listed_severe_crashes" in facts.numbers
        else None
    )
    told = f"{_crashes(facts, 'city.listed_bike_crashes').replace('bike', 'police-recorded bike')}"
    told += f" in {_years(facts)}"
    if severe is not None:
        told += (
            ", none of them serious or fatal"
            if severe == 0
            else f", {facts.text('city.listed_severe_crashes')}"
            f" {'of them ' if facts.value('city.listed_bike_crashes') > 1 else ''}"
            "serious or fatal"
        )
    if one:
        lines = [f"This {noun} stands out in {city}: it had {told}."]
    else:
        lines = [f"These {len(entries)} {noun}s stand out in {city}: they had {told}."]
    # The typical count is the sum over the listed places, over the same years as their
    # crash count, so it is said as a total for that many typical places.
    given = nv.writer_input(held, {})["numbers"].get("city.listed_typical_crashes")
    if given:
        typical = e(str(given["text"]))
        lines.append(
            f"A typical {noun} like this would see {typical} over the same years."
            if one
            else f"{_opening(len(entries), str(len(entries)))} typical {noun}s like these"
            f" would see {typical} bike crashes in total over the same years."
        )
    kids = [x for x in entries if x["id"] in set(nv.children_first(held))]
    # Modeled trips, not children seen there: "estimated" comes before the number (#304).
    kid_mark = (
        f"an estimated {facts_module.HEAVY_SCHOOL_TRIPS} or more walking and cycling trips"
        " to school a school day on modeled routes"
    )
    names = e(_and([str(x["name"]) for x in kids])) if kids else ""
    if kids and one:
        lines.append(f"It has high estimated school travel, with {kid_mark}.")
    elif kids and len(kids) == len(entries):
        every = "Both" if len(entries) == 2 else f"All {len(entries)}"
        lines.append(f"{every} {noun}s have high estimated school travel, each with {kid_mark}.")
    elif len(kids) == 1:
        lines.append(
            f"One of the {noun}s, {names}, has high estimated school travel, with {kid_mark}."
        )
    elif kids:
        lines.append(
            f"{_opening(len(kids), str(len(kids)))} of the {noun}s ({names}) have high"
            f" estimated school travel, each with {kid_mark}."
        )
    lines.append(_shared(facts))
    watch = len(held.get("watch", []))
    if watch:
        places = "place" if watch == 1 else "places"
        lines.append(f"The report also names {watch} {places} to watch, on weaker evidence.")
    return " ".join(x for x in lines if x)


def on_line_count(facts: Facts) -> str:
    """A paragraph of its own, after the opening whichever wrote it (CL-03): how many of the
    listed places have a corner on the city line, and the neighbours named across it, not
    tied to any one place (CL-02); "" for none (Geoff, 2026-12-11)."""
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
    near = f" with {e(_and(across))}" if across else ""
    return (
        f'<p class="line">{len(on)} of the {len(entries)} places listed'
        f" {'are' if len(on) != 1 else 'is'} on the city line{near}; fixes there may need"
        " both sides.</p>"
    )


def _lead_paragraph(facts: Facts, told: Mapping[str, Any]) -> str:
    """The opening paragraph: the checked written one where there is one, else the
    template's (``_summary``); "" when the facts give neither."""
    if told.get("summary"):
        return f'<p class="lead written">{_written(told["summary"], told.get("plans", {}))}</p>'
    opening = _summary(facts)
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


WEB_VERSION = "Web version, with links to the crash map"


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
    city = e(held["city"]["name"])
    entries = held["entries"]
    names = {x["id"]: str(x["place"]) for x in entries}
    short = (
        f'<p class="sub briefing-link screen">For a meeting: <a href="{e(briefing_link)}">print the'
        " two-page briefing</a>; this full report has each place's details.</p>"
        if briefing_link
        else ""
    )
    spots = {x["id"]: f"place {x['place']}" for x in entries}
    spots |= {w["id"]: f"place to watch {w['place']}" for w in held.get("watch", [])}
    printed = _site(facts, CRASH_MAP)
    # Only the stronger corners left out are named: a weak one is a place to watch or
    # not named at all, so it is never set beside them as their equal (WF-01).
    left = [x for x in held.get("left_out", []) if not x.get("weak")]
    left_line = (
        '<p class="sub">Also stood out, not listed: '
        + e(_and([str(x["name"]) for x in left]))
        + ".</p>"
        if left
        else ""
    )
    listed = "".join(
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
    )
    watched = list(told.get("watch", {}).values())
    sources = sources_line(held.get("credits", []) if credits is None else credits, links)
    return (
        f'<div class="report"><div class="band">{qr(_site(facts, "report/"), WEB_VERSION)}'
        '<p class="kicker">Bike safety briefing</p>'
        f"<h1>Bike safety in {city}: places to start</h1>"
        f'<p class="sub">Records {_through(held)} {e(held["records_through"])} · made {e(built)}'
        f' · Source: <a href="{e(SITE)}">bikesafetyca.org</a></p>'
        f"{_headline(facts)}</div>{draft_note(draft)}{short}{summary}{on_line_count(facts)}{plan_summary(facts)}"
        f'<p class="map-address">Every place listed here is on the crash map:'
        f' <a href="{e(printed)}">{e(printed.removeprefix("https://"))}</a><br>'
        "How the crash model works and how it was tested:"
        f" {_methods(e(METHODS.removeprefix('https://')))}</p>"
        f"<p>The places in {city} where more bike crashes were recorded than"
        f" at corners like them. {order(facts)} Each name opens the crash map there. What"
        " a corner like each would typically see comes from the site's crash model"
        f" ({_methods('how it works and how it was tested')}).{_rounded_note()}</p>"
        f'<ol class="corners">{listed}</ol>'
        f"{_after_heading(_patterns(facts), told.get('patterns', []), plans)}"
        f"{_after_heading(_watch(facts), watched, plans)}{left_line}"
        f"{_risk(facts, names)}"
        f"{_kinds(facts, names)}"
        f"{_street_list(facts)}"
        f"{_after_heading(_findings(facts, spots), told.get('routes', []), plans)}"
        f"{_after_heading(_steps(facts, names), told.get('next_steps', []), plans)}"
        f"{_limits(facts)}"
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


def fill(part: str, text: str) -> str:
    """One of the briefing's optional parts (``FILL``), marked so the build can cut it."""
    return f"<!--fill:{part}-->{text}<!--/fill:{part}-->" if text else ""


def unfill(page: str, part: str | None = None) -> str:
    """The briefing without its optional ``part`` (every copy of it), or without any."""
    name = re.escape(part) if part else r"[a-z]+"
    return re.sub(rf"<!--fill:({name})-->.*?<!--/fill:\1-->", "", page, flags=re.S)


def filled(page: str) -> list[str]:
    """The optional parts in the briefing, in the order they are added (``FILL``)."""
    return [part for part in FILL if f"<!--fill:{part}-->" in page]


def _brief_place(
    facts: Facts,
    entry: Mapping[str, Any],
    pictures: Mapping[str, str] | None = None,
    details: bool = True,
) -> str:
    """A listed place in the briefing: its number, its name linked to the crash map, its
    city line tag, and its counts with the lead line. Where there is room, its picture
    and, with ``details``, what is mapped there, what the city's plan says and the kept
    notes on it, as in the full report."""
    link = place_link(facts, entry)
    severe = facts.value(entry["figures"]["severe_crashes"]) > 0
    more = _existing(facts, entry) + _in_plan(facts, entry) + _notes(entry) if details else ""
    return (
        f'<li class="corner{" severe" if severe else ""}">'
        f"{fill('pictures', _figure(facts, entry, pictures or {}))}<div>"
        f'<h3><span class="num">{e(str(entry["place"]))}</span>'
        f' <a href="{link}">{e(entry["name"])}</a>{_city_lines(facts, entry)}</h3>'
        f"{_brief_corners(entry)}{_figures(facts, entry)}{fill('details', more)}</div></li>"
    )


def _brief_watch(facts: Facts) -> str:
    """The places to watch, one line each, which the next steps name by number."""
    watch = facts.held.get("watch", [])
    if not watch:
        return ""
    rows = []
    for w in watch:
        kid = (
            f", {facts.text(w['child_crashes'])} with a child cyclist"
            if facts.value(w["child_crashes"])
            else ""
        )
        tag = f' <span class="tag">{_city_line(facts, w)}</span>' if _city_line(facts, w) else ""
        rows.append(
            f'<li><strong><a href="{crash_link(facts, w["lat"], w["lon"], place=w)}">'
            f"{e(w['name'])}</a></strong>:"
            f" {_lead(facts, w['bike_crashes'], w.get('typical_crashes'), 'a corner like this', kid)}"
            f".{tag}</li>"
        )
    return (
        '<section class="watch"><h2>Places to watch</h2>'
        f"<p>{e(facts.held['watch_rule'])} Too few crashes to be sure about any of them.</p>"
        f'<ol class="watch">{"".join(rows)}</ol></section>'
    )


def _brief_findings(facts: Facts, names: Mapping[str, str]) -> str:
    """The route studies' findings without the full report's scoring rules or plan notes."""
    lists = _finding_lists(facts, names, plans=False)
    if not lists:
        return ""
    return (
        '<section class="findings"><h2>What the route studies found</h2>'
        f"<p>{e(facts.held['route_findings']['rule'])} Found on modeled routes, not designs;"
        " the full report says how each is scored.</p>"
        f"{lists}</section>"
    )


def _brief_risk(facts: Facts, names: Mapping[str, str]) -> str:
    """The model's riskiest corners, the first ``BRIEF_RISK``, each with the model's
    estimate for the corner itself (never called typical, CR-01)."""
    risky = (facts.held.get("modelled_risk") or [])[:BRIEF_RISK]
    if not risky:
        return ""
    rows = []
    for r in risky:
        link = f'<a href="{crash_link(facts, r["lat"], r["lon"], RISK_MAP, place=r)}">{e(r["name"])}</a>'
        line = f"<strong>{link}</strong>: {_crashes(facts, r['bike_crashes'])} in {_years(facts)}"
        if r.get("typical_crashes") is not None:
            line += f"; the model estimates {facts.text(r['typical_crashes'])} for it"
        if r["listed"] and names.get(str(r.get("entry"))):
            # Not "above": past BRIEF_PLACES the place is in the full report only.
            line += f" (listed as place {e(names[str(r['entry'])])})"
        elif r["listed"] or r["standout"]:
            line += " (also a stand-out corner)"
        line += "."
        if r.get("city_line"):  # BF-02: as the full report says it
            line += f" {e(r['city_line'])}"
        rows.append(f"<li>{line}</li>")
    return (
        '<section class="risk"><h2>Where the model expects the most bike crashes</h2>'
        "<p>Mostly busy corners. The figure beside each is the crash model's estimate for"
        " the corner itself, its own record included, not the typical count given above"
        f" ({_methods('how the model works')}).</p>"
        f'<ol class="risk">{"".join(rows)}</ol></section>'
    )


def _brief_limits(facts: Facts) -> str:
    """The full report's limits, cut to what a reader of two pages must not miss."""
    held = facts.held
    return (
        '<section class="limits"><h2>Limits</h2><ul>'
        f"<li>Police-recorded bike crashes, {e(held['years'])}, records"
        f" {_through(held)} {e(held['records_through'])}. Many crashes, minor ones above"
        " all, never reach a police report.</li>"
        "<li>Places are compared with others in the city only, against what the site's"
        " crash model says a place like each typically sees"
        f" ({_methods('how it works and how it was tested')}).</li>"
        "<li>The steps are where to start asking, not designs: what a place needs is for"
        " the city's engineers to decide.</li></ul></section>"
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
    the city's warnings of falls in police reporting, said here as they are on the
    city's page. ``draft``: as for ``body``. Where there is room, it also has the parts
    in ``FILL``, each marked (``fill``): the places to watch, the route studies' findings
    and the model's riskiest corners, which the next steps name; each place's details
    (only with ``details``) and picture (from ``pictures``, as for ``body``); and what
    the crashes share. The build cuts them, last first, until it prints on two pages.
    ``links``: as for ``body``."""
    facts = Facts(held)
    told = narrative or {}
    city = e(held["city"]["name"])
    entries = held["entries"]
    names = {x["id"]: str(x["place"]) for x in entries}
    # The findings name places as the full report's do: "place 2", "place to watch 1".
    spots = {x["id"]: f"place {x['place']}" for x in entries}
    spots |= {w["id"]: f"place to watch {w['place']}" for w in held.get("watch", [])}
    shown, rest = entries[:BRIEF_PLACES], len(entries) - BRIEF_PLACES
    more = (
        f'<p class="sub">{rest} more place{"" if rest == 1 else "s"} in the full report.</p>'
        if rest > 0
        else ""
    )
    reporting = "".join(f'<p class="reporting">{e(note)}</p>' for note in notes)
    full, printed = _site(facts, "report/"), _site(facts, CRASH_MAP)
    sources = sources_line(held.get("credits", []) if credits is None else credits, links)
    return (
        f'<div class="report briefing"><div class="band">{qr(full, "Full report, with the crash map")}'
        '<p class="kicker">Bike safety briefing · two pages</p>'
        f"<h1>Bike safety in {city}: places to start</h1>"
        f'<p class="sub">Records {_through(held)} {e(held["records_through"])} · made {e(built)}'
        f' · Source: <a href="{e(SITE)}">bikesafetyca.org</a></p>'
        f"{_headline(facts, rest > 0)}</div>{draft_note(draft)}"
        # On screen, the full report a click away, as it offers this briefing; on paper
        # its address is at the end.
        '<p class="sub briefing-link screen">Each place in detail, with its picture, plans'
        ' and the modeled walking and biking routes: <a href="index.html">read the full report</a>.</p>'
        f"{_lead_paragraph(facts, told)}"
        f"{on_line_count(facts)}"
        f"{reporting}"
        f"<h2>Places to start</h2><p>Where more bike crashes were recorded than at places"
        f" like them in {city}. {order(facts)} Each name opens the crash map there.</p>"
        f'<ol class="corners">'
        f"{''.join(_brief_place(facts, x, pictures, details) for x in shown)}</ol>{more}"
        f"{fill('patterns', _patterns(facts, rest > 0))}{fill('watch', _brief_watch(facts))}"
        f"{fill('findings', _brief_findings(facts, spots))}"
        f"{fill('risk', _brief_risk(facts, names))}"
        f"{_steps(facts, names)}{_brief_limits(facts)}"
        '<p class="map-address">Each place\'s details, modeled routes, plans'
        f"{' and places to watch' if facts.held.get('watch') else ''}"
        f': <a href="{e(full)}">{e(full.removeprefix("https://"))}</a><br>'
        f'The crash map: <a href="{e(printed)}">{e(printed.removeprefix("https://"))}</a></p>'
        f'<section class="credits"><h2>Sources</h2><p>{sources}</p></section></div>'
    )
