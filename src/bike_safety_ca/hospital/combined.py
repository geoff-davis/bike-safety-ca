"""A county's walking and biking report: hospital and police figures side by side.

``python -m bike_safety_ca.hospital.combined --county "Santa Clara" --tables <the
county's EpiCenter profile> --walking <the pedestrian tables> --police <folder of
hospital.police> --residents <Census PEP> --race <cc-est2024-alldata-06.csv> --out
<folder> --pdf``

It holds the county's bike report (``hospital.profile``) whole, under the same headings,
and adds people walking, what police recorded and what cities could do.  Every figure is
worked out from the tables, and a finding is written only where the county's own figures
bear it out.  Walking and biking are never added together, and people killed (police)
are never added to people treated (hospital).

A count the source hides (1 to 10) enters as that range, as in ``profile``.  By race and
ethnicity only rates are given, only for groups with nothing hidden and enough cases, and
the counts and their total are never printed.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
from pathlib import Path
from typing import Any, NamedTuple

import pandas as pd

from bike_safety_ca import links
from bike_safety_ca.hospital import (
    charts,
    disclosure,
    epicenter,
    pdf,
    police,
    population,
    profile,
    rates,
)
from bike_safety_ca.hospital.profile import _poisson, _span
from bike_safety_ca.hospital.report import CREDIT, SHARING

TITLE = "Walking and biking injuries"  # ``site.build`` knows the page by it
YEARS = police.RECENT
SPAN = f"{YEARS[0]}–{YEARS[1]}"
RATE_YEARS = epicenter.STATEWIDE_YEARS
RATE_SPAN = f"{RATE_YEARS[0]}–{RATE_YEARS[1]}"
TRAFFIC = {"ped": "Transportation: MVT-Pedestrian", "bike": profile.MVT}
WHO = {"ped": "walking", "bike": "biking"}
ENOUGH = 50  # the fewest cases a rate by race is given for: chance alone moves it under 30%
BEARS = 30  # the fewest people killed or seriously hurt that a finding about them rests on
RACES = {"Black": "NHBA", "Hispanic": "H", "White": "NHWA", "Asian": "NHAA"}
NAMED = {"Hispanic": "Latino"}
POLICE_CREDIT = (
    "*Source: California Crash Reporting System (CCRS), California Highway Patrol, via "
    "data.ca.gov.*"
)
PRINT_CREDIT = f"{pdf.CREDIT}; California Crash Reporting System (CCRS), California Highway Patrol"
# The evidence.  Each was opened and read for the claim it stands beside; a suggested change
# with no such source is left out, and a step that only gathers information says so.
CROSSINGS = (
    "https://www.iihs.org/media/39aa08e0-a985-4534-8630-ea2d7c318b8d/MvL4ng/Topics/"
    "Research%20summaries/IIHS-HLDI%20Safety%20Solution%E2%80%94pedestrian%20crossings.pdf"
)
SPEED = "https://www.iihs.org/news/detail/vehicle-height-compounds-dangers-of-speed-for-pedestrians"
SPEED_LIMIT = "https://pubmed.ncbi.nlm.nih.gov/30636698/"
IN_PAVEMENT = "https://www.fhwa.dot.gov/publications/research/safety/15043/008.cfm"
HEAD_START = "https://www.fhwa.dot.gov/publications/research/safety/18044/index.cfm"
BIKE_TURNS = "https://www.nyc.gov/html/dot/downloads/pdf/cycling-at-a-crossroads-2018.pdf"
LINKED = "https://media.api.sf.gov/documents/2024_Vision_Zero_Network_Update_Methodology_8.2026.pdf"
SKILLS = "https://pubmed.ncbi.nlm.nih.gov/24263707/"
SCHOOL_ROUTES = "https://pmc.ncbi.nlm.nih.gov/articles/PMC5005687/"
HELMETS = "https://pubmed.ncbi.nlm.nih.gov/15846689/"
MONTHS = "J F M A M J J A S O N D".split()
MONTH_NAMES = (
    "January February March April May June July August September October November December"
).split()


class Range(NamedTuple):
    low: float
    high: float

    def text(self, scale: float = 1) -> str:
        return _span(self.low, self.high, scale).replace(" to ", "–")


class Sources(NamedTuple):
    county: str
    profile: Path
    walking: Path
    police: Path
    residents: Path
    race: Path
    cities: Path


# --- the tables --------------------------------------------------------------


def saved(folder: Path, name: str, years: tuple[int, int] = epicenter.YEARS) -> pd.DataFrame:
    """One pedestrian-pull table with each cell's lowest and highest count, refused unless
    the note beside it describes this very file, for ``years``."""
    path = Path(folder) / f"{name}.csv"
    note = json.loads(path.with_suffix(".json").read_text())
    if note["name"] != name or hashlib.sha256(path.read_bytes()).hexdigest() != note["sha256"]:
        raise ValueError(f"{path.name} is not the file its note describes")
    if tuple(note["years"]) != years:
        raise ValueError(f"{path.name} covers {note['years']}, not {years}")
    table = pd.read_csv(path)
    if [*table.columns[:-1]] != note["groups"]:
        raise ValueError(f"{path.name} is not split as its note says")
    found = rates.cells(table, note["groups"], pd.MultiIndex.from_frame(table[note["groups"]]))
    return found.reset_index()


def _sum(rows: pd.DataFrame, scale: float = 1) -> Range:
    return Range(float(rows.low.sum()) * scale, float(rows.high.sum()) * scale)


def treated(folder: Path, county: str) -> pd.DataFrame:
    """Each year's hospital counts by who, whether in traffic, and ED or admission, for the
    county's residents (``home``) and for hospitals in it (``there``)."""
    slug, parts = county.lower().replace(" ", "_"), []
    for who, traffic in TRAFFIC.items():
        for outcome, place in (
            ("ed", "ED Location, County"),
            ("hosp", "Hospital Location, County"),
        ):
            there = saved(folder, f"A2_{outcome}_{who}_location_year")
            for where, table in (
                ("home", saved(folder, f"A_{outcome}_{who}_{slug}")),
                ("there", there[there[place].eq(county)]),
            ):
                parts.append(
                    table[["low", "high", "hidden"]].assign(
                        year=table.Year.astype(int),
                        traffic=table["Injury Mechanism"].eq(traffic),
                        who=who, outcome=outcome, where=where,
                    )
                )  # fmt: skip
    return pd.concat(parts, ignore_index=True)


def _in(table: pd.DataFrame, **want: Any) -> pd.DataFrame:
    for column, value in want.items():
        table = table[table[column].eq(value)]
    return table


