"""The held-out check of the corners with unusually many crashes.

``python -m bike_safety_ca.checks.unusual_final``.  It carries out
``plans/unusual-validation.md`` as frozen: the final-test cities, fitted through
2020 and scored on 2021 to 2024, with checks A (does the excess persist), B (do the
same kinds of crash come back), C (serious crashes only) and D (a predictive
comparison of later counts).  Section numbers below are the plan's.

All figures written are sums over groups of corners, never individual records.
"""

from __future__ import annotations

import argparse
import json
import logging
from collections.abc import Collection, Mapping
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

from bike_safety_ca.checks import cities as cross
from bike_safety_ca.checks.candidates import _hash, _revision
from bike_safety_ca.checks.evaluation import SEED, TEST_FROM, TEST_TO, TRAIN_TO, WORST_CODES
from bike_safety_ca.crashes.california import party_table
from bike_safety_ca.network import area as outlines
from bike_safety_ca.network.streets import path as street_path
from bike_safety_ca.report import codes
from bike_safety_ca.report.movement import in_order, party_entry, pattern
from crash_corners import CAR, CYCLISTS, crash_history
from crash_corners.io import crs_tag

log = logging.getLogger(__name__)

LISTED, ONE, OTHER = "listed", "one crash", "other"
DRAWS = 10_000  # unit redraws (section 3) and predictive draws (D)
SHUFFLES = 1_000  # per city (B)
MIN_CITIES = 30  # scored cities needed for any criterion (section 3)
MIN_A3_CITIES = 5
MAX_LEFT_OUT = 0.01  # share of redraws with a zero denominator (section 4)
USABLE_MOVES = frozenset("ABCDEFGHIJKLMNOPQ")  # codes A to Q of ``codes.MOVES``
BANDS = [0, 0.8, 1.0, 1.25, 2, 4, np.inf]  # section 5.6's bands of estimate over background
BAND_NAMES = ["below 0.8", "0.8 to 1.0", "1.0 to 1.25", "1.25 to 2", "2 to 4", "over 4"]


def rounded_chance(sites: pd.DataFrame) -> pd.Series:
    """The chance as the ranking file records it (section 2): pandas' own rounding."""
    chance = pd.DataFrame({"chance_above_background": crash_history.chance_above(sites)})
    return chance.round({"chance_above_background": 4})["chance_above_background"]


def groups(sites: pd.DataFrame) -> dict[str, pd.Series]:
    """The three groups of section 4, from ``fit_street_model``'s table."""
    chance = rounded_chance(sites)
    listed = crash_history.unusual(sites.observed, chance)
    return {
        LISTED: listed,
        ONE: chance.ge(crash_history.UNUSUAL_CHANCE) & sites.observed.eq(1),
        OTHER: sites.observed.ge(crash_history.UNUSUAL_CRASHES) & ~listed,
    }


def usable_pattern(parties: pd.DataFrame) -> str:
    """A crash's pattern if it is usable for B, else "".

    Usable: exactly two parties, one of them the cyclist, both directions of travel
    recorded and both movements one of codes A to Q.
    """
    if len(parties) != 2:
        return ""
    # The recorded codes, before the map's entry fills in a parked party's movement.
    if not (
        parties.DIR_OF_TRAVEL.astype(str).isin(list(codes.BEARINGS)).all()
        and parties.MOVE_PRE_ACC.astype(str).isin(list(USABLE_MOVES)).all()
    ):
        return ""
    entries = [party_entry(p, [], 18) for p in in_order(party_table(parties)).itertuples()]
    if sum(e["k"] == codes.BICYCLE for e in entries) != 1:
        return ""
    if not all(e["d"] and e["m"] in USABLE_MOVES for e in entries):
        return ""
    return pattern(entries)


def patterns(parties: pd.DataFrame) -> pd.Series:
    """Each crash's usable pattern (or ""), by ``merged_id`` (the parties' ``CASE_ID``)."""
    found = {str(case): usable_pattern(rows) for case, rows in parties.groupby("CASE_ID")}
    return pd.Series(found, dtype="string")


