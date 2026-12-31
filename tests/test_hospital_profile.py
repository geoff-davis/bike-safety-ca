"""The statewide profile, on a made-up state of two counties and made-up counts."""

from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path

import pandas as pd
import pytest

from bike_safety_ca.hospital import epicenter, pdf, population, profile, tables

GROUPS = ["<1", "1-4", "5-9", "10-14", "15-19", "20-24", "25-44", "45-64", "65-84", "85+"]
MVT, OTHER = epicenter.BIKE
# cause, mechanism, e-bike
CAUSES = [
    ("Pedal cyclist injured in collision with car, pick-up truck or van in traffic accident", MVT),
    ("Pedal cyclist (driver) injured in noncollision transport accident", OTHER),
    ("Electric (assisted) bicycle driver injured in noncollision transport accident", OTHER),
    ("Electric (assisted) bicycle driver injured in collision with car in traffic accident", MVT),
]
STATE = epicenter.STATEWIDE_YEARS


def _save(folder: Path, name: str, rows: list[dict]) -> None:
    """A statewide table and its manifest entry, as the downloader writes them."""
    folder.mkdir(parents=True, exist_ok=True)
    text = pd.DataFrame(rows).to_csv(index=False)
    (folder / f"{name}.csv").write_text(text)
    ages = tables._ages()[f"{name}.csv"]
    first, last = epicenter.YEARS if "_trend_" in name else STATE
    summary = f"Counts from {first} to {last} for residents aged {ages[0]} to {ages[1]} "
    if name.startswith("hosp"):
        summary += "(comprehensive case definition) "
    filters = ["Injury Intent: Unintentional", "Injury Mechanism: " + ", ".join(epicenter.BIKE)]
    record = folder / tables.MANIFEST
    manifest = json.loads(record.read_text()) if record.exists() else {"files": {}}
    manifest["files"][f"{name}.csv"] = {
        "site_filter_text": summary + "filtered by:\n" + "\n".join(filters),
        "sha256": hashlib.sha256(text.encode()).hexdigest(),
    }
    record.write_text(json.dumps(manifest))


def _tables(folder: Path) -> None:
    age, sex, mech, cause = "Age, Summary Groups", "Sex", "Injury Mechanism", profile.CAUSE
    # Unique visits: under-1s hidden; one ED visit of unknown sex group.
    for outcome, men, women in (("ed", 48, 16), ("hosp", 12, 12)):
        rows = [
            {age: g, sex: s, "Count": None if g == "<1" and outcome == "ed" else count}
            for g in GROUPS
            for s, count in (("Male", men), ("Female", women))
        ]
        if outcome == "ed":
            rows.append({age: "25-44", sex: "Other/Unknown", "Count": 15})
        _save(folder, f"{outcome}_state_total_age_sex", rows)
        # The same visits by age alone: men, women and the one of unknown sex.
        total = [
            {
                age: g,
                "Count": None
                if g == "<1" and outcome == "ed"
                else men + women + (15 if (g, outcome) == ("25-44", "ed") else 0),
            }
            for g in GROUPS
        ]
        _save(folder, f"{outcome}_state_total_age_groups", total)
    # Mechanism by age and sex.  Female ages 10-14: motor-vehicle cells hidden in both
    # tables; female ages 15-19: hidden in the ED table only.
    counts = {"ed": {MVT: 30, OTHER: 70}, "hosp": {MVT: 20, OTHER: 30}}
    female_counts = {"ed": {MVT: 30, OTHER: 50}, "hosp": {MVT: 20, OTHER: 20}}
    for outcome in ("ed", "hosp"):
        rows = []
        for g in GROUPS:
            for s in ("Male", "Female"):
                for m in (MVT, OTHER):
                    count: int | None = (female_counts if s == "Female" else counts)[outcome][m]
                    if (
                        s == "Female"
                        and m == MVT
                        and (g == "10-14" or (g, outcome) == ("15-19", "ed"))
                    ):
                        count = None
                    rows.append({mech: m, age: g, sex: s, "Count": count})
        _save(folder, f"{outcome}_state_bike_mech_age_sex", rows)
    # Cause and mechanism: the same in every age group and for each sex.
    per = {"ed": (40, 60, 20, 20), "hosp": (20, 20, 20, 20)}
    for outcome, values in per.items():
        for by, labels in ((age, GROUPS), (sex, ["Male", "Female"])):
            rows = [
                {cause: c, mech: m, by: label, "Count": n}
                for label in labels
                for (c, m), n in zip(CAUSES, values, strict=True)
            ]
            suffix = "age" if by == age else "sex"
            _save(folder, f"{outcome}_state_bike_cause_mech_{suffix}", rows)
    # Trends: 30 in every age group and year, but under-1s hidden in 2016's ED table;
    # causes as above in every year.
    years = range(epicenter.YEARS[0], epicenter.YEARS[1] + 1)
    for outcome, values in per.items():
        rows = [
            {"Year": y, age: g, "Count": None if (y, g, outcome) == (2016, "<1", "ed") else 30}
            for y in years
            for g in GROUPS
        ]
        _save(folder, f"{outcome}_state_trend_total_year_age", rows)
        rows = [
            {cause: c, mech: m, "Year": y, "Count": n}
            for y in years
            for (c, m), n in zip(CAUSES, values, strict=True)
        ]
        _save(folder, f"{outcome}_state_trend_bike_cause_mech_year", rows)