def by_age(source: Sources) -> pd.DataFrame:
    """Rates per 100,000 a year by age, as ranges: people walking (every cause), cyclists hit
    in traffic, and cyclists hurt with no motor vehicle."""
    everyone = population.residents(source.residents)
    here = everyone[everyone.county.eq(source.county) & everyone.year.between(*RATE_YEARS)]
    people = here.groupby(here.age_group.map(profile._group)).residents.sum()
    counts: dict[str, Any] = {}
    for outcome in profile.OUTCOMES:
        table = saved(source.walking, f"D_{outcome}_ped_county_age", RATE_YEARS)
        table = table[table["County of Residence"].eq(source.county)]
        age = table[profile.AGE].map(population.age_group).map(profile._group)
        counts[f"ped {outcome}"] = table.groupby(age)[["low", "high"]].sum()
        bike = profile.cells(source.profile, f"{outcome}_state_bike_mech_age_sex")
        for traffic in (True, False):
            rows = bike[bike.vehicle.eq(traffic)]
            counts[f"{traffic} {outcome}"] = rows.groupby("age")[["low", "high"]].sum()
    ages = profile._age_groups()
    out = pd.DataFrame(index=ages)
    for name, key in (("ped", "ped"), ("traffic", "True"), ("alone", "False")):
        total = sum(counts[f"{key} {o}"].reindex(ages, fill_value=0) for o in profile.OUTCOMES)
        for end in ("low", "high"):
            out[f"{name}_{end}"] = total[end] / people.reindex(ages) * 1e5
            out[f"{name}_{end}_n"] = total[end]
        stays = counts[f"{key} hosp"].reindex(ages, fill_value=0)
        out[f"{name}_stay_low"], out[f"{name}_stay_high"] = stays.low, stays.high
    return out


def by_race(source: Sources) -> pd.DataFrame:
    """Pedestrian injuries per 100,000 a year by race and ethnicity, with the 95% range for
    chance and the group's share of residents.  Only groups with every count published and
    at least ``ENOUGH`` cases; the counts themselves are not returned."""
    census = pd.read_csv(source.race, encoding="latin-1", dtype={"COUNTY": str})
    census = census[census.CTYNAME.eq(f"{source.county} County") & census.AGEGRP.eq(0)]
    census = census[census.YEAR.isin([5, 6])]  # the July 2023 and July 2024 estimates
    if len(census) != 2:
        raise ValueError(f"no 2023 and 2024 residents by race for {source.county} County")
    tables = [saved(source.walking, f"D_{o}_ped_county_race", RATE_YEARS) for o in profile.OUTCOMES]
    rows = {}
    for race, code in RACES.items():
        cells = [
            t[t["County of Residence"].eq(source.county) & t["Race/Ethnicity"].eq(race)]
            for t in tables
        ]
        cases = int(sum(c.low.sum() for c in cells))
        if any(c.hidden.any() for c in cells) or cases < ENOUGH:
            continue
        people = int(census[[f"{code}_MALE", f"{code}_FEMALE"]].to_numpy().sum())
        low, high = _poisson(cases, cases)
        rows[NAMED.get(race, race)] = {
            "share": people / census.TOT_POP.sum(),
            **{k: n / people * 1e5 for k, n in (("rate", cases), ("low", low), ("high", high))},
        }  # fmt: skip
    return pd.DataFrame.from_dict(rows, orient="index", columns=["share", "rate", "low", "high"])


def leaks(source: Sources, sexes: bool = True, held: str = "") -> dict[str, int]:
    """How many of the source's hidden counts this report would let a reader narrow, by table,
    from its walking and biking figures together (``disclosure.narrowed``)."""
    counts = treated(source.walking, source.county)
    counts = counts[counts["where"].eq("home")]
    recent = counts.year.between(*RATE_YEARS)
    counts["period"] = recent.map({True: "report", False: ""})
    shown = set(by_race(source).index)
    found = {}
    for outcome in profile.OUTCOMES:
        tables = profile.printed(source.profile, outcome, sexes)
        if held and outcome == "ed":  # treated is not given at this age, by motor vehicle or not
            mech = tables["bike_mech_age_sex"].cells
            mech["printed"] = mech.age.ne(held) | mech.hidden.astype(bool)
        mine = counts[counts.outcome.eq(outcome)].rename(columns={"traffic": "vehicle"})
        # The chart gives people hit in traffic by year, visits and admissions in one sum.  Where
        # either part can be told the other can, so each is taken as printed.  Everything else is
        # the years together, and an earlier year is on the page only in the chart.
        yearly = mine.vehicle.astype(bool)
        mine["printed"] = yearly | mine.year.between(*YEARS)
        mine["said"] = mine.year.astype(str).where(yearly, SPAN)
        for who in TRAFFIC:
            tables[f"{who} yearly"] = disclosure.Table(mine[mine.who.eq(who)], ["said", "vehicle"])
        walked = tables["ped yearly"]
        kept = walked.cells[walked.cells.period.eq("report")]  # the years by age and race cover
        tables["ped yearly"] = disclosure.Table(kept, walked.by)
        ages = saved(source.walking, f"D_{outcome}_ped_county_age", RATE_YEARS)
        ages = ages[ages["County of Residence"].eq(source.county)]
        ages["age"] = ages[profile.AGE].map(population.age_group).map(profile._group)
        tables["ped by age"] = disclosure.Table(ages, ["age"])
        race = saved(source.walking, f"D_{outcome}_ped_county_race", RATE_YEARS)
        race = race[race["County of Residence"].eq(source.county)]
        race["printed"] = race["Race/Ethnicity"].replace(NAMED).isin(shown)
        tables["ped by race"] = disclosure.Table(race, ["Race/Ethnicity"])
        links = [*disclosure.LINKS, *disclosure.WALKING]
        for name, n in disclosure.narrowed(tables, links).items():
            found[f"{outcome} {name}"] = n
    return found


class Police:
    """The county's police totals (``hospital.police``)."""

    def __init__(self, folder: Path, county: str) -> None:
        path = Path(folder) / police.file_name(county)
        self.table = pd.read_csv(path, dtype={"group": str})
        about = json.loads(path.with_suffix(".json").read_text())
        if about["county"] != county or tuple(about["recent"]) != YEARS:
            raise ValueError(f"{path.name} is not {county} County, {SPAN}")
        self.short = {
            city
            for city, years in about["short_reports"].items()
            if any(YEARS[0] <= y <= YEARS[1] for y in years)
        }

    def n(self, measure: str, group: str, who: str, bad: bool = False) -> int:
        """People in a group; with ``bad``, those killed or seriously hurt."""
        t = _in(self.table, measure=measure, group=group, who=who)
        return int((t.killed + t.serious if bad else t.people).sum())

    def one(self, measure: str, group: str, who: str, column: str) -> int:
        return int(_in(self.table, measure=measure, group=group, who=who)[column].sum())

    def share(self, measure: str, group: str, who: str, bad: bool = False) -> float:
        whole = self.whole(measure, who, bad)
        return self.n(measure, group, who, bad) / whole if whole else 0.0

    def whole(self, measure: str, who: str, bad: bool = False) -> int:
        """The people a measure's shares are of: fewer than all for ``moving``, which is
        known only in crashes with one driver."""
        t = _in(self.table, measure=measure, who=who)
        return int((t.killed + t.serious if bad else t.people).sum())

    def hurt(self, measure: str, who: str) -> float:
        """People hurt and not killed, a year, over ``YEARS``."""
        t = _in(self.table, measure=measure, who=who)
        t = t[t.group.astype(int).between(*YEARS)]
        return float((t.people - t.killed).sum()) / 3


