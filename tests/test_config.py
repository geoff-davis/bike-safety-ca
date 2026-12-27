"""A config value that would silently change results is refused when the file is loaded."""

from __future__ import annotations

from pathlib import Path

import pytest
import yaml

from bike_safety_ca import config

ROOT = Path(__file__).resolve().parents[1]
SETTINGS: dict[str, object] = {
    "city": "Alder",
    "county": "Made Up",
    "crash_source": "tims+ccrs",
    "first_year": 2014,
    "child_max_age": 15,
    "holdout_windows": [[2018, 2019, 2022], [2022, 2023, None]],
    "crs": "EPSG:26910",
    "ccrs_county_code": 99,
    "ccrs_cities": ["Alder", "Birch"],
    "latitude": [36.9, 37.1],
    "longitude": [-122.1, -121.9],
}


RULE: dict[str, object] = {"filed_as": "0102", "agency": "0101", "beat_prefix": "AL"}
POINTS: dict[str, object] = {"area_points": [[-122.0, 37.0]], "area_buffer_m": 100.0}


def _settings(folder: Path, text: str = "", **changes: object) -> Path:
    path = folder / "alder.yaml"
    path.write_text(yaml.safe_dump(SETTINGS | changes) + text)
    return path


@pytest.mark.parametrize("path", sorted((ROOT / "config").glob("*.yaml")), ids=lambda p: p.stem)
def test_every_config_in_the_repository_loads(path: Path) -> None:
    assert config.load(path).city


HELD_BACK = ROOT / "config" / "held_back"
BORDER = {"ccrs_cities", "area_margin_m"}
WALKING = {"walking", "walking_notes"}  # the site draws walking maps; the evaluation does not


@pytest.mark.parametrize("path", sorted((HELD_BACK / "site").glob("*.yaml")), ids=lambda p: p.stem)
def test_a_site_copy_of_a_held_back_city_differs_only_in_its_border_and_walking(path: Path) -> None:
    # The evaluation reads the selection and final-test folders alone, so the site's
    # copy may add neighbours; anything else changed there would be a different city.
    (held,) = [
        HELD_BACK / s / path.name
        for s in ("selection", "final_test")
        if (HELD_BACK / s / path.name).exists()
    ]
    site, kept = yaml.safe_load(path.read_text()), yaml.safe_load(held.read_text())
    assert {k: v for k, v in site.items() if k not in BORDER | WALKING} == {
        k: v for k, v in kept.items() if k not in BORDER
    }
    assert set(kept["ccrs_cities"]) < set(site["ccrs_cities"])
    assert "area_margin_m" not in kept and not WALKING & set(kept)
    assert config.load(path).city == config.load(held).city


def test_the_made_up_config_loads(tmp_path: Path) -> None:
    assert config.load(_settings(tmp_path)).ccrs_cities == ("Alder", "Birch")