def _residents(folder: Path, monkeypatch) -> None:
    """Two counties, each with 600 men and 400 women in every Census age column, every year."""
    monkeypatch.setattr(population, "COUNTIES", 2)
    monkeypatch.setattr(population, "CODES", (1, 3))
    monkeypatch.setattr(population, "NAMES", ("Alder", "Birch"))
    monkeypatch.setattr(population, "SOURCES", [("pep.csv", "", 2016, 2, 2024)])
    columns = [c.removesuffix("_TOT") for cols in population.AGE_GROUPS.values() for c in cols]
    rows = []
    for code, name in ((1, "Alder"), (3, "Birch")):
        for year in range(2, 11):
            row = {"COUNTY": code, "CTYNAME": f"{name} County", "YEAR": year}
            row |= {"POPESTIMATE": 1000 * len(columns), "POPEST_MALE": 600 * len(columns)}
            row |= {"POPEST_FEM": 400 * len(columns)}
            for c in columns:
                row |= {f"{c}_TOT": 1000, f"{c}_MALE": 600, f"{c}_FEM": 400}
            rows.append(row)
    folder.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(rows).to_csv(folder / "pep.csv", index=False)


@pytest.fixture
def as_given(monkeypatch):
    """The older made-up tables do not add up to each other, so there is nothing to check."""
    monkeypatch.setattr(profile, "leaks", lambda folder, sexes=True: {})


def test_residents_by_sex_add_up(tmp_path, monkeypatch):
    _residents(tmp_path, monkeypatch)
    by_sex = population.residents(tmp_path, by_sex=True)
    assert set(by_sex.sex) == {"Male", "Female"}
    one = by_sex[(by_sex.year == 2023) & (by_sex.age_group == "10-14")]
    assert one.groupby("sex").residents.sum().to_dict() == {"Female": 800, "Male": 1200}


