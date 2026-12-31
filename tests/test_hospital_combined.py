"""The walking and biking county report, on made-up figures."""

import ast
import hashlib
import json
import re
from dataclasses import replace
from pathlib import Path

import pandas as pd
import pytest

from bike_safety_ca.hospital import combined, disclosure, pdf, police
from bike_safety_ca.hospital import profile as bike

COUNTY = "Napa"


def _victims(**over: object) -> pd.DataFrame:
    row = {
        "InjuredPersonType": "Pedestrian", "ExtentOfInjuryCode": "PossibleInjury", "StatedAge": "30",
        "_crash_dt": pd.Timestamp("2023-01-09 17:30"), "year": 2023, "city": "Here", "with_vehicle": True,
        "one_driver": True, "moving": "PROCEEDING STRAIGHT", "LightingDescription": "DAYLIGHT",
        "PedestrianActionDesc": None, "HitRun": None, "IsFreeway": None,
    }  # fmt: skip
    return pd.DataFrame([row | over])


def _save(folder: Path, name: str, table: pd.DataFrame) -> None:
    path = folder / f"{name}.csv"
    table.to_csv(path, index=False)
    note = {
        "name": name, "groups": [*table.columns[:-1]], "years": [2023, 2024],
        "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
    }  # fmt: skip
    path.with_suffix(".json").write_text(json.dumps(note))


def _police(
    folder: Path, victims: list[pd.DataFrame], short: dict | None = None
) -> combined.Police:
    path = folder / police.file_name(COUNTY)
    police.summarise(pd.concat(victims, ignore_index=True)).to_csv(path, index=False)
    about = {"county": COUNTY, "recent": police.RECENT, "short_reports": short or {}}
    path.with_suffix(".json").write_text(json.dumps(about))
    return combined.Police(folder, COUNTY)


def _ages(teen: float = 100, stay: float = 5) -> pd.DataFrame:
    with bike.joined_ages():
        ages = pd.DataFrame(index=bike._age_groups())
    for kind in ("ped", "traffic", "alone"):
        for end in ("low", "high"):
            ages[f"{kind}_{end}"] = 40.0
            ages.loc[["10-14", "15-19"], f"{kind}_{end}"] = teen
            ages[f"{kind}_{end}_n"] = 50
            ages[f"{kind}_stay_{end}"] = stay
    return ages


EVEN = {k: combined.Range(100, 100) for k in ("ped", "traffic", "alone")}


def test_the_killed_are_not_among_the_hurt_and_crashes_without_a_vehicle_stand_apart(
    tmp_path: Path,
) -> None:
    p = _police(
        tmp_path,
        [
            *[_victims()] * 6,
            _victims(ExtentOfInjuryCode="Fatal"),
            _victims(ExtentOfInjuryCode="SuspectSerious"),
            _victims(with_vehicle=False),
            _victims(year=2019, _crash_dt=pd.Timestamp("2019-01-09 17:30")),
        ],
    )
    assert p.n("all", "all", "walking") == 8
    assert p.one("all", "all", "walking", "killed") == 1
    assert p.hurt("year", "walking") == pytest.approx(7 / 3)
    assert p.hurt("no_vehicle_year", "walking") == pytest.approx(1 / 3)
    assert p.n("all", "all", "walking", bad=True) == 2


def test_a_campus_is_in_its_city_and_the_rest_keep_their_names() -> None:
    names = pd.Series(
        ["San Jose", "San Jose State Univ", "Unincorporated", "Los Altos", "Los Altos Hills"]
    )
    assert police._city(names).tolist() == [
        "San Jose", "San Jose", police.OUTSIDE, "Los Altos", "Los Altos Hills",
    ]  # fmt: skip