@pytest.mark.parametrize(
    ("key", "value", "message"),
    [
        ("latitude", [37.1, 36.9], "low first"),  # reversed
        ("latitude", [37.0, 37.0], "low first"),
        ("latitude", [-122.1, -121.9], "between -90 and 90"),  # longitude's values
        ("longitude", [-121.9, -122.1], "low first"),
        ("longitude", [-200.0, -121.9], "between -180 and 180"),
        ("longitude", [-122.1], "low first"),
        ("longitude", ["west", "east"], "low first"),
        ("ccrs_cities", "Alder", "list of city names"),
        ("ccrs_cities", [], "list of city names"),
        ("ccrs_cities", ["Alder", 7], "list of city names"),
        ("first_year", 2014.5, "whole year from 1990 to 2100"),
        ("first_year", 20140, "whole year from 1990 to 2100"),
        ("first_year", "2014", "whole year from 1990 to 2100"),
        ("first_year", True, "whole year from 1990 to 2100"),
        ("holdout_windows", [[2018, 2019]], "each window is"),
        ("holdout_windows", [[2018, 20190, None]], "each window is"),
        ("holdout_windows", [[2018, "2019", None]], "each window is"),
        ("holdout_windows", [[2018, 2019, 2018]], "out of order"),
        ("holdout_windows", [[2019, 2019, None]], "out of order"),
        ("holdout_windows", 2018, "each window is"),
        ("child_max_age", -3, "from 0 to 120"),
        ("child_max_age", "eighteen", "from 0 to 120"),
        ("child_max_age", 17.5, "from 0 to 120"),
        ("child_max_age", 180, "from 0 to 120"),
        ("osm_date", "22 August 2031", "in quotes"),
        ("osm_date", '2031"];node(1);out;[', "in quotes"),
        ("osm_date", "2031-02-30T00:00:00Z", "not a real date"),
        ("osm_date", 2031, "in quotes"),
        ("area_buffer_m", -1, "0 or more"),
        ("area_buffer_m", float("inf"), "0 or more"),
        ("area_buffer_m", float("nan"), "0 or more"),
        ("area_buffer_m", "two miles", "0 or more"),
        ("area_buffer_m", True, "0 or more"),
        ("map_margin_m", -1, "0 or more"),
        ("map_margin_m", "300 m", "0 or more"),
        ("map_margin_m", float("inf"), "0 or more"),
        ("agency_reassignments", [RULE | {"from_year": 2023.9}], "from_year must be a whole year"),
        ("agency_reassignments", [RULE | {"from_year": "2023"}], "from_year must be a whole year"),
        ("agency_reassignments", [RULE | {"from_year": 20230}], "from_year must be a whole year"),
        ("ccrs_county_code", "Made Up", "whole number from 1 to 99"),
        ("ccrs_county_code", 19.5, "whole number from 1 to 99"),
        ("ccrs_county_code", 0, "whole number from 1 to 99"),
        ("ccrs_county_code", 190, "whole number from 1 to 99"),
        ("synthetic", "false", "true or false, without quotes"),
        ("synthetic", 1, "true or false, without quotes"),
        ("walking", 1, "true or false, without quotes"),
        ("walking_notes", "one", "a list of sentences"),
        ("summer_break", ["13-45", "14-99"], "first day then last"),
        ("summer_break", ["02-30", "08-14"], "first day then last"),
        ("summer_break", ["08-14", "06-08"], "first day then last"),
        ("summer_break", ["06-08"], "first day then last"),
        ("summer_break", ["June 8", "Aug 14"], "first day then last"),
        ("summer_break", "06-08", "first day then last"),
        ("prints", {"name": "city"}, "list of framings"),
        ("prints", [{"name": "City"}], "lower-case"),
        ("prints", [{"name": "../city"}], "lower-case"),  # never a path out of the folder
        ("prints", [{"name": "a"}, {"name": "a"}], "named twice"),
        ("prints", [{"name": "a", "where": "x"}], "unknown key where"),
        ("prints", [{"name": "a", "at": "A / B"}], "a zoom goes with"),
        ("prints", [{"name": "a", "zoom": 14}], "a zoom goes with"),
        ("prints", [{"name": "a", "at": "A / B", "centre": [34, -118], "zoom": 14}], "not both"),
        ("prints", [{"name": "a", "centre": [-118, 34], "zoom": 14}], "latitude, longitude"),
        ("prints", [{"name": "a", "centre": [34, -118], "zoom": 25}], "from 1 to 20"),
        ("prints", [{"name": "a", "view": "map"}], "crashes or risk"),
        ("prints", [{"name": "predicted_risk"}], "made by --pdf"),  # would overwrite it
        ("prints", [{"name": "unusual_corners"}], "made by --pdf"),
        ("prints", [{"name": "top_corners"}], "made by --pdf"),
        ("prints", [{"top": 0}], "from 1 to 50"),
        ("prints", [{"top": True}], "from 1 to 50"),
        ("prints", [{"top": 2, "zoom": 30}], "from 1 to 20"),
        ("prints", [{"top": 2, "view": "map"}], "crashes or risk"),
        ("prints", [{"top": 2, "at": "A / B"}], "unknown key at"),
        ("prints", [{"top": 2, "rank": 1}], "unknown key rank"),
        ("prints", [{"name": "rank-1", "rank": 1}], "unknown key rank"),
        ("prints", [{"top": 2}, {"name": "corner-2"}], "corner-2 is named twice"),
        ("prints", [{"name": "corner-1"}, {"top": 2}], "corner-1 is named twice"),
    ],
)
def test_a_value_that_would_change_results_is_refused(
    key: str, value: object, message: str, tmp_path: Path
) -> None:
    path = tmp_path / "alder.yaml"
    path.write_text(yaml.safe_dump(SETTINGS | POINTS | {key: value}))
    with pytest.raises(ValueError, match=message) as refusal:
        config.load(path)
    # The message says which key to fix, and in which file.
    assert str(refusal.value).startswith(f"{path}: {key}: ")


