"""Each site city's hit-and-runs and drivers' ages, for its report's table
(``site.city_report``): what the crash maps do not hold. Writes ``site/city_totals.json``,
totals only::

    python -m bike_safety_ca.checks.city_totals --root <folder with data/ and output/>

Older drivers are compared with the drivers on the city's streets at the same hours: those
not at fault in its crashes with no cyclist or pedestrian and two drivers. Run it again after
the crash tables or a city's ranked years change.
"""

import argparse
import json
import re
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from typing import Any

import pandas as pd

OUT = Path("site/city_totals.json")
MODES = {"bike": "bike_involved", "walk": "ped_involved"}
OLDER = 65
HOURS = (0, 6, 10, 15, 19, 24)  # night, morning, midday, afternoon, evening
DRIVER = "1"
LEAST = 20  # other drivers at some hours before a crash's driver there is compared with them
# ``merged_id`` is what the merged party table calls CASE_ID, for reports of either source.
CRASH = ["merged_id", "CITY", "year", "collision_hour", "HIT_AND_RUN", "COLLISION_SEVERITY",
         "injury_crash", "duplicate_of", *MODES.values()]  # fmt: skip
PARTY = ["CASE_ID", "PARTY_TYPE", "AT_FAULT", "PARTY_AGE"]


def _ages(parties: pd.DataFrame) -> pd.Series:
    """Drivers' ages, missing where the record has none (998) or one no driver has."""
    age = pd.to_numeric(parties.PARTY_AGE, errors="coerce")
    return age.where(age.between(14, 110))


def totals(
    crashes: pd.DataFrame,
    parties: pd.DataFrame,
    name: str,
    years: tuple[int, int] | None,
    least: int = LEAST,
) -> dict[str, Any]:
    """One city's totals by ``MODES``. ``hit_run``: the injury crashes the driver left, of
    those with a record of it, ``serious`` for the ones that killed or seriously hurt.
    ``older``: the drivers of ``OLDER`` or more, of those ``matched``: with an age (``known``,
    out of all ``drivers``) and at hours with ``least`` other drivers. ``usual`` is the share
    among those others, at the same hours in the same numbers."""
    town = crashes[crashes.CITY.astype("string").str.upper().eq(name.upper()).fillna(False)]
    town = town[town.duplicate_of.isna()]
    if years is not None:
        town = town[town.year.between(*years)]
    foot, bike = (town[MODES[m]].fillna(False).astype(bool) for m in ("walk", "bike"))
    drivers = parties[parties.PARTY_TYPE.astype("string").eq(DRIVER).fillna(False)]
    drivers = drivers.assign(
        age=_ages(drivers),
        band=drivers.CASE_ID.map(
            pd.cut(
                town.set_index("merged_id").collision_hour.astype("float"),
                HOURS,
                right=False,
                labels=False,
            )  # fmt: skip
        ),
    )
    cars = town[~foot & ~bike].merged_id
    two = drivers[drivers.CASE_ID.isin(cars)]
    two = two[two.groupby("CASE_ID").CASE_ID.transform("size").eq(2)]
    other = two[two.AT_FAULT.eq("N") & two.age.notna()]
    hours = other.age.ge(OLDER).groupby(other.band).agg(["mean", "size"])
    by_hour = hours[hours["size"] >= least]["mean"]
    out: dict[str, Any] = {}
    for mode, involved in (("bike", bike), ("walk", foot)):
        ours = town[involved & town.injury_crash.fillna(False).astype(bool)]
        said = ours[ours.HIT_AND_RUN.isin(["F", "M", "N"])]
        bad = said[pd.to_numeric(said.COLLISION_SEVERITY, errors="coerce").isin([1, 2])]
        left = [int(rows.HIT_AND_RUN.isin(["F", "M"]).sum()) for rows in (said, bad)]
        here = drivers[drivers.CASE_ID.isin(ours.merged_id)]
        known = here[here.age.notna()]
        matched = known[known.band.isin(by_hour.index)]
        usual = matched.band.map(by_hour).mean()
        out[mode] = {
            "hit_run": {"has": left[0], "total": len(said)},
            "hit_run_serious": {"has": left[1], "total": len(bad)},
            "older": {
                "has": int(matched.age.ge(OLDER).sum()),
                "matched": len(matched),
                "known": len(known),
                "drivers": len(here),
                "usual": None if pd.isna(usual) else round(float(usual), 4),
            },
        }
    return out


def processed(folder: Path) -> str:
    """The name of the crash tables a city's output folder was made from."""
    return re.split(r"_(?:r\d_|share_)?watch", folder.name)[0]


def _one(job: tuple[str, str, Path, tuple[int, int] | None]) -> tuple[str, dict[str, Any]]:
    id, name, folder, years = job
    crashes = pd.read_parquet(folder / "crashes_merged_4326.parquet", columns=CRASH)
    parties = pd.read_parquet(folder / "parties_merged.parquet", columns=PARTY)
    return id, totals(crashes, parties, name, years)


def main(argv: list[str] | None = None) -> None:
    from bike_safety_ca.site import build

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path("."), help="holds data/ and output/")
    parser.add_argument("--out", type=Path, default=OUT)
    args = parser.parse_args(argv)
    site = build.load(Path("site/cities.yaml"), args.root)
    jobs = [
        (c.id, c.name, args.root / "data/processed" / processed(Path(c.folder)) / "crashes",
         build.ranked_years(c))
        for c in site.cities
    ]  # fmt: skip
    with ProcessPoolExecutor(8) as pool:
        held = dict(pool.map(_one, jobs))
    args.out.write_text(json.dumps(held, indent=1, sort_keys=True) + "\n")


if __name__ == "__main__":
    main()