def test_a_summary_line_is_given_only_where_the_figures_bear_it_out(tmp_path: Path) -> None:
    dark = {"LightingDescription": "DARK-STREET LIGHTS", "ExtentOfInjuryCode": "Fatal"}
    p = _police(tmp_path, [*[_victims(**dark)] * 40, *[_victims()] * 60])
    none = {k: combined.Range(0, 0) for k in EVEN}
    said = "\n".join(combined.summary(p, _ages(teen=40), none, EVEN))
    assert (
        "mostly in the dark.** 100%" in said and "100% were hit by a driver going straight" in said
    )
    for absent in ("urning drivers", "10 to 19", "no motor vehicle", "Police records miss"):
        assert absent not in said
    few = _police(tmp_path, [*[_victims(**dark)] * 10, *[_victims()] * 60])
    assert combined.summary(few, _ages(teen=40), none, EVEN) == []
    more = EVEN | {"alone": combined.Range(150, 150)}
    said = "\n".join(combined.summary(few, _ages(), EVEN, more))
    assert "aged 10 to 19" in said and "school travel times" not in said  # no teens on record
    assert "150 hospital admissions a year, against 100" in said
    assert "Hospitals treated 100 county residents a year, and police recorded 0 people" in said


def test_an_overlap_from_hidden_counts_is_not_called_the_highest() -> None:
    ages = _ages()
    assert combined._teens_highest(ages)
    ages.loc["0-9", "alone_high"] = 101
    assert not combined._teens_highest(ages)


def _races(folder: Path, black: tuple[int | None, int | None]) -> combined.Sources:
    for outcome, i in (("ed", 0), ("hosp", 1)):
        rows = [("White", 90), ("Hispanic", 211), ("Asian", 15), ("Black", black[i])]
        table = pd.DataFrame(
            [(COUNTY, race, n) for race, n in rows],
            columns=["County of Residence", "Race/Ethnicity", "Count"],
        )
        _save(folder, f"D_{outcome}_ped_county_race", table)
    census = {"COUNTY": "055", "CTYNAME": f"{COUNTY} County", "AGEGRP": 0, "TOT_POP": 400_000}
    for code in combined.RACES.values():
        census |= {f"{code}_MALE": 50_000, f"{code}_FEMALE": 50_000}
    pd.DataFrame([census | {"YEAR": y} for y in (5, 6)]).to_csv(folder / "race.csv", index=False)
    return combined.Sources(
        COUNTY, folder, folder, folder, folder, folder / "race.csv", folder / "cities.csv"
    )


def test_rates_by_race_leave_out_hidden_and_small_groups_and_print_no_count(tmp_path: Path) -> None:
    race = combined.by_race(_races(tmp_path, (80, None)))
    assert set(race.index) == {"White", "Latino"}  # Asian has 30 cases; Black has a hidden count
    assert race.rate["Latino"] == pytest.approx(422 / 200_000 * 1e5)
    text = "\n".join(combined._race(race))
    assert "| Latino |" in text
    assert "422" not in text and "180" not in text and "Black" not in text
    assert "Black" in combined.by_race(_races(tmp_path, (80, 20))).index


def test_a_table_that_is_not_the_one_its_note_describes_is_refused(tmp_path: Path) -> None:
    _races(tmp_path, (80, 20))
    path = tmp_path / "D_ed_ped_county_race.csv"
    path.write_text(path.read_text().replace("90", "91"))
    with pytest.raises(ValueError, match="not the file"):
        combined.saved(tmp_path, "D_ed_ped_county_race", (2023, 2024))
    with pytest.raises(ValueError, match="covers"):
        combined.saved(tmp_path, "D_hosp_ped_county_race")


def test_a_city_with_missing_reports_is_marked_for_the_years_shown_only(tmp_path: Path) -> None:
    victims = [_victims(), _victims(city="There"), _victims(city=police.OUTSIDE)]
    p = _police(tmp_path, victims, short={"Here": [2023], "There": [2019]})
    rows = combined._city_table(p)[2:]
    assert [r.split(" | ")[0] for r in rows] == ["| Here*", "| There", f"| {police.OUTSIDE}"]