@pytest.mark.usefixtures("as_given")
def test_the_profile_figures_match_ones_worked_out_by_hand(tmp_path, monkeypatch):
    _tables(tmp_path / "state")
    _residents(tmp_path / "pep", monkeypatch)
    text, drawn = profile.markdown(tmp_path / "state", tmp_path / "pep")
    assert "EpiCenter@cdph.ca.gov" in text
    # Each panel is named by its title, not by where it sits, which a phone changes (#312).
    assert "Left:" not in text and "Right:" not in text
    assert "Unintentional bicycle injuries only. Injuries treated per 100,000 a year:" in text
    assert "in admission counts once, as an admission). Share admitted: the share" in text
    assert "E-bike share of injuries treated: of all bicycle injuries treated" in text
    assert set(drawn) == {
        "totals",
        "sexes",
        "vehicle",
        "ebike",
        "admitted",
        "trend_rates",
        "trend_vehicle",
    }
    assert all(
        svg.startswith("<svg") and f"<!-- chart: {n} -->" in text for n, svg in drawn.items()
    )
    # All riders, ages 10-14 over 2023-2024: 2 x 2,000 residents.  64 ED visits and 24
    # admissions: 1,600, 600 and 2,200 per 100,000; 24 of 88 admitted.
    assert "| 10–14 | 1,600.0 | 600.0 | 2,200.0 | 27% |" in text
    # Under-fives join a hidden "<1" ED cell to a published "1-4" one: a range.  ED 65
    # to 74, admissions 48; admitted 48 / (48 + 74) to 48 / (48 + 65).
    assert "| 0–4 | 1,625.0 to 1,850.0 | 1,200.0 | 2,825.0 to 3,050.0 | 39 to 43% |" in text
    # Why there are ranges is said once, before the first of them.
    assert text.count(profile.RANGES) == 1 and text.index(profile.RANGES) < text.index("0–4")
    # By sex, ages 10-14: women 28 of 2 x 800 (12 of 28 admitted), men 60 of 2 x 1,200
    # (12 of 60).  Under-fives: women 41 to 50, men 73 to 82, 24 admissions each.
    assert "| 10–14 | 1,750.0 | 2,500.0 | 43% | 20% |" in text
    assert "| 0–4 | 2,562.5 to 3,125.0 | 3,041.6 to 3,416.7 | 48 to 59% | 29 to 33% |" in text
    assert "left out: 15 emergency department visits and 0 admissions" in text
    # Motor vehicle by age, both sexes.  Ages 10-14: men 50, women two hidden cells (2
    # to 20), against 170 others.  Ages 15-19: women one hidden beside a published 20.
    assert "| 10–14 | 23 to 30% |" in text
    assert "| 15–19 | 29 to 32% |" in text
    # E-bikes: 80 of 220 treated; motor vehicle in 40 of 80, against 60 of 140.
    assert "| 10–14 | 36% | 50% | 43% |" in text
    assert "| Female | 36% | 50% | 43% |" in text and "| Male | 36% | 50% | 43% |" in text
    # Admitted, all ages: e-bikes 200 of 400 either way; others 200 of 600 and 200 of 800.
    assert "| Electric bicycle | 50% | 50% |" in text
    assert "| Other bicycle | 33% | 25% |" in text
    # Within each age, e-bikes 40 of 80 admitted, others 40 of 140: 40 / (80 x 2/7) = 1.75.
    assert profile.admission_ratio(tmp_path / "state") == (1.75, 1.75)
    assert "**E-bike injuries were admitted more often: about 1.8 times as often**" in text
    # Key points.  Men 553 to 562 treated over 600 a Census column, women 265 to 274 over
    # 400: 1.35 to 1.41, rounded outwards.  E-bikes, 80 in each of the ten EpiCenter age
    # groups: two of them in each of 10-19 and 25-64, so 2/10 each.
    assert "**Males were treated at 1.3 to 1.5 times the rate of females**" in text
    assert (
        "**By count, ages 10–19 and 25–64 cannot be told apart:** ages 25–64 had 20% of all "
        "e-bike injuries treated and ages 10–19 20%."
    ) in text
    assert "Caveat: an admitted patient's record is fuller" in text
    # Trends, under 15: four groups of 30 over 3 columns x 1,000 x 2 counties a year;
    # in 2016 one ED cell is hidden, so 91 to 100.
    assert "| 2016 | 1,516.6 to 1,666.7 |" in text and "| 2024 | 2,000.0 |" in text
    # Motor vehicle in (40 + 20) + (20 + 20) of 220; e-bikes 80 of 220, from 2023 only.
    assert "| 2016 | 45% | — |" in text and "| 2024 | 45% | 36% |" in text
    # Trend key points.  Under 15: ED 91 to 100 in 2016, 120 in 2024: +20 to +32%.  Every
    # group grows alike from 2022, so the first two in order; e-bikes 80 a year, others 140.
    assert (
        "**Over 2016–2024, emergency visits grew most for ages under 15:** 1,516 to 1,667 "
        "in 2016, 2,000 in 2024 (+20 to +32%)"
    ) in text
    # Flat from 2022 in every group: no growth is claimed.
    assert "the highest changes in emergency visits were for ages under 15 and 15–24:**" in text
    assert "**E-bike injuries treated, 2023 to 2024: +0%. Other bicycles: +0%.**" in text
    assert "E-bikes: 80 in 2023, 80 in 2024." in text


def test_the_chance_intervals_match_standard_ones():
    from statsmodels.stats.proportion import proportion_confint

    part = pd.Series({"low": 40, "high": 40, "hidden": 0, "cells": 1})
    rest = pd.Series({"low": 60, "high": 60, "hidden": 0, "cells": 1})
    figure = profile.share_of(part, rest)
    wilson = proportion_confint(40, 100, method="wilson")
    assert figure["ci_low"] == pytest.approx(wilson[0]) and figure["ci_high"] == pytest.approx(
        wilson[1]
    )
    # A range: the lower limit at the lowest share (31 of 100), the upper at the highest (40 of 100).
    hidden = pd.Series({"low": 31, "high": 40, "hidden": 1, "cells": 2})
    ranged = profile.share_of(hidden, pd.Series({"low": 60, "high": 60}))
    assert ranged["ci_low"] == pytest.approx(proportion_confint(31, 91, method="wilson")[0])
    assert ranged["ci_high"] == pytest.approx(proportion_confint(40, 100, method="wilson")[1])
    # No cases among 100,000 resident-years: up to 3.69 a year by chance (exact Poisson).
    none = profile.rate_of(pd.Series({"low": 0, "high": 0, "hidden": 0, "cells": 1}), 1e5)
    assert none["ci_low"] == 0 and none["ci_high"] == pytest.approx(3.689, abs=1e-3)


def test_the_profile_needs_its_tables(tmp_path, monkeypatch):
    _tables(tmp_path / "state")
    _residents(tmp_path / "pep", monkeypatch)
    (tmp_path / "state" / "hosp_state_bike_cause_mech_sex.csv").unlink()
    record = tmp_path / "state" / tables.MANIFEST
    manifest = json.loads(record.read_text())
    del manifest["files"]["hosp_state_bike_cause_mech_sex.csv"]
    record.write_text(json.dumps(manifest))
    with pytest.raises(ValueError, match="no manifest entry"):
        profile.markdown(tmp_path / "state", tmp_path / "pep")