# --- the words ---------------------------------------------------------------


def _pc(share: float) -> str:
    return f"{share * 100:.0f}%"


def _about(figure: Range) -> str:
    """A rounded figure for the summary, and "about", which its table gives in full."""
    middle = (figure.low + figure.high) / 2
    to = 100 if middle >= 1000 else 10 if middle >= 100 else 1
    return f"about {round(middle / to) * to:,}"


def _and(items: list[str]) -> str:
    return items[0] if len(items) == 1 else f"{', '.join(items[:-1])} and {items[-1]}"


def _people(n: int, one: str) -> str:
    return f"{n:,} {one}" if n == 1 else f"{n:,} {one}s"


def _teens_highest(ages: pd.DataFrame) -> bool:
    """Whether 10–14 and 15–19 are each above every other age, hidden counts allowed for,
    among cyclists hit in traffic and among those hurt with no vehicle."""
    teens = ["10-14", "15-19"]
    others = ages.drop(index=teens)
    return all(
        ages.loc[teens, f"{k}_low"].min() > others[f"{k}_high"].max() for k in ("traffic", "alone")
    )


def summary(
    p: Police, ages: pd.DataFrame, home: dict[str, Range], stay: dict[str, Range]
) -> list[str]:
    """What stands out and what to look at: each only where the county's figures bear it out."""
    said = []
    dark, seen = p.share("light", "dark", "walking", bad=True), p.share("light", "dark", "walking")
    if p.n("light", "dark", "walking", bad=True) >= BEARS_RATE and dark > seen and dark > 0.5:
        straight = p.share("moving", "straight", "walking", bad=True)
        known = straight > 0.5 and p.whole("moving", "walking", bad=True) >= BEARS
        said.append(
            f"**Pedestrians are killed or badly hurt mostly in the dark.** {_pc(dark)} were hit in the dark."
            + (
                f" Of those hit in crashes with one driver, {_pc(straight)} were hit by a driver "
                "going straight."
                if known
                else ""
            )
            + f" Look at [crossing islands, lighting]({CROSSINGS}), [flashing beacons at crossings "
            f"without a signal]({CROSSINGS}) and [slower speeds]({SPEED})."
        )
    if home["traffic"].low > p.hurt("year", "biking") * 1.2:
        said.append(
            "**Hospitals treat more cyclists hit by drivers than police record.** Hospitals treated "
            f"{home['traffic'].text()} county residents a year, and police recorded "
            f"{p.hurt('year', 'biking'):,.0f} people hurt in the county. Nobody knows how many are on "
            "both lists. Don’t plan from police data alone. To learn more, ask the "
            f"county health department to match the two lists, [as San Francisco does]({LINKED})."
        )
    if stay["alone"].low > stay["traffic"].high:
        said.append(
            "**Many cycling injuries involve no motor vehicle.** "
            f"They led to {stay['alone'].text()} hospital admissions a year, against "
            f"{stay['traffic'].text()} from crashes with drivers. To learn more, start collecting where "
            "riders fall."
        )
    if _teens_highest(ages):
        school = _school(p)
        said.append(
            "**Cyclists aged 10 to 19 are treated at the highest rates.** "
            + (
                f"{_pc(school)} of those aged 10 to 17 hit by drivers were hit around school travel times. "
                if school
                else ""
            )
            + f"Look at [street changes on routes to school]({SCHOOL_ROUTES}). Skills classes alone "
            f"[haven’t been shown to prevent injuries]({SKILLS})."
        )
    turning, right = _turning(p)
    if turning:
        said.append(
            f"**Turning drivers hit {_pc(turning)} of the pedestrians**"
            + (f", and right-turning drivers hit {_pc(right)} of the cyclists," if right else "")
            + f" in crashes with one driver. Look at [signal head starts]({HEAD_START}) for people walking"
            + (f" and at [how bike lanes meet turning drivers]({BIKE_TURNS})." if right else ".")
        )
    return [f"- {line}" for line in said]


def _turning(p: Police) -> tuple[float, float]:
    """The share of pedestrians hit by turning drivers, and of cyclists by right-turning ones;
    0 where it is small or rests on few people."""
    turning = p.share("moving", "left", "walking") + p.share("moving", "right", "walking")
    right = p.share("moving", "right", "biking")
    return (
        turning if turning >= 0.25 and p.whole("moving", "walking") >= BEARS else 0,
        right if right >= 0.2 and p.whole("moving", "biking") >= BEARS else 0,
    )


def _school(p: Police) -> float:
    """The share of teens hit by drivers who were hit around school travel times, or 0."""
    yes, no = (p.n("school_time", f"teens {k}", "biking") for k in ("yes", "no"))
    return yes / (yes + no) if yes >= BEARS_RATE else 0


def _city_table(p: Police) -> list[str]:
    cities = _in(p.table, measure="city")
    order = sorted(set(cities.group) - {police.OUTSIDE}) + [police.OUTSIDE]
    lines = [
        "| City | Pedestrians hurt or killed | Killed | Seriously hurt | "
        "Cyclists hurt or killed | Killed | Seriously hurt |",
        "|---|---:|---:|---:|---:|---:|---:|",
    ]
    for city in order:
        if city not in set(cities.group):
            continue
        cells = [
            f"{p.one('city', city, who, column):,}"
            for who in ("walking", "biking")
            for column in ("people", "killed", "serious")
        ]
        lines.append(f"| {city}{'*' if city in p.short else ''} | {' | '.join(cells)} |")
    return lines


def city_residents(path: Path, county: str) -> pd.Series:
    """Residents of each city or town wholly or partly in the county, a year over ``YEARS``."""
    t = pd.read_csv(path, dtype={"SUMLEV": str, "COUNTY": str, "PLACE": str}, encoding="latin-1")
    code = t[t.SUMLEV.eq("050") & t.NAME.eq(f"{county} County")].COUNTY
    if len(code) != 1:
        raise ValueError(f"{path} has no {county} County")
    parts = t[t.SUMLEV.eq("157") & t.COUNTY.eq(code.iloc[0]) & t.PLACE.ne("99990")]
    names = parts.NAME.str.replace(r" (?:city|town)(?: \(pt\.\))?$", "", regex=True)
    years = [f"POPESTIMATE{y}" for y in range(YEARS[0], YEARS[1] + 1)]
    return parts.set_index(names)[years].mean(axis=1)