def test_the_site_page_opens_with_the_reports_own_summary(tmp_path: Path) -> None:
    from bike_safety_ca.site import build

    text = f"# {combined.TITLE}: Napa County, 2022–2024\n\n<!-- lead -->\n\nThe summary.\n\n## Who\n\n- A.\n"
    (tmp_path / "r.md").write_text(text)
    (tmp_path / "r.html").write_text(pdf.page(text, {}, combined.PRINT_CREDIT))
    county = build.County(id="napa", name="Napa County", hospital=tmp_path / "r")
    assert build._county_title(county) == "Walking and biking injuries, Napa County"
    site = build.Site(title="T", intro="", state_reports=(), cities=(), counties={"napa": county})
    page = build.report_page(site, tmp_path / "r", depth=2, printed="r.pdf")
    assert "Key findings" not in page and 'content="The summary."' in page
    assert page.index("The summary.</p>") < page.index("(PDF)</a></p>") < page.index("<h2 id=")
    assert pdf.CREDIT in page


def test_no_text_keeps_a_name_in_braces() -> None:
    """A string missing its ``f`` prints ``{CREDIT}`` on the page in place of the source."""
    tree = ast.parse(Path(combined.__file__).read_text(encoding="utf-8"))
    left = [
        (n.lineno, n.value)
        for n in ast.walk(tree)
        if isinstance(n, ast.Constant)
        and isinstance(n.value, str)
        and re.search(r"\{[A-Za-z_]\w*\}", n.value)
    ]
    assert left == []


def _filed(number: str, day: str, file: int, **over: object) -> dict[str, object]:
    """A made-up crash row of one yearly file, in Napa (county 28)."""
    row = dict.fromkeys(police._CRASH) | {
        "Collision Id": number, "Report Number": f"R{number}", "Report Version": "1",
        "ModifiedDate": "1/2/2022 9:00:00 AM", "PrimaryRoad": "ELM ST", "NCIC Code": "2801",
        "Crash Date Time": f"{day} 5:30:00 PM", "City Name": "Napa", "County Code": "28",
        "IsDeleted": "False", "ccrs_file": f"Crashes_{file}",
    }  # fmt: skip
    return row | over


def test_a_crash_filed_more_than_once_is_counted_as_its_last_report_has_it() -> None:
    later = {"Report Version": "2", "ModifiedDate": "3/2/2024 9:00:00 AM"}
    crashes = [
        _filed("1", "5/1/2022", 2022),  # deleted later, in the same file
        _filed("1", "5/1/2022", 2022, **later, IsDeleted="True"),
        _filed("2", "5/2/2022", 2022),  # carried in two files, moved to another county in the last
        _filed("2", "5/2/2022", 2023, **later, **{"County Code": "48"}),
        _filed("3", "5/3/2022", 2022),  # carried in two files
        _filed("3", "5/3/2022", 2023, **later),
        _filed("4", "6/1/2022", 2022, **{"Report Number": "SAME"}),  # sent again under a new id
        _filed("5", "6/1/2022", 2022, **later, **{"Report Number": "SAME"}),
        _filed("6", "12/31/2021", 2022),  # a crash of the year before its file's
    ]
    hurt = [
        {
            "CollisionId": c["Collision Id"], "InjuredWitPassId": f"P{c['Collision Id']}", "StatedAge": "30",
            "ExtentOfInjuryCode": "Fatal", "InjuredPersonType": "Pedestrian",
            "ccrs_file": str(c["ccrs_file"]).replace("Crashes", "InjuredWitnessPassengers"),
        }
        for c in crashes
    ]  # fmt: skip
    car = {
        "PartyNumber": "1",
        "PartyType": "Driver",
        "MovementPrecCollDescription": "MAKING LEFT TURN",
    }
    cars = [
        car | {
            "CollisionId": h["CollisionId"], "PartyId": f"C{h['CollisionId']}",
            "ccrs_file": str(h["ccrs_file"]).replace("InjuredWitnessPassengers", "Parties"),
        }
        for h in hurt
    ]  # fmt: skip
    tables = pd.DataFrame(crashes), pd.DataFrame(cars), pd.DataFrame(hurt)
    kept, victims = police._join(*tables, "28", (2021, 2024))
    assert sorted(kept["Collision Id"]) == ["3", "5", "6"]
    assert dict(zip(victims.CollisionId, victims.year)) == {"3": 2022, "5": 2022, "6": 2021}
    assert len(victims) == 3 and victims.one_driver.all()
    crashes[0]["Crash Date Time"] = "2022-05-01"
    with pytest.raises(ValueError):  # never taken as a missing date
        police._join(pd.DataFrame(crashes), *tables[1:], "28", (2021, 2024))


