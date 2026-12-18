"""How past street changes have gone: counts for the full report's section.  ``python -m bike_safety_ca.checks.past_changes``.

Descriptive only, as ``docs/change_evaluation_method.md`` settles: no corner is
labelled better or worse, and no figure here says a change worked.  Two things
are written to ``past_changes.json`` in the city's output folder, which the
site build reads (``actions.facts``):

- each changed corner's bike crashes before its first confirmed change (up to
  ``BEFORE_MONTHS``) and since its last (from ``SETTLE_MONTHS`` after it), with
  the months each covers.  The report gives a rate a year only where the two
  periods hold ``RATE_MIN`` crashes or more between them, and plain counts
  otherwise;
- where enough corners have records from four years before their first change
  to four years after (``PANEL``), their crashes per 1,000 at the city's
  unchanged intersections in the same months, year by year, for bike crashes
  and, as a check, car-only crashes.  A change across the city that moves
  crashes everywhere by the same share moves both sides of that measure and
  cancels; an uneven one, or one at these corners alone, does not.

Crashes in an agency-year marked as a certain fall or rise in reporting are
left out everywhere (``checks.before_after.flags``), as in
``checks.corner_change``, and so is the latest month, still filling in. So
is a year marked only as a possible fall (or rise) between two certain ones
(``between_falls``). A corner's period with years left out also keeps every
recorded crash over its whole span: police records only ever miss
crashes, so that count is a floor, whatever the flagged years hold.
"""

from __future__ import annotations

import argparse
import json
from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Any

import pandas as pd

from bike_safety_ca.checks.before_after import (
    RADIUS_M,
    complete_through,
    flagged_years,
    month_number,
    month_of,
    month_text,
    reporting_assessed,
)

BEFORE_MONTHS = 48  # the most months counted before a corner's first change
SETTLE_MONTHS = 2  # the change's month and the next count in neither period
RATE_MIN = 10  # crashes across both periods before a corner's counts get rates
PANEL = (-4, 4)  # years from the first change every corner in the profile has
BEFORE_YEARS = (-4, -1)  # the profile's years pooled as "before"
AFTER_YEARS = (0, 3)  # and as "after": four years, as many as before
PANEL_MIN = 10  # corners the profile needs before it is shown
FILE = "past_changes.json"
# A confirmed change that gives its corner a dated note only, and never takes it off the
# ranked list (Geoff, 2026-12-17): paint alone, or a project that only ends at the corner.
NOTE_ONLY = {"paint_only": "paint only", "ends_here": "the project ends here"}


def _confirmed(item: Mapping[str, Any]) -> list[Mapping[str, Any]]:
    return [c for c in item.get("changes", []) if c.get("cutoff") == "confirmed"]


def corners(
    items: Sequence[Mapping[str, Any]], city: str, site_at: Any
) -> tuple[list[dict[str, Any]], int]:
    """The changes file's items for ``city`` (slug) with a confirmed change and ``at``,
    gathered by the intersection ``site_at(lat, lon)`` finds (None: none near), and how
    many such items found none. Each corner: ``site``, ``name``, its confirmed
    ``changes`` (month, label, source, and ``note_only`` where the list gives one of
    ``NOTE_ONLY``) in order, and its ``planned`` months."""
    found: dict[Any, dict[str, Any]] = {}
    missed = 0
    for item in items:
        if item.get("city") != city or "at" not in item or not _confirmed(item):
            continue
        lat, lon = (float(x) for x in item["at"])
        site = site_at(lat, lon)
        if site is None:
            missed += 1
            continue
        corner = found.setdefault(
            site,
            {"site": site, "name": " at ".join(item["streets"]), "changes": [], "planned": []},
        )
        for change in item.get("changes", []):
            if change.get("cutoff") == "confirmed":
                note = change.get("note_only")
                if note is not None and note not in NOTE_ONLY:
                    raise ValueError(
                        f"{item['streets']}: note_only must be one of {sorted(NOTE_ONLY)},"
                        f" not {note!r}"
                    )
                corner["changes"].append(
                    {
                        "month": str(change["month"]),
                        "label": str(change.get("map_label") or change.get("label", "")).strip(),
                        "source": str(change.get("source", "")),
                        **({"note_only": note} if note else {}),
                    }
                )
            else:
                corner["planned"].append(str(change["month"]))
    for corner in found.values():
        corner["changes"].sort(key=lambda c: c["month"])
        corner["planned"].sort()
    return list(found.values()), missed