def shuffle_matches(
    later_sites: np.ndarray,
    later_labels: np.ndarray,
    early: Mapping[Any, Collection[str]],
    rng: np.random.Generator,
    shuffles: int = SHUFFLES,
) -> tuple[int, float, int]:
    """B for one city: matches, mean matches over shuffles, and the denominator.

    ``later_sites`` and ``later_labels`` are the city's usable later bike crashes at
    all its intersections; ``early`` maps each included listed corner to its early
    patterns.  A shuffle permutes the labels among those crashes, so each corner
    keeps its number of them.
    """
    at = np.array([site in early for site in later_sites], dtype=bool)
    if not at.any():
        return 0, 0.0, 0

    def count(labels: np.ndarray) -> int:
        return sum(
            label in early[site] for site, label in zip(later_sites[at], labels[at], strict=True)
        )

    shuffled = [count(rng.permutation(later_labels)) for _ in range(shuffles)]
    return count(later_labels), float(np.mean(shuffled)), int(at.sum())


def city_parts(
    hits: pd.DataFrame,
    sites: Collection[Any],
    streets: Mapping[Any, Collection[str]],
    labels: pd.Series,
    rng: np.random.Generator,
    roads: pd.DataFrame | None = None,
) -> dict[str, Any]:
    """Everything one city contributes: the sums for A, B and C, and D's inputs.

    ``hits`` is indexed by ``merged_id`` and has ``site``, ``year``, ``group`` and
    ``COLLISION_SEVERITY``; ``labels`` is ``patterns``, by ``merged_id`` as text.
    """
    index = pd.Index(sites)

    def count(chosen: pd.DataFrame) -> pd.Series:
        return chosen.groupby("site").size().reindex(index, fill_value=0)

    bike = hits[hits.group.isin(CYCLISTS)]
    before, after = bike[bike.year.le(TRAIN_TO)], bike[bike.year.between(TEST_FROM, TEST_TO)]
    early, car = count(before), count(hits[hits.group.eq(CAR) & hits.year.le(TRAIN_TO)])
    ranked = crash_history.rank_intersections(early, car, streets, roads=roads)
    out: dict[str, Any] = {"training crashes": int(early.sum())}
    if ranked["fit"] is None:
        enough = early.sum() >= crash_history.MIN_CRASHES
        out["status"] = f"fit failed: {ranked['reason']}" if enough else "too few crashes"
        return out
    table = ranked["fit"]["sites"]
    later = count(after)
    serious = after.COLLISION_SEVERITY.astype("string").str.strip().isin(list(WORST_CODES))
    later_serious = count(after[serious])
    k = later.sum() / table.eb.sum()
    b = later.sum() / table.predicted.sum()
    b_serious = later_serious.sum() / table.predicted.sum()
    out |= {"status": "scored", "later crashes": int(later.sum())}
    chosen = groups(table)
    for name, member in chosen.items():
        out[f"{name}: corners"] = int(member.sum())
        out[f"{name}: recorded later"] = int(later[member].sum())
        out[f"{name}: from background"] = float(table.predicted[member].sum() * b)
        out[f"{name}: from model"] = float(table.eb[member].sum() * k)
    # The write-up's six bands of estimate over background, every corner (A, reported).
    band = pd.cut(table.eb / table.predicted, BANDS, right=False, labels=BAND_NAMES)
    for name in BAND_NAMES:
        member = band.eq(name).to_numpy()
        out[f"band {name}: recorded later"] = int(later[member].sum())
        out[f"band {name}: from background"] = float(table.predicted[member].sum() * b)
        out[f"band {name}: from model"] = float(table.eb[member].sum() * k)
    listed = chosen[LISTED]
    out["serious: recorded later"] = int(later_serious[listed].sum())
    out["serious: from background"] = float(table.predicted[listed].sum() * b_serious)
    # B, for the listed corners and for the other group.
    label = labels.reindex(bike.index.astype(str)).fillna("").to_numpy()
    usable = label != ""
    is_after = bike.year.between(TEST_FROM, TEST_TO).to_numpy()
    is_before = bike.year.le(TRAIN_TO).to_numpy()
    site = bike.site.to_numpy()
    out["usable early"], out["usable later"] = (
        int((usable & is_before).sum()),
        int((usable & is_after).sum()),
    )
    for name in (LISTED, OTHER):
        members = set(index[chosen[name].to_numpy()])
        early_sets: dict[Any, set[str]] = {}
        for s, lab in zip(site[usable & is_before], label[usable & is_before], strict=True):
            if s in members:
                early_sets.setdefault(s, set()).add(lab)
        matched, expected, denominator = shuffle_matches(
            site[usable & is_after], label[usable & is_after], early_sets, rng
        )
        out[f"B {name}: matches"] = matched
        out[f"B {name}: expected"] = expected
        out[f"B {name}: denominator"] = denominator
    # D's inputs: one row per listed corner.
    out["D"] = pd.DataFrame(
        {
            "shape": table.prior_shape[listed] + table.observed[listed],
            "rate": table.prior_shape[listed] / table.predicted[listed] + 1,
            "prior shape": table.prior_shape[listed],
            "background": table.predicted[listed],
            "k": k,
            "b": b,
            "later": later[listed],
        }
    )
    return out