def city_rates(p: Police, residents: pd.Series, whole: float) -> pd.DataFrame:
    """People hurt or killed per 100,000 residents a year in each city, with a 95% range for
    chance, and in the whole county.  A city with reports missing, or too few people hurt,
    has no rate."""
    found = {}
    cities = sorted(set(_in(p.table, measure="city").group) & set(residents.index))
    for who in WHO.values():
        for city in [*cities, ALL_CITIES]:
            n = p.n("all", "all", who) if city == ALL_CITIES else p.n("city", city, who)
            scale = 100_000 / 3 / (whole if city == ALL_CITIES else residents[city])
            why = "reports missing" if city in p.short else "too few" if n < BEARS_RATE else ""
            low, high = _poisson(n, n)
            ends = {"rate": n * scale, "low": low * scale, "high": high * scale}
            found[city, who] = {**ends, "why": why, "n": n}
    return pd.DataFrame.from_dict(found, orient="index")


ALL_CITIES = "Whole county"
MATCHED = "https://pubmed.ncbi.nlm.nih.gov/16084782/"
BEARS_RATE = 20
"""The fewest people a rate or a finding may rest on."""


def _rate_table(rates: pd.DataFrame) -> list[str]:
    def text(row: Any) -> str:
        return row.why or f"{row.rate:.0f} ({row.low:.0f} to {row.high:.0f})"

    cities: list[Any] = list(dict.fromkeys(rates.index.get_level_values(0)))
    return [
        "| City | Pedestrians per 100,000 residents (95% range) | "
        "Cyclists per 100,000 residents (95% range) |",
        "|---|---:|---:|",
        *(
            f"| {city} | {' | '.join(text(rates.loc[(city, w)]) for w in WHO.values())} |"
            for city in cities
        ),
    ]


def _county_residents(path: Path, county: str) -> float:
    t = pd.read_csv(path, dtype={"SUMLEV": str}, encoding="latin-1")
    whole = t[t.SUMLEV.eq("050") & t.NAME.eq(f"{county} County")]
    return float(
        whole[[f"POPESTIMATE{y}" for y in range(YEARS[0], YEARS[1] + 1)]].mean(axis=1).iloc[0]
    )


def _older_admitted(ages: pd.DataFrame) -> str:
    """How much of the cyclists admitted are 45 or older, in words, or nothing if under half."""
    old = ["45-64", "65+"]
    kinds = ("traffic", "alone")
    least = sum(ages.loc[old, f"{k}_stay_low"].sum() for k in kinds)
    most = sum(ages.loc[old, f"{k}_stay_high"].sum() for k in kinds)
    young_least = sum(ages.drop(index=old)[f"{k}_stay_low"].sum() for k in kinds)
    young_most = sum(ages.drop(index=old)[f"{k}_stay_high"].sum() for k in kinds)
    if least <= young_most:
        return ""
    low, high = least / (least + young_most), most / (most + young_least)
    return "about two-thirds" if 0.6 <= low and high <= 0.74 else "more than half"


def _above(rates: pd.DataFrame, who: str) -> list[str]:
    """Cities whose rate is above the county's by more than chance."""
    t = rates.xs(who, level=1)
    whole = t.loc[ALL_CITIES]
    return [
        str(c) for c, r in t.drop(index=ALL_CITIES).iterrows() if not r.why and r.low > whole.high
    ]


def _none_above(rates: pd.DataFrame) -> list[str]:
    """Said where no city stands out, and only if some city has a rate to compare."""
    cities = rates[rates.index.get_level_values(0) != ALL_CITIES]
    if not cities.why.eq("").any():
        return []
    return ["No city with a rate is above the county’s by more than chance."]


def _busy(p: Police, who: str) -> str:
    """The three hours in a row with the most victims, and their share."""
    hours = [p.n("hour", str(h), who) for h in range(24)]
    start = max(range(22), key=lambda h: sum(hours[h : h + 3]))

    def clock(h: int) -> str:
        return f"{(h - 1) % 12 + 1} {'AM' if h % 24 < 12 else 'PM'}"

    return f"between {clock(start)} and {clock(start + 3)} ({_pc(sum(hours[start : start + 3]) / sum(hours))})"


def _teens(p: Police, ages: pd.DataFrame, home: Any) -> list[str]:
    """Teen cyclists: only for a county where they stand out."""
    if not _teens_highest(ages):
        return []
    teens, adults = (
        {
            "all": p.n("school_time", f"{g} yes", "biking")
            + p.n("school_time", f"{g} no", "biking"),
            "school": p.n("school_time", f"{g} yes", "biking"),
            "bad": p.n("school_time", f"{g} yes", "biking", True)
            + p.n("school_time", f"{g} no", "biking", True),
        }
        for g in ("teens", "adults")
    )
    t = ages.loc[["10-14", "15-19"]]
    least = t.alone_low_n.sum() / (t.alone_low_n.sum() + t.traffic_high_n.sum())
    most = t.alone_high_n.sum() / (t.alone_high_n.sum() + t.traffic_low_n.sum())
    out = [
        "## Teen cyclists: would safety education help?",
        "",
        "**It can go alongside safer streets, but not replace them.** Skills classes alone haven’t "
        "been shown to prevent injuries. Street changes near schools have better evidence.",
        "",
        "**What is behind the high rate**",
        "",
    ]
    if least > 0.5:
        out.append(
            f"- **Most injuries don’t involve a motor vehicle:** {_span(least, most, 100, 0, '%')} of "
            f"those treated in hospital at ages 10 to 19, {RATE_SPAN}."
        )
    if (
        min(teens["all"], adults["all"]) >= 50
        and teens["school"] / teens["all"] > adults["school"] / adults["all"] + 0.1
    ):
        out.append(
            f"- **Crashes with drivers cluster around school hours.** {_pc(teens['school'] / teens['all'])} "
            "of cyclists aged 10 to 17 hit by drivers were hit on weekdays from August to May, "
            "between 7 and 9 AM or 2 and 5 PM. For ages 25 to 64 it was "
            f"{_pc(adults['school'] / adults['all'])}. That shows when they were hit, not that "
            "school routes are riskier."
        )
        if teens["bad"] / teens["all"] < adults["bad"] / adults["all"] / 1.5:
            out.append(
                f"- **Teens’ crashes with drivers are less severe.** {_pc(teens['bad'] / teens['all'])} of "
                f"those hit were killed or seriously hurt, against {_pc(adults['bad'] / adults['all'])} "
                "at ages 25 to 64."
            )
    out += [
        "- **Some of it may be more riding.** We have no counts of rides by age, so we can’t say how "
        "risky each ride is.",
        "",
        "**What the research says**",
        "",
        f"- A [review of 25 studies]({SKILLS}) found that bike skills training can improve knowledge "
        "but had no clear effect on injuries.",
        "- In Texas, after Safe Routes to School projects, injury rates for school-age children walking "
        f"or biking fell [14% more than adults’ did]({SCHOOL_ROUTES}). Most of that program’s "
        "money must go to street changes such as sidewalks and safer crossings. The study can’t prove "
        "the projects were the cause.",
        f"- Programs that promote helmets, above all those that [give them away]({HELMETS}), get more "
        "children wearing them. Helmets reduce head and face injuries.",
        "",
        "**What to look at**",
        "",
        f"- **[Street changes on routes to school]({SCHOOL_ROUTES}),** starting where teens are being hit.",
        f"- **[Free helmets]({HELMETS})** alongside any class.",
        "- **Counts of student riders and injuries,** before and after. That is gathering information, "
        "not a safety fix.",
        "",
    ]
    return out


