"""The figures needed to add a city to the site, read from its tables and outputs.

    uv run --locked python -m bike_safety_ca.site.new_city --config config/<city>.yaml \\
        --processed data/processed/<city> --out output/<city>_<date> \\
        [--routes ../walkbike-routes-reports/<study>/site ...]

Prints, for ``docs/adding_a_city.md``:

- a ``prints:`` line for the city's config: the middle of the 1st to 99th
  percentile of the cyclist crashes the crash map draws inside the city limit,
  so a few far-off points do not pull the page off the city;
- how many crashes the printed city map shows (``city.pdf``), once the report
  has been run with that framing;
- how far the ranking moves a corner's estimate towards its own count, for the
  range given in ``docs/forecasting_model.md``;
- for each walkbike-routes export, whether it keeps crash layers and whether
  its credits name them with the current wording.

It reads crash tables, so it runs in the main checkout and its output is not
shared with the reviewer beyond the figures above.
"""

from __future__ import annotations

import argparse
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

import geopandas as gpd
import pandas as pd

from bike_safety_ca import config as settings
from bike_safety_ca.config import Config
from bike_safety_ca.network import area as outlines
from bike_safety_ca.report import crashes as crash_table
from crash_corners.io import read_shapes

RANKING = Path("ranking") / "intersection_ranking.csv"
# The credit walkbike-routes gives the crash layers it takes from this project.
# An export made before the site moved names its old address, which the build updates.
CREDIT_NOW = "the crash model on safercorners.org"
CREDIT_BEFORE = "the crash model on bikesafetyca.org"
CREDIT_OLD = "bike-safety-ca, "
# The crash map's "In view" sentence, in each of its forms, with the line breaks and
# spaces a PDF's text may put between its words.
COVERAGE = re.compile(
    r"(\d[\d,]*)\s+of\s+the\s+(\d[\d,]*)\s+crash(?:es)?\s+that\s+match(?:es)?\s+the"
    r"\s+filters\s+(?:is|are)\s+in\s+view"
)


def city_crashes(
    config: Config, crashes: Path, processed: Path, area: Path | None = None
) -> gpd.GeoDataFrame:
    """The cyclist crashes the report's crash map draws, inside the city limit.

    The outlines are chosen as the report chooses them (``area.chosen``: the
    caller's, else the config's, else the ones built under ``processed``), and the
    crashes are the report's (``report.crashes.load``: merged, located injury crashes
    from the config's first year).  With no city limit, the whole outline is used.
    """
    chosen = outlines.chosen(config, processed / "boundaries", area)
    assert chosen["area"] is not None
    outline = read_shapes(chosen["area"]).to_crs(config.crs).union_all()
    rows = crash_table.cyclists(crash_table.load(crashes, config, outline))
    if chosen["city_limit"] is not None:
        rows = rows[rows.within(read_shapes(chosen["city_limit"]).to_crs(config.crs).union_all())]
    return rows


def print_centre(crashes: gpd.GeoDataFrame) -> tuple[float, float, int]:
    """The middle of the 1st–99th percentile extent of ``crashes``.

    Returns (latitude, longitude, crashes counted); the crashes may be in any
    projection.
    """
    if crashes.empty:
        raise ValueError("no cyclist crashes inside the city limit")
    points = crashes.to_crs("EPSG:4326").geometry
    lat, lon = points.y, points.x
    return (
        round(float(lat.quantile(0.01) + lat.quantile(0.99)) / 2, 5),
        round(float(lon.quantile(0.01) + lon.quantile(0.99)) / 2, 5),
        len(crashes),
    )


def own_count_weight(ranking: pd.DataFrame) -> float | None:
    """How far the estimates move from the background towards each corner's own count.

    The median of (estimate - background) / (observed - background) over corners
    whose count differs from the background by more than half a crash: 0 means the
    background alone, 1 the count alone.  None when there is no such corner, as in
    a ranking made by the hand-built blend, which has no background.
    """
    background = pd.to_numeric(ranking["background_bike_crashes"], errors="coerce")
    expected = pd.to_numeric(ranking["expected_bike_crashes"], errors="coerce")
    gap = pd.to_numeric(ranking["observed_bike_crashes"], errors="coerce") - background
    usable = gap.abs().gt(0.5) & expected.notna()
    if not usable.any():
        return None
    return float(((expected - background)[usable] / gap[usable]).median())


