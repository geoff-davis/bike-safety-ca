"""Did bike crashes fall after a street change?  ``python -m bike_safety_ca.checks.before_after``.

A comparison-group before/after study (Hauer, *Observational Before-After
Studies in Road Safety*, 1997).  For each change, the bike injury crashes at
the place before and after it are compared with the crashes elsewhere in the
city over the same months, which carry any city-wide change (a pandemic, a
change of records system, a general rise in cycling) into the count expected
without the change.  Many changes are pooled into one index: below 1 means
fewer crashes than expected.

Reporting changes are handled as follows (see ``checks.reporting``):

- only injury crashes are counted, since CCRS adds reports of crashes without
  injury that the older TIMS records lack;
- the comparison group is the crashes reported by the same agency as most of
  the place's crashes, so a change in one department's reporting moves both;
- months in an agency-year that the agency reporting table
  (``crashes_merged_agency_reporting.csv``) marks as a certain fall or rise are
  left out of both periods, for the place and the comparison group alike;
- the latest month, which reports are still reaching, is left out (with any thin
  months before it, judged from all the city's injury crashes: ``records_through``), and a
  change needs ``MIN_AFTER`` months after it.

Places come from ``config/streets/changes.yaml`` (items with ``at``: crashes
within ``--radius`` metres of the corner) and, with ``--corridors``, from a CSV
of street stretches (``street, from_lat, from_lon, to_lat, to_lon, month``:
crashes within ``--radius`` metres of the straight line between the ends whose
report names the street).  The month of the change and the month after it are
left out, so work in progress counts in neither period.  Only changes a source
confirms as built count (``cutoff: confirmed``): a planned change is skipped, and
does not end the after period of the change before it.

All output is counts per place and pooled figures, not individual records.
Too few crashes at one place make its own index meaningless; read the pooled
figure, and its interval.
"""

from __future__ import annotations

import argparse
import math
import re
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

MIN_AFTER = 12  # months after a change before it is studied
MIN_BEFORE = 12
RADIUS_M = 30.0
GAP_MONTHS = 1  # months left out after the month of the change


@dataclass(frozen=True)
class Place:
    """One change: where, which street names a report must give (empty: any), and when."""

    name: str
    month: int  # months since January 2000
    points: tuple[tuple[float, float], ...]  # one point, or the two ends of a stretch
    streets: tuple[str, ...] = ()
    note: str = ""
    until: int | None = None  # a later change at the same place ends the after period


def month_number(text: str) -> int:
    """``YYYY-MM`` as months since January 2000."""
    year, month = (int(x) for x in str(text).split("-")[:2])
    return (year - 2000) * 12 + month - 1


THIN = 0.8  # a month under this share of its level a year before is still filling in
MAX_THIN = 12  # months at most left out at the end of the records that way
MIN_LEVEL = 10  # injury crashes in a usual month, below which months are too noisy to judge


def month_of(dates: pd.Series) -> pd.Series:
    """Dates as months since January 2000."""
    return (dates.dt.year - 2000) * 12 + dates.dt.month - 1


def complete_through(months: pd.Series, last: int) -> int:
    """The last month (months since January 2000) before the records thin out.

    ``months`` are the injury crashes' months, ``last`` the latest month to count.  Police
    file late, so the latest months of a download hold too few reports: in December 2026
    Oakland's injury crashes on record ran at about 70% of their usual level from April and
    about half from July.  Walking back from ``last``, a month counts as still filling in
    while it holds under ``THIN`` of the median month in the year before the latest 12, and
    at most ``MAX_THIN`` months are left out this way.  Without a full year before that,
    or with a median month under ``MIN_LEVEL`` crashes, ``last``.
    """
    if months.empty or last - 23 < int(months.min()):
        return last
    counts = months.value_counts()
    level = float(np.median([int(counts.get(m, 0)) for m in range(last - 23, last - 11)]))
    if level < MIN_LEVEL:
        return last
    end = last
    while end > last - MAX_THIN and counts.get(end, 0) < THIN * level:
        end -= 1
    return end