EBIKES = "Electric bicycles, by age"


def _ebikes_unknown(source: Sources) -> bool:
    """Whether hidden counts leave an age group's share of the e-bike injuries so open that
    comparing ages says nothing: half of the whole or more, either way."""
    reach = profile.ebike_reach(source.profile, source.residents, source.county)
    shares = [reach[f"{g}_share"] for g in ("teens", "adults")]
    return any(not s["high"] - s["low"] < 0.5 for s in shares)  # nan, with no counts, is unknown


def _parts(text: str) -> dict[str, str]:
    """The bike report's sections by heading, each with its heading."""
    found = re.split(r"^(?=## )", text, flags=re.M)[1:]
    return {part.split("\n", 1)[0].removeprefix("## "): part.rstrip() + "\n" for part in found}


def markdown(source: Sources) -> tuple[str, dict[str, str]]:
    """The report's Markdown and its charts (SVG), for ``pdf.write``."""
    with profile.joined_ages():
        return _markdown(source)


def _markdown(source: Sources) -> tuple[str, dict[str, str]]:
    county, place = source.county, f"{source.county} County"
    bike_text, drawn = profile.markdown(source.profile, source.residents, county)
    bike = _parts(bike_text.replace("<!-- appendix -->\n\n", ""))
    # Beside the yearly totals, the split by motor vehicle may need one age left out too.
    sexes = "Bike injuries treated in hospital, by age and sex" in bike
    hidden_age = "65+" if leaks(source, sexes) else ""
    if hidden_age:
        disclosure.refuse(leaks(source, sexes, hidden_age))
        del bike["How often a motor vehicle was involved, by age"], drawn["vehicle"]
    if _ebikes_unknown(source):
        bike[EBIKES] = (
            f"## {EBIKES}\n\nToo many of this county’s electric bicycle counts are hidden to compare "
            "ages. What is known is [in the appendix](#table-ebike).\n"
        )
        del drawn["ebike"]
    p, ages, race = Police(source.police, county), by_age(source), by_race(source)
    counts = treated(source.walking, source.county)
    recent = counts[counts.year.between(*YEARS)]
    columns = {"ped": ("ped", True), "traffic": ("bike", True), "alone": ("bike", False)}

    def held(where: str, scale: float = 1 / 3, **more: Any) -> dict[str, Range]:
        return {
            k: _sum(_in(recent, where=where, who=who, traffic=t, **more), scale)
            for k, (who, t) in columns.items()
        }

    home, there, stay = held("home"), held("there"), held("home", outcome="hosp")
    killed = {w: p.one("all", "all", w, "killed") for w in WHO.values()}
    serious = {w: p.one("all", "all", w, "serious") for w in WHO.values()}
    injured = {"ped": p.hurt("year", "walking"), "traffic": p.hurt("year", "biking")}
    other = _sum(_in(recent, where="home", who="ped", traffic=False), 1 / 3)
    drawn["who_yearly"] = _yearly(counts, p)
    drawn["months"] = charts.columns(
        [
            (title, pd.Series([p.n("month", str(m), who) for m in range(1, 13)]))
            for title, who in (
                ("Pedestrians hurt or killed", "walking"),
                ("Cyclists hurt or killed", "biking"),
            )
        ],
        MONTHS,
        [charts.FIRST, charts.SECOND],
    )
    todo = summary(p, ages, home, stay)
    out = [
        f"# {TITLE}: {place}, {SPAN}",
        "",
        '<a id="what-cities-could-do"></a>',
        "",
        "## Summary",
        "",
        "<!-- lead -->",
        "",
        f"From {YEARS[0]} to {YEARS[1]}, police recorded {_people(killed['walking'], 'pedestrian')} and "
        f"{_people(killed['biking'], 'cyclist')} killed in crashes with motor vehicles in {place}. Each "
        f"year hospitals treat {_about(home['ped'])} residents hit while walking, "
        f"{_about(home['traffic'])} hit while biking, and {_about(home['alone'])} cyclists hurt with no "
        "motor vehicle involved.",
        "",
        *todo,
        "",
    ]
    row = lambda name, cells: f"| {name} | " + " | ".join(cells) + " |"  # noqa: E731
    keys = list(columns)
    alone_killed = int(_recent(p, "no_vehicle_year", "biking").killed.sum())
    alone_serious = _recent(p, "no_vehicle_year", "biking").serious.sum() / 3
    alone_hurt = p.hurt("no_vehicle_year", "biking")
    more = home["traffic"].low - injured["traffic"]
    cities = city_residents(source.cities, county)
    rates = city_rates(p, cities, _county_residents(source.cities, county))
    out += [
        "## How many people are hurt",
        "",
        "**Nobody has a full count. Each list misses people.**",
        "",
        f"Yearly averages for {SPAN}, except people killed, who are all three years together. The other "
        "rows leave out people who died.",
        "",
        "| | Pedestrians hit in traffic | Cyclists hit in traffic | Cyclists, no motor vehicle |",
        "|---|---:|---:|---:|",
        row("Killed, 3 years (police)", [f"{killed['walking']:,}", f"{killed['biking']:,}", f"{alone_killed:,}"]),
        row("Treated, residents (hospitals)", [home[k].text() for k in keys]),
        row("Treated in the county (hospitals)", [there[k].text() for k in keys]),
        row("Admitted, residents (hospitals)", [stay[k].text() for k in keys]),
        row("Hurt, any severity (police)", [f"{injured['ped']:,.0f}", f"{injured['traffic']:,.0f}", f"{alone_hurt:,.0f}"]),
        row("Seriously hurt (police)", [f"{serious['walking'] / 3:,.0f}", f"{serious['biking'] / 3:,.0f}", f"{alone_serious:,.0f}"]),
        "",
        "*Treated is emergency department visits plus admissions. "
        f"Residents live in the county, wherever they were treated.* {CREDIT} {POLICE_CREDIT}",
        "",
        "- **Hospitals** miss people treated at a clinic, or not at all. Most people they treat are not "
        f"admitted: {stay['ped'].text()} of {home['ped'].text()} pedestrians were.",
        "- **Police** list every severity. Over three years they recorded "
        f"{serious['walking']:,} pedestrians seriously hurt and "
        f"{round(injured['ped'] * 3) - serious['walking']:,} hurt less seriously. For cyclists it was "
        f"{serious['biking']:,} and {round(injured['traffic'] * 3) - serious['biking']:,}.",
        *(
            ["- **Crashes with no motor vehicle** show a wide gap: police recorded "
             f"{alone_hurt:,.0f} cyclists a year, and hospitals treated {home['alone'].text()}."]
            if home["alone"].low > alone_hurt * 2
            else []
        ),
        *(
            ["- **Cyclists hit by drivers:** hospitals treated about "
             f"{round(more / 10) * 10:,.0f} more residents a year than police recorded people hurt."
             + (f" Some police reports from {_and(sorted(p.short))} appear to be missing." if p.short else "")
             + " The two also cover different areas: where people live, and where they were hit. So the "
             "gap doesn’t show how many police missed."]
            if more > injured["traffic"] * 0.2
            else []
        ),
        *(
            ["- **Pedestrians:** the two totals are close, but that doesn’t show the same people are on "
             "both lists. A study that matched records in San Francisco for 2000 and 2001 found that "
             f"police reports [missed 21%]({MATCHED}) of injured pedestrians."]
            if abs(home["ped"].low - injured["ped"]) < injured["ped"] * 0.1
            else []
        ),
        "",
        "To learn more, ask the county health department to match hospital and police records. San "
        f"Francisco [does this]({LINKED}) to find where people were hurt in crashes not reported to police."
        + (" Ask police departments with missing reports to send them to the state." if p.short else "")
        + " This is gathering information, not a safety fix.",
        "",
        "<!-- chart: who_yearly -->",
        "",
        "People hit in traffic each year, not counting people killed. Hospital: county residents "
        "treated. Police: people hurt in the county. Bands: a 95% interval for chance. "
        f"{CREDIT} {POLICE_CREDIT}",
        "",
        f"Hospitals also file {_about(other)} pedestrian cases a year under “Pedestrian, Other”, which "
        "includes driveway and parking-lot crashes. They aren’t in this table.",
        "",
        *_how(p),
        "## Who is hurt",
        "",
    ]  # fmt: skip
    old = _older_admitted(ages)
    first_words = [
        *(["Cyclists aged 10 to 19 are treated at the highest rates."] if _teens_highest(ages) else []),
        *([f"People 45 and older are {old} of the cyclists admitted to hospital."] if old else []),
    ]  # fmt: skip
    if first_words:
        out += [f"**{' '.join(first_words)}**", ""]
    cell = lambda age, r, k: (  # noqa: E731
        "not shown"
        if age == hidden_age and k != "ped"
        else Range(r[f"{k}_low"], r[f"{k}_high"]).text()
    )
    out += [
        f"Hospital-treated injuries per 100,000 county residents a year, {RATE_SPAN}.",
        "",
        "| Age | Pedestrians, all causes | Cyclists hit in traffic | Cyclists, no motor vehicle |",
        "|---|---:|---:|---:|",
        *(
            row(str(age).replace("-", "–"), [cell(age, r, k) for k in ("ped", "traffic", "alone")])
            for age, r in ages.iterrows()
        ),
        "",
        "*Ranges protect patients’ privacy: the state hides counts under 11."
        + (" “Not shown” is left out because, beside the totals, it would let a reader work one out." if hidden_age else "")
        + f" “All causes” includes “Pedestrian, Other”.* {CREDIT}",
        "",
    ]  # fmt: skip
    shown = _race(race)
    if shown:
        out += [
            "Pedestrian injury rates by race and ethnicity are [in the appendix](#table-race).",
            "",
        ]
    out += _teens(p, ages, home)
    out += [
        "## Cycling injuries with no motor vehicle",
        "",
        f"**Hospitals treat {_about(home['alone'])} county cyclists a year after falls and other "
        f"crashes with no motor vehicle. Police recorded {alone_hurt:,.0f} a year.**",
        "",
        f"Hospitals admitted {stay['alone'].text()} of them a year, {SPAN}. The hospital data doesn’t "
        "say where these happened or why. Look at asking riders to report where they fell, and "
        "comparing that with lists of pavement repairs. That is gathering information, not a safety "
        f"fix. {CREDIT} {POLICE_CREDIT}",
        "",
        "## Where police recorded crashes",
        "",
        "**These are counts, not risk.** Bigger cities have more people walking and biking.",
        "",
        f"People hurt or killed in crashes with motor vehicles, {SPAN} added together, by the city "
        "where the crash happened.",
        "",
        *_city_table(p),
        "",
        *(
            [r"\* Some police reports appear to be missing for these years, so the real numbers are "
             "probably higher.", ""]
            if p.short
            else []
        ),
        f"Cities are in alphabetical order. {POLICE_CREDIT}",
        "",
    ]  # fmt: skip
    free, bad_free = (p.share("freeway", "yes", "walking", b) for b in (False, True))
    if bad_free > free and p.n("freeway", "yes", "walking", bad=True) >= BEARS_RATE:
        out += [
            f"{_pc(free)} of pedestrians were hit on a freeway, but {_pc(bad_free)} of those killed or "
            "seriously hurt were. Freeways are run by the state (Caltrans), not cities.",
            "",
        ]
    above = {n: _above(rates, w) for n, w in (("pedestrian", "walking"), ("cyclist", "biking"))}
    said = [
        f"The {n} rate is above the county’s by more than chance in {_and(c)}."
        for n, c in above.items()
        if c
    ]
    said = said or _none_above(rates)
    out += [
        "### Per resident",
        "",
        *([f"**{' '.join(said)}**", ""] if said else []),
        f"People hurt or killed per 100,000 residents a year, {SPAN}, with a 95% range for chance. "
        "“More than chance” means the city’s range is wholly above the county’s.",
        "",
        *_rate_table(rates),
        "",
        "This is per resident, not per person walking or riding. Commuters and visitors push up the rate "
        "in places with many jobs or a busy downtown. “Too few” means under "
        f"{BEARS_RATE} people in three years. “Reports missing” means some police reports appear not to "
        f"have reached the state. {POLICE_CREDIT} *Residents: U.S. Census Bureau, Population Estimates "
        "Program.*",
        "",
        "To see which intersections and streets, open a city’s page on this site.",
        "",
    ]
    limits = bike.pop("Limits")
    first = next(iter(bike))
    bike[first] = bike[first].replace(
        "\n\n", f"\n\nThe sections from here to “Limits” are about bicycle injuries only, {RATE_SPAN} "
        "except the trends.\n\n", 1
    )  # fmt: skip
    appendix = {k: bike.pop(k) for k in [*bike] if k.startswith("Appendix")}

    out += [*bike.values()]
    out += [limits.rstrip(), *_limits(p), "", *_sources(), "<!-- appendix -->", ""]
    pages = [part.replace(links.MADE_WITH, "").rstrip() + "\n" for part in appendix.values()]
    if hidden_age:
        pages = [
            re.sub(r'<h3 id="table-vehicle">.*?(?=<h3|\Z)', "", part, flags=re.S) for part in pages
        ]
    out += [pages[0], *shown, *pages[1:]]
    out += [links.MADE_WITH, ""]
    return "\n".join(out), drawn


