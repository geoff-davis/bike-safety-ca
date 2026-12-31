"""Crash summaries and the movement map: ``python -m bike_safety_ca.report --config ...``.

Steps: ``summary`` (tables of totals, printed and written as CSV) and ``map``
(the crash movement map).  With no step named, both run.  Everything goes to
``output/``, which is git-ignored.  The map shows individual crash records,
with the TIMS and CCRS credits.
"""

from __future__ import annotations

import argparse
import json
import logging
import math
import re
from pathlib import Path
from typing import Any
from urllib.parse import urlencode

import geopandas as gpd
import pandas as pd
from shapely.geometry.base import BaseGeometry

from bike_safety_ca import config as settings
from bike_safety_ca.checks import change_files, corridors, reporting
from bike_safety_ca.cli import chosen_steps
from bike_safety_ca.crashes import california
from bike_safety_ca.network import area as outlines
from bike_safety_ca.network import junctions
from bike_safety_ca.network import streets as street_table
from bike_safety_ca.report import (
    changed,
    corner_states,
    movement,
    ranking,
    street_choice,
    study_streets,
    summary,
    walking,
)
from bike_safety_ca.report import crashes as crash_table
from bike_safety_ca.report.places import CALIFORNIA
from crash_corners import age_label
from crash_corners.io import crs_tag, read_shapes

STEPS = ["summary", "map"]


def framing_url(
    framing: settings.Print, page: Path, places: list[dict[str, Any]] | None = None
) -> str:
    """The map page's address that opens on ``framing``.

    An ``at`` is looked up among the intersections the page draws, and must name exactly one.
    A ``rank`` is the ``rank``-th of ``places`` (the city report's places, as
    ``print_places`` gives them), framed on all its corners and titled with its name.
    """
    asked = [("view", "risk")] if framing.view == "risk" else []
    centre = framing.centre
    if framing.rank is not None:
        place = (places or [])[framing.rank - 1]
        if place.get("wide"):
            asked.append(("area", "all"))
        asked.append(("place", f"#{framing.rank} · {place['n']}"))
        url = page.resolve().as_uri() + f"?{urlencode(asked)}"
        (lat, lon), zoom = fit(place["points"], framing.zoom or settings.TOP_ZOOM)
        return f"{url}#{lat:.5f},{lon:.5f},{zoom:g}"
    if framing.at is not None:
        # The paper's title names the corner, with its rank for a ``corner-N`` framing.
        rank = re.fullmatch(r"corner-(\d+)", framing.name)
        asked.append(("place", f"#{rank.group(1)} · {framing.at}" if rank else framing.at))
    url = page.resolve().as_uri() + (f"?{urlencode(asked)}" if asked else "")
    if framing.at is not None:
        text = page.read_text()
        drawn, _ = json.JSONDecoder().raw_decode(text, text.index("const SITES=") + 12)
        found = [(s["lat"], s["lon"]) for s in drawn if s.get("n") == framing.at]
        if len(found) != 1:
            raise ValueError(
                f"prints: {framing.name}: {len(found) or 'no'} intersections on the map are "
                f"named {framing.at!r}; use the name exactly as the map shows it, or a centre"
            )
        centre = found[0]
    if centre is None:
        return url  # the map's opening view
    return f"{url}#{centre[0]:.5f},{centre[1]:.5f},{framing.zoom:g}"


# The map on a printed page is at least this many pixels across, and a place's corners
# are kept this far inside it (as a share of the width) when its print is framed.
PRINT_PX = 600
PRINT_MARGIN = 1.5


def fit(points: list[tuple[float, float]], most: float) -> tuple[tuple[float, float], float]:
    """The centre of ``points`` and the closest zoom, at most ``most``, that shows them all
    on a printed page."""
    lats, lons = [p[0] for p in points], [p[1] for p in points]
    lat, lon = (min(lats) + max(lats)) / 2, (min(lons) + max(lons)) / 2
    cos = math.cos(math.radians(lat))
    span = max((max(lats) - min(lats)) * 111_320, (max(lons) - min(lons)) * 111_320 * cos)
    if span <= 0:
        return (lat, lon), most
    # Web Mercator: 156,543 m a pixel at zoom 0 on the equator, halved at each zoom.
    widest = math.log2(156_543.03 * cos * PRINT_PX / (span * PRINT_MARGIN))
    return (lat, lon), min(most, max(1.0, math.floor(widest * 2) / 2))