def test_what_drivers_did_is_said_only_of_crashes_with_one_driver(tmp_path: Path) -> None:
    dark = {"LightingDescription": "DARK-STREET LIGHTS", "ExtentOfInjuryCode": "Fatal"}
    many = [*[_victims(**dark, one_driver=False)] * 39, *[_victims(one_driver=False)] * 60]
    p = _police(tmp_path, [_victims(**dark), *many])
    said = "\n".join(combined.summary(p, _ages(teen=40), EVEN, EVEN))
    assert "mostly in the dark.**" in said and "going straight" not in said
    table = "\n".join(combined._how(p))
    assert "| In the dark | 40% | 100% |" in table
    assert "going straight\\* | too few | too few |" in table
    p = _police(tmp_path, [*[_victims(**dark)] * 30, *many])
    said = "\n".join(combined.summary(p, _ages(teen=40), EVEN, EVEN))
    assert "crashes with one driver, 100% were hit by a driver going straight" in said


def _hospital(years: range) -> pd.DataFrame:
    return pd.DataFrame(
        [
            {"where": "home", "traffic": True, "who": w, "year": y, "low": 5, "high": 9}
            for w in ("ped", "bike")
            for y in years
        ]
    )


def test_a_year_with_nobody_hurt_keeps_its_place_on_the_chart(tmp_path: Path) -> None:
    cyclist = {"InjuredPersonType": "Bicyclist"}
    p = _police(tmp_path, [_victims(year=2017), _victims(year=2016, **cyclist)])
    years = range(police.YEARS[0], police.YEARS[1] + 1)
    drawn = combined._yearly(_hospital(years), p)
    assert "Recorded by police, Pedestrians: 2016 0, 2017 1, 2018 0" in drawn
    assert "Recorded by police, Cyclists: 2016 1, 2017 0, 2018 0" in drawn
    with pytest.raises(ValueError, match="do not cover every year"):
        combined._yearly(_hospital(years[1:]), p)


def test_the_reader_follows_a_report_to_another_county_and_needs_every_file(tmp_path: Path) -> None:
    same = {"Report Number": "R1"}
    moved = {"Report Version": "2", "ModifiedDate": "3/2/2023 9:00:00 AM", "County Code": "48"}
    crashes = [
        _filed("1", "5/1/2022", 2022, **same),
        _filed("2", "5/1/2022", 2023, **same, **moved),
        _filed("3", "5/2/2022", 2022),
    ]
    for year in (2022, 2023):
        rows = [c for c in crashes if c["ccrs_file"] == f"Crashes_{year}"]
        pd.DataFrame(rows).drop(columns="ccrs_file").to_csv(tmp_path / f"Crashes_{year}.csv")
        people = [
            dict.fromkeys(police._PERSON)
            | {"CollisionId": c["Collision Id"], "InjuredWitPassId": f"P{c['Collision Id']}"}
            | {"ExtentOfInjuryCode": "Fatal", "InjuredPersonType": "Pedestrian"}
            for c in rows
        ]
        pd.DataFrame(people).to_csv(tmp_path / f"InjuredWitnessPassengers_{year}.csv")
        cars = [
            dict.fromkeys(police._PARTY)
            | {"CollisionId": c["Collision Id"], "PartyNumber": "1", "PartyType": "Driver"}
            for c in rows
        ]
        pd.DataFrame(cars).to_csv(tmp_path / f"Parties_{year}.csv")
    assert police.read(tmp_path, "Napa", (2022, 2022))[1].CollisionId.tolist() == ["3"]
    assert police.read(tmp_path, "Solano", (2022, 2022))[1].CollisionId.tolist() == ["2"]
    (tmp_path / "Parties_2023.csv").unlink()
    with pytest.raises(ValueError, match="lacks Parties_2023.csv"):
        police.read(tmp_path, "Napa", (2022, 2022))