def test_the_optional_values_load_in_their_expected_forms(tmp_path: Path) -> None:
    loaded = config.load(
        _settings(
            tmp_path,
            area_points=[[-122.0, 37.0]],
            area_buffer_m=0,
            agency_reassignments=[RULE | {"from_year": 2023}],
            synthetic=True,
            summer_break=["02-29", "08-14"],
        )
    )
    assert loaded.area_buffer_m == 0 and loaded.synthetic is True
    assert loaded.agency_reassignments[0].from_year == 2023
    assert loaded.summer_break == ((2, 29), (8, 14))


def test_map_framings_load_in_their_expected_forms(tmp_path: Path) -> None:
    framings = [
        {"name": "city"},
        {"name": "corner-1", "at": "A / B", "zoom": 18},
        {"name": "downtown", "centre": [34, -118.5], "zoom": 14, "view": "risk"},
    ]
    path = tmp_path / "alder.yaml"
    path.write_text(yaml.safe_dump(SETTINGS | POINTS | {"prints": framings}))
    assert config.load(path).prints == (
        config.Print("city"),
        config.Print("corner-1", at="A / B", zoom=18.0),
        config.Print("downtown", centre=(34.0, -118.5), zoom=14.0, view="risk"),
    )


def test_a_top_entry_stands_for_the_rankings_first_corners(tmp_path: Path) -> None:
    framings = [{"name": "city"}, {"top": 2}, {"top": 1, "zoom": 16, "view": "risk"}]
    path = tmp_path / "alder.yaml"
    path.write_text(yaml.safe_dump(SETTINGS | POINTS | {"prints": framings[:2]}))
    assert config.load(path).prints == (
        config.Print("city"),
        config.Print("corner-1", zoom=18.0, rank=1),
        config.Print("corner-2", zoom=18.0, rank=2),
    )
    assert config.prints_of(path) == config.load(path).prints
    path.write_text(yaml.safe_dump(SETTINGS | POINTS | {"prints": framings[2:]}))
    assert config.load(path).prints == (config.Print("corner-1", zoom=16.0, view="risk", rank=1),)


def test_a_first_year_after_the_training_years_is_refused(tmp_path: Path) -> None:
    path = _settings(tmp_path, first_year=2019)
    with pytest.raises(ValueError, match=r"out of order \(first_year is 2019\)") as refusal:
        config.load(path)
    assert str(refusal.value).startswith(f"{path}: holdout_windows: ")


def test_an_unquoted_map_date_is_put_back_in_overpass_form(tmp_path: Path) -> None:
    quoted = _settings(tmp_path, osm_date="2031-01-02T03:04:05Z")
    assert config.load(quoted).osm_date == "2031-01-02T03:04:05Z"
    # YAML reads an unquoted time as a time, not as text.
    for written, kept in [
        ("2031-01-02T03:04:05Z", "2031-01-02T03:04:05Z"),
        ("2031-01-02 03:04:05", "2031-01-02T03:04:05Z"),
        ("2031-01-02T03:04:05-08:00", "2031-01-02T11:04:05Z"),
    ]:
        assert config.load(_settings(tmp_path, f"osm_date: {written}\n")).osm_date == kept
    path = _settings(tmp_path, "osm_date: 2031-01-02\n")  # a day, with no time
    with pytest.raises(ValueError, match="in quotes.*no time of day") as refusal:
        config.load(path)
    assert str(refusal.value).startswith(f"{path}: osm_date: ")


def test_unknown_and_missing_keys_are_refused(tmp_path: Path) -> None:
    path = _settings(tmp_path, frist_year=2014)
    with pytest.raises(ValueError, match="unknown key frist_year") as refusal:
        config.load(path)
    assert str(path) in str(refusal.value)
    rule = {"filed_as": "0102", "agency": "0101", "beat_prefx": "AL"}
    with pytest.raises(ValueError, match="agency_reassignments: unknown key beat_prefx"):
        config.load(_settings(tmp_path, agency_reassignments=[rule]))
    school = {"school": "Tapir Elementary", "distrct": "Made Up Unified"}
    with pytest.raises(ValueError, match="area_schools: unknown key distrct"):
        config.load(_settings(tmp_path, area_schools=[school], area_buffer_m=100.0))
    path.write_text(yaml.safe_dump({k: v for k, v in SETTINGS.items() if k != "latitude"}))
    with pytest.raises(ValueError, match="latitude: this key is required") as refusal:
        config.load(path)
    assert str(path) in str(refusal.value)
    path.write_text("")
    with pytest.raises(ValueError, match="must be a list of `key: value` settings") as refusal:
        config.load(path)
    assert str(path) in str(refusal.value)