def print_places(
    framings: tuple[settings.Print, ...], facts: Path | None, city: str
) -> list[dict[str, Any]] | None:
    """The city report's places, in its order, for the ``rank`` framings (``{top: N}``):
    each its name (``n``), its corners' ``points``, and ``wide`` where a crash counted
    at it is beyond the city line. ``None`` when no framing has a
    rank or no ``facts.json`` was given. A facts file for another city, or one whose
    places are not whole (no list of entries, places not numbered 1 to N, a place with
    no name or no corner, a corner with no position) is refused before any print is
    changed; an empty list of entries is a report with no places."""
    if facts is None or not any(f.rank for f in framings):
        return None
    held = json.loads(facts.read_text())
    named = (held.get("city") or {}).get("name") if isinstance(held, dict) else None
    if named != city:
        raise ValueError(f"{facts}: the facts are for {named!r}, not {city!r}")
    entries = held.get("entries")
    if not isinstance(entries, list):
        raise ValueError(f"{facts}: no list of entries")
    places = []
    for entry in entries:
        corners = entry.get("corners") if isinstance(entry, dict) else None
        name = entry.get("name") if isinstance(entry, dict) else None
        if not (isinstance(name, str) and name and isinstance(corners, list) and corners):
            raise ValueError(f"{facts}: an entry with no name or no corners: {entry!r:.80}")
        points = [(c.get("lat"), c.get("lon")) for c in corners if isinstance(c, dict)]
        if len(points) != len(corners) or not all(_number(a) and _number(b) for a, b in points):
            raise ValueError(f"{facts}: {name}: a corner with no position")
        # The map opens on the city and its margin (``area=all``) where a crash counted at
        # the place is beyond the city line, as the report's picture of it does.
        wide = any(isinstance(c, dict) and c.get("crashes_beyond_line") for c in corners)
        places.append((entry.get("place"), {"n": name, "points": points, "wide": wide}))
    numbers = [at for at, _ in places]
    whole = all(isinstance(at, int) and not isinstance(at, bool) for at in numbers)
    if not whole or sorted(numbers) != list(range(1, len(places) + 1)):
        raise ValueError(f"{facts}: the places are not numbered 1 to {len(places)}")
    return [place for _, place in sorted(places, key=lambda item: item[0])]


def _number(value: object) -> bool:
    return isinstance(value, int | float) and not isinstance(value, bool) and math.isfinite(value)


def print_framings(
    framings: tuple[settings.Print, ...],
    page: Path,
    out: Path,
    places: list[dict[str, Any]] | None,
    ranked: bool,
) -> list[Path]:
    """Print each framing of the map page to ``<name>.pdf`` in ``out``.

    ``places`` are the city report's places (``print_places``), by which a ``rank``
    framing is placed; ``None`` leaves every ``rank`` framing and its print as they are,
    with a warning (the report's facts are written after the map, from its ranking).
    ``ranked`` says whether the page itself lists ranked corners, which a risk framing
    needs: without them the page has no risk view.  A ``rank`` past the report's last
    place is left out, with a warning, and its old print removed, so a city whose list
    grew shorter keeps no stale place.  Every framing is checked before anything in
    ``out`` is changed.  The place of each ``rank`` print is recorded in
    ``settings.PRINTED_PLACES``.
    """
    from bike_safety_ca.hospital import pdf as printer

    if places is None and any(f.rank for f in framings):
        logging.warning(
            "prints: the top places' prints follow the city report (--facts); not printed"
        )
        framings = tuple(f for f in framings if f.rank is None)
    count = len(places or [])
    kept = [f for f in framings if f.rank is None or f.rank <= count]
    for framing in kept:
        if framing.view == "risk" and not ranked:
            raise ValueError(
                f"prints: {framing.name}: a risk framing needs ranked corners (--ranking with"
                " corners in the city), and this map has no ranked corners"
            )
    urls = [(framing, framing_url(framing, page, places)) for framing in kept]
    record = out / settings.PRINTED_PLACES
    done = _places(record)
    for framing in framings:
        if framing not in kept:
            logging.warning(
                "prints: %s: the city report lists %d places; not printed",
                framing.name,
                count,
            )
            (out / f"{framing.name}.pdf").unlink(missing_ok=True)
            done.pop(f"{framing.name}.pdf", None)
    written = []
    for framing, url in urls:
        target = out / f"{framing.name}.pdf"
        done.pop(target.name, None)  # until it is printed again
        _keep(record, done)
        written.append(printer.print_url(url, target, wait_ms=15000))
        if framing.rank is not None:
            done[target.name] = (places or [])[framing.rank - 1]["n"]
    if done or record.is_file():
        _keep(record, done)
    return written


