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
from bike_safety_ca.hospital import charts, epicenter, pdf, police, population, profile, rates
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
FHWA = "https://highways.dot.gov/safety/proven-safety-countermeasures/"
NHTSA = "https://www.nhtsa.gov/book/countermeasures-that-work/bicycle-safety/countermeasures/"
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


def _compared(race: pd.DataFrame) -> list[str]:
    """How the groups' rates compare with White residents', where the ranges do not meet."""
    if "White" not in race.index:
        return []
    base = race.loc["White"]
    return [
        f"{name} residents are treated at about {row.rate / base.rate:.1f} times the rate of"
        " White residents."
        for name, row in race.drop(index="White").iterrows()
        if row.low > base.high
    ]


def advice(p: Police, ages: pd.DataFrame, stays: dict[str, Range], race: pd.DataFrame) -> list[str]:
    """What cities could do: each only where the county's figures bear it out."""
    said = []
    bad = {w: p.n("all", "all", w, bad=True) for w in WHO.values()}
    dark, seen = p.share("light", "dark", "walking", bad=True), p.share("light", "dark", "walking")
    if bad["walking"] >= BEARS and dark > seen and dark >= 0.4:
        straight = p.share("moving", "straight", "walking", bad=True)
        said.append(
            "**Light the crosswalks, and slow drivers on the busiest streets.** "
            f"{_pc(dark)} of pedestrians killed or seriously hurt were hit in the dark"
            + (
                f". In crashes with one driver, {_pc(straight)} of them were hit by a driver going straight"
                if straight >= 0.5 and p.whole("moving", "walking", bad=True) >= BEARS
                else ""
            )
            + ". Look at lighting, crossing islands and speed on wide streets. The Federal Highway "
            f"Administration (FHWA) credits lighting with [up to 42%]({FHWA}lighting) fewer "
            "nighttime pedestrian injury crashes at intersections, and crossing islands with "
            f"[56%]({FHWA}medians-and-pedestrian-refuge-islands-urban-and-suburban-areas) fewer "
            "pedestrian crashes."
        )
    turning = p.share("moving", "left", "walking") + p.share("moving", "right", "walking")
    right = p.share("moving", "right", "biking")
    if turning >= 0.25 and p.whole("moving", "walking") >= BEARS:
        said.append(
            "**Look at giving people crossing a head start, and at slowing turning drivers.** "
            f"In crashes with one driver, {_pc(turning)} of pedestrians were hit by a driver turning left or "
            "right. FHWA credits a "
            f"head start at signals with [13%]({FHWA}leading-pedestrian-interval) fewer pedestrian "
            "crashes at intersections."
            + (
                f" In the same kind of crash, {_pc(right)} of cyclists were hit by a driver turning right, so check how bike "
                "lanes meet right-turn lanes."
                if right >= 0.2 and p.whole("moving", "biking") >= BEARS
                else ""
            )
        )
    if _teens_highest(ages):
        said.append(
            "**Make the routes students ride to school safer, and teach riding skills too.** "
            "Cyclists aged 10 to 19 have the highest injury rates. See “Teen cyclists” below."
        )
    if stays["alone"].low > stays["traffic"].high:
        said.append(
            "**Find out why cyclists fall.** More cyclists were admitted to hospital after crashes "
            f"with no motor vehicle ({stays['alone'].text()} over three years) than after crashes "
            f"with one ({stays['traffic'].text()}). Cities could ask riders to report where they "
            "fell, and compare that with their lists of pavement repairs."
        )
    old = ["45-64", "65+"]
    kinds = ("traffic", "alone")
    low = sum(ages.loc[old, f"{k}_stay_low"].sum() for k in kinds)
    young = sum(ages.drop(index=old)[f"{k}_stay_high"].sum() for k in kinds)
    if low > young:
        known = p.n("age", "45+", "biking", bad=True) + p.n("age", "under 45", "biking", bad=True)
        share = p.n("age", "45+", "biking", bad=True) / known if known else 0
        said.append(
            "**Include older adults in cycling safety work.** More than half of the cyclists "
            "admitted to hospital were 45 or older"
            + (
                f", and so were {_pc(share)} of those police recorded as killed or seriously hurt"
                if known >= BEARS
                else ""
            )
            + ". School programs don’t reach them."
        )
    if _compared(race):
        higher = [
            str(n)
            for n, r in race.iterrows()
            if n != "White" and r.low > race.low["White"] and r.low > race.high["White"]
        ]
        said.append(
            "**Check that improvements reach the people hurt most.** "
            f"{_and(higher)} residents are treated for pedestrian injuries at higher rates than "
            "White residents. See “Pedestrian injuries by race and ethnicity” below."
        )
    return [f"- {line}" for line in said]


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
        "**It can go alongside safer streets, but not replace them.** The evidence that education "
        "alone prevents injuries is weak. Street changes have better evidence.",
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
            f"{_pc(adults['school'] / adults['all'])}."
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
        "- A [review of 25 studies](https://injuryprevention.bmj.com/content/20/3/191.full) found that "
        "bike skills training can improve knowledge but had no clear effect on injuries. The federal "
        "highway safety agency (NHTSA) gives it [2 stars out of 5](https://www.nhtsa.gov/node/134731).",
        "- Safe Routes to School programs, which often include street changes, get "
        f"[3 stars]({NHTSA}other-strategies-behavior-change/safe-routes-school). Most of that "
        "evidence is about walking.",
        "",
        "**What to look at**",
        "",
    ]
    hit = {
        c: (p.n("city_teens", c, "biking"), p.n("city", c, "biking"))
        for c in set(_in(p.table, measure="city").group) - {police.OUTSIDE} - p.short
    }
    named = sorted(c for c, (n, _) in hit.items() if n >= 20)
    where = _and([f"{hit[c][0]} of the {hit[c][1]} hit in {c}" for c in named]) if named else ""
    out += [
        "- **Start with streets near schools** where teens are being hit."
        + (f" In {SPAN}, cyclists aged 10 to 17 were {where}, in police reports." if named else ""),
        "- **Teach on bikes, during school.** Practice braking, turning, scanning and riding past "
        "driveways. A free class at school can reach students a paid one does not.",
        "- **Include helmet fitting.** Education programs do raise helmet use, and helmets prevent "
        "head injuries.",
        "- **Measure it.** Count student riders and injuries before and after, because the evidence "
        "is thin.",
        "",
    ]
    return out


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
    p, ages, race = Police(source.police, county), by_age(source), by_race(source)
    counts = treated(source.walking, county)
    recent = counts[counts.year.between(*YEARS)]
    columns = {"ped": ("ped", True), "traffic": ("bike", True), "alone": ("bike", False)}

    def held(where: str, scale: float = 1 / 3, **more: Any) -> dict[str, Range]:
        return {
            k: _sum(_in(recent, where=where, who=who, traffic=t, **more), scale)
            for k, (who, t) in columns.items()
        }

    home, there, stay = held("home"), held("there"), held("home", outcome="hosp")
    stays = held("home", 1, outcome="hosp")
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
    todo = advice(p, ages, stays, race)
    out = [
        f"# {TITLE}: {place}, {SPAN}",
        "",
        "<!-- lead -->",
        "",
        f"From {YEARS[0]} to {YEARS[1]}, police recorded {_people(killed['walking'], 'pedestrian')} and "
        f"{_people(killed['biking'], 'cyclist')} killed in crashes with motor vehicles in {place}. In a "
        f"typical year, hospitals treat {_about(home['ped'])} pedestrians and {_about(home['traffic'])} "
        "cyclists who live in the county and were hit in traffic. They treat "
        f"{_about(home['alone'])} more cyclists hurt with no motor "
        "vehicle involved.",
        "",
        "Walking and biking are shown side by side and never added together. Police and hospital "
        "figures are different counts, and people killed are counted separately.",
        "",
    ]
    if todo:
        out += [
            "## What cities could do",
            "",
            "These are things to look at, from the countywide figures below. They do not say what any "
            "one street needs.",
            "",
            *todo,
            "",
        ]
    row = lambda name, cells: f"| {name} | " + " | ".join(cells) + " |"  # noqa: E731
    keys = list(columns)
    out += [
        "## How many people are hurt",
        "",
        f"Yearly averages for {SPAN}, except people killed, who are all three years together. The other "
        "rows leave out people who died.",
        "",
        "| | Pedestrians hit in traffic | Cyclists hit in traffic | Cyclists, no motor vehicle |",
        "|---|---:|---:|---:|",
        row("Killed, 3 years (police)", [f"{killed['walking']:,}", f"{killed['biking']:,}", f"{int(_recent(p, 'no_vehicle_year', 'biking').killed.sum()):,}"]),
        row("Treated, residents", [home[k].text() for k in keys]),
        row("Treated in the county", [there[k].text() for k in keys]),
        row("Admitted, residents", [stay[k].text() for k in keys]),
        row("Hurt (police)", [f"{injured['ped']:,.0f}", f"{injured['traffic']:,.0f}", f"{p.hurt('no_vehicle_year', 'biking'):,.0f}"]),
        row("Seriously hurt (police)", [f"{serious['walking'] / 3:,.0f}", f"{serious['biking'] / 3:,.0f}", f"{_recent(p, 'no_vehicle_year', 'biking').serious.sum() / 3:,.0f}"]),
        "",
        "*Treated and admitted are hospital figures: treated is emergency department visits plus admissions. "
        f"Residents live in the county, wherever they were treated.* {CREDIT} {POLICE_CREDIT}",
        "",
        "<!-- chart: who_yearly -->",
        "",
        "People hit in traffic each year, not counting people killed. Hospital: county residents "
        "treated. Police: people hurt in the county. Bands: a 95% interval for chance. "
        f"{CREDIT} {POLICE_CREDIT}",
        "",
        "The two lists are not the same people. Police record minor injuries that never reach a "
        "hospital, and hospitals treat people police never recorded. Hospital figures go by where "
        "patients live or were treated, and police figures by where the crash happened. Hospitals also "
        f"file {_about(other)} pedestrian cases a year under “Pedestrian, Other”, which includes "
        "driveway and parking-lot crashes. They aren’t in this table.",
        "",
        "## Where police recorded crashes",
        "",
        f"People hurt or killed in crashes with motor vehicles, {SPAN} added together, by the city "
        "where the crash happened.",
        "",
        *_city_table(p),
        "",
        *(
            ["* Some police reports appear to be missing for these years, so the real numbers are "
             "probably higher.".replace("* ", r"\* ", 1), ""]
            if p.short
            else []
        ),
        "Cities are in alphabetical order. This table doesn’t rank safety: bigger cities have more "
        f"people walking and biking, and police departments differ in what they record. {POLICE_CREDIT}",
        "",
    ]  # fmt: skip
    free, bad_free = (p.share("freeway", "yes", "walking", b) for b in (False, True))
    if bad_free > free and p.n("freeway", "yes", "walking", bad=True) >= 10:
        out += [
            f"{_pc(free)} of pedestrians were hit on a freeway, but {_pc(bad_free)} of those killed or "
            "seriously hurt were. That is a different problem from city streets.",
            "",
        ]
    out += [
        "## Who is hurt",
        "",
        f"Hospital-treated injuries per 100,000 county residents a year, {RATE_SPAN}.",
        "",
        "| Age | Pedestrians, all causes | Cyclists hit in traffic | Cyclists, no motor vehicle |",
        "|---|---:|---:|---:|",
        *(
            row(
                str(age).replace("-", "–"),
                [Range(r[f"{k}_low"], r[f"{k}_high"]).text() for k in ("ped", "traffic", "alone")],
            )
            for age, r in ages.iterrows()
        ),
        "",
        "*A range means the state hides a count under 11 to protect patients’ privacy. “All causes” "
        f"includes “Pedestrian, Other”.* {CREDIT}",
        "",
    ]
    if _teens_highest(ages):
        out += [
            "- **Cyclists aged 10 to 19 have the highest rates**, with or without a vehicle involved."
        ]
    rest = ages.drop(index="0-9")
    if ages.ped_high["0-9"] < rest.ped_low.min():
        out += ["- **Pedestrian rates are lowest for children under 10.**"]
    spread = {
        k: rest[f"{k}_high"].max() / rest[f"{k}_low"].min() for k in ("ped", "traffic", "alone")
    }
    if spread["ped"] < 2 and min(spread["traffic"], spread["alone"]) > 2:
        out += ["- **From age 10 up, pedestrian rates vary less by age than cyclists’ do.**"]
    out += ["", *_race(race), *_teens(p, ages, home)]
    out += ["## When", "", *_months(p), "<!-- chart: months -->", "",
            f"Police-recorded people hurt or killed in crashes with motor vehicles, by month, {SPAN}. {POLICE_CREDIT}",
            "",
            f"The busiest three hours for pedestrians were {_busy(p, 'walking')}. For cyclists they were {_busy(p, 'biking')}.",
            "", *_how(p)]  # fmt: skip
    alone = [
        "## Cycling injuries with no motor vehicle",
        "",
        f"Hospitals treated {_about(home['alone'])} county cyclists a year for falls and other crashes "
        f"with no motor vehicle, {SPAN}, and admitted {_about(stay['alone'])} of them a year. Police "
        f"recorded {p.hurt('no_vehicle_year', 'biking'):.0f} a year.",
        "",
        "The hospital data doesn’t say where these happened or why. Reports of potholes, rail tracks "
        f"and poor pavement could show whether street repairs would help. {CREDIT} {POLICE_CREDIT}",
        "",
    ]
    out += alone
    limits = bike.pop("Limits")
    first = next(iter(bike))
    bike[first] = bike[first].replace(
        "\n\n", f"\n\nThe sections from here to “Limits” are about bicycle injuries only, {RATE_SPAN} "
        "except the trends.\n\n", 1
    )  # fmt: skip
    appendix = {k: bike.pop(k) for k in [*bike] if k.startswith("Appendix")}

    out += [*bike.values()]
    out += [limits.rstrip(), *_limits(p), "", *_sources(), "<!-- appendix -->", ""]
    out += [part.replace(links.MADE_WITH, "").rstrip() + "\n" for part in appendix.values()]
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
        "### Pedestrian injuries by race and ethnicity",
        "",
        *([" ".join(_compared(race)), ""] if _compared(race) else []),
        "| Group | Share of county residents | Hospital-treated pedestrian injuries per 100,000 a year "
        "| 95% range |",
        "|---|---:|---:|---:|",
        *(
            f"| {name} | {_pc(r.share)} | {r.rate:.0f} | {r.low:.0f} to {r.high:.0f} |"
            for name, r in race.sort_values("rate", ascending=False).iterrows()
        ),
        "",
        f"The range allows for chance. These cover all causes, {RATE_SPAN}, for groups with enough cases "
        "and no hidden counts. The data can’t say why the rates differ. Latino includes any race, and "
        "the other groups are people who are not Latino. Hospitals record race and ethnicity "
        "themselves, so the groups may not match the Census exactly. We don’t have the same figures "
        f"for cyclists. {CREDIT}",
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