@pytest.mark.usefixtures("as_given")
def test_the_profile_leaves_out_trends_not_yet_pulled(tmp_path, monkeypatch):
    _tables(tmp_path / "state")
    _residents(tmp_path / "pep", monkeypatch)
    record = tmp_path / "state" / tables.MANIFEST
    manifest = json.loads(record.read_text())
    del manifest["files"]["ed_state_trend_total_year_age.csv"]
    record.write_text(json.dumps(manifest))
    text, drawn = profile.markdown(tmp_path / "state", tmp_path / "pep")
    assert "## Trends" not in text and "trend_rates" not in drawn and "totals" in drawn


@pytest.mark.usefixtures("as_given")
def test_the_profile_command_writes_its_file(tmp_path, monkeypatch):
    _tables(tmp_path / "state")
    _residents(tmp_path / "pep", monkeypatch)
    common = ["--tables", str(tmp_path / "state"), "--residents", str(tmp_path / "pep")]
    profile.main([*common, "--out", str(tmp_path / "out")])
    assert [p.name for p in (tmp_path / "out").iterdir()] == ["hospital_profile_california.md"]


def test_the_census_download_keeps_only_a_county_table(tmp_path):
    good, bad = tmp_path / "good.csv", tmp_path / "bad.csv"
    good.write_text("SUMLEV,STATE,COUNTY,STNAME,CTYNAME,YEAR,POPESTIMATE\n")
    bad.write_text("<html>not found</html>\n")
    assert population._holds_county_table(good) and not population._holds_county_table(bad)


def test_a_change_is_signed_and_rounded_outwards():
    def figure(low, high):
        return pd.Series({"low": low, "high": high})

    assert profile._change(figure(100, 100), figure(90, 90)) == "-10%"
    assert profile._change(figure(91, 100), figure(120, 120)) == "+20 to +32%"
    assert profile._change(figure(0, 5), figure(10, 10)) == "from none"
    # Exactly 100 points wide, both ways: too wide, whatever the float noise.
    assert profile._change(figure(18, 18), figure(14, 32)) == "-23 to +78%"
    assert profile._too_wide(figure(18, 18), figure(14, 32))
    assert not profile._too_wide(figure(18, 18), figure(14, 31))
    assert not profile._too_wide(figure(18, 18), figure(18, 40))  # none allows a fall


def _trend(**groups):
    """ED and admission rates per group: (2016, 2022, 2024) figures, each a number or a
    (low, high) range."""
    years = (2016, 2022, 2023, 2024)

    def frame(values):
        a, b, c = values
        rows = dict(zip(years, (a, b, b, c), strict=True))
        ends = {y: v if isinstance(v, tuple) else (v, v) for y, v in rows.items()}
        return pd.DataFrame(
            {y: {"low": lo, "high": hi, "suppressed": False} for y, (lo, hi) in ends.items()}
        ).T.infer_objects()

    frames = {g: frame(v) for g, v in groups.items()}
    share = pd.DataFrame({y: {"low": 0.3, "high": 0.3} for y in years}).T
    counts = pd.DataFrame({y: {"low": 10.0, "high": 10.0} for y in (2023, 2024)}).T
    return profile.trend_points(
        {"ed": frames, "hosp": frames}, share, {True: counts, False: counts}
    )["trend_rates"]


@pytest.fixture
def trend_years(monkeypatch):
    monkeypatch.setattr(profile, "TREND_YEARS", (2016, 2024))


def test_trend_leads_claim_growth_only_where_rates_clearly_rose(trend_years):
    rising = _trend(A=(100, 100, 150), B=(100, 100, 120))
    assert "grew most for ages a:**" in rising[0]
    assert "grew most for ages a and b:**" in rising[1]
    falling = _trend(A=(100, 95, 90), B=(100, 95, 80))
    assert "fell in every age group, least for ages a:**" in falling[0]
    assert "highest changes in emergency visits were for ages a and b:**" in falling[1]
    assert "grew" not in "".join(falling)
    # One rising, one falling: the first lead may say so, the pair may not.
    mixed = _trend(A=(100, 100, 130), B=(100, 100, 90))
    assert "grew most for ages a:**" in mixed[0]
    assert "highest changes in emergency visits were for ages a and b:**" in mixed[1]
    flat = _trend(A=(100, 100, 100), B=(100, 100, 90))
    assert "the highest change in emergency visits was for ages a:**" in flat[0]
    assert "grew" not in flat[0]
    # A ranged figure with the highest middle (1.20) but no clear direction, beside a group
    # that clearly grew: the lead says nothing of every group.
    ranged = _trend(A=(100, 100, (90, 150)), B=(100, 100, 110))
    assert "the highest change in emergency visits was for ages a:**" in ranged[0]
    assert "no age group" not in ranged[0] and "grew" not in ranged[0]