def pooled(
    table: pd.DataFrame, top: str, bottom: str, units: pd.Series, rng: np.random.Generator
) -> dict[str, Any]:
    """A pooled ratio of sums over cities and its interval over unit redraws (section 4)."""
    numerator, denominator = float(table[top].sum()), float(table[bottom].sum())
    if denominator == 0:
        return {"value": None, "low": None, "high": None, "left out": 0, "scorable": False}
    names = units.unique()
    by_unit = table.groupby(units)[[top, bottom]].sum().reindex(names, fill_value=0)
    draws = rng.integers(0, len(names), size=(DRAWS, len(names)))
    tops = by_unit[top].to_numpy()[draws].sum(axis=1)
    bottoms = by_unit[bottom].to_numpy()[draws].sum(axis=1)
    kept = bottoms > 0
    ratios = tops[kept] / bottoms[kept]
    left = int((~kept).sum())
    return {
        "value": numerator / denominator,
        "low": float(np.percentile(ratios, 5)) if len(ratios) else None,
        "high": float(np.percentile(ratios, 95)) if len(ratios) else None,
        "left out": left,
        "scorable": left <= MAX_LEFT_OUT * DRAWS,
    }


def difference(table: pd.DataFrame, units: pd.Series, rng: np.random.Generator) -> dict[str, Any]:
    """B's pooled difference: (matches - expected) summed over denominators summed."""
    gap = table["B listed: matches"] - table["B listed: expected"]
    frame = pd.DataFrame({"gap": gap, "denominator": table["B listed: denominator"]})
    return pooled(frame, "gap", "denominator", units, rng)


def predictive(parts: list[pd.DataFrame], rng: np.random.Generator) -> dict[str, Any]:
    """D: the recorded later total at listed corners against two sets of draws."""
    corners = pd.concat(parts, ignore_index=True) if parts else pd.DataFrame()
    if corners.empty:
        return {"scorable": False}
    model = rng.gamma(corners["shape"], 1 / corners["rate"], size=(DRAWS, len(corners)))
    model = rng.poisson(model * corners["k"].to_numpy())
    usual = rng.gamma(
        corners["prior shape"],
        corners["background"] / corners["prior shape"],
        size=(DRAWS, len(corners)),
    )
    usual = rng.poisson(usual * corners["b"].to_numpy())
    bar = (corners["background"] * corners["b"]).to_numpy()
    result: dict[str, Any] = {
        "scorable": True,
        "corners": len(corners),
        "recorded later": int(corners["later"].sum()),
        "share above background later": float((corners["later"].to_numpy() > bar).mean()),
    }
    for name, drawn in (("model", model), ("background", usual)):
        totals = drawn.sum(axis=1)
        result[f"{name} draws: 5th, 50th, 95th"] = [
            float(np.percentile(totals, q)) for q in (5, 50, 95)
        ]
        result[f"{name} draws: share above background later"] = float((drawn > bar).mean())
    return result


