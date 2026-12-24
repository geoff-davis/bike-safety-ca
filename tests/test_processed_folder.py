"""The hold-out and corridor checks read built outlines and streets from ``--processed``."""

from __future__ import annotations

import shutil
import sys
from collections.abc import Callable
from dataclasses import asdict
from pathlib import Path

import geopandas as gpd
import pandas as pd
import pytest
import yaml

from bike_safety_ca import config, demo
from bike_safety_ca.checks import calibration, corridors, holdout
from bike_safety_ca.model import ranking
from bike_safety_ca.network import area
from crash_corners import CAR
from crash_corners.io import read_shapes

ROOT = Path(__file__).resolve().parents[1]
SETTINGS = config.load(ROOT / "config" / "demo_claremont.yaml")


@pytest.fixture(scope="module")
def city(tmp_path_factory: pytest.TempPathFactory) -> dict[str, Path]:
    """The demo city built in a folder of its own, with built outlines and a plain config.

    The config names no outline files, so the checks must find the built ones.
    The area is a small part of the demo's, to keep the checks quick.
    """
    assert SETTINGS.area_file is not None and SETTINGS.city_limit_file is not None
    root = tmp_path_factory.mktemp("city")
    processed = demo.build(SETTINGS, root)["crashes"].parents[1]
    whole = read_shapes(SETTINGS.area_file).to_crs(SETTINGS.crs).union_all()
    limit = read_shapes(SETTINGS.city_limit_file).to_crs(SETTINGS.crs).union_all()
    part = whole.centroid.buffer(1500)
    written = area.paths(processed / "boundaries", SETTINGS.crs)
    written["area"].parent.mkdir()
    for kind, shape in (("area", part), ("city_limit", limit.intersection(part))):
        gpd.GeoDataFrame(geometry=[shape], crs=SETTINGS.crs).to_parquet(written[kind])
    raw = yaml.safe_load((ROOT / "config" / "demo_claremont.yaml").read_text())
    plain = {k: v for k, v in raw.items() if not k.endswith("_file")}
    path = root / "plain.yaml"
    path.write_text(yaml.safe_dump(plain))
    assert asdict(config.load(path))["area_file"] is None
    return {"config": path, "processed": processed}


def _settings(city: dict[str, Path]) -> config.Config:
    """The plain config the fixture wrote, which finds the built outlines."""
    return config.load(city["config"])


def _run(monkeypatch: pytest.MonkeyPatch, main: Callable[[], None], *arguments: object) -> None:
    monkeypatch.setattr(sys, "argv", ["command", *(str(argument) for argument in arguments)])
    main()