def records_through(crash_folder: Path, crs: str) -> int:
    """The last month to count in a crash table: all but the latest month, and the months
    before it that are still filling in (``complete_through``), judged from every injury
    crash in the table, duplicates out."""
    from bike_safety_ca.io import crs_tag

    table = pd.read_parquet(
        crash_folder / f"crashes_merged_{crs_tag(crs)}.parquet",
        columns=["collision_date", "injury_crash", "possible_duplicate_of"],
    )
    dates = pd.to_datetime(table.collision_date)
    if dates.dropna().empty:
        return 0  # no records: ``run`` finds nothing to count (CS-12)
    latest = int(month_of(dates.dropna()).max()) - 1
    injury = table.injury_crash.astype(bool) & table.possible_duplicate_of.isna()
    return complete_through(month_of(dates[injury].dropna()), latest)


def month_text(n: int) -> str:
    return f"{2000 + n // 12}-{n % 12 + 1:02d}"


def street_key(name: object) -> str:
    """A street name without its type, case or punctuation: "S. Van Ness Ave" -> "south van ness"."""
    s = str(name or "").lower().replace("’", "'").replace(".", "")
    s = re.sub(r"^s ", "south ", s)
    s = re.sub(r"^n ", "north ", s)
    s = re.sub(
        r"\b(street|st|avenue|ave|av|boulevard|blvd|bl|way|wy|drive|dr|road|rd|place|pl"
        r"|terrace|ter|lane|ln|court|ct)\b",
        "",
        s,
    )
    return re.sub(r"\s+", " ", s).strip()


def distance_to(x: np.ndarray, y: np.ndarray, ends: Sequence[tuple[float, float]]) -> np.ndarray:
    """Metres from each point to a point, or to the straight line between two (projected x, y)."""
    if len(ends) == 1:
        return np.hypot(x - ends[0][0], y - ends[0][1])
    (ax, ay), (bx, by) = ends
    dx, dy = bx - ax, by - ay
    t = np.clip(((x - ax) * dx + (y - ay) * dy) / ((dx * dx + dy * dy) or 1.0), 0, 1)
    return np.hypot(x - ax - t * dx, y - ay - t * dy)


def flags(table: pd.DataFrame) -> set[tuple[str, int]]:
    """(agency, year) pairs the agency reporting table (``crashes_merged_agency_reporting.csv``,
    from ``crashes.merge``) marks as a certain fall or rise in reporting."""
    marked = table[table["change"].astype(str).isin(["fall", "rise"])]
    return {(str(a), int(y)) for a, y in zip(marked.reporting_agency, marked.year, strict=True)}