def _for_county(folder: Path, county: str) -> None:
    """Make the saved tables one county's, as ``epicenter --profile`` saves them."""
    record = folder / tables.MANIFEST
    manifest = json.loads(record.read_text())
    for entry in manifest["files"].values():
        head, rest = entry["site_filter_text"].split("filtered by:\n", 1)
        entry["site_filter_text"] = f"{head}filtered by:\nCounty of Residence: {county}\n{rest}"
    record.write_text(json.dumps(manifest))


@pytest.mark.usefixtures("as_given")
def test_a_county_profile_counts_only_that_countys_residents(tmp_path, monkeypatch):
    # The same counts over half the residents (one county of two alike) double each rate.
    _tables(tmp_path / "state")
    _tables(tmp_path / "alder")
    _for_county(tmp_path / "alder", "Alder")
    _residents(tmp_path / "pep", monkeypatch)
    state = profile.rates_by_age(tmp_path / "state", tmp_path / "pep")
    county = profile.rates_by_age(tmp_path / "alder", tmp_path / "pep", "Alder")
    rate = next(c for c in state.columns if pd.api.types.is_float_dtype(state[c]))
    assert state[rate].notna().any()
    assert (county[rate] / state[rate]).dropna().round(9).eq(2).all()
    common = ["--tables", str(tmp_path / "alder"), "--residents", str(tmp_path / "pep")]
    profile.main([*common, "--county", "Alder", "--out", str(tmp_path / "out")])
    text = (tmp_path / "out" / "hospital_profile_alder.md").read_text()
    assert "hospital: Alder County, " in text and "residents of Alder County" in text


@pytest.mark.parametrize(
    ("pulled_for", "asked_for"), [(None, "Alder"), ("Birch", "Alder"), ("Alder", None)]
)
def test_a_profile_refuses_tables_pulled_for_another_place(
    tmp_path, monkeypatch, pulled_for, asked_for
):
    # Statewide counts over one county's residents, or the reverse, would be wrong rates.
    _tables(tmp_path / "tables")
    if pulled_for:
        _for_county(tmp_path / "tables", pulled_for)
    _residents(tmp_path / "pep", monkeypatch)
    with pytest.raises(ValueError, match="is not "):
        profile.markdown(tmp_path / "tables", tmp_path / "pep", asked_for)


@pytest.mark.usefixtures("as_given")
def test_too_many_hidden_counts_leave_out_the_e_bike_admission_comparison(tmp_path, monkeypatch):
    # Ages 85+ with ordinary-bike ED visits hidden (1 to 10 each): their ordinary share
    # admitted can be near 1, so the pairing of hidden-count ends no longer bounds the ratio.
    _tables(tmp_path / "state")
    name = "ed_state_bike_cause_mech_age"
    table = pd.read_csv(tmp_path / "state" / f"{name}.csv")
    ordinary = ~table[profile.CAUSE].str.startswith("Electric")
    table.loc[ordinary & table["Age, Summary Groups"].eq("85+"), "Count"] = None
    _save(tmp_path / "state", name, table.to_dict("records"))
    _residents(tmp_path / "pep", monkeypatch)
    assert profile.admission_ratio(tmp_path / "state") is None
    text, _ = profile.markdown(tmp_path / "state", tmp_path / "pep")
    assert "**Too few e-bike injuries were counted here to tell" in text
    assert "times as often" not in text


@pytest.mark.usefixtures("as_given")
def test_a_county_profile_joins_the_youngest_and_oldest_ages_and_drops_one_chart(
    tmp_path, monkeypatch
):
    _tables(tmp_path / "alder")
    _for_county(tmp_path / "alder", "Alder")
    _residents(tmp_path / "pep", monkeypatch)
    text, drawn = profile.markdown(tmp_path / "alder", tmp_path / "pep", "Alder")
    assert "| 0–9 |" in text and "| 65+ |" in text
    assert not any(f"| {g} |" in text for g in ("0–4", "5–9", "65–84", "85+"))
    assert "admitted" not in drawn and "<!-- chart: admitted -->" not in text
    _tables(tmp_path / "state")
    state_text, state_drawn = profile.markdown(tmp_path / "state", tmp_path / "pep")
    assert "admitted" in state_drawn and "| 85+ |" in state_text  # outside a county, as before
    with profile.joined_ages():
        joined = profile.rates_by_age(tmp_path / "alder", tmp_path / "pep")
    assert list(joined.index[:2]) == ["0–9", "10–14"] and "65+" in joined.index