def _recent(p: Police, measure: str, who: str) -> pd.DataFrame:
    t = _in(p.table, measure=measure, who=who)
    return t[t.group.astype(int).between(*YEARS)]


def _yearly(counts: pd.DataFrame, p: Police) -> str:
    """People hit in traffic by year, hospital beside police, neither with people killed."""
    names = {"ped": "Pedestrians", "bike": "Cyclists"}
    years = range(police.YEARS[0], police.YEARS[1] + 1)

    def frame(ends: pd.DataFrame) -> pd.DataFrame:
        chance = [_poisson(low, high) for low, high in zip(ends.low, ends.high)]
        return ends.assign(ci_low=[c[0] for c in chance], ci_high=[c[1] for c in chance])

    here = _in(counts, where="home", traffic=True)
    hospital = {
        n: frame(_in(here, who=w).groupby("year")[["low", "high"]].sum()) for w, n in names.items()
    }
    for name, f in hospital.items():
        if [*f.index] != [
            *years
        ]:  # a hidden count has a row, so a year with none was not asked for
            raise ValueError(f"the hospital counts of {name.lower()} do not cover every year")
    seen = {}
    for w, name in names.items():
        t = _in(p.table, measure="year", who=WHO[w])
        # Every year's reports were read, so a year without a row is a year with nobody hurt.
        hurt = (t.people - t.killed).set_axis(t.group.astype(int)).reindex(years, fill_value=0)
        seen[name] = frame(pd.DataFrame({"low": hurt, "high": hurt}))
    return charts.lines(
        [("Treated in hospital", hospital), ("Recorded by police", seen)],
        {"Pedestrians": charts.FIRST, "Cyclists": charts.SECOND},
        same_scale=True,
    )