def _places(record: Path) -> dict[str, str]:
    """The places recorded beside the prints; none from a record that is missing or
    damaged (cut short, say), which the run then writes afresh."""
    try:
        held = json.loads(record.read_text()) if record.is_file() else {}
    except ValueError:
        return {}
    return {k: v for k, v in held.items() if isinstance(v, str)} if isinstance(held, dict) else {}


def _keep(record: Path, places: dict[str, str]) -> None:
    """Write the record whole or not at all: to a file beside it, then put in its place."""
    draft = record.with_suffix(".json.part")
    draft.write_text(json.dumps(places, indent=1, ensure_ascii=False) + "\n")
    draft.replace(record)


def _feet(metres: float) -> str:
    """A margin as the site's pages give a distance: "about 490 feet (150 m)", to the
    nearest 10 feet (100 from 1,000; 5 under 100 and 1 under 10, so a short margin is
    not rounded up to 10 feet), one that rounds to no feet as "less than 1 foot", and
    none as "0 feet (0 m)". The crash map rounds its own the same way (``FEET`` there),
    halves upward as JavaScript does."""
    if metres == 0:
        return "0 feet (0 m)"
    feet = metres * 3.28084
    step = 1 if feet < 10 else 5 if feet < 100 else 10 if feet < 1000 else 100
    shown = math.floor(feet / step + 0.5) * step
    if shown == 0:
        return f"less than 1 foot ({metres:g} m)"
    return f"about {shown:,} {'foot' if shown == 1 else 'feet'} ({metres:g} m)"


def area_label(
    city: str,
    *,
    on_line: bool,
    area_margin_m: float | None,
    map_margin_m: float | None,
    from_margin: bool,
) -> str:
    """The crash map's name for its wider area, the area menu's second choice.

    A map drawn to a margin (``map_margin_m``) is the city and that margin.  A margin
    of 0 adds nothing around the city, but the choice still differs from the first,
    which keeps only crashes filed under the city: it takes every crash inside the city
    limits, whichever agency filed it, and is named so (MWP-03).  Where the
    outline is the city limit (``on_line``) the wider area adds only the crashes on its
    line.  An outline that is the city and ``area_margin_m`` around it (``from_margin``,
    see ``_city_and_margin``) is named as the methods page names it; any other, such as
    an area given with --area or the config's ``area_file`` (CLN-04), keeps the plain
    "whole area".
    """
    within = f"All crashes within the {city} city limits"
    if map_margin_m:
        return f"{city} and {_feet(map_margin_m)} around it"
    if map_margin_m is not None:  # 0: the map is drawn to the city itself
        return within
    if on_line:
        return f"{city}, with intersections on the city boundary"
    if area_margin_m is not None and from_margin:
        return f"{city} and {_feet(area_margin_m)} around it" if area_margin_m else within
    return "whole area"


def _from_margin(
    config: settings.Config, area: Path | None, city: BaseGeometry | None, outline: BaseGeometry
) -> bool:
    """Whether the outline is the one the build made from ``area_margin_m``: none was
    supplied (--area, ``area`` here, or the config's ``area_file``), since a supplied
    outline is not known to be that margin however it lies (CLN-04), and it is the city
    and that margin (``_city_and_margin``)."""
    if city is None or config.area_margin_m is None:
        return False
    if area is not None or config.area_file is not None:
        return False
    return _city_and_margin(city, outline, config.area_margin_m)


def _city_and_margin(city: BaseGeometry, outline: BaseGeometry, margin_m: float) -> bool:
    """Whether an outline is the city and at most ``margin_m`` metres around it, as
    ``area_margin_m`` makes it (kept within the listed cities, so it need not reach the
    full margin everywhere): it covers the city and lies within the margin, allowing for
    how each was stored."""
    lost = city.difference(outline).area <= 1e-6 * city.area
    return bool(lost and outline.difference(city.buffer(margin_m + 1)).area <= 1e-6 * outline.area)


