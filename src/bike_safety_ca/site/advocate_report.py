"""The residents' version of a city's printable report, at ``<city>/report/advocate.html``.

The same corners, figures and order as the city's report (``site/city_report.py``),
from the same facts file, for residents rather than city staff: a plain opening on
what the report is for, how to bring a corner to the city (the bodies that handle
street safety, from ``config/reports/advocate.yaml``; process only, never a street
design), the city's own plan where a corner is in it, and the corners' counts as a
table and a CSV file beside the page. Counts only: no crash is listed on its own.
No language model writes any of it.
"""

from __future__ import annotations

import copy
import csv
import html
import io
import re
from collections.abc import Mapping, Sequence
from html import escape as e
from pathlib import Path
from typing import Any

import yaml

from bike_safety_ca.actions import narrative as nv
from bike_safety_ca.site import change_tips
from bike_safety_ca.site import city_report as cr

CONTACTS = "config/reports/advocate.yaml"
PAGE = "advocate.html"
COUNTS = "corner-counts.csv"
RESIDENTS_RULE = (
    "This section lists, from each route study, its top-ranked crossing and its top-ranked"
    " street for walking and for cycling, in the study's own order. The changes the studies"
    " model, and how many people each would help, are in the full report."
)
COLUMNS = (
    "place",
    "name",
    "period",
    "corners",
    "bike_crashes",
    "injury_crashes",
    "serious_or_fatal_crashes",
    "child_cyclist_crashes",
    "typical_crashes",
    "high_estimated_school_travel",
    "on_city_line",
    "caveat",
)


# Over the table of places: the section above it is on walking too.
PLACES = "Places to ask about, for biking"


def _on_line(place: Mapping[str, Any]) -> str:
    """A place's corners on the city line, for the counts file: "with <neighbour>" for
    each (or "yes" with no neighbour named), "; " between a group's, "no" for none."""
    said = []
    for c in place.get("corners") or [place]:
        if c.get("on_city_line"):
            across = " and ".join(str(n) for n in c.get("shared_with") or [])
            said.append(f"with {across}" if across else "yes")
    return "; ".join(said) if said else "no"


def contacts(path: Path, city: str) -> dict[str, Any] | None:
    """The city's entry in ``advocate.yaml``; None when the city is not listed, and so
    gets no residents' version."""
    if not path.is_file():
        return None
    for item in yaml.safe_load(path.read_text(encoding="utf-8")) or []:
        if item.get("city") == city:
            return dict(item)
    return None


def plan_refs(held: Mapping[str, Any], folder: Path, root: Path) -> dict[str, dict[str, Any]]:
    """Each listed place in the city's own plan, by its id: the plan's name, address
    and page, from the plan check beside the facts (``narrative.given_for``). Only a
    place the check finds in the plan, with a page for its project, is given."""
    if not (folder / "plan_check.json").is_file():
        return {}
    numbers = nv.given_for(held, folder, root)["numbers"]
    return {
        key.removesuffix(".plan"): dict(v)
        for key, v in numbers.items()
        if key.endswith(".plan") and v.get("url") and v.get("page")
    }


def _counts_link(facts: cr.Facts) -> str:
    """The counts file, linked beside the page and given by its full address, so a
    printed copy says where to find it (CR-09)."""
    city = str((facts.held.get("city") or {}).get("id") or "")
    shown = f"{cr.SITE}/{city}/report/{COUNTS}" if city else COUNTS
    return f'<a href="{COUNTS}">{e(shown.removeprefix("https://"))}</a>'


def _without(value: Any, key: str) -> Any:
    """``value`` with every mapping's ``key`` emptied, however deep."""
    if isinstance(value, Mapping):
        return {k: [] if k == key else _without(v, key) for k, v in value.items()}
    if isinstance(value, list):
        return [_without(v, key) for v in value]
    return value


def residents_facts(held: Mapping[str, Any]) -> dict[str, Any]:
    """The facts as the residents' version reads them; ``held`` is left as it is.

    - No crash is listed on its own.
    - No street design: the route studies' barrier changes (a bike lane or a crosswalk
      they model, and the people it would help) are left out; what the studies
      observed stays.
    - A group of corners is never said to be heavily used by children: its walking
      and cycling counts can come from different corners, so no one corner is known to
      reach the mark.
    """
    out: dict[str, Any] = copy.deepcopy(dict(held))
    for part in ("entries", "route_findings"):
        if part in out:
            out[part] = _without(out[part], "barriers")
    found = out.get("route_findings")
    if isinstance(found, dict) and "rule" in found:
        # The changes the studies model are left out above, so the rule does not promise
        # them (CR-10); the staff briefing has them.
        found["rule"] = RESIDENTS_RULE
    for x in out.get("entries", []):
        for record in x.get("recent_redesigns", []):
            record["since"] = None
        if x.get("kind") == "corridor" and "routes" in x:
            x["routes"]["heavy_children"] = False
    return out