def test_street_lights_and_the_dark_months_are_counted_apart(tmp_path: Path) -> None:
    lit = {"LightingDescription": "DARK-STREET LIGHTS", "ExtentOfInjuryCode": "Fatal"}
    unlit = lit | {"LightingDescription": "DARK-NO STREET LIGHTS"}
    many = []
    for month in range(1, 13):
        when = {"_crash_dt": pd.Timestamp(2023, month, 9, 18)}
        many += [_victims(**lit, **when)] * (60 if month == 12 else 20) + [_victims(**when)] * 30
    p = _police(tmp_path, [*many, *[_victims(**unlit, _crash_dt=pd.Timestamp(2023, 12, 9))] * 30])
    said = "\n".join(combined._look(p))
    assert "for 310 pedestrians" in said and "For 280 there were working" in said
    assert "for 30 there were none, and for 0" in said and "how bright the crossings are" in said
    text = "\n".join(combined._dark_months(p))
    assert "to 90 in December" in text and "between 30 and 30 a month" in text


def test_a_city_has_a_rate_only_with_enough_people_and_all_its_reports(tmp_path: Path) -> None:
    cities = {"Here": 300, "Gone": 60, "Small": 19, "Quiet": 30}
    p = _police(
        tmp_path,
        [v for city, n in cities.items() for v in [_victims(city=city)] * n],
        {"Gone": [2024]},
    )
    path = tmp_path / "cities.csv"
    people = {"Napa County": 400_000, "Here city": 100_000, "Gone town": 100_000}
    people |= {"Small city": 100_000, "Quiet city (pt.)": 100_000, "Balance of Napa County": 9}
    rows = [
        {"SUMLEV": "050" if "Napa C" in n and "Bal" not in n else "157", "COUNTY": "055", "NAME": n}
        | {"PLACE": "99990" if "Balance" in n else "00001"}
        | {f"POPESTIMATE{y}": size for y in (2022, 2023, 2024)}
        for n, size in people.items()
    ]
    pd.DataFrame(rows).to_csv(path, index=False)
    residents = combined.city_residents(path, COUNTY)
    assert sorted(residents.index) == ["Gone", "Here", "Quiet", "Small"]
    rates = combined.city_rates(p, residents, combined._county_residents(path, COUNTY))
    assert rates.loc[("Here", "walking"), "rate"] == pytest.approx(100)  # 300 in three years
    text = combined._rate_table(rates)
    assert "| Gone | reports missing | reports missing |" in text
    assert "| Small | too few | too few |" in text
    assert combined._above(rates, "walking") == ["Here"]
    assert combined._none_above(rates)
    assert (
        combined._none_above(rates.drop(index=["Here", "Quiet"], level=0)) == []
    )  # none left to compare


def test_one_age_is_left_out_of_the_split_by_motor_vehicle(monkeypatch: pytest.MonkeyPatch) -> None:
    seen: dict[str, list] = {}

    def narrowed(tables: dict, links: list) -> dict[str, int]:
        cells = tables["bike_mech_age_sex"].cells
        seen.setdefault("printed", []).append(list(cells.get("printed", [])))
        return {}

    mech = pd.DataFrame({"age": ["45-64", "65+", "65+"], "hidden": [False, False, True]})
    nobody = pd.DataFrame(
        columns=["Race/Ethnicity", "County of Residence", bike.AGE, "low", "high", "hidden"]
    )
    counts = {
        "where": ["home"],
        "year": [2023],
        "outcome": ["ed"],
        "traffic": [True],
        "who": ["ped"],
        "low": [20],
    }
    monkeypatch.setattr(combined, "treated", lambda *_: pd.DataFrame(counts))
    monkeypatch.setattr(combined, "by_race", lambda _: nobody)
    monkeypatch.setattr(combined, "saved", lambda *_: nobody.copy())
    monkeypatch.setattr(
        bike,
        "printed",
        lambda *_: {"bike_mech_age_sex": combined.disclosure.Table(mech.copy(), ["age"])},
    )
    monkeypatch.setattr(combined.disclosure, "narrowed", narrowed)
    here = Path()
    combined.leaks(
        combined.Sources(COUNTY, here, here, here, here, here, here), True, combined.Cuts("65+")
    )
    assert seen["printed"] == [[True, False, True], []]  # only among those treated