def _race(race: pd.DataFrame) -> list[str]:
    """Rates and shares of residents only: never a count, nor a total they add up to."""
    if len(race) < 2:
        return []
    return [
        '<h3 id="table-race">Pedestrian injuries by race and ethnicity</h3>',
        "",
        "| Group | Share of county residents | Hospital-treated pedestrian injuries per 100,000 a year "
        "| 95% range |",
        "|---|---:|---:|---:|",
        *(
            f"| {name} | {_pc(r.share)} | {r.rate:.0f} | {r.low:.0f} to {r.high:.0f} |"
            for name, r in race.sort_values("rate", ascending=False).iterrows()
        ),
        "",
        "These figures can’t say why the rates differ, and hospitals and the Census don’t record race "
        "the same way.",
        "",
        f"*All causes, {RATE_SPAN}, for groups with enough cases and no hidden counts. The range allows "
        f"for chance. Latino includes any race, and the other groups are not Latino.* {CREDIT}",
        "",
    ]


def _months(p: Police) -> list[str]:
    said = []
    for who, name in (("walking", "pedestrians"), ("biking", "cyclists")):
        counts = [p.n("month", str(m), who) for m in range(1, 13)]
        # A peak is said only where chance alone would seldom give it.
        if sum(counts) >= 100 and _poisson(max(counts), max(counts))[0] > sum(counts) / 12:
            top = sorted(sorted(range(12), key=lambda m: -counts[m])[:3])
            said.append(f"- **The most {name} were hit in {_and([MONTH_NAMES[m] for m in top])}.**")
    return [*said, ""] if said else []


def _hours(p: Police) -> list[str]:
    said = [
        f"The busiest three hours for {name} were {_busy(p, who)}."
        for who, name in (("walking", "pedestrians"), ("biking", "cyclists"))
        if p.n("all", "all", who) >= BEARS
    ]
    return [" ".join(said)] if said else []


def _dark_words(p: Police) -> list[str]:
    dark, seen = p.share("light", "dark", "walking", True), p.share("light", "dark", "walking")
    straight = p.share("moving", "straight", "walking", True)
    enough = min(p.n("light", "dark", "walking", True), p.whole("moving", "walking", True)) >= BEARS
    if not (enough and dark > 0.5 and dark > seen and straight > 0.5):
        return []
    return [
        "**Most pedestrians killed or seriously hurt were hit in the dark. Where there was one driver, "
        "most were hit by a driver going straight.**",
        "",
    ]


def _not_crossing(p: Police) -> list[str]:
    """What lights at crosswalks can't reach, where most of the worst-hurt weren't in one."""
    out = sum(p.share("place", k, "walking", True) for k in ("outside", "road"))
    if p.n("all", "all", "walking", bad=True) < BEARS or out <= 0.5:
        return []
    return [
        "**Lights and beacons at crosswalks help people using a crosswalk, not the last two groups,** "
        f"who were {_pc(out)} of those killed or seriously hurt. So look too at where people cross without a "
        "crosswalk, and why. That is gathering information, not a safety fix.",
        "",
    ]


def _look(p: Police) -> list[str]:
    """What to look at, each change with its evidence."""
    said = []
    lamps = {k: p.n("lamps", k, "walking", True) for k in ("working", "none", "broken")}
    known = sum(lamps.values())
    if _dark_words(p) and known >= BEARS:
        lit = lamps["working"] / known > 0.5
        said += [
            f"Police noted the street lights for {known:,} pedestrians killed or seriously hurt in the "
            f"dark. For {lamps['working']:,} there were working street lights, for {lamps['none']:,} "
            f"there were none, and for {lamps['broken']:,} they were not working."
            + (
                " So check how bright the crossings are, not only whether they have a light. That "
                "is gathering information, not a safety fix."
                if lit
                else ""
            ),
            "",
        ]
    if _dark_words(p):
        said += [
            "**What could help people crossing in the dark**",
            "",
            "The Insurance Institute for Highway Safety (IIHS) sums up studies of crossings:",
            "",
            f"- **Streetlights at intersections:** [42% fewer]({CROSSINGS}) nighttime crashes that injure "
            "pedestrians.",
            f"- **Crossing islands:** [about half]({CROSSINGS}) as many pedestrian crashes at marked "
            "crosswalks.",
            "",
            "At crossings with no signal or stop sign, there are also lights that warn drivers:",
            "",
            f"- **Flashing beacons on crossing signs:** [47% fewer]({CROSSINGS}) pedestrian crashes, in a "
            "study of 14 U.S. cities. IIHS says they suit less challenging crossings.",
            "- **Beacons that show drivers a red light,** for more challenging crossings: "
            f"[45% fewer]({CROSSINGS}) crashes that injure or kill pedestrians, in a large Arizona study.",
            f"- **Lights aimed at the person crossing:** they [tripled the odds]({CROSSINGS}) of drivers "
            "yielding at poorly lit places, in a small Michigan study.",
            "- **Flashing lights in the pavement:** at most places studied, [more drivers yielded]"
            f"({IN_PAVEMENT}), above all at night. Most studies were short, and the lights need regular "
            "cleaning. We found no solid figure for crashes.",
            "",
            f"**Slower speeds** matter too. Cutting a crash from 30 to 25 mph lowers a pedestrian’s risk of "
            f"serious injury [from 50% to 32%]({SPEED}). When Boston lowered its speed limit from 30 to "
            f"25 mph, the odds of a driver going over 35 mph [fell 29%]({SPEED_LIMIT}).",
            "",
        ]
    turning, right = _turning(p)
    if turning or right:
        said += ["**What could help where drivers turn**", ""]
    if turning:
        said.append(
            "- **A head start for people walking,** before drivers get a green light: "
            f"[13% fewer]({HEAD_START}) crashes between vehicles and pedestrians, in a federal study of "
            "cities including Chicago and New York."
        )
    if right:
        said.append(
            "- **Protected bike lanes that slow turning drivers at the corner, or give them a separate "
            f"green light:** [30% fewer]({BIKE_TURNS}) bike crashes for the number of riders, at "
            "intersections in New York City."
        )
    return [*said, ""] if turning or right else said