def study(
    crashes: pd.DataFrame,
    at_place: pd.Series,
    place: Place,
    last: int,
    flagged: set[tuple[str, int]],
) -> dict[str, Any] | None:
    """One change's counts, or None when it cannot be studied.

    ``crashes`` holds the city's bike injury crashes with ``month`` and ``agency``;
    ``at_place`` marks those at the place.  ``last`` is the last month counted.
    """
    first = int(crashes.month.min())
    end = last if place.until is None else min(last, place.until - 1)
    here = crashes[at_place.reindex(crashes.index, fill_value=False)]
    counted = (here.month < place.month) | here.month.between(place.month + 1 + GAP_MONTHS, end)
    unflagged = [
        (str(a), int(m) // 12 + 2000) not in flagged
        for a, m in zip(here.agency, here.month, strict=True)
    ]
    eligible = here[counted & pd.Series(unflagged, index=here.index, dtype=bool)]
    if eligible.empty:
        return None
    # The agency that reported most of the crashes counted at the place; a tie goes to
    # the first code in order, so the choice never depends on row order.
    agency = str(eligible.agency.astype(str).value_counts().sort_index().idxmax())
    same = crashes.agency.astype(str).eq(agency)
    kept = ~pd.Series(
        [(agency, int(m) // 12 + 2000) in flagged for m in crashes.month], index=crashes.index
    )
    last = end
    before = crashes.month.between(first, place.month - 1)
    after = crashes.month.between(place.month + 1 + GAP_MONTHS, last)
    months_before = sum((agency, m // 12 + 2000) not in flagged for m in range(first, place.month))
    months_after = sum(
        (agency, m // 12 + 2000) not in flagged
        for m in range(place.month + 1 + GAP_MONTHS, last + 1)
    )
    if months_before < MIN_BEFORE or months_after < MIN_AFTER:
        return None
    pick = same & kept & at_place.reindex(crashes.index, fill_value=False)
    other = same & kept & ~at_place.reindex(crashes.index, fill_value=False)
    n_before, n_after = int((pick & before).sum()), int((pick & after).sum())
    c_before, c_after = int((other & before).sum()), int((other & after).sum())
    if n_before == 0 or c_before == 0 or c_after == 0:
        return None
    expected = n_before * c_after / c_before
    # Hauer's variance of the expected count, with the comparison ratio estimated.
    variance = expected**2 * (1 / n_before + 1 / c_before + 1 / c_after)
    return {
        "place": place.name,
        "month": month_text(place.month),
        "agency": agency,
        "months_before": months_before,
        "months_after": months_after,
        "before": n_before,
        "after": n_after,
        "expected": expected,
        "variance": variance,
        "note": place.note,
    }


def pooled(rows: Iterable[Mapping[str, Any]]) -> dict[str, float]:
    """Hauer's pooled index (after / expected, bias-corrected) and its 95% interval, which
    is left out when there were no crashes after (a normal interval around zero means
    nothing)."""
    rows = list(rows)
    after = sum(r["after"] for r in rows)
    expected = sum(r["expected"] for r in rows)
    variance = sum(r["variance"] for r in rows)
    if not rows or expected == 0:
        return {"places": len(rows), "after": after, "expected": expected}
    corr = 1 + variance / expected**2
    index = (after / expected) / corr
    out = {"places": len(rows), "after": after, "expected": expected, "index": index}
    if after == 0:
        return out  # no normal interval around no crashes after: left out, not invented
    se = math.sqrt(index**2 * (1 / after + variance / expected**2)) / corr
    return out | {"low": max(0.0, index - 1.96 * se), "high": index + 1.96 * se}


def places_from_changes(items: Sequence[Mapping[str, Any]], city: str) -> list[Place]:
    """The changes file's confirmed changes with ``at`` for one city (its slug, as in
    the file)."""
    found = []
    for item in items:
        if item.get("city") != city or "at" not in item:
            continue
        dated = [c for c in item.get("changes", []) if c.get("cutoff") == "confirmed"]
        for n, change in enumerate(dated):
            following = dated[n + 1]["month"] if n + 1 < len(dated) else None
            month = str(change["month"])
            lat, lon = item["at"]
            found.append(
                Place(
                    name=f"{' / '.join(item['streets'])}: {change.get('map_label', '')}".strip(),
                    month=month_number(month),
                    points=((float(lat), float(lon)),),
                    until=month_number(str(following)) if following else None,
                )
            )
    return found


def places_from_corridors(table: pd.DataFrame) -> list[Place]:
    return [
        Place(
            name=str(r["street"]),
            month=month_number(str(r["month"])),
            points=(
                (float(r["from_lat"]), float(r["from_lon"])),
                (float(r["to_lat"]), float(r["to_lon"])),
            ),
            streets=(street_key(r["street"]),),
        )
        for r in table.to_dict("records")
    ]


def at_place(crashes: pd.DataFrame, place: Place, project: Any, radius: float) -> pd.Series:
    """Crashes within ``radius`` m of the place, naming one of its streets if it has any."""
    ends = [project(lat, lon) for lat, lon in place.points]
    near = distance_to(crashes.x.to_numpy(), crashes.y.to_numpy(), ends) < radius
    mask = pd.Series(near, index=crashes.index)
    if place.streets:
        named = crashes.road1.isin(place.streets) | crashes.road2.isin(place.streets)
        mask &= named
    return mask


def flagged_years(crash_folder: Path, config: Any, keep: bool = False) -> set[tuple[str, int]]:
    """(agency, year) pairs whose reports ran short (``reporting.department_short_years``
    on the crash folder's table): the one set of flagged years the caution reads too.  What
    a tool does with them (leave them out, keep them, judge by share) is the city's
    ``flagged_years`` and ``judge_by_share`` settings."""
    from bike_safety_ca.checks import reporting

    if keep or config.flagged_years == "keep":
        return set()  # flagged years kept (the city's setting or --keep-flagged): no table needed
    crashes = reporting.load(
        crash_folder, config.crs, config.first_year, unknown=True, columns=reporting.DROP_FIELDS
    )
    # Can the table judge the city's own police against its neighbours?  Judged on the
    # same cities, peers and zero-filled base years as the flags themselves (SYP-04).
    why = reporting.short_years(crashes, config.city).attrs.get("unjudged")
    if why:
        raise SystemExit(
            f"{crash_folder}: cannot judge {config.city}'s reporting years ({why}); give"
            " --area-crashes the area's crash folder (the report's), or keep flagged years"
            " (the city's flagged_years: keep, or rough_change's --keep-flagged)"
        )
    found = reporting.department_short_years(crashes)
    return {(str(a), int(y)) for a, y in zip(found.reporting_agency, found.year, strict=True)}


def reporting_assessed(config: Any, keep: bool = False) -> str:
    """What the tools did with the reporting years, for their output: ``not assessed``
    when the city keeps its flagged years (or ``--keep-flagged``), so no table judged them;
    else ``flagged years left out``."""
    if keep or config.flagged_years == "keep":
        return "not assessed (flagged years kept)"
    return "flagged years left out"


def reporting_tables(crash_folder: Path, processed: Path) -> list[Path]:
    """The agency reporting tables for a build: the crash folder's own, else those of the
    county folders a combined build was made from."""
    own = crash_folder / "crashes_merged_agency_reporting.csv"
    if own.exists():
        return [own]
    return sorted(processed.glob("county_*/crashes_merged_agency_reporting.csv"))


def load(config: Any, processed: Path, crash_folder: Path) -> pd.DataFrame:
    """The city's bike injury crashes: month, agency, projected x/y, road keys."""
    import geopandas as gpd

    from bike_safety_ca import CYCLISTS
    from bike_safety_ca.crashes import groups
    from bike_safety_ca.io import crs_tag, read_shapes
    from bike_safety_ca.network.area import chosen

    limit_path = chosen(config, processed / "boundaries")["city_limit"]
    if limit_path is None:
        raise SystemExit("no city limit: build the boundaries first")
    limit = read_shapes(limit_path).to_crs(config.crs).union_all()
    c = groups.load(crash_folder, config.crs, config.child_max_age, limit)
    c = c[c.group.isin(CYCLISTS) & c.injury_crash.astype(bool) & c.geometry.within(limit)]
    extra = pd.read_parquet(
        crash_folder / f"crashes_merged_{crs_tag(config.crs)}.parquet",
        columns=["merged_id", "collision_date", "reporting_agency"],
    )
    c = c.merge(extra, on="merged_id", how="left")
    when = pd.to_datetime(c.collision_date)
    geo = gpd.GeoSeries(c.geometry, crs=config.crs)
    return pd.DataFrame(
        {
            "month": ((when.dt.year - 2000) * 12 + when.dt.month - 1).astype(int),
            "agency": c.reporting_agency.astype(str),
            "x": geo.x,
            "y": geo.y,
            "road1": c.PRIMARY_RD.map(street_key),
            "road2": c.SECONDARY_RD.map(street_key),
        }
    )


def run(
    crashes: pd.DataFrame,
    places: Sequence[Place],
    project: Any,
    flagged: set[tuple[str, int]],
    radius: float = RADIUS_M,
    last: int | None = None,
) -> tuple[pd.DataFrame, dict[str, float], list[str]]:
    """Per-place counts, the pooled index, and the places skipped. ``flagged``: the
    (agency, year) pairs to leave out (``flags``). ``last``: the last month to count,
    from all the city's injury crashes (``records_through``), since ``crashes`` are bike
    crashes alone and must not choose their own months (CS-11); without it, all but the
    latest month, which is still filling in."""
    if last is None:
        last = int(crashes.month.max()) - 1 if not crashes.empty else 0
    crashes = crashes[crashes.month <= last]
    if crashes.empty:
        return pd.DataFrame(), pooled([]), [place.name for place in places]
    rows, skipped = [], []
    for place in places:
        row = study(crashes, at_place(crashes, place, project, radius), place, last, flagged)
        if row is None:
            skipped.append(place.name)
        else:
            rows.append(row)
    return pd.DataFrame(rows), pooled(rows), skipped


def main(argv: Sequence[str] | None = None) -> None:
    import yaml
    from pyproj import Transformer

    from bike_safety_ca.config import load as load_config

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, required=True, help="city settings (YAML)")
    parser.add_argument("--processed", type=Path, required=True, help="the city's built folder")
    parser.add_argument("--crashes", type=Path, help="crash tables (default: <processed>/crashes)")
    parser.add_argument("--changes", type=Path, default=Path("config/streets/changes.yaml"))
    parser.add_argument("--corridors", type=Path, help="CSV of changed street stretches")
    parser.add_argument("--radius", type=float, default=RADIUS_M)
    parser.add_argument("--out", type=Path, help="CSV of the per-place counts")
    parser.add_argument(
        "--area-crashes",
        type=Path,
        help="the crash folder whose table, with the neighbouring cities, the flagged"
        " reporting years are judged from: the one the report's caution reads (default: the"
        " city's own, which a city-only table cannot judge)",
    )
    args = parser.parse_args(argv)
    config = load_config(args.config)
    places: list[Place] = []
    if args.changes.exists():
        slug = config.city.lower().replace(" ", "-")
        places += places_from_changes(yaml.safe_load(args.changes.read_text()) or [], slug)
    if args.corridors:
        places += places_from_corridors(pd.read_csv(args.corridors))
    if not places:
        raise SystemExit("no dated changes for this city")
    folder = args.crashes or args.processed / "crashes"
    crashes = load(config, args.processed, folder)
    to_xy = Transformer.from_crs("EPSG:4326", config.crs, always_xy=True)
    marked = flagged_years(args.area_crashes or folder, config)
    print(f"reporting years: {reporting_assessed(config)}")
    table, total, skipped = run(
        crashes,
        places,
        lambda lat, lon: to_xy.transform(lon, lat),
        marked,
        args.radius,
        records_through(folder, config.crs),
    )
    for r in table.to_dict("records"):
        print(
            f"{r['place']} [{r['month']}, agency {r['agency']}]: before {r['before']} over"
            f" {r['months_before']} months, after {r['after']} over {r['months_after']} months,"
            f" expected {r['expected']:.1f}" + (f" ({r['note']})" if r["note"] else "")
        )
    for name in skipped:
        print(f"skipped (too few months or crashes): {name}")
    if "index" in total:
        print(
            f"pooled over {total['places']} places: after {total['after']} vs expected"
            f" {total['expected']:.1f}; index {total['index']:.2f}"
            + (
                f" (95% {total['low']:.2f} to {total['high']:.2f})"
                if "low" in total
                else " (no interval: no crashes after)"
            )
        )
    print("Crash data: TIMS (SafeTREC, UC Berkeley) and CCRS (California Highway Patrol).")
    if args.out:
        table.to_csv(args.out, index=False)


if __name__ == "__main__":
    main()