def test_every_suggested_change_has_a_source_or_says_it_only_gathers_information(
    tmp_path: Path,
) -> None:
    dark = {"LightingDescription": "DARK-STREET LIGHTS", "ExtentOfInjuryCode": "Fatal"}
    turn = {"moving": "MAKING RIGHT TURN"}
    rider = {"InjuredPersonType": "Bicyclist", "StatedAge": "14"}
    p = _police(
        tmp_path,
        [
            *[_victims(**dark)] * 40,
            *[_victims(**turn)] * 60,
            *[_victims(**rider, **turn)] * 60,
            *[_victims(**rider | {"StatedAge": "40"})] * 60,
        ],
    )
    more = EVEN | {"alone": combined.Range(150, 150)}
    ages = _ages()
    said = combined.summary(p, ages, EVEN, more)
    assert len(said) == 5
    teens = combined._teens(p, ages, EVEN)
    changes = [
        *(line for line in said if "Look at" in line),
        *(line for line in combined._look(p) if line.startswith(("- ", "**Slower"))),
        *(line for line in teens[teens.index("**What to look at**") :] if line.startswith("- ")),
    ]
    assert len(changes) == 3 + 9 + 3
    for line in changes:
        assert "](https://" in line or "gathering information" in line, line
    assert "flashing beacons at crossings without a signal](https://" in said[0]


def test_lights_at_crosswalks_are_said_to_reach_only_people_using_one(tmp_path: Path) -> None:
    bad = {"ExtentOfInjuryCode": "Fatal"}
    inside = {"PedestrianActionDesc": "CROSSING IN CROSS WALK AT INTERSECTION"}
    road = {"PedestrianActionDesc": "IN ROAD - INCLUDES SHOULDER"}
    p = _police(tmp_path, [*[_victims(**bad, **inside)] * 30, *[_victims(**bad, **road)] * 70])
    text = "\n".join(combined._how(p))
    assert "not the last two groups,** who were 70% of those killed" in text
    p = _police(tmp_path, [*[_victims(**bad, **inside)] * 70, *[_victims(**bad, **road)] * 30])
    assert "not the last two groups" not in "\n".join(combined._how(p))


@pytest.mark.parametrize(
    "ends, unknown",
    [((0.14, 0.83), True), ((0.40, 0.55), False), ((float("nan"), float("nan")), True)],
)
def test_ages_of_e_bike_riders_are_compared_only_where_enough_is_known(
    monkeypatch: pytest.MonkeyPatch, ends: tuple[float, float], unknown: bool
) -> None:
    shares = {
        "teens_share": pd.Series({"low": 0.2, "high": 0.3}),
        "adults_share": pd.Series(dict(zip(("low", "high"), ends))),
    }
    monkeypatch.setattr(bike, "ebike_reach", lambda *_: shares)
    here = Path()
    source = combined.Sources(COUNTY, here, here, here, here, here, here)
    assert combined._ebikes_unknown(source) is unknown


def test_the_charts_earlier_years_count_for_admissions_too(monkeypatch: pytest.MonkeyPatch) -> None:
    """A year's plotted sum gives its admissions away where its visits are known, and those
    bound a hidden age group."""
    rows = [
        {"outcome": o, "traffic": hit, "n": n}
        for o, hit, n in (
            ("ed", True, None),
            ("ed", False, 50),
            ("hosp", True, 40),
            ("hosp", False, 20),
        )
    ]
    counts = pd.DataFrame(rows).assign(year=2021, who="bike")
    counts["where"], counts["hidden"] = "home", counts.n.isna()
    counts["low"], counts["high"] = counts.n.fillna(1), counts.n.fillna(10)

    def printed(_: Path, outcome: str, sexes: bool) -> dict:
        known = 50 if outcome == "ed" else 30
        visits = pd.DataFrame({"broad": ["young", "old"], "low": [known, 1], "high": [known, 10]})
        visits = visits.assign(hidden=[False, True], year=2021, period="")
        by = ["year", "broad", "period"]
        return {"trend_total_year_age": combined.disclosure.Table(visits, by)}

    real = combined.disclosure.narrowed
    nobody = pd.DataFrame(
        columns=["Race/Ethnicity", "County of Residence", bike.AGE, "low", "high", "hidden"]
    )
    monkeypatch.setattr(combined, "treated", lambda *_: counts)
    monkeypatch.setattr(combined, "by_race", lambda _: nobody)
    monkeypatch.setattr(combined, "saved", lambda *_: nobody.copy())
    monkeypatch.setattr(bike, "printed", printed)
    monkeypatch.setattr(
        combined.disclosure,
        "narrowed",
        lambda tables, links: real({k: t for k, t in tables.items() if "ped" not in k}, links),
    )
    here = Path()
    found = combined.leaks(combined.Sources(COUNTY, here, here, here, here, here, here))
    assert found == {"hosp trend_total_year_age": 1}


