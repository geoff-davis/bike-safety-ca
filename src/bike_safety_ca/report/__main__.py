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
import re
from pathlib import Path
from urllib.parse import urlencode

import geopandas as gpd
import pandas as pd
from shapely.geometry.base import BaseGeometry

from bike_safety_ca import age_label
from bike_safety_ca import config as settings
from bike_safety_ca.checks import reporting
from bike_safety_ca.cli import chosen_steps
from bike_safety_ca.io import crs_tag, read_shapes
from bike_safety_ca.network import area as outlines
from bike_safety_ca.network import junctions
from bike_safety_ca.network import streets as street_table
from bike_safety_ca.report import crashes as crash_table
from bike_safety_ca.report import movement, ranking, summary

STEPS = ["summary", "map"]


def framing_url(framing: settings.Print, page: Path) -> str:
    """The map page's address that opens on ``framing``.

    An ``at`` is looked up among the intersections the page draws, and must name exactly one.
    """
    asked = [("view", "risk")] if framing.view == "risk" else []
    centre = framing.centre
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


def print_framings(
    framings: tuple[settings.Print, ...], page: Path, out: Path, ranked: bool
) -> list[Path]:
    """Print each framing of the map page to ``<name>.pdf`` in ``out``.

    ``ranked`` says whether the page has ranked corners, which a risk framing needs: without
    them the page has no risk view.  Every framing is checked before anything is printed.
    """
    from bike_safety_ca.hospital import pdf as printer

    for framing in framings:
        if framing.view == "risk" and not ranked:
            raise ValueError(
                f"prints: {framing.name}: a risk framing needs ranked corners (--ranking with"
                " corners in the city), and this map has no ranked corners"
            )
    urls = [(framing.name, framing_url(framing, page)) for framing in framings]
    return [printer.print_url(url, out / f"{name}.pdf", wait_ms=15000) for name, url in urls]


def area_label(
    city: str,
    *,
    on_line: bool,
    area_margin_m: float | None,
    map_margin_m: float | None,
    from_margin: bool,
) -> str:
    """The crash map's name for its wider area, the area menu's second choice.

    A map drawn to a margin (``map_margin_m``) is the city and that margin.  Where the
    outline is the city limit (``on_line``) the wider area adds only the crashes on its
    line.  An outline that is the city and ``area_margin_m`` around it (``from_margin``,
    see ``_city_and_margin``) is named as the methods page names it; any other, such as
    an area given with --area or the config's ``area_file`` (CLN-04), keeps the plain
    "whole area".
    """
    if map_margin_m is not None:
        return f"{city} and {map_margin_m:g} m around it"
    if on_line:
        return f"{city}, with corners on the city line"
    if area_margin_m is not None and from_margin:
        return f"{city} and {area_margin_m:g} m around it"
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
        " map and writes top_corners.md beside it, and unusual_list.md if any corner stands out",
    )
    parser.add_argument("--top", type=int, default=20, help="how many top corners (default 20)")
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
    chosen = outlines.chosen(config, args.processed / "boundaries", args.area)
    assert chosen["area"] is not None
    outline = read_shapes(chosen["area"]).to_crs(config.crs).union_all()
    # Read out to the edge reach: the map also shows a crash recorded just
    # outside the outline when its intersection is inside (``shown`` below).
    nearby = crash_table.load(args.crashes, config, outline.buffer(junctions.EDGE_REACH_M))
    crashes = nearby[nearby.geometry.within(outline)]
    parties = pd.read_parquet(args.crashes / "parties_merged.parquet")
    # Lasting falls in the reports of the departments the city relies on
    # (``checks.reporting.city_drops``): written with the summary, and warned of on the
    # map.  None without the merged crash table.
    merged = args.crashes / f"crashes_merged_{crs_tag(config.crs)}.parquet"
    drops = (
        reporting.city_drops(
            reporting.load(
                args.crashes,
                config.crs,
                config.first_year,
                unknown=True,
                columns=reporting.DROP_FIELDS,
            ),
            config.city,
        )
        if merged.exists()
        else None
    )
    if "summary" in steps:
        scopes = {"area": crashes, config.city.lower().replace(" ", "_"): crashes[crashes.in_city]}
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
    top = ranking.top(args.ranking, args.top) if args.ranking else None
    # None with no crashes to date them: the map is then the streets alone.
    years = (int(crashes.year.min()), int(crashes.year.max())) if len(crashes) else None
    # The ranking's own years, where it records them: its counts and estimates are for those.
    ranked_years = ranking.ranked_years(args.ranking, years)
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
        standouts = ranking.standouts(args.ranking, ranked_years) if args.ranking else None
        written = movement.build(
            shown,
            parties[movement.PARTY_COLUMNS],
            ways,
            config,
            args.out / "crash_movement_map.html",
            centre,
            area=outline,
            offline=args.offline,
            ranked=ranking.markers(top, ranked_years) if top is not None else None,
            circles=ranking.circles(args.ranking, ranked_years) if args.ranking else None,
            unusual=standouts,
            view=view,
            view_label=view_label,
            margin_m=config.map_margin_m if view is not None else None,
            line=city if city is not None else outline,
            line_is_city=city is not None,
            warnings=[] if drops is None else reporting.drop_notes(drops, config.city),
            drops=drops,
        )
        logging.info("wrote %s", written)
        if top is not None and args.pdf:
            if top.empty:  # the page has no risk view to print
                logging.warning("no ranked corner in the city: predicted_risk.pdf not printed")
            else:
                from bike_safety_ca.hospital import pdf as printer

                risk = written.parent / "predicted_risk.pdf"
                printer.print_url(written.resolve().as_uri() + "?view=risk", risk, wait_ms=15000)
                logging.info("wrote %s", risk)
        # The page has that view only if the ranking names such a corner (one from the
        # hand-built blend has no background to be above, and a small city may have none).
        if standouts is not None and standouts["c"] and args.pdf:
            from bike_safety_ca.hospital import pdf as printer

            odd = written.parent / "unusual_corners.pdf"
            printer.print_url(written.resolve().as_uri() + "?view=unusual", odd, wait_ms=15000)
            logging.info("wrote %s", odd)
        if args.pdf and config.prints:
            ranked = top is not None and not top.empty
            for target in print_framings(config.prints, written, args.out, ranked):
                logging.info("wrote %s", target)
    if top is not None:
        for written in ranking.write(top, config.city, ranked_years, args.out, args.pdf):
            logging.info("wrote %s", written)
        odd_list = ranking.unusual(args.ranking)
        # What each corner's crashes share, as the map just written holds it.
        page = args.out / "crash_movement_map.html"
        on_map = ranking.held_unusual(page.read_text()) if page.is_file() else []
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
            listed, config.city, ranked_years, args.out, args.pdf, patterns, held
        ):
            logging.info("wrote %s", written)


if __name__ == "__main__":
    main()
