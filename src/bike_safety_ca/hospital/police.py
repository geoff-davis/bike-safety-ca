"""A county's police-recorded pedestrian and cyclist victims, as totals only.

``python -m bike_safety_ca.hospital.police --county "Santa Clara" --ccrs <folder>
--out <folder>`` reads the statewide CCRS files (``Crashes_YYYY.csv`` and so on) and
writes ``police_<county>.csv``: one row per group, with how many people were hurt, killed
and seriously hurt.  ``--county California`` does the whole state.  No crash or person has a row.  ``hospital.combined`` reads it.

A victim is a pedestrian or cyclist a police report lists as hurt or killed, by where the
crash happened.  ``with_vehicle`` is true where a motor vehicle, moving or parked, was a
party to the crash.  Crashes in which nobody was hurt are not counted.
"""

from __future__ import annotations

import argparse
import json
from concurrent.futures import ProcessPoolExecutor
from itertools import repeat
from pathlib import Path

import pandas as pd

from bike_safety_ca.checks import reporting
from bike_safety_ca.crashes import merge
from bike_safety_ca.hospital import epicenter, population

YEARS = epicenter.YEARS
RECENT = (2022, 2024)  # the years added together in every split
WHO = {"Pedestrian": "walking", "Bicyclist": "biking"}
VEHICLES = ("Driver", "ParkedVehicle", "AutonomousVehicle")
SERIOUS = ("SevereInactive", "SuspectSerious")
MOVES = {
    "PROCEEDING STRAIGHT": "straight",
    "MAKING LEFT TURN": "left",
    "MAKING RIGHT TURN": "right",
}
PLACES = {
    "CROSSING IN CROSS WALK AT INTERSECTION": "crosswalk",
    "CROSSING - NOT IN CROSSWALK": "outside",
    "IN ROAD - INCLUDES SHOULDER": "road",
}
TEENS, ADULTS = (10, 17), (25, 64)
STATE = "California"
OUTSIDE = "Outside any city"
UNKNOWN = "not recorded"
COLUMNS = ["measure", "group", "who", "people", "killed", "serious"]
_CRASH = [
    "Collision Id", "Report Number", "Report Version", "ModifiedDate", "PrimaryRoad", "SecondaryRoad",
    "NCIC Code", "Crash Date Time", "City Name", "County Code", "HitRun", "IsDeleted",
    "LightingDescription", "PedestrianActionDesc", "IsFreeway", "NumberInjured", "NumberKilled",
]  # fmt: skip
_PARTY = ["CollisionId", "PartyId", "PartyNumber", "PartyType", "MovementPrecCollDescription"]
_PERSON = [
    "CollisionId",
    "InjuredWitPassId",
    "StatedAge",
    "ExtentOfInjuryCode",
    "InjuredPersonType",
]

TABLES = {"Crashes": _CRASH, "Parties": _PARTY, "InjuredWitnessPassengers": _PERSON}
DATES = ("Crash Date Time", "ModifiedDate")


def _read(path: Path, columns: list[str]) -> pd.DataFrame:
    """One yearly file's named columns, each row marked with the file it came from."""
    head = pd.read_csv(path, nrows=0, encoding="utf-8-sig").columns
    kept = [c for c in head if c.strip() in columns]
    if missing := set(columns) - {c.strip() for c in kept}:
        raise ValueError(f"{path.name} has no column {sorted(missing)}")
    found = pd.read_csv(
        path, usecols=kept, dtype=str, encoding="utf-8-sig", keep_default_na=False, na_values=[""]
    )
    return found.rename(columns=str.strip).assign(ccrs_file=path.stem)


def _walked(path: Path) -> set[str]:
    """The crashes of one yearly file in which a pedestrian or cyclist is listed."""
    v = _read(path, ["CollisionId", "InjuredPersonType"])
    return set(v.CollisionId[v.InjuredPersonType.isin(list(WHO))].dropna())


def _filed(path: Path, state: str) -> pd.DataFrame:
    """One yearly file's crashes: id, agency and report number, and whether in the county."""
    c = _read(path, ["Collision Id", "County Code", "NCIC Code", "Report Number"])
    number = c["Report Number"].str.strip().str.upper().fillna("")
    report = c["NCIC Code"].str.strip().fillna("") + "|" + number
    return pd.DataFrame(
        {"id": c["Collision Id"], "report": report.where(number.ne("")), "here": _here(c, state)}
    )


def _wanted(filed: pd.DataFrame) -> set[str]:
    """The ids of the county's crashes, and of every report that might replace one: those of
    the same agency and number, wherever they are filed."""
    ids = set(filed.id[filed.here].dropna())
    while True:
        reports = set(filed.report[filed.id.isin(ids)].dropna())
        more = ids | set(filed.id[filed.report.isin(reports)].dropna())
        if more == ids:
            return ids
        ids = more


def _rows(path: Path, columns: list[str], ids: set[str]) -> pd.DataFrame:
    found = _read(path, columns)
    return found[found[columns[0]].isin(ids)]


