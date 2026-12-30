"""The walking and biking county report, on made-up figures."""

import ast
import hashlib
import json
import re
from pathlib import Path

import pandas as pd
import pytest

from bike_safety_ca.hospital import combined, pdf, police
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


NO_RACE = pd.DataFrame(columns=["share", "rate", "low", "high"])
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


def test_a_step_is_listed_only_where_the_figures_bear_it_out(tmp_path: Path) -> None:
    dark = {"LightingDescription": "DARK-STREET LIGHTS", "ExtentOfInjuryCode": "Fatal"}
    p = _police(tmp_path, [*[_victims(**dark)] * 40, *[_victims()] * 60])
    said = "\n".join(combined.advice(p, _ages(teen=40), EVEN, NO_RACE))
    assert "Light the crosswalks" in said and "100% of pedestrians killed" in said
    for absent in ("head start", "students", "cyclists fall", "older adults", "hurt most"):
        assert absent not in said
    few = _police(tmp_path, [*[_victims(**dark)] * 10, *[_victims()] * 60])
    assert combined.advice(few, _ages(teen=40), EVEN, NO_RACE) == []
    more = EVEN | {"alone": combined.Range(150, 160)}
    said = "\n".join(combined.advice(few, _ages(), more, NO_RACE))
    assert "students ride" in said and "150–160 over three years" in said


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
    return combined.Sources(COUNTY, folder, folder, folder, folder, folder / "race.csv")


def test_rates_by_race_leave_out_hidden_and_small_groups_and_print_no_count(tmp_path: Path) -> None:
    race = combined.by_race(_races(tmp_path, (80, None)))
    assert set(race.index) == {"White", "Latino"}  # Asian has 30 cases; Black has a hidden count
    assert race.rate["Latino"] == pytest.approx(422 / 200_000 * 1e5)
    text = "\n".join(combined._race(race))
    assert "Latino residents are treated at about 2.3 times" in text
    assert "422" not in text and "180" not in text and "Black" not in text
    assert "Black" in combined.by_race(_races(tmp_path, (80, 20))).index


def test_rates_whose_ranges_meet_are_not_compared(tmp_path: Path) -> None:
    race = combined.by_race(_races(tmp_path, (80, 100)))  # 180 cases, as White residents have
    assert [line.split()[0] for line in combined._compared(race)] == ["Latino"]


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
    said = "\n".join(combined.advice(p, _ages(teen=40), EVEN, NO_RACE))
    assert "Light the crosswalks" in said and "going straight" not in said
    table = "\n".join(combined._how(p))
    assert "| In the dark | 40% | 100% |" in table
    assert "going straight\\* | too few | too few |" in table
    p = _police(tmp_path, [*[_victims(**dark)] * 30, *many])
    said = "\n".join(combined.advice(p, _ages(teen=40), EVEN, NO_RACE))
    assert "In crashes with one driver, 100% of them were hit by a driver going straight" in said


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