def _how(p: Police) -> list[str]:
    who = ("walking", "biking")
    head = [
        "## How crashes with drivers happen",
        "",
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
    return [*head, *table, "", rf"\* Of crashes with one driver. {POLICE_CREDIT}", "",
            "**Where pedestrians were**", "", *where, ""]  # fmt: skip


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
        "by age and by race and ethnicity.",
        "",
        f"**{SHARING}**",
        "",
    ]


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description="One county's walking and biking injuries.")
    parser.add_argument("--county", required=True, choices=population.NAMES, metavar="COUNTY")
    for name in ("tables", "walking", "police", "residents", "race", "out"):
        parser.add_argument(f"--{name}", type=Path, required=True)
    parser.add_argument("--pdf", action="store_true", help="also print a PDF (needs Chrome)")
    a = parser.parse_args(argv)
    text, drawn = markdown(Sources(a.county, a.tables, a.walking, a.police, a.residents, a.race))
    a.out.mkdir(parents=True, exist_ok=True)
    stem = "hospital_profile_" + a.county.lower().replace(" ", "_")
    (a.out / f"{stem}.md").write_text(text)
    print(f"wrote {a.out / f'{stem}.md'}")
    if a.pdf:
        print(f"wrote {pdf.write(stem, text, drawn, a.out, PRINT_CREDIT)}")


if __name__ == "__main__":
    main()