def _kids(held: Mapping[str, Any]) -> list[Mapping[str, Any]]:
    heavy = set(nv.children_first(held))
    return [x for x in held["entries"] if x["id"] in heavy]


def counts_rows(held: Mapping[str, Any]) -> list[dict[str, Any]]:
    """One row of counts for each listed place, as the facts file gives them. Every
    count covers the ranking's years (``period``); a group of corners is counted
    together, its typical count too (``corners``)."""
    held = residents_facts(held)
    facts = cr.Facts(held)
    period = html.unescape(cr._years(facts))
    heavy = {x["id"] for x in _kids(held)}
    rows = []
    for x in held["entries"]:
        f = x["figures"]

        def figure(key: str, f: Mapping[str, Any] = f) -> Any:
            got = f.get(key)
            if got is None or got not in facts.numbers:
                return ""
            # The figure exactly as the page words it ("about 2.5"), so the table
            # and the download never round the same count two ways.
            shown = html.unescape(facts.text(got)).strip().removeprefix("about ").strip()
            # A bound stays a bound ("under 0.1"), never a point figure (AR-05).
            if not re.fullmatch(r"\d[\d,]*(?:\.\d+)?", shown):
                return shown
            number = shown.replace(",", "")
            return float(number) if "." in number else int(number)

        rows.append(
            {
                "place": x["place"],
                "name": x["name"],
                "period": period,
                "corners": len(x.get("corners") or [x]),
                "bike_crashes": figure("bike_crashes"),
                "injury_crashes": figure("injury_crashes"),
                "serious_or_fatal_crashes": figure("severe_crashes"),
                "child_cyclist_crashes": figure("child_crashes"),
                "typical_crashes": figure("typical_crashes"),
                # A group of corners is not judged: its walking and cycling counts can
                # come from different corners, so "no" would say more than is known.
                "high_estimated_school_travel": (
                    "not judged for a group of intersections"
                    if x.get("kind") == "corridor"
                    else "yes"
                    if x["id"] in heavy
                    else "no"
                ),
                # Geoff, 2026-12-11: corners on the city line are pointed out everywhere.
                "on_city_line": _on_line(x),
                # As its card says it: "Only 2 crashes: too few to be sure. One was
                # serious." (Geoff, 2026-12-20: such places are in the main list).
                "caveat": cr.few_line(x),
            }
        )
    return rows


def counts_csv(held: Mapping[str, Any], credit: str) -> str:
    """The listed places' counts as CSV, for residents to reuse; ``credit``, the crash
    records' credit, goes on every row, so a copied row keeps it."""
    out = io.StringIO()
    writer = csv.DictWriter(out, fieldnames=(*COLUMNS, "source"), lineterminator="\n")
    writer.writeheader()
    writer.writerows({**row, "source": credit} for row in counts_rows(held))
    return out.getvalue()


def _lead(city: str) -> str:
    """The opening for residents: what the report is for, in two sentences."""
    return (
        f'<p class="lead">This report is for residents of {city} who want safer streets for'
        " people on bikes. It lists the intersections where police recorded more bike crashes"
        f" than at similar intersections, and says how to bring one to the city. {cr.SIMILAR}"
        " What to build there is for the city's engineers to work out with the people who"
        " use the intersection.</p>"
    )


def _on_line_places(held: Mapping[str, Any]) -> tuple[str, int]:
    """The listed places on the city line, as the staff report's next step names them,
    and how many; ("", 0) with none."""
    ids: list[str] = next(
        (s["for"] for s in held.get("next_steps", []) if s["step"] == "city_line"), []
    )
    listed = [str(x["place"]) for x in held["entries"] if x["id"] in ids]
    return (cr._places(listed) if listed else ""), len(listed)


def check(words: str, contact: str, place: str, address: str, root: str | None) -> str:
    """The first step: what has changed since the crashes, in the city page's ``words``
    (``change_tips.check``), with its button and, for paper, the address to write to."""
    if button := change_tips.button(contact, place, address, root):
        words += f" To tell us, write to {e(contact)} and name the intersection."
    # This report's apostrophes are straight.
    return f"<li>{words}{button}</li>".replace("’", "'")