def _count(own: pd.Series, site: Any, lo: int, hi: int) -> int:
    """Crashes at ``site`` in months ``lo`` to ``hi``; ``own`` counts by (site, month)."""
    if hi < lo:
        return 0
    at = own.loc[site] if site in own.index.get_level_values(0) else pd.Series(dtype=int)
    return int(at[(at.index >= lo) & (at.index <= hi)].sum())


def _main_agency(bike: pd.DataFrame, site: Any, windows: Sequence[tuple[int, int]]) -> str:
    """The agency that recorded most of the corner's bike crashes in its two periods,
    else most of the city's in those months (as ``checks.corner_change.main_agency``);
    a tie goes to the first code in order. ``bike`` is already without flagged
    agency-years. "" when there is no crash to go by."""
    inside = pd.Series(False, index=bike.index)
    for lo, hi in windows:
        inside |= bike.month.between(lo, hi)
    pool = bike[inside & bike.site.eq(site)]
    if pool.empty:
        pool = bike[inside]
    if pool.empty or "agency" not in pool:
        return ""
    return str(pool.agency.astype(str).value_counts().sort_index().idxmax())


def _window(
    bike: pd.DataFrame,
    site: Any,
    lo: int,
    hi: int,
    agency: str,
    flagged: set[tuple[str, int]],
    every: pd.DataFrame | None = None,
) -> dict[str, Any] | None:
    """The corner's bike crashes in months ``lo`` to ``hi``, already within the records,
    leaving out the years its main agency's reporting changed (as ``checks.corner_change``
    does): None when the records hold no month of it; ``months`` 0, with the years
    left out, when every month was left out. When years are left out, ``at_least`` holds
    every recorded crash at the corner over the whole period (``every``: all records,
    flagged years included): police records only ever miss crashes, so
    the count is a floor."""
    if hi < lo:
        return None
    left = sorted(
        {m // 12 + 2000 for m in range(lo, hi + 1) if (agency, m // 12 + 2000) in flagged}
    )
    months = [m for m in range(lo, hi + 1) if m // 12 + 2000 not in left]
    at = bike[bike.site.eq(site) & bike.month.isin(months)]
    found: dict[str, Any] = {"crashes": len(at), "months": len(months)}
    if left:
        found["years_left_out"] = left
        full = bike if every is None else every
        whole = full[full.site.eq(site) & full.month.between(lo, hi)]
        found["at_least"] = {"crashes": len(whole), "months": hi - lo + 1}
    return found


def periods(
    changed: Sequence[Mapping[str, Any]],
    bike: pd.DataFrame,
    first: int,
    last: int,
    flagged: set[tuple[str, int]] | None = None,
) -> list[dict[str, Any]]:
    """Each corner with its ``before`` and ``since`` counts and months, each clipped to
    the records (months ``first`` to ``last``) and None when no month of it is held.
    ``bike`` holds every agency's crashes; those in ``flagged`` (agency, year) pairs, which
    mark reporting changes, are left out, and so are the corner's main agency's flagged
    years, from both periods."""
    from bike_safety_ca.checks.corner_change import unflagged

    flagged = flagged or set()
    kept = unflagged(bike, flagged) if flagged else bike
    rows = []
    for corner in changed:
        start = month_number(corner["changes"][0]["month"])
        end = month_number(corner["changes"][-1]["month"])
        spans = [
            (max(start - BEFORE_MONTHS, first), min(start - 1, last)),
            (max(end + SETTLE_MONTHS, first), last),
        ]
        agency = _main_agency(kept, corner["site"], spans) if flagged else ""
        before, since = (
            _window(kept, corner["site"], lo, hi, agency, flagged, bike) for lo, hi in spans
        )
        rows.append(
            {
                "corner": corner["name"],
                "changes": corner["changes"],
                "planned": corner["planned"],
                "before": before,
                "since": since,
            }
        )
    return rows


def _year(t: int, start: int) -> tuple[int, int]:
    lo = start + 12 * t
    return (lo + SETTLE_MONTHS if t == 0 else lo), lo + 11


def profile(
    changed: Sequence[Mapping[str, Any]],
    events: pd.DataFrame,
    first: int,
    last: int,
    minimum: int = PANEL_MIN,
) -> dict[str, Any] | None:
    """The changed corners with records over every year of ``PANEL``: per year, their
    bike and car-only crashes per 1,000 at the city's unchanged intersections in the same
    months, and the same pooled over ``BEFORE_YEARS`` and ``AFTER_YEARS``. None when
    fewer than ``minimum`` corners have every year."""
    sites = {c["site"]: c for c in changed}
    years = range(PANEL[0], PANEL[1] + 1)
    kept = []
    for site, corner in sites.items():
        start = month_number(corner["changes"][0]["month"])
        if _year(PANEL[0], start)[0] >= first and _year(PANEL[1], start)[1] <= last:
            kept.append((site, start))
    if len(kept) < minimum:
        return None
    totals: dict[str, dict[int, list[float]]] = {}
    raw: dict[int, int] = dict.fromkeys(years, 0)
    for kind, frame in (("bike", events[events.bike]), ("car", events[~events.bike])):
        own = frame.groupby(["site", "month"]).size()
        city = frame[~frame.site.isin(list(sites))].groupby("month").size()
        city = city.reindex(range(first, last + 1), fill_value=0)
        sums = {t: [0.0, 0.0] for t in years}
        for site, start in kept:
            for t in years:
                lo, hi = _year(t, start)
                n = _count(own, site, lo, hi)
                # Each bin as a year: year 0's ten months count as twelve on both sides.
                scale = 12 / (hi - lo + 1)
                sums[t][0] += n * scale
                sums[t][1] += float(city.loc[lo:hi].sum()) * scale
                if kind == "bike":
                    raw[t] += n
        totals[kind] = sums

    def per(kind: str, span: tuple[int, int]) -> float | None:
        """Per 1,000 at the unchanged intersections; None when they had none."""
        n = sum(totals[kind][t][0] for t in range(span[0], span[1] + 1))
        c = sum(totals[kind][t][1] for t in range(span[0], span[1] + 1))
        return round(1000 * n / c, 3) if c else None

    later = sum(
        1
        for site, start in kept
        if any(
            start < month_number(c["month"]) <= _year(PANEL[1], start)[1]
            for c in sites[site]["changes"]
        )
    )
    return {
        "corners": len(kept),
        "later_work": later,
        "years": [
            {"year": t, "bike": per("bike", (t, t)), "car": per("car", (t, t))} for t in years
        ],
        "bike_before": per("bike", BEFORE_YEARS),
        "bike_after": per("bike", AFTER_YEARS),
        "car_before": per("car", BEFORE_YEARS),
        "car_after": per("car", AFTER_YEARS),
        "bike_crashes_before": sum(raw[t] for t in range(BEFORE_YEARS[0], BEFORE_YEARS[1] + 1)),
        "bike_crashes_after": sum(raw[t] for t in range(AFTER_YEARS[0], AFTER_YEARS[1] + 1)),
    }


def summary(
    changed: Sequence[Mapping[str, Any]],
    events: pd.DataFrame,
    first: int,
    last: int,
    missed: int = 0,
    sources: Sequence[str] = (),
    flagged: set[tuple[str, int]] | None = None,
) -> dict[str, Any]:
    """What ``past_changes.json`` holds. ``events``: placed injury crashes with ``site``,
    ``month``, ``bike`` and ``agency``, months ``first`` to ``last`` (months since January
    2000). ``flagged``: (agency, year) pairs whose reporting changed; their crashes are
    left out everywhere, and each corner's periods also leave out its main agency's
    flagged years (``periods``)."""
    from bike_safety_ca.checks.corner_change import unflagged

    flagged = flagged or set()
    kept = events[events.month.between(first, last)]
    return {
        "records_from": month_text(first),
        "records_through": month_text(last),
        "before_months": BEFORE_MONTHS,
        "settle_months": SETTLE_MONTHS,
        "rate_min": RATE_MIN,
        "unplaced": missed,
        "sources": list(sources),
        "corners": periods(changed, kept[kept.bike], first, last, flagged),
        "profile": profile(changed, unflagged(kept, flagged) if flagged else kept, first, last),
    }


def between_falls(table: pd.DataFrame) -> set[tuple[str, int]]:
    """(agency, year) pairs the agency reporting table marks only as a possible fall (or
    rise) while the years on both sides are a certain one: its reporting is as doubtful as
    theirs, so it is left out with them."""
    change = {
        (str(a), int(y)): str(c)
        for a, y, c in zip(table.reporting_agency, table.year, table.change, strict=True)
    }
    return {
        (a, y)
        for (a, y), c in change.items()
        for kind in ("fall", "rise")
        if c == f"possible {kind}"
        and change.get((a, y - 1)) == kind
        and change.get((a, y + 1)) == kind
    }


def start_month(first: Any, first_year: int) -> int:
    """The records' first month (months since January 2000): the crash table's first
    date, but no earlier than the config's first year, where the placed crashes start
    (``holdout.placed``)."""
    return max((first.year - 2000) * 12 + first.month - 1, (first_year - 2000) * 12)


def main(argv: Sequence[str] | None = None) -> None:
    import yaml
    from pyproj import Transformer

    from bike_safety_ca.checks.corner_change import load, nearest_site
    from bike_safety_ca.config import load as load_config
    from bike_safety_ca.io import crs_tag

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, required=True, help="city settings (YAML)")
    parser.add_argument("--processed", type=Path, required=True, help="the city's built folder")
    parser.add_argument(
        "--changes",
        type=Path,
        nargs="+",
        default=[Path("config/streets/changes.yaml")],
        help="changes files (the format of config/streets/changes.yaml)",
    )
    parser.add_argument("--out", type=Path, required=True, help="the city's output folder")
    parser.add_argument(
        "--source",
        action="append",
        default=[],
        help="who the changes come from, for the report's credits (repeatable)",
    )
    parser.add_argument(
        "--area-crashes",
        type=Path,
        help="the crash folder whose table, with the neighbouring cities, the flagged"
        " reporting years are judged from: the one the report's caution reads (default: the"
        " city's own, which a city-only table cannot judge)",
    )
    args = parser.parse_args(argv)
    config = load_config(args.config)
    sites, _, events = load(config, args.processed)
    marked = flagged_years(args.area_crashes or args.processed / "crashes", config)
    to_xy = Transformer.from_crs("EPSG:4326", config.crs, always_xy=True)

    def site_at(lat: float, lon: float) -> Any:
        return nearest_site(sites.geometry, *to_xy.transform(lon, lat))

    slug = config.city.lower().replace(" ", "-")
    items = [item for path in args.changes for item in (yaml.safe_load(path.read_text()) or [])]
    changed, missed = corners(items, slug, site_at)
    if missed:
        print(f"{missed} changes with no intersection within {RADIUS_M:.0f} m, left out")
    # The records' months come from the crash table, not from the placed crashes, which
    # may have none in a quiet month; the latest month is still filling in, and so may be
    # a few before it (``before_after.complete_through``, from the injury crashes).
    table = pd.read_parquet(
        args.processed / "crashes" / f"crashes_merged_{crs_tag(config.crs)}.parquet",
        columns=["collision_date", "injury_crash", "possible_duplicate_of"],
    )
    dates = pd.to_datetime(table.collision_date)
    first, latest = dates.min(), dates.max()
    injury = table.injury_crash.astype(bool) & table.possible_duplicate_of.isna()
    last = complete_through(month_of(dates[injury]), (latest.year - 2000) * 12 + latest.month - 2)
    # The placed crashes start at the config's first year (``holdout.placed``).
    start = start_month(first, config.first_year)
    found = summary(
        changed,
        events,
        start,
        last,
        missed,
        args.source,
        marked,
    )
    found["reporting"] = reporting_assessed(config)
    args.out.mkdir(parents=True, exist_ok=True)
    target = args.out / FILE
    target.write_text(json.dumps(found, indent=1, ensure_ascii=False) + "\n")
    shown = found["profile"]
    print(
        f"{len(changed)} changed corners; profile:"
        f" {shown['corners'] if shown else 'none'}; wrote {target}"
    )


if __name__ == "__main__":
    main()