def test_a_group_is_named_alone_only_when_its_range_clears_the_others():
    def frame(**ranges):
        return pd.DataFrame(ranges, index=["low", "high"]).T

    def text(row):
        return f"{row['low']:g}-{row['high']:g}"

    assert profile._pick(frame(a=(10, 12), b=(5, 9), c=(1, 2)), True, text) == ("a", "10-12")
    assert profile._pick(frame(a=(10, 12), b=(5, 9), c=(1, 2)), False, text) == ("c", "1-2")
    tied = profile._pick(frame(a=(10, 12), b=(4, 30), c=(1, 2)), True, text)
    # Named in the frame's order, each figure with its group: neither is put first (#312).
    assert tied == (
        "a and b (too close to rank)",
        "10-12 at a and 4-30 at b",
    )
    assert profile._names(tied) == ["a", "b"]
    assert profile._pick(frame(a=(1, 9), b=(1, 9), c=(1, 9), d=(1, 9)), True, text) is None
    # C's top (6) is under A's bottom (10): C cannot be highest, though B overlaps both.
    overlapping = profile._pick(frame(a=(10, 12), b=(4, 30), c=(5, 6)), True, text)
    assert overlapping is not None and profile._names(overlapping) == ["a", "b"]
    # Four could be highest though E is clearly lowest: the highest is unknown, not every age.
    leaders = frame(a=(10, 20), b=(11, 19), c=(12, 18), d=(13, 17), e=(1, 2))
    assert profile._pick(leaders, True, text) is None
    assert profile._pick(leaders, False, text) == ("e", "1-2")


def test_groups_too_close_to_tell_apart_show_their_overlap_youngest_first():
    # The youngest ages' hidden counts leave them 0 to 6%; 15-19 is 2%: either could be
    # lowest. Both are named by age, each with its range, none as if it had won (#312).
    share = pd.DataFrame(
        {"0–9": (0.0, 0.06), "10–14": (0.03, 0.03), "15–19": (0.02, 0.02), "65+": (0.22, 0.25)},
        index=["low", "high"],
    ).T
    line = profile._admitted_line(share, "about 9%")
    assert line == (
        "- **The share admitted was lowest at ages 0–9 and 15–19 (too close to "
        "rank) and highest at 65+:** 0 to 6% at 0–9 and 2% at 15–19 against "
        "about 24%."
    )


@pytest.mark.usefixtures("as_given")
def test_each_chart_links_to_its_table_in_the_appendix(tmp_path, monkeypatch):
    _tables(tmp_path / "state")
    _residents(tmp_path / "pep", monkeypatch)
    text, drawn = profile.markdown(tmp_path / "state", tmp_path / "pep")
    page = pdf.page(text, drawn)
    links = re.findall(r'<a href="#([^"]+)">', page)
    ids = re.findall(r'<h3 id="([^"]+)">', page)
    # Every chart's note links its table, and every link lands on a heading in the appendix.
    assert set(links) == set(ids) and len(ids) == len(set(ids))
    assert {"table-totals", "table-sexes", "table-vehicle", "table-ebike", "table-admitted"} <= set(
        ids
    )
    # The appendix heading stays with its table on the printed page.
    kept = r'<div class="keep">(?:(?!</div>).)*<h3 id="table-totals">[^<]*</h3>\s*<table'
    assert re.search(kept, page, re.S)


@pytest.mark.parametrize("flip", [False, True])
def test_one_clear_end_is_named_when_the_other_is_not(flip):
    # Four could be highest, E is clearly lowest; flipped, four could be lowest, E is highest.
    ranges = {"a": (0.10, 0.20), "b": (0.11, 0.19), "c": (0.12, 0.18), "d": (0.13, 0.17)}
    ranges["e"] = (0.01, 0.02)
    if flip:
        ranges = {g: (1 - high, 1 - low) for g, (low, high) in ranges.items()}
    frame = pd.DataFrame(ranges, index=["low", "high"]).T
    admitted = profile._admitted_line(frame, "ALL")
    vehicle = profile._vehicle_line(frame)
    if flip:
        assert admitted.startswith("- **The share admitted was highest at ages e:** about 98%")
        assert admitted.endswith("no age group clearly had the lowest.")
        assert vehicle.startswith("- **A motor vehicle was involved most often at ages e:**")
        assert vehicle.endswith("No age group clearly had one involved least often.")
    else:
        assert admitted.startswith("- **The share admitted was lowest at ages e:** about 2%")
        assert admitted.endswith("no age group clearly had the highest.")
        assert vehicle.startswith("- **A motor vehicle was involved least often at ages e:**")
        assert vehicle.endswith("No age group clearly had one involved most often.")
    # Both ends clear, and neither.
    clear = pd.DataFrame({"x": (0.1, 0.2), "y": (0.5, 0.6)}, index=["low", "high"]).T
    assert "lowest at ages x and highest at y" in profile._admitted_line(clear, "ALL")
    blur = pd.DataFrame(dict.fromkeys("abcde", (0.1, 0.9)), index=["low", "high"]).T
    assert profile._admitted_line(blur, "ALL").startswith("- **No age group clearly had")
    assert profile._vehicle_line(blur).startswith("- **No age group clearly had")