def _here(crashes: pd.DataFrame, state: str) -> pd.Series:
    """Whether each crash is in the county numbered ``state``; all are, for the state ("")."""
    if not state:
        return pd.Series(True, index=crashes.index)
    return crashes["County Code"].str.strip().str.lstrip("0").eq(state)


def _city(names: pd.Series) -> pd.Series:
    """The city a crash is filed under; a campus filed by its own name is in its city."""
    clean = names.fillna("").str.strip()
    cities = sorted(set(clean) - {""}, key=len)

    def home(name: str) -> str:
        if name in ("", "Unincorporated"):
            return OUTSIDE
        campus = name.split()[-1].lower() in ("univ", "clg", "college", "university")
        inside = [c for c in cities if campus and name.startswith(c + " ")]
        return inside[0] if inside else name

    return clean.map({name: home(name) for name in {*clean}})


def _join(
    crashes: pd.DataFrame,
    parties: pd.DataFrame,
    people: pd.DataFrame,
    state: str,
    years: tuple[int, int],
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """The county's crashes, and its victims, from the rows of every yearly file.

    A crash can be filed more than once: corrected, deleted, or sent again under a new id,
    in the same file or a later year's.  ``crashes.merge`` picks the report that stands, as
    it does for the city pages, and only then is a crash placed in a county and a year.
    """
    # The statewide files' dates are not in a form ``merge`` reads, and it would take them
    # as missing without a word, so they are read here, where one not understood stops the run.
    dates = {k: _when(crashes[k]).dt.strftime("%Y-%m-%dT%H:%M:%S") for k in DATES}
    kept = merge.clean_crashes(crashes.assign(**dates))[0]
    p = merge.latest_rows(parties, [["PartyId"], ["CollisionId", "PartyNumber"]], kept)
    v = merge.latest_rows(people, [["InjuredWitPassId"]], kept)
    c = kept.assign(year=kept._crash_dt.dt.year)
    c = c[_here(c, state) & c.year.between(*years)]
    p = p[p.PartyType.isin(VEHICLES)]
    drivers = p[p.PartyType.ne("ParkedVehicle")].drop_duplicates("CollisionId", keep=False)
    moving = drivers.set_index("CollisionId").MovementPrecCollDescription
    v = v[v.InjuredPersonType.isin(list(WHO)) & v.ExtentOfInjuryCode.notna()]
    v = v.drop(columns="ccrs_file").merge(c, left_on="CollisionId", right_on="Collision Id")
    v["with_vehicle"] = v.CollisionId.isin(p.CollisionId)
    v["one_driver"] = v.CollisionId.isin(moving.index)
    v["moving"] = v.CollisionId.map(moving)
    return c, v


def read(folder: Path, county: str, years: tuple[int, int]) -> tuple[pd.DataFrame, pd.DataFrame]:
    """The county's crashes, and its pedestrian and cyclist victims.

    Every yearly file is read, those after ``years`` too: a later one can correct a report.
    For ``STATE`` the crashes are only those with a pedestrian or cyclist.
    """
    whole = county == STATE
    # CCRS numbers the counties 1 to 58.
    state = "" if whole else str(population.NAMES.index(county) + 1)
    files = {n: sorted(Path(folder).glob(f"{n}_*.csv")) for n in TABLES}
    found = {n: {p.stem.removeprefix(f"{n}_") for p in paths} for n, paths in files.items()}
    # A correction in one year's crash file needs that year's parties and people too.
    needed = {str(y) for y in range(years[0], years[1] + 1)}.union(*found.values())
    if missing := sorted(f"{n}_{y}.csv" for n in TABLES for y in needed - found[n]):
        raise ValueError(f"{folder} lacks {', '.join(missing)}")
    with ProcessPoolExecutor(3) as pool:  # the statewide files are large
        filed = pd.concat(pool.map(_filed, files["Crashes"], repeat(state)))
        if whole:
            walked = set().union(*pool.map(_walked, files["InjuredWitnessPassengers"]))
            filed["here"] = filed.id.isin(walked)
        ids = _wanted(filed)
        crashes, parties, people = (
            pd.concat(pool.map(_rows, files[n], repeat(columns), repeat(ids)), ignore_index=True)
            for n, columns in TABLES.items()
        )
    return _join(crashes, parties, people, state, years)


def _when(stamps: pd.Series) -> pd.Series:
    return pd.to_datetime(stamps, format="%m/%d/%Y %I:%M:%S %p")


def short(crashes: pd.DataFrame) -> dict[str, list[int]]:
    """Cities whose police reports ran short, and in which years, by the check the city
    pages use (``checks.reporting.short_years``)."""
    counts = crashes[["NumberInjured", "NumberKilled"]].apply(pd.to_numeric, errors="coerce")
    when = crashes._crash_dt
    named = pd.DataFrame(
        {
            "reporting_agency": crashes["NCIC Code"].fillna("").str.strip(),
            "CITY": crashes.city.str.upper(),
            "collision_date": when.dt.normalize(),
            "year": when.dt.year,
        }
    )
    table = named.loc[counts.sum(axis=1).gt(0)]
    found = {c: reporting.short_years(table, c) for c in sorted(set(crashes.city) - {OUTSIDE})}
    return {c: [int(y) for y in f.year] for c, f in found.items() if len(f)}


def _county(code: object) -> str:
    number = "" if pd.isna(code) else str(code).strip()
    known = number.isdigit() and 1 <= int(number) <= len(population.NAMES)
    return population.NAMES[int(number) - 1] if known else UNKNOWN


def _light(word: object) -> str:
    return UNKNOWN if pd.isna(word) else "dark" if str(word).startswith("DARK") else "light"


LAMPS = {
    "DARK-STREET LIGHTS": "working",
    "DARK-NO STREET LIGHTS": "none",
    "DARK-STREET LIGHTS NOT FUNCTIONING*": "broken",
}
"""What police noted of the street lights in a dark crash."""


def summarise(victims: pd.DataFrame, recent: tuple[int, int] = RECENT) -> pd.DataFrame:
    """People hurt, killed and seriously hurt by group, one measure at a time."""
    v = victims.assign(
        who=victims.InjuredPersonType.map(WHO),
        killed=victims.ExtentOfInjuryCode.eq("Fatal"),
        serious=victims.ExtentOfInjuryCode.isin(SERIOUS),
    )
    when, age = v._crash_dt, pd.to_numeric(v.StatedAge, errors="coerce")
    school = (
        when.dt.day_of_week.lt(5)
        & ~when.dt.month.isin([6, 7])
        & when.dt.hour.isin([7, 8, 14, 15, 16])
    )
    band = pd.Series("other", index=v.index)
    for name, (first, last) in {"teens": TEENS, "adults": ADULTS}.items():
        band[age.between(first, last)] = name
    since45 = age.ge(45).map({True: "45+", False: "under 45"}).where(age.notna(), UNKNOWN)
    hit = v.with_vehicle & v.year.between(*recent)
    everyone = pd.Series(True, index=v.index)
    splits = {
        "year": (v.year.astype(str), v.with_vehicle),
        "no_vehicle_year": (v.year.astype(str), ~v.with_vehicle),
        "all": (everyone.map({True: "all"}), hit),
        "city": (v.city, hit),
        "city_teens": (v.city, hit & band.eq("teens")),
        "light": (v.LightingDescription.map(_light, na_action=None), hit),
        "lamps": (v.LightingDescription.map(LAMPS), hit & v.LightingDescription.isin(LAMPS)),
        "moving": (v.moving.map(MOVES).fillna("other"), hit & v.one_driver),
        "left_scene": (v.HitRun.notna().map({True: "yes", False: "no"}), hit),
        "freeway": (v.IsFreeway.eq("True").map({True: "yes", False: "no"}), hit),
        "place": (v.PedestrianActionDesc.map(PLACES).fillna("other"), hit),
        "month": (when.dt.month.astype(str), hit),
        "dark_month": (
            when.dt.month.astype(str),
            hit & v.LightingDescription.map(_light, na_action=None).eq("dark"),
        ),
        "hour": (when.dt.hour.astype(str), hit),
        "age": (since45, hit),
        "school_time": (band + school.map({True: " yes", False: " no"}), hit),
    }
    if "county" in v:
        splits["county"] = (v.county, hit)
    rows = []
    for measure, (group, kept) in splits.items():
        named = v[kept].assign(measure=measure, group=group[kept], people=1)
        sums = named.groupby(["measure", "group", "who"])[["people", "killed", "serious"]].sum()
        rows.append(sums.astype(int).reset_index())
    return pd.concat(rows, ignore_index=True)[COLUMNS]


def file_name(county: str) -> str:
    return f"police_{county.lower().replace(' ', '_')}.csv"


def write(folder: Path, county: str, out: Path) -> Path:
    crashes, victims = read(folder, county, YEARS)
    names = pd.concat([crashes["City Name"], victims["City Name"]])
    home = dict(zip(names, _city(names)))
    crashes, victims = (t.assign(city=t["City Name"].map(home)) for t in (crashes, victims))
    if county == STATE:
        victims["county"] = victims["County Code"].map(_county)
    out.mkdir(parents=True, exist_ok=True)
    target = out / file_name(county)
    summarise(victims).to_csv(target, index=False)
    about = {
        "county": county,
        "years": YEARS,
        "recent": RECENT,
        "short_reports": {} if county == STATE else short(crashes),
    }
    target.with_suffix(".json").write_text(json.dumps(about, indent=1) + "\n")
    return target


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description="One county's police-recorded victims, as totals.")
    parser.add_argument(
        "--county", required=True, choices=[STATE, *population.NAMES], metavar="COUNTY"
    )
    parser.add_argument("--ccrs", type=Path, required=True, help="the statewide CCRS folder")
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args(argv)
    print(f"wrote {write(args.ccrs, args.county, args.out)}")


if __name__ == "__main__":
    main()