def criteria(table: pd.DataFrame, units: pd.Series, rng: np.random.Generator) -> dict[str, Any]:
    """Section 5's figures and verdicts for the scored cities."""
    scored = table[table.status.eq("scored")] if "status" in table else table.iloc[0:0]
    if scored.empty:
        return {"scored cities": 0, "verdict": "unscorable: fewer than 30 cities"}
    unit = units.reindex(scored.index)
    described = descriptives(scored, unit, rng)
    if len(scored) < MIN_CITIES:
        return {
            "scored cities": len(scored),
            "verdict": "unscorable: fewer than 30 cities",
            "reported": described,
        }
    a1 = pooled(scored, f"{LISTED}: recorded later", f"{LISTED}: from background", unit, rng)
    a2 = pooled(scored, f"{LISTED}: recorded later", f"{LISTED}: from model", unit, rng)
    eligible = scored[
        scored[f"{LISTED}: corners"].gt(0) & scored[f"{LISTED}: from background"].ge(2)
    ]
    above = eligible[f"{LISTED}: recorded later"] > eligible[f"{LISTED}: from background"]
    b1 = difference(scored, unit, rng)
    c1 = pooled(scored, "serious: recorded later", "serious: from background", unit, rng)

    def passed(ok: bool, *figures: dict[str, Any]) -> str:
        if not all(f["scorable"] for f in figures):
            return "unscorable"
        return "pass" if ok else "fail"

    a3_ok = len(eligible) >= MIN_A3_CITIES and above.mean() >= 2 / 3
    verdicts = {
        "A1": passed(a1["scorable"] and (a1["low"] or 0) > 1.5, a1),
        "A2": passed(a2["scorable"] and 0.67 <= (a2["value"] or 0) <= 1.5, a2),
        "A3": "unscorable" if len(eligible) < MIN_A3_CITIES else ("pass" if a3_ok else "fail"),
        "B1": passed(b1["scorable"] and (b1["value"] or 0) > 0 and (b1["low"] or 0) > 0, b1),
        "C1": passed(c1["scorable"] and (c1["low"] or 0) > 1.0, c1),
    }
    return {
        "scored cities": len(scored),
        "A1 listed, recorded later / from background": a1,
        "A2 listed, recorded later / from model": a2,
        "A3 eligible cities": len(eligible),
        "A3 cities above background": int(above.sum()),
        "B1 pooled difference": b1,
        "C1 serious, recorded later / from background": c1,
        "verdicts": verdicts,
        "reported": described,
    }


def descriptives(scored: pd.DataFrame, unit: pd.Series, rng: np.random.Generator) -> dict:
    """The figures section 5 reports without criteria."""
    found: dict[str, Any] = {}
    for name in (ONE, OTHER):
        found[f"A {name}, recorded later / from background"] = pooled(
            scored, f"{name}: recorded later", f"{name}: from background", unit, rng
        )
        found[f"A {name}, recorded later / from model"] = pooled(
            scored, f"{name}: recorded later", f"{name}: from model", unit, rng
        )
    found["A bands"] = {
        name: {
            what: float(scored[f"band {name}: {what}"].sum())
            for what in ("recorded later", "from background", "from model")
        }
        for name in BAND_NAMES
    }
    gap = scored[f"B {OTHER}: matches"] - scored[f"B {OTHER}: expected"]
    frame = pd.DataFrame({"gap": gap, "denominator": scored[f"B {OTHER}: denominator"]})
    found["B other, pooled difference"] = pooled(frame, "gap", "denominator", unit, rng)
    found["B usable crashes, early and later"] = [
        int(scored["usable early"].sum()),
        int(scored["usable later"].sum()),
    ]
    return found