def test_the_opening_points_give_one_figure_for_each_range():
    # The middle of a range, rounded as usual, with "about"; an exact figure stays as it is.
    assert profile._point(120.6, 120.8, places=1) == "about 120.7"
    assert profile._point(0.021, 0.027, 100, unit="%") == "about 2%"
    assert profile._point(0.29, 0.29, 100, unit="%") == "29%"
    assert profile._point(float("nan"), 1.0) == "none"
    row = pd.Series({"low": 10.0, "high": 12.0, "suppressed": True})
    assert profile._rate_point(row) == "about 11 (suppressed)"
    # The tables keep the range.
    assert profile._rate_text(row) == "10.0 to 12.0 (suppressed)"


def test_the_e_bike_admission_point_says_when_it_cannot_tell():
    # A range above 1 or below 1 is a direction; one that holds 1 is said plainly.
    assert profile.admitted_point((1.2, 2.4)).startswith(
        "**E-bike injuries were admitted more often: about 1.2 to 2.4 times as often** as"
    )
    assert "admitted less often: about 0.4 to 0.8 times" in profile.admitted_point((0.4, 0.8))
    unsure = profile.admitted_point((0.1, 6.5))
    assert unsure.startswith("**Too few cases to tell whether e-bike injuries were admitted")
    assert unsure.endswith("riders of the same ages.")
    assert "could be told" not in unsure


def _same_visits(folder: Path, women: int | None, men: int) -> None:
    """Visits at ages 10-14 by sex and by age, that add up; under 11 is hidden."""
    age, true = "Age, Summary Groups", {"Female": women or 6, "Male": men}
    rows = [{age: "10-14", "Sex": s, "Count": n if n > 10 else None} for s, n in true.items()]
    _save(folder, "ed_state_total_age_sex", rows)
    _save(folder, "ed_state_total_age_groups", [{age: "10-14", "Count": sum(true.values())}])


def test_the_split_by_sex_is_checked_against_the_exact_total(tmp_path):
    _same_visits(tmp_path, None, 60)
    assert profile.leaks(tmp_path) == {"ed total_age_sex": 1}
    assert profile.leaks(tmp_path, sexes=False) == {}  # what the report then prints
    _same_visits(tmp_path, 30, 60)
    assert profile.leaks(tmp_path) == {}


@pytest.mark.parametrize("told", [False, True])
def test_a_report_that_would_give_a_count_away_leaves_out_the_split_by_sex(
    tmp_path, monkeypatch, told
):
    _tables(tmp_path / "state")
    _residents(tmp_path / "pep", monkeypatch)
    monkeypatch.setattr(
        profile, "leaks", lambda folder, sexes=True: {"ed x": 1} if told and sexes else {}
    )
    text, drawn = profile.markdown(tmp_path / "state", tmp_path / "pep")
    assert ("sexes" in drawn) != told
    assert ("by age and sex\n" in text) != told and ("table-sexes" in text) != told
    assert ("No figures by age and sex" in text) == told


def test_a_report_that_still_gives_a_count_away_is_not_written(tmp_path, monkeypatch):
    _tables(tmp_path / "state")
    _residents(tmp_path / "pep", monkeypatch)
    monkeypatch.setattr(profile, "leaks", lambda folder, sexes=True: {"ed x": 1})
    with pytest.raises(ValueError, match="narrow 1 hidden counts"):
        profile.markdown(tmp_path / "state", tmp_path / "pep")


@pytest.mark.parametrize(
    ("middle", "said"),
    [
        ((20, 25), "was lowest in 2020** (20 to 25%), against"),
        ((20, 45), "involved** was 30 to 35% in 2016 and 30 to 40% in 2024."),
        ((20, 29), "and 30 to 40% in 2024, and lower in 2020 (20 to 29%)."),
    ],
)
def test_a_lowest_year_is_named_only_where_hidden_counts_cannot_turn_it(
    middle: tuple[int, int], said: str
) -> None:
    first, last = profile.TREND_YEARS
    ends = {y: (30, 40) if y not in (first, 2020) else (30, 35) for y in range(first, last + 1)}
    ends[2020] = middle
    if middle == (20, 29):
        ends[2021] = (25, 40)  # it could be lower than 2020
    vehicle = pd.DataFrame({y: {"low": a / 100, "high": b / 100} for y, (a, b) in ends.items()}).T
    vehicle["ci_low"], vehicle["ci_high"] = vehicle.low, vehicle.high
    vehicle["suppressed"] = False
    counts = {
        k: pd.DataFrame({"low": [50.0, 60.0], "high": [50.0, 60.0]}, index=[2023, last])
        for k in (True, False)
    }
    points = profile._kind_points(vehicle, counts)["trend_vehicle"]
    assert said in points[0]