def _raise(
    facts: cr.Facts,
    who: Mapping[str, Any],
    plans: Mapping[str, Mapping[str, Any]],
    plan_source: Mapping[str, Any] | None,
    check: str = "",
) -> str:
    held = facts.held
    city = e(str(held["city"]["name"]))
    steps = [check] if check else []
    committee = who.get("committee") or {}
    if committee:
        steps.append(
            f"<li><strong>Start with the {cr._linked(e(committee['url']), e(committee['name']))}"
            if committee.get("url")
            else f"<li><strong>Start with the {e(committee['name'])}"
        )
        steps[-1] += (
            ".</strong> It advises the city council on walking and cycling. Each meeting has"
            " a time for public comment, and its agenda says how to send written comments"
            " beforehand.</li>"
        )
    if who.get("council"):
        steps.append(
            f"<li><strong>Speak at a {e(who['council'])} meeting.</strong> During public"
            " comment anyone may speak briefly on a matter not on the agenda. Nothing is"
            " decided on it that night, but it goes on the record, and staff may be"
            " asked to look into it.</li>"
        )
    kids = _kids(held)
    safe = who.get("safe_routes") or {}
    if kids and safe:
        name = cr._linked(e(safe["url"]), e(safe["name"])) if safe.get("url") else e(safe["name"])
        places = cr._places([str(x["place"]) for x in kids])
        steps.append(
            f"<li><strong>For {places}, also contact the {name}.</strong>"
            # What a busy school route is was said in the opening (``_summary``), which
            # names the places on one whenever this step is given.
            f" {'It is' if len(kids) == 1 else 'Each is'} on an estimated busy school route,"
            " so schools and parent groups there may already be asking about it.</li>"
        )
    line, many = _on_line_places(held)
    if line:
        # Geoff, 2026-12-11: corners on the city line are pointed out everywhere; CL-05:
        # who is across the line is asked, not assumed.
        steps.append(
            f"<li><strong>For {line}, ask who is responsible for the other side of the"
            f" boundary.</strong> {'It is' if many == 1 else 'Each is'} on the city boundary."
            " A change there may need work from both sides.</li>"
        )
    if plan_source and plan_source.get("url"):
        # "The Los Altos ... Plan", but "Let's Bike Oakland, Oakland Bike Plan (2019)" with no
        # "The" before its own title (``city_report._the_name``), as the staff report says it.
        named = cr._linked(e(plan_source["url"]), e(cr._the_name(plan_source["name"], True)))
        listed = {x["id"]: str(x["place"]) for x in held["entries"]}
        cited = [
            (e(listed[k]), e(str(v["row"])) if v.get("row") else "page " + e(str(v["page"])), v)
            for k, v in sorted(plans.items(), key=lambda kv: int(listed.get(kv[0], "0")))
            if k in listed
        ]
        found = [f"place {place} ({ref})" for place, ref, _ in cited]
        # A plan read from its project tables is cited by table row, not PDF page; said
        # before the list, so the list is not followed by a clause about it.
        by = (
            "each with its row in the plan's project tables"
            if any(v.get("row") for v in plans.values())
            else "each with its page in the plan's PDF"
        )

        def projects(verb: str) -> str:
            """ " It has projects at these places, each with ...: place 1 (page 12) and
            place 3 (page 14).", or for one place " It has a project at place 1 (page 12
            of the plan's PDF)." (review RW-02: "these places" said of one did not read)."""
            if not found:
                return ""
            if len(cited) == 1:
                place, ref, v = cited[0]
                where = ", in the plan's project tables" if v.get("row") else " of the plan's PDF"
                return f" It {verb} a project at place {place} ({ref}{where})."
            return f" It {verb} projects at these places, {by}: {cr._and(found)}."

        if plan_source.get("draft"):
            # A draft has not been adopted: its projects are proposals, not agreements.
            steps.append(
                f"<li><strong>Point to the city's own plan.</strong> {named} is a draft"
                " plan for walking and cycling, not yet adopted when this report was made."
                + projects("proposes")
                + " Ask whether the plan has been adopted since, and where a place stands in"
                " it: that keeps the talk on what the city has proposed.</li>"
            )
        else:
            steps.append(
                f"<li><strong>Point to the city's own plan.</strong> {named} sets the"
                " city's priorities for walking and cycling."
                + projects("has")
                + " Asking where a place stands in the plan keeps the talk on what the city"
                " has already agreed.</li>"
            )
    steps.append(
        "<li><strong>What to bring.</strong> The place's name and number in this report, and"
        f" its link to the crash map; its row in the counts file ({_counts_link(facts)});"
        " what you see there"
        " yourself (when it is busy, where people wait to cross); and this report's sources."
        " Ask what the city already knows or plans there, rather than proposing a design.</li>"
    )
    return (
        '<section class="steps"><h2>How to raise this</h2>'
        f"<p>Who at the City of {city} handles street safety, how to reach them, and what to"
        " bring.</p>"
        f"<ol>{''.join(steps)}</ol></section>"
    )