def _dark_months(p: Police) -> list[str]:
    """The months with the fewest and the most hit in the dark, where that is the larger swing."""
    dark = [p.n("dark_month", str(m), "walking") for m in range(1, 13)]
    rest = [p.n("month", str(m), "walking") - d for m, d in zip(range(1, 13), dark)]
    low, high = min(range(12), key=dark.__getitem__), max(range(12), key=dark.__getitem__)
    if min(dark) < BEARS_RATE or high not in (9, 10, 11, 0) or max(dark) < 2 * min(dark):
        return []
    if max(dark) - min(dark) <= max(rest) - min(rest):
        return []
    return [
        "Over three years, the number of pedestrians hit in the "
        f"dark went from {dark[low]} in {MONTH_NAMES[low]} to {dark[high]} in {MONTH_NAMES[high]}. "
        f"The rest stayed between {min(rest)} and {max(rest)} a month.",
        "",
    ]


def _how(p: Police) -> list[str]:
    who = ("walking", "biking")
    head = [
        "## How crashes with drivers happen",
        "",
        *_dark_words(p),
        f"From police reports, people hurt or killed in crashes with motor vehicles, {SPAN}.",
        "",
    ]
    enough = {w: p.n("all", "all", w, bad=True) >= BEARS for w in who}
    names = {"walking": "Pedestrians", "biking": "Cyclists"}
    shown = [(w, bad) for w in who for bad in (False, True) if not bad or enough[w]]
    titles = [names[w] + (" killed or seriously hurt" if bad else ", all") for w, bad in shown]
    rows = (
        ("In the dark", "light", "dark"),
        (r"Driver going straight\*", "moving", "straight"),
        (r"Driver turning left\*", "moving", "left"),
        (r"Driver turning right\*", "moving", "right"),
        ("Driver left the scene", "left_scene", "yes"),
    )

    def share(m: str, g: str, w: str, bad: bool) -> str:
        return _pc(p.share(m, g, w, bad)) if p.whole(m, w, bad) >= BEARS else "too few"

    table = [
        f"| What police recorded | {' | '.join(titles)} |",
        "|---|" + "---:|" * len(shown),
        *(
            f"| {label} | " + " | ".join(share(m, g, w, bad) for w, bad in shown) + " |"
            for label, m, g in rows
        ),
    ]
    spots = (
        ("In a crosswalk at an intersection", "crosswalk"),
        ("Crossing outside a crosswalk", "outside"),
        ("In the road or on the shoulder", "road"),
    )
    where = [
        f"- **{label}:** {_pc(p.share('place', key, 'walking'))} of pedestrians"
        + (
            f", and {_pc(p.share('place', key, 'walking', True))} of those killed or seriously hurt."
            if enough["walking"]
            else "."
        )
        for label, key in spots
    ]
    return [*head, *table, "", rf"\* Of people hurt or killed in crashes with one driver. {POLICE_CREDIT}", "",
            "**Where pedestrians were**", "", *where, "", *_not_crossing(p), *_look(p),
            '<a id="when"></a>', "", "**When**", "", *_months(p), *_dark_months(p),
            "<!-- chart: months -->", "",
            f"Police-recorded people hurt or killed in crashes with motor vehicles, by month, {SPAN}. {POLICE_CREDIT}",
            "",
        *_hours(p),
            ""]  # fmt: skip


def _limits(p: Police) -> list[str]:
    return [
        "- **Visits, not people.** Hospital figures count visits, so a transfer can count twice.",
        "- **Pedestrians in hospital records** include people on scooters, skateboards and "
        "wheelchairs. Statewide, about a third of the records for pedestrians hit in traffic don’t say "
        "whether the crash was on a road.",
        "- **Hospital and police figures can’t be set against each other person by person.** Only "
        "matching the two sets of records could show who is missing from each.",
        "- **Police figures** leave out crashes with only property damage. They depend on what "
        "officers were told and wrote down.",
    ]


def _sources() -> list[str]:
    return [
        "## Sources",
        "",
        "- **Hospital:** California Department of Public Health, [EpiCenter – California Injury Data "
        f"Online]({epicenter.URL}): unintentional, non-fatal injuries, emergency department visits plus "
        "admissions. Unless noted, they cover county residents wherever they were hurt.",
        "- **Police:** [California Crash Reporting System](https://data.ca.gov/dataset/ccrs), "
        "California Highway Patrol: pedestrians and cyclists hurt or killed, by where the crash "
        "happened. Except where a figure says “no motor vehicle”, only crashes with a motor vehicle "
        "count.",
        "- **Residents:** U.S. Census Bureau, Population Estimates Program, "
        "by age, by race and ethnicity, and by city.",
        "",
        f"**{SHARING}**",
        "",
    ]


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description="One county's walking and biking injuries.")
    parser.add_argument("--county", required=True, choices=population.NAMES, metavar="COUNTY")
    for name in ("tables", "walking", "police", "residents", "race", "cities", "out"):
        parser.add_argument(f"--{name}", type=Path, required=True)
    parser.add_argument("--pdf", action="store_true", help="also print a PDF (needs Chrome)")
    a = parser.parse_args(argv)
    text, drawn = markdown(
        Sources(a.county, a.tables, a.walking, a.police, a.residents, a.race, a.cities)
    )
    a.out.mkdir(parents=True, exist_ok=True)
    stem = "hospital_profile_" + a.county.lower().replace(" ", "_")
    (a.out / f"{stem}.md").write_text(text)
    print(f"wrote {a.out / f'{stem}.md'}")
    if a.pdf:
        print(f"wrote {pdf.write(stem, text, drawn, a.out, PRINT_CREDIT)}")


if __name__ == "__main__":
    main()