def read_units(named: pd.DataFrame) -> tuple[dict[str, str], str]:
    """Each city's police-agency unit, and a complaint if the file disagrees with itself.

    A blank unit counts as none.  A city listed twice must have the same unit both times.
    """
    rows = named.dropna(subset=["city", "unit"])
    rows = rows[rows.city.str.strip().ne("") & rows.unit.str.strip().ne("")]
    rows = rows.assign(city=rows.city.str.strip(), unit=rows.unit.str.strip())
    units = rows.groupby("city").unit.unique()
    clash = sorted(str(city) for city, found in units.items() if len(found) > 1)
    said = f"cities with more than one unit: {clash}" if clash else ""
    return {str(city): str(found[0]) for city, found in units.items()}, said


def unready(
    planned: list[str], places: Collection[str], left: Mapping[str, str], unit_of: Mapping[str, str]
) -> str:
    """Why the plan's sample is not all there, or "": every planned city built and
    placed, and every one in a police-agency unit (section 3)."""
    missing = {n: left.get(n, "no outline or street table") for n in planned if n not in places}
    no_unit = [n for n in planned if n not in unit_of]
    if not missing and not no_unit:
        return ""
    return f"the planned cities are not all ready: missing {missing}, no unit {no_unit}"


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--configs", type=Path, required=True)
    parser.add_argument("--processed", type=Path, default=Path("data/processed"))
    parser.add_argument("--units", type=Path, required=True, help="CSV of city and unit")
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    rng = np.random.default_rng(SEED)
    planned = sorted(path.stem for path in args.configs.glob("*.yaml"))
    found, left = cross.built(args.configs, args.processed)
    places = cross.place(found)
    unit_of, clash = read_units(pd.read_csv(args.units, dtype=str))
    problem = clash or unready(planned, places, left, unit_of)
    if problem:
        parser.error(problem)
    inputs: dict[str, dict[str, str]] = {}
    rows, corners = {}, []
    for name, (sites, streets, hits) in sorted(places.items()):
        config, root = found[name]
        folder = root / "crashes"
        inputs[name] = {
            "crash table": _hash(folder / f"crashes_merged_{crs_tag(config.crs)}.parquet"),
            "parties": _hash(folder / "parties_merged.parquet"),
            "streets": _hash(street_path(root / "network", config.crs)),
            "outline": _hash(Path(str(outlines.chosen(config, root / "boundaries")["area"]))),
        }
        parties = pd.read_parquet(
            folder / "parties_merged.parquet",
            columns=[
                "CASE_ID", "PARTY_NUMBER", "PARTY_TYPE", "STWD_VEHICLE_TYPE",
                "DIR_OF_TRAVEL", "MOVE_PRE_ACC", "AT_FAULT", "PARTY_AGE",
            ],
        )  # fmt: skip
        parts = city_parts(
            hits, sites.index, streets.to_dict(), patterns(parties), rng, sites[["major", "minor"]]
        )
        if "D" in parts:
            corners.append(parts.pop("D"))
        rows[name] = parts
    table = pd.DataFrame.from_dict(rows, orient="index")
    units = pd.Series(unit_of).reindex(table.index)
    result = criteria(table, units, rng) | {"D": predictive(corners, rng)}
    args.out.mkdir(parents=True, exist_ok=True)
    table.to_csv(args.out / "cities.csv")
    record = {
        "revision": _revision(),
        "configs": str(args.configs),
        "window": [TRAIN_TO, TEST_FROM, TEST_TO],
        "draws": DRAWS,
        "shuffles": SHUFFLES,
        "seed": SEED,
        "processed": str(args.processed),
        "units": str(args.units),
        "units sha256": _hash(args.units),
        "cities": planned,
        "inputs sha256": inputs,
    }
    (args.out / "run.json").write_text(json.dumps(record, indent=2) + "\n")
    (args.out / "result.json").write_text(json.dumps(result, indent=2, default=str) + "\n")
    print(json.dumps(result, indent=2, default=str))


if __name__ == "__main__":
    main()