def test_the_holdout_reads_outlines_and_streets_from_the_processed_folder(
    city: dict[str, Path], monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    monkeypatch.chdir(tmp_path)  # no data/processed here: the default folder would not be found
    processed = city["processed"]
    arguments = ["--config", city["config"], "--crashes", processed / "crashes"]
    _run(monkeypatch, holdout.main, *arguments, "--processed", processed, "--out", "named.csv")
    named = pd.read_csv("named.csv")
    # The built city limit was found too: the city is scored on its own.
    assert set(named.area) == {"All intersections", "Claremont"}
    assert named["later crashes"].sum() > 0

    # Without the option the folder is data/processed, as before.
    with pytest.raises(FileNotFoundError):
        _run(monkeypatch, holdout.main, *arguments)
    Path("data").mkdir()
    shutil.copytree(processed, "data/processed")
    _run(monkeypatch, holdout.main, "--config", city["config"], "--out", "default.csv")
    pd.testing.assert_frame_equal(pd.read_csv("default.csv"), named)


def test_the_corridor_check_reads_outlines_and_streets_from_the_processed_folder(
    city: dict[str, Path], monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    monkeypatch.chdir(tmp_path)
    processed = city["processed"]
    arguments = ["--config", city["config"], "--crashes", processed / "crashes"]
    _run(monkeypatch, corridors.main, *arguments, "--processed", processed, "--out", "named")
    named = pd.read_csv("named/corridor_holdout.csv")
    assert {"All corridors", "Claremont"} <= set(named.area)
    assert Path("named/corridor_forecast_cyclists_city.csv").exists()

    with pytest.raises(FileNotFoundError):
        _run(monkeypatch, corridors.main, *arguments, "--out", "default")
    Path("data").mkdir()
    shutil.copytree(processed, "data/processed")
    _run(monkeypatch, corridors.main, "--config", city["config"], "--out", "default")
    pd.testing.assert_frame_equal(pd.read_csv("default/corridor_holdout.csv"), named)


def test_the_calibration_check_splits_a_built_city_into_halves(
    city: dict[str, Path], monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    monkeypatch.chdir(tmp_path)
    years = calibration.declared_years(city["config"], DEMO_LAST)
    first, second, streets, listable, info = calibration.city_halves(
        city["config"], city["processed"], years=years
    )
    assert info["years"] == (SETTINGS.first_year, 2019, DEMO_LAST)
    # The halves split the whole record between them, bike and car alike.
    pd.testing.assert_series_equal(first[0] + second[0], info["bike"])
    assert first[1].sum() + second[1].sum() > 0
    # The built city limit is found: a list holds only corners in or near it.
    assert 0 < len(listable) < len(info["bike"])
    assert set(listable) <= set(streets)
    arguments = ["--config", city["config"], "--processed", city["processed"]]
    # The last year is declared, never read from the crashes.
    with pytest.raises(SystemExit):
        _run(monkeypatch, calibration.main, *arguments)
    _run(monkeypatch, calibration.main, *arguments, "--last-year", DEMO_LAST, "--out", "tables")
    assert pd.read_csv("tables/by_observed.csv").iloc[-1, 0] == "all"
    _run(monkeypatch, calibration.main, *arguments, "--years", 2014, 2021, "--out", "given")
    *_, given = calibration.city_halves(city["config"], city["processed"], years=(2014, 2021))
    assert given["years"] == (2014, 2017, 2021)


# The demo's made-up crashes run to 2025; with its first year, 2014, the cut is 2019.
DEMO_LAST = 2025


def test_the_calibration_split_does_not_move_with_the_crashes(
    city: dict[str, Path], monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    # Through the ranking as built, its file, the split and the follow-up: a car crash
    # dated a year later moves the ranking file's last year, which the cut once came
    # from, and moves nothing in the check, whose years are declared.
    processed = city["processed"]
    real = calibration.placed

    def shifted(change: str) -> Callable[..., object]:
        def placed(*args: object, **kwargs: object) -> object:
            sites, streets, hits = real(*args, **kwargs)  # type: ignore[arg-type]
            cars = hits.index[hits.group.eq(CAR)]
            last = hits.loc[cars, "year"].idxmax()
            if change == "later":  # the latest car crash, a year after the record
                hits = hits.assign(year=hits.year.where(hits.index != last, DEMO_LAST + 1))
            elif change == "earlier":  # the latest car crash, a year before
                hits = hits.assign(year=hits.year.where(hits.index != last, DEMO_LAST - 1))
            return sites, streets, hits

        return placed

    results = {}
    for change in ("none", "later", "earlier"):
        monkeypatch.setattr(calibration, "placed", shifted(change))
        monkeypatch.setattr(ranking, "placed", shifted(change))
        inputs = ranking.inputs(_settings(city), processed / "crashes", processed)
        assert inputs["area"] and inputs["ways"] and inputs["crashes"]
        table, _ = ranking.rank(
            _settings(city),
            inputs["crashes"],
            inputs["ways"],
            inputs["area"],
            inputs["city_limit"],
        )
        csv = tmp_path / f"{change}.csv"
        table.drop(columns="geometry").to_csv(csv, index=False)
        built = calibration.built_ranking(csv)
        years = calibration.declared_years(city["config"], DEMO_LAST)
        first, second, streets, listable, info = calibration.city_halves(
            city["config"], processed, years=years
        )
        assert calibration.count_differences(info["bike"], built) == 0
        # The test area is small: the model's floor is lowered so both halves are fitted.
        rows = calibration.check(first, second, streets, listable, min_crashes=30)
        results[change] = (int(pd.read_csv(csv).last_year.max()), info["years"], rows, second[1])

    file_last, cut, rows, cars = results["none"]
    assert len(rows) > 0 and rows.attrs["fitted"] == [calibration.FIRST, calibration.SECOND]
    assert file_last == DEMO_LAST
    assert results["later"][0] == DEMO_LAST + 1  # the file's years moved...
    for change in ("later", "earlier"):
        assert results[change][1] == cut  # ...the check's did not
    # Moved within the record, the car crash changes nothing at all.
    pd.testing.assert_frame_equal(results["earlier"][2], rows)
    # Moved out of it, it leaves the second half's fit, and only that: the corners the
    # first half lists, and their forecasts, stay as they were.
    listed_first = rows[rows.direction.eq(calibration.FIRST)]
    later = results["later"][2]
    pd.testing.assert_frame_equal(later[later.direction.eq(calibration.FIRST)], listed_first)
    # Moved out of the record, the car crash leaves the second half; moved within it, not.
    assert int(results["later"][3].sum()) == int(cars.sum()) - 1
    pd.testing.assert_series_equal(results["earlier"][3], cars)