def print_coverage(text: str) -> tuple[int, int] | None:
    """(in view, matching the filters) from the text of a printed map, if it says."""
    found = COVERAGE.search(text)
    if found is None:
        return None
    return int(found[1].replace(",", "")), int(found[2].replace(",", ""))


def routes_problems(folder: Path) -> list[str]:
    """What keeps a walkbike-routes export from being published here; empty when it is ready.

    The export must keep crash layers (``crash_layers``), and one of its credits
    (``credits``) must name them with the current wording and none with the old.
    """
    meta_file = folder / "site.json"
    if not meta_file.exists():
        return [f"{meta_file} is missing"]
    meta = json.loads(meta_file.read_text())
    credits = [c if isinstance(c, str) else json.dumps(c) for c in meta.get("credits") or []]
    problems = []
    if not meta.get("crash_layers"):
        problems.append("no crash_layers")
    if any(CREDIT_OLD in credit for credit in credits):
        problems.append(f"crash credits still say {CREDIT_OLD!r}")
    elif not any(x in credit for x in (CREDIT_NOW, CREDIT_BEFORE) for credit in credits):
        problems.append(f"no credit names {CREDIT_NOW!r}")
    return problems


def _pdf_text(pdf: Path) -> str | None:
    tool = shutil.which("pdftotext")
    if tool is None or not pdf.exists():
        return None
    done = subprocess.run([tool, str(pdf), "-"], capture_output=True, text=True, check=False)
    return done.stdout if done.returncode == 0 else None


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n", 1)[0])
    parser.add_argument("--config", type=Path, required=True, help="the city's config")
    parser.add_argument(
        "--processed", type=Path, required=True, help="the city's data/processed folder"
    )
    parser.add_argument(
        "--crashes", type=Path, help="the city's crash tables (default: <processed>/crashes)"
    )
    parser.add_argument("--area", type=Path, help="your own outline, as given to the report")
    parser.add_argument("--out", type=Path, required=True, help="the city's output folder")
    parser.add_argument(
        "--routes", type=Path, nargs="*", default=[], help="walkbike-routes export folders"
    )
    args = parser.parse_args(argv)
    config = settings.load(args.config)
    ok = True

    _, _, n = print_centre(
        city_crashes(config, args.crashes or args.processed / "crashes", args.processed, args.area)
    )
    # With no centre or zoom, the city print is framed on every crash it counts (#302).
    print(f"framing ({n:,} cyclist crashes on the map inside the city limit):")
    print("  prints:\n    - {name: city}")

    text = _pdf_text(args.out / "city.pdf")
    coverage = print_coverage(text) if text else None
    if coverage is None:
        print("city print: no count found in city.pdf (run the report with --pdf; needs pdftotext)")
    elif coverage[1] == 0:
        print("city print: no crash matches the map's filters")
    else:
        shown, total = coverage
        print(f"city print: {shown:,} of {total:,} crashes in view ({shown / total:.0%})")
        if shown < total:
            print(
                "  not every crash is on the map: give the city framing no centre or zoom"
                " ({name: city}), and it is framed on all of them"
            )

    ranking_file = args.out / RANKING
    if ranking_file.exists():
        ranked = pd.read_csv(ranking_file)
        weight = own_count_weight(ranked)
        if weight is not None:
            print(f"own-count weight: {weight:.3f}")
        elif pd.to_numeric(ranked["background_bike_crashes"], errors="coerce").notna().any():
            print(
                "own-count weight: none; no corner's count differs from its background"
                " by more than half a crash"
            )
        else:
            method = ranked["method"].iloc[0] if len(ranked) else "no corners"
            reason = ranked["fallback_reason"].dropna().astype(str)
            why = f" ({reason.iloc[0]})" if len(reason) and reason.iloc[0] else ""
            print(f"own-count weight: none; the ranking has no background: {method}{why}")
    else:
        print(f"own-count weight: no {ranking_file} yet")
        ok = False

    for folder in args.routes:
        problems = routes_problems(folder)
        print(f"routes {folder}: {'ready' if not problems else '; '.join(problems)}")
        ok = ok and not problems
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