def _same_shape(a: BaseGeometry, b: BaseGeometry) -> bool:
    """Whether two outlines cover the same ground, allowing for how each was stored."""
    return bool(a.symmetric_difference(b).area <= 1e-6 * max(a.area, b.area))


def _deciding(args: argparse.Namespace, years: tuple[int, int] | None) -> Any:
    """``corner_states.decide`` for this run's ranking, changes and route studies, given
    the map's bike crashes (``None`` before the map is drawn)."""
    changes_file = args.out / (changed.WALKING_FILE if args.walking else changed.FILE)
    changes = changed.load(changes_file)
    school = None
    if args.routes:
        from bike_safety_ca.site import build  # it imports the report's modules

        school = corner_states.schools_from(build.route_studies_in(args.routes))

    def states_from(crashes: list[dict[str, Any]] | None) -> corner_states.States:
        return corner_states.States(
            corner_states.decide(
                args.ranking,
                crashes=crashes,
                years=years,
                changes=changes,
                school=school,
                changes_digest=corner_states.digest(changes_file),
                routes=corner_states.route_names(args.routes),
                risky_top=args.top,
            )
        )

    return states_from


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("steps", nargs="*", help=f"any of: {' '.join(STEPS)} (default: all)")
    parser.add_argument("--config", type=Path, required=True)
    parser.add_argument("--crashes", type=Path, default=Path("data/processed/crashes"))
    parser.add_argument("--area", type=Path, help="your own outline of the area")
    parser.add_argument("--processed", type=Path, default=Path("data/processed"))
    parser.add_argument("--out", type=Path, default=Path("output"))
    parser.add_argument(
        "--ranking",
        type=Path,
        help="the model's intersection_ranking.csv: adds a switch to its top corners on the"
        " map and writes top_corners.md beside it, and unusual_list.md if any intersection"
        " has more crashes than similar ones",
    )
    parser.add_argument(
        "--facts",
        type=Path,
        help="the city report's facts.json (python -m bike_safety_ca.actions): the config's"
        " {top: N} prints show its first N places; without it they are left as they are",
    )
    parser.add_argument(
        "--walking",
        action="store_true",
        help=f"with the map step alone: draw {walking.FILE}, of pedestrian crashes, from the "
        "ranking `model --walking` wrote, in a city whose settings have walking: true. Without "
        "--ranking, for a city with too few pedestrian crashes to rank, it has the recorded "
        "crashes and the streets alone",
    )
    parser.add_argument(
        "--other-ranking",
        type=Path,
        help="the ranking the other map is drawn from (the walking one for the crash map, the "
        "biking one with --walking): adds the switch between the two maps",
    )
    parser.add_argument(
        "--other-unranked",
        action="store_true",
        help="in place of --other-ranking, for the crash map of a city whose walking map has no "
        "ranking: adds the switch",
    )
    parser.add_argument("--top", type=int, default=20, help="how many top corners (default 20)")
    parser.add_argument(
        "--routes",
        type=Path,
        action="append",
        default=[],
        help="a walkbike-routes export for the city (a folder with site.json), as the site's"
        " cities.yaml lists them; repeat for more. With --ranking, a stand-out corner resting"
        " on too few crashes that is heavily used on routes to school is kept after the"
        " stronger ones (corner_states.json)",
    )
    parser.add_argument(
        "--pdf",
        action="store_true",
        help="print the config's map framings (prints:) when the map is made; with --ranking,"
        " also top_corners.pdf, predicted_risk.pdf (the map's risk view with its list of"
        " corners) and, if the city has any, unusual_corners.pdf (its view of the corners with"
        " unusually many crashes, with their list) and unusual_list.pdf (that list alone)",
    )
    parser.add_argument(
        "--offline",
        action="store_true",
        help="build the map library into the page, so it opens with no internet connection",
    )
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    config = settings.load(args.config)
    steps = chosen_steps(parser, args.steps, STEPS)
    if args.walking:
        if not config.walking:
            parser.error(f"--walking: {config.city}'s settings lack walking: true")
        if list(steps) != ["map"] or args.pdf:
            parser.error("--walking goes with the map step alone and no --pdf")
        if args.ranking is None and args.other_ranking is None:
            parser.error("--walking needs --ranking, or the crash map's as --other-ranking")
    if args.other_unranked:
        if args.walking or not config.walking or args.other_ranking is not None:
            parser.error(
                "--other-unranked is for the crash map of a city whose settings have "
                "walking: true, in place of --other-ranking"
            )
        if "map" not in steps:
            parser.error("--other-unranked goes with the map step")
    # For every run: a walking ranking read as a biking one would also replace its lists.
    wrong = walking.mixed_up(args.walking, args.ranking, args.other_ranking, config.walking)
    if wrong:
        parser.error(wrong)
    # The report's places for the {top: N} prints, read and checked before anything is
    # written, so facts that are not whole stop the run with every output as it was.
    places = (
        print_places(config.prints, args.facts, config.city)
        if "map" in steps and args.pdf
        else None
    )
    chosen = outlines.chosen(config, args.processed / "boundaries", args.area)
    assert chosen["area"] is not None
    outline = read_shapes(chosen["area"]).to_crs(config.crs).union_all()
    # Read out to the edge reach: the map also shows a crash recorded just
    # outside the outline when its intersection is inside (``shown`` below).
    nearby = crash_table.load(
        args.crashes, config, outline.buffer(junctions.EDGE_REACH_M), args.walking
    )
    crashes = nearby[nearby.geometry.within(outline)]
    parties = pd.read_parquet(args.crashes / "parties_merged.parquet")
    # Lasting falls in the reports of the departments the city relies on
    # (``checks.reporting.city_drops``): written with the summary, and warned of on the
    # map.  None without the merged crash table.
    merged = args.crashes / f"crashes_merged_{crs_tag(config.crs)}.parquet"
    reported = (
        reporting.load(
            args.crashes, config.crs, config.first_year, unknown=True, columns=reporting.DROP_FIELDS
        )
        if merged.exists()
        else None
    )
    drops = None if reported is None else reporting.city_drops(reported, config.city)
    # Years the city's police reports run short of its neighbours' trend
    # (``checks.reporting.short_years``): the caution names them.
    short = None if reported is None else reporting.short_years(reported, config.city)
    if "summary" in steps:
        seen = None
        if config.map_margin_m is not None and chosen["city_limit"] is not None:
            seen = read_shapes(chosen["city_limit"]).to_crs(config.crs).union_all()
            seen = seen.buffer(config.map_margin_m)
        town = movement.city_crashes(crashes, seen)
        scopes = {"area": crashes, config.city.lower().replace(" ", "_"): town}
        for scope, rows in scopes.items():
            found = summary.tables(rows, parties, config.child_max_age)
            found = {  # headings follow the config's child age
                name: table.rename(
                    index=lambda v: age_label(v, config.child_max_age) if isinstance(v, str) else v,
                    columns=lambda v: (
                        age_label(v, config.child_max_age) if isinstance(v, str) else v
                    ),
                )
                for name, table in found.items()
            }
            for name, table in found.items():
                print(f"\n{scope}: {name.replace('_', ' ')}\n{table.to_string()}")
            for written in summary.write(found, args.out / "summary", scope):
                logging.info("wrote %s", written)
        if drops is not None:
            path = args.out / "summary" / f"{config.city.lower().replace(' ', '_')}_reporting.csv"
            drops.to_csv(path, index=False)
            logging.info("wrote %s", path)
        if short is not None:
            stem = config.city.lower().replace(" ", "_")
            path = args.out / "summary" / f"{stem}_reporting_years.csv"
            short.to_csv(path, index=False)
            logging.info("wrote %s", path)
    # None with no crashes to date them: the map is then the streets alone.
    years = (int(crashes.year.min()), int(crashes.year.max())) if len(crashes) else None
    # The ranking's own years, where it records them: its counts and estimates are for those.
    ranked_years = ranking.ranked_years(args.ranking, years)
    # Every corner's standing is decided once (``report.corner_states``) and written beside
    # the ranking, for the map, the lists and the site to read: first without the crashes
    # (the risky list and the stand-out corners need none), then from the map's crashes.
    states_from = _deciding(args, ranked_years) if args.ranking else None
    early = states_from(None) if states_from is not None else None
    top = ranking.top(args.ranking, args.top, early) if args.ranking else None
    decided: dict[str, corner_states.States] = {}
    if "map" in steps:
        ways = gpd.read_parquet(street_table.path(args.processed / "network", config.crs))
        limit = chosen["city_limit"]
        centre = read_shapes(limit).geometry if limit is not None else None
        # A bike crash recorded just outside the outline is drawn when the
        # ranking counts it: at an intersection inside (``assign_in_area``).
        sites, names = junctions.build_junctions(ways, outline)
        at_edge = junctions.assign_in_area(
            crash_table.cyclists(nearby), sites.geometry, names, ways, outline
        ).index
        inside = nearby.geometry.within(outline)
        # ``at_edge`` marks the ones outside the outline, for the page and the site,
        # whose summary counts only the crashes inside.
        shown = nearby[inside | nearby.merged_id.isin(at_edge)].assign(at_edge=~inside)
        view = None
        # The line drawn on the map is the city limit where there is one, even where the
        # outline takes in more (a pooled area, of which the map shows the city and a margin);
        # a custom area with no city limit has its own edge drawn.
        city = read_shapes(limit).to_crs(config.crs).union_all() if limit is not None else None
        # Where the outline is the city limit, the whole area adds only the crashes on its
        # line (at_edge): say so.  An outline that takes in more (a custom area) keeps its name.
        if config.map_margin_m is not None:
            if city is None:
                parser.error("map_margin_m in the config needs a city limit to measure from")
            view = city.buffer(config.map_margin_m)
        view_label = area_label(
            config.city,
            on_line=city is not None and _same_shape(city, outline),
            area_margin_m=config.area_margin_m,
            map_margin_m=config.map_margin_m,
            from_margin=_from_margin(config, args.area, city, outline),
        )
        standouts = ranking.standouts(args.ranking, ranked_years, early) if args.ranking else None
        markers = ranking.markers(top, ranked_years) if top is not None else None
        # Changed corners (issue 414): those still being watched or cleared leave the
        # stand-out list; the map's list and marks are the states' (``map_lists``).
        listed_map, changed_marks = (
            corner_states.map_lists(early, standouts, markers or (), ranked_years)
            if early is not None
            else (None, [])
        )

        def decide(rows: list[dict[str, Any]]) -> tuple[dict[str, Any] | None, list[Any]]:
            assert states_from is not None
            decided["states"] = states_from(rows)
            return corner_states.map_lists(
                decided["states"], standouts, markers or (), ranked_years
            )

        # The streets to study, from the city's corridor table beside its ranking folder,
        # drawn inside the city (the piece the table counts) as the report lists them.
        study, study_how = None, None
        # That table is of bike crashes: the walking map's streets are the ones with the most
        # pedestrian crashes on record, with no estimate.
        named = args.ranking or (args.other_ranking if args.walking else None)
        if named is not None:
            folder = named.parent.parent
            area = city.intersection(outline) if city is not None else outline
            table_rows = pd.DataFrame() if args.walking else study_streets.table(folder)
            # Which crashes are each street's, by the street model's own match: the corridor
            # tables keep only their number.
            of_street = None
            if len(table_rows) or args.walking:
                network = street_table.path(args.processed / "network", config.crs)
                inside_city = (
                    read_shapes(limit).to_crs(config.crs).union_all() if limit is not None else None
                )
                data = corridors.load(
                    config, args.crashes, network, outline, inside_city, args.walking
                )
                if args.walking:
                    table_rows, of_street = study_streets.recorded(
                        data, config.city if limit is not None else None
                    )
                else:
                    of_street = study_streets.matched(data, [str(n) for n in table_rows.index])
            study = study_streets.lines(
                table_rows, ways, area, study_streets.full_names(named), of_street
            )
            study_how = None if args.walking else study_streets.method(folder)
        points, people = california.map_tables(shown, parties)
        if args.walking:
            points["type_label"] = walking.label(points, shown, people)
        elif (off_road := crash_table.off_road(shown)) is not None:
            # The bike map draws a pedestrian the record puts off the road at the street's edge.
            points[crash_table.OFF_ROAD] = off_road.to_numpy(bool)
        written = movement.build(
            points,
            people,
            ways,
            config,
            args.out / (walking.FILE if args.walking else "crash_movement_map.html"),
            centre,
            area=outline,
            offline=args.offline,
            ranked=markers,
            circles=ranking.circles(args.ranking, ranked_years) if args.ranking else None,
            unusual=listed_map,
            changed=changed_marks,
            decide=decide if states_from is not None else None,
            study=study,
            study_how=study_how,
            # The ranking's corners in the city, for the kinds of crash that stand out.
            kind_corners=ranking._in_city(ranking.read(args.ranking)) if args.ranking else None,
            kind_years=ranked_years,
            view=view,
            view_label=view_label,
            margin_m=config.map_margin_m if view is not None else None,
            line=city if city is not None else outline,
            line_is_city=city is not None,
            chooser=street_choice.chooser(args.crashes, config.crs, CALIFORNIA.names),
            # The site's one sentence on the reporting first (``short_caution``, else ``caution``),
            # then the check's detail, its years the caution's (``reporting.notes``).
            warnings=[] if drops is None else reporting.notes(drops, short, config.city),
            drops=drops,
            change_lists=change_files.of(config.city),
            decided=[args.out / name for name in (changed.FILE, changed.WALKING_FILE)]
            if args.walking or args.other_ranking or args.other_unranked
            else (),
            walking=args.walking,
            other=walking.both(
                args.other_ranking,
                args.top,
                args.out / (changed.FILE if args.walking else changed.WALKING_FILE),
            )
            if args.other_ranking
            else (walking.NONE if args.other_unranked else None),
        )
        logging.info("wrote %s", written)
        if args.walking:  # the lists, prints and corner states are the biking map's
            return
        if top is not None and args.pdf:
            if top.empty:  # the page has no risk view to print
                logging.warning("no ranked corner in the city: predicted_risk.pdf not printed")
            else:
                from bike_safety_ca.hospital import pdf as printer

                risk = written.parent / "predicted_risk.pdf"
                printer.print_url(
                    written.resolve().as_uri() + "?view=risk&all=1", risk, wait_ms=15000
                )
                logging.info("wrote %s", risk)
        # The page has that view only if the ranking names such a corner (one from the
        # hand-built blend has no background to be above, and a small city may have none).
        final = (
            corner_states.map_lists(decided["states"], standouts, (), ranked_years)[0]
            if "states" in decided
            else listed_map
        )
        if final is not None and final["c"] and args.pdf:
            from bike_safety_ca.hospital import pdf as printer

            odd = written.parent / "unusual_corners.pdf"
            printer.print_url(
                written.resolve().as_uri() + "?view=unusual&all=1", odd, wait_ms=15000
            )
            logging.info("wrote %s", odd)
        if args.pdf and config.prints:
            ranked = top is not None and not top.empty  # the map has a risk view
            for target in print_framings(config.prints, written, args.out, places, ranked):
                logging.info("wrote %s", target)
    if top is not None:
        assert args.ranking is not None and states_from is not None and early is not None
        # A corner still watched or cleared after a change keeps its risky rank, with its
        # dated note (Geoff, 2026-12-19).
        notes = early.risky_notes()
        # The city page's one sentence on missing police reports, on both printed lists.
        caution = reporting.short_caution(short, config.city) if short is not None else None
        if caution is None and drops is not None:
            caution = reporting.caution(drops, config.city)
        for written in ranking.write(
            top, config.city, ranked_years, args.out, args.pdf, notes, caution
        ):
            logging.info("wrote %s", written)
        # What each corner's crashes share, as the map just written holds it.
        page = args.out / "crash_movement_map.html"
        text = page.read_text() if page.is_file() else ""
        on_map = ranking.held_unusual(text)
        # The states from the map's crashes: those this run's map was drawn from, or, with
        # no map made now, those of the map there is.
        states = decided.get("states") or states_from(ranking.held_crashes(text))
        logging.info("wrote %s", corner_states.write(args.ranking, states.data))
        # Without the changed corners still being watched or cleared, and with those
        # resting on too few crashes last, numbered as the map numbers them.
        odd_list = corner_states.listing_rows(ranking.read(args.ranking), states)
        patterns = ranking.shared_patterns(on_map)
        held = {
            (c["c"], c["n"])
            for c in on_map
            if isinstance(c.get("c"), int)
            and not isinstance(c.get("c"), bool)
            and isinstance(c.get("n"), str)
        }
        listed = odd_list.head(args.top) if odd_list is not None else None
        for written in ranking.write_unusual(
            listed, config.city, ranked_years, args.out, args.pdf, patterns, held, caution
        ):
            logging.info("wrote %s", written)


if __name__ == "__main__":
    main()