def body(
    held: Mapping[str, Any],
    built: str,
    who: Mapping[str, Any],
    pictures: Mapping[str, str] | None = None,
    plans: Mapping[str, Mapping[str, Any]] | None = None,
    plan_source: Mapping[str, Any] | None = None,
    credits: Sequence[str] | None = None,
    draft: str | None = None,
    links: Mapping[str, Sequence[tuple[str, str]]] | None = None,
    check: str = "",
) -> str:
    """The residents' page body from the city's facts. ``who``: the city's entry in
    ``advocate.yaml``. ``plans``: the places in the city's plan (``plan_refs``);
    ``plan_source``: the plan's name and address (``narrative.plan_sources``); ``draft``:
    as for ``city_report.body``; ``links``: likewise; ``check``: the
    first step (``check``), what has changed."""
    held = residents_facts(held)
    facts = cr.Facts(held)
    city = e(held["city"]["name"])
    entries = held["entries"]
    names = {x["id"]: str(x["place"]) for x in entries}
    spots = {x["id"]: f"place {x['place']}" for x in entries}
    printed = cr._site(facts, cr.CRASH_MAP)
    # The opening above (``_lead``) has said what the list is and what a similar
    # intersection is.
    opening = cr._summary(facts, introduced=True, short=True)
    listed = cr.with_lead(facts, entries, [cr._entry(facts, x, pictures or {}) for x in entries])
    sources = cr.sources_line(held.get("credits", []) if credits is None else credits, links)
    return (
        f'<div class="report"><div class="band">{cr.qr(cr._site(facts, "report/" + PAGE), cr.WEB_VERSION)}'
        '<p class="kicker">For residents</p>'
        f"<h1>Bike safety in {city}: places to raise</h1>"
        f'<p class="sub">Records {cr._through(held)} {e(held["records_through"])} · made {e(built)}'
        f' · Source: <a href="{e(cr.SITE)}">bikesafetyca.org</a></p>'
        f"{cr._headline(facts)}</div>{cr.draft_note(draft)}{_lead(city)}"
        + (f"<p>{opening}</p>" if opening else "")
        + cr.on_line_count(facts)
        + cr.children_said(facts)
        + held.get("helps", {}).get("residents", "")
        + (f"<h2>{PLACES}</h2>" if entries else "")
        + cr.places_table(facts, entries)
        + f'<p class="map-address">Every place listed here is on the crash map:'
        f' <a href="{e(printed)}">{e(printed.removeprefix("https://"))}</a></p>'
        f"{_raise(facts, who, plans or {}, plan_source, check)}"
        f"<h2>The places: {cr.LIST_NAME}</h2><p>{cr.order(facts)} {cr._covers(facts)} Each place name links"
        f" to the crash map there.{cr.site_numbers_said(facts)}</p>"
        f'{cr._plan_para(facts)}<ol class="corners">{listed}</ol>'
        f"{cr._risk(facts, names)}"
        # Corners the city has rebuilt and still watches, as the staff report and the
        # city page name them.
        f"{cr._findings(facts, spots)}{cr._changed_watching(held)}{cr._limits(facts, steps=False)}"
        f"{cr.scoring(facts, spots)}"
        f'<section class="credits"><h2>Sources</h2><p>{sources}</p>'
        # The counts are said at each place, so they are a download only (Geoff, 2026-12-11).
        f"<p>The figures for each place cover {cr._years(facts)}. They are the bike crashes"
        " police recorded, the number a similar intersection would usually have (an"
        " estimate from the crash model), the serious or fatal crashes, whether the place is"
        " on an estimated busy school route, and whether it rests on too few crashes to be"
        " sure."
        f" Download them (CSV): {_counts_link(facts)}. The file holds counts only. It lists"
        f" no crash on its own.{cr._rounded_note()}</p></section></div>"
    )