def test_no_more_is_left_out_than_keeps_every_count_hidden(monkeypatch: pytest.MonkeyPatch) -> None:
    here = Path()
    source = combined.Sources(COUNTY, here, here, here, here, here, here)
    tried = []

    def leaks(_: object, __: bool, cuts: combined.Cuts) -> dict[str, int]:
        tried.append(cuts)
        told = {} if cuts.split == combined.EVERY else {"ed bike_mech_age_sex": 1}
        return told | ({} if cuts.walk else {"ed ped by age": 1})

    monkeypatch.setattr(combined, "leaks", leaks)
    ages = pd.DataFrame({"age": ["0-9", "10-14", "15-19"], "hidden": [False, False, True]})
    monkeypatch.setattr(combined, "_walked", lambda *_: ages)
    with bike.joined_ages():
        found = combined._least_loss(source, False)
    assert found == combined.Cuts(combined.EVERY, False, ("15-19", "20-24"))
    monkeypatch.setattr(combined, "leaks", lambda *_: {"ed x": 2})
    with bike.joined_ages(), pytest.raises(ValueError, match="narrow 2 hidden counts"):
        combined._least_loss(source, False)


def test_the_last_age_is_hidden_with_the_one_before(monkeypatch: pytest.MonkeyPatch) -> None:
    here = Path()
    source = combined.Sources(COUNTY, here, here, here, here, here, here)
    ages = pd.DataFrame({"age": ["45-64", "65+"], "hidden": [False, True]})
    monkeypatch.setattr(combined, "_walked", lambda *_: ages)
    with bike.joined_ages():
        assert combined._walk_ages(source, ["ed"]) == ("45-64", "65+")


def test_a_place_that_is_no_city_counts_as_outside_any() -> None:
    p = object.__new__(combined.Police)
    p.short = {"Sf Intl Airport", "Town"}
    rows = [("Saint Helena", 1), ("Sf Intl Airport", 2), (police.OUTSIDE, 4), ("Town", 8)]
    p.table = pd.DataFrame(
        [
            {
                "measure": "city",
                "group": g,
                "who": "walking",
                "people": n,
                "killed": 0,
                "serious": 0,
            }
            for g, n in rows
        ]
    )
    p.fold(pd.Index(["St. Helena", "Town"]))
    assert {g: p.n("city", g, "walking") for g in p.table.group} == {
        "St. Helena": 1, police.OUTSIDE: 6, "Town": 8,
    }  # fmt: skip
    assert p.short == {"Town"}


def test_a_city_short_of_reports_is_known_by_its_census_name() -> None:
    about = {"short_reports": {"Saint Helena": [combined.YEARS[1]], "Napa": [2017]}}
    assert combined.Police._short(about) == {"St. Helena"}


def test_a_few_more_people_in_hospital_is_no_gap() -> None:
    assert not combined._clear_gap(1, 3)  # 12 cases beside 9 in three years
    assert not combined._clear_gap(10, 100)
    assert combined._clear_gap(10, 40)