def test_the_trends_can_be_for_all_ages_together() -> None:
    with profile.whole_trend():
        assert set(profile._broad().values()) == {profile.ALL}
    assert set(profile._broad().values()) == set(profile.BROAD.values())
    first, last = profile.TREND_YEARS
    rates = pd.DataFrame({"low": [10.0, 20.0], "high": [10.0, 20.0]}, index=[first, last])
    rates["ci_low"], rates["ci_high"], rates["suppressed"] = rates.low, rates.high, False
    (said,) = profile._whole_points({o: {profile.ALL: rates} for o in profile.OUTCOMES})[
        "trend_rates"
    ]
    assert "per resident rose" in said and "all ages together" in said


def _hidden(cells: int = 1) -> pd.Series:
    return pd.Series({"low": cells, "high": 10 * cells, "hidden": cells, "cells": cells})


def test_no_share_is_given_of_a_group_that_could_be_under_eleven() -> None:
    """0% or 100% of a few people would tell something of every one of them."""
    none, some = _published(0), _published(11)
    for part, rest in ((_hidden(), none), (none, _hidden()), (_hidden(), _hidden(9))):
        assert profile._share_text(profile.share_of(part, rest)) == "too few"
        assert profile._share_point(profile.share_of(part, rest)) == "too few"
    assert profile._share_text(profile.share_of(some, none)) == "100%"
    assert profile._share_text(profile.share_of(none, none)) == "none"  # nobody at all
    assert profile._drawn(float("nan"), float("nan")) == "not given"


def _published(n: int) -> pd.Series:
    return pd.Series({"low": n, "high": n, "hidden": 0, "cells": 1})


@pytest.mark.parametrize("wide", [True, False])
def test_a_section_is_left_out_only_where_wide_ranges_leave_nothing_to_tell(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path, wide: bool
) -> None:
    ends = (0.1, 0.4) if wide else (0.2, 0.25)
    first, last = profile.TREND_YEARS

    def shares(rows: list) -> pd.DataFrame:
        return pd.DataFrame({"low": ends[0], "high": ends[1], "few": False}, index=rows)

    counts = pd.DataFrame({"low": 10.0, "high": 90.0}, index=[profile.EBIKE_CODES, last])
    monkeypatch.setattr(profile, "vehicle_by_age", lambda _: shares(["10–14", "15–19"]))
    monkeypatch.setattr(profile, "admission_ratio", lambda _: (0.5, 3.0) if wide else (0.9, 1.1))
    monkeypatch.setattr(profile, "trend_kinds", lambda _: (shares([first, last]), None))
    monkeypatch.setattr(profile, "ebike_counts", lambda _: {True: counts, False: counts})
    assert "trend_vehicle" not in profile.unclear(tmp_path)  # its table isn't there
    (tmp_path / f"ed_{profile.TRENDS_BY_KIND}.csv").touch()
    assert profile.unclear(tmp_path) == (
        {"vehicle", "admitted", "trend_vehicle"} if wide else set()
    )


@pytest.mark.parametrize("missing", ["one", "every"])
def test_a_year_or_age_with_too_few_people_is_neither_ranked_nor_drawn(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path, missing: str
) -> None:
    first, last = profile.TREND_YEARS
    years = range(first, last + 1)
    few = profile.share_of(_published(0), _hidden())
    half, third = (profile.share_of(_published(n), _published(100 - n)) for n in (50, 33))
    shares = profile._frame(
        {y: few if missing == "every" or y == 2021 else third if y == 2020 else half for y in years}
    )
    counts = {
        k: profile._frame({y: _published(50) for y in range(profile.EBIKE_CODES, last + 1)})
        for k in (True, False)
    }
    rates = profile._frame({y: profile.rate_of(_published(50), 1e5) for y in years})
    ages = dict.fromkeys(profile._broad().values(), rates)
    monkeypatch.setattr(profile, "trend_rates", lambda *_: dict.fromkeys(profile.OUTCOMES, ages))
    monkeypatch.setattr(profile, "trend_kinds", lambda _: (shares, shares.loc[[2023, 2024]]))
    monkeypatch.setattr(profile, "ebike_counts", lambda _: counts)
    body, _, drawn = profile.trend_section(tmp_path, tmp_path)
    text = "\n".join(body)
    assert "trend_vehicle" not in drawn and "chart: trend_vehicle" not in text
    assert "lowest" not in text and "lower in" not in text and "| 2021 | too few |" in text
    said = "involved** was 50% in" if missing == "one" else "**Too few injuries in 2016 or 2024"
    assert said in text
    # An age with too few could be either end, so no other is called one.
    by_age = profile._frame({"10–14": third, "15–19": half, "85+": few})
    assert profile._ends(by_age) == (None, None)
    assert profile._ends(by_age.drop(index="85+")) == (("10–14", "33%"), ("15–19", "50%"))
    if missing == "every":
        (tmp_path / f"ed_{profile.TRENDS_BY_KIND}.csv").touch()
        monkeypatch.setattr(profile, "vehicle_by_age", lambda _: by_age)
        monkeypatch.setattr(profile, "admission_ratio", lambda _: (1.2, 1.4))
        assert "trend_vehicle" in profile.unclear(tmp_path)