def test_a_street_finding_comes_first_and_says_who_was_in_a_crosswalk(tmp_path: Path) -> None:
    bad = {"ExtentOfInjuryCode": "Fatal", "moving": "MAKING LEFT TURN"}
    inside = {"PedestrianActionDesc": "CROSSING IN CROSS WALK AT INTERSECTION"}
    road = {"PedestrianActionDesc": "IN ROAD - INCLUDES SHOULDER"}
    rows = [*[_victims(**bad, **inside)] * 30, *[_victims(**bad, **road)] * 20]
    none = {k: combined.Range(0, 0) for k in EVEN}
    p = _police(tmp_path, rows)
    first, *rest = combined.summary(p, _ages(teen=40), EVEN, none)
    assert "**Turning drivers hit 100%" in first and "Hospitals treat more" in rest[0]
    assert "badly hurt, 60% were in a crosswalk at an intersection, against 60% of all" in first
    p = _police(tmp_path, [*[_victims(**bad, **inside)] * 20, *[_victims(**bad, **road)] * 30])
    first, *_ = combined.summary(p, _ages(teen=40), EVEN, none)
    assert "**Turning drivers hit 100%" in first and "crosswalk" not in first
    # With no finding about drivers, the one about streets to school comes first.
    p = _police(tmp_path, [_victims()] * 5)
    assert "aged 10 to 19" in combined.summary(p, _ages(), EVEN, none)[0]


def test_people_counted_twice_loosen_the_whole_and_not_each_mechanism() -> None:
    """A year's total may hold a visit under both mechanisms, but neither holds it twice."""
    cells = pd.DataFrame({
        "said": ["a", "b"], "vehicle": [True, False], "low": [60, 45], "high": [60, 45], "hidden": False,
    })  # fmt: skip
    ages = pd.DataFrame(
        {"age": ["10", "20"], "low": [58, 1], "high": [58, 10], "hidden": [False, True]}
    )
    tables = {
        "ped yearly": disclosure.Table(cells, ["said", "vehicle"]),
        "ped by age": disclosure.Table(ages, ["age"]),
    }
    same = disclosure.Link("ped yearly", "ped by age")
    # 59 to 68 visits by age: at least the 60 hit in traffic, so the hidden one is 2 to 10.
    assert disclosure.narrowed(tables, combined._twice(same), least=9) == {}
    assert disclosure.narrowed(tables, combined._twice(same), least=10) == {"ped by age": 1}
    loose = [replace(same, kind=disclosure.NOT_LESS)]
    assert disclosure.narrowed(tables, loose, least=10) == {}
    other = disclosure.Link("ped by age", "ped by race")
    assert combined._twice(other) == [other]


def test_sections_left_out_keep_a_place_to_land() -> None:
    bike = {name: f"## {name}\n" for name in combined.SECTIONS.values()}
    bike["Trends, 2016–2024"] = f"## Trends\n\nRates.\n\n{combined.BY_KIND}\n\nShares.\n"
    bike["Limits"] = "## Limits\n\n- **Seriousness and coding.** x\n- **Coding.** y\n"
    combined._leave_out(bike, {"admitted", "trend_vehicle"}, "county")
    assert combined.SECTIONS["admitted"] not in bike and combined.SECTIONS["ebike"] in bike
    assert bike["Trends, 2016–2024"] == "## Trends\n\nRates.\n\n"
    assert "Seriousness" not in bike["Limits"] and "**Coding.** y" in bike["Limits"]
    assert "**Not shown.** Too many of the county’s counts are hidden" in bike["Limits"]
    text = '<h3 id="table-race">'
    assert combined._anchors(["table-race", "table-ebike"], text) == [
        '<a id="table-ebike"></a>',
        "",
    ]
    assert combined._anchors(["table-race"], text) == []


def test_one_city_that_is_the_county_has_no_table() -> None:
    text = " ".join(combined._one_city("San Francisco"))
    assert "https://safercorners.org/ca/san-francisco/" in text and "|" not in text


def test_all_california_is_told_by_county() -> None:
    state = pd.Series(["01", "38", "", None, "99"])
    assert [*state.map(police._county)] == ["Alameda", "San Francisco", *["not recorded"] * 3]
    assert police._here(pd.DataFrame({"County Code": ["01", None]}), "").all()
