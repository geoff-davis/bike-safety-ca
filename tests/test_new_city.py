"""The figures for adding a city to the site, from made-up crashes and rankings."""

from __future__ import annotations

import json
from pathlib import Path

import geopandas as gpd
import pandas as pd
import pytest
from shapely.geometry import Point

from bike_safety_ca import config, demo
from bike_safety_ca.io import read_shapes
from bike_safety_ca.report import crashes as crash_table
from bike_safety_ca.site import new_city

ROOT = Path(__file__).resolve().parents[1]
DEMO = ROOT / "config" / "demo_claremont.yaml"


@pytest.fixture(scope="module")
def demo_city(tmp_path_factory: pytest.TempPathFactory) -> Path:
    """The demo city's tables (real streets, made-up crashes); returns its processed folder."""
    out = tmp_path_factory.mktemp("demo")
    demo.build(config.load(DEMO), out)
    return out / "processed"


def _points(points: list[tuple[float, float]]) -> gpd.GeoDataFrame:
    return gpd.GeoDataFrame(
        geometry=[Point(lon, lat) for lat, lon in points], crs="EPSG:4326"
    ).to_crs("EPSG:26910")


def test_the_framing_takes_the_maps_cyclist_crashes_inside_the_configured_limit(
    demo_city: Path,
) -> None:
    settings = config.load(DEMO)  # EPSG:26911, with its own city_limit_file
    found = new_city.city_crashes(settings, demo_city / "crashes", demo_city)
    assert settings.city_limit_file is not None and settings.area_file is not None
    limit = read_shapes(settings.city_limit_file).to_crs(settings.crs).union_all()
    area = read_shapes(settings.area_file).to_crs(settings.crs).union_all()
    every = crash_table.load(demo_city / "crashes", settings, area)
    cyclists = crash_table.cyclists(every)
    assert len(found) == int(cyclists.within(limit).sum()) > 50
    assert found.group.isin(crash_table.CYCLISTS).all()
    assert found.year.ge(settings.first_year).all()
    assert len(every) > len(cyclists) > len(found)  # other crashes, and cyclists outside, left out


def test_the_framing_is_centred_on_the_crashes() -> None:
    grid = [(37.30 + i / 2000, -122.10 + j / 2000) for i in range(1, 100) for j in range(1, 100)]
    lat, lon, n = new_city.print_centre(_points(grid))
    assert n == len(grid)
    assert lat == pytest.approx(37.325, abs=1e-3)
    assert lon == pytest.approx(-122.075, abs=1e-3)


def test_a_few_far_off_crashes_do_not_move_the_framing() -> None:
    near = [(37.40 + i / 10000, -122.00 + i / 10000) for i in range(200)]
    lat, lon, _ = new_city.print_centre(_points([*near, (37.59, -121.81)]))
    assert lat == pytest.approx(37.41, abs=1e-3)
    assert lon == pytest.approx(-121.99, abs=1e-3)


def test_no_crash_in_the_city_is_an_error() -> None:
    with pytest.raises(ValueError, match="no cyclist crashes"):
        new_city.print_centre(_points([]))


def test_the_weight_is_how_far_estimates_move_towards_the_counts() -> None:
    background = pd.Series([1.0, 2.0, 0.5, 3.0, 1.2])
    observed = pd.Series([5.0, 0.0, 4.5, 3.2, 1.0])
    ranking = pd.DataFrame(
        {
            "background_bike_crashes": background,
            "observed_bike_crashes": observed,
            "expected_bike_crashes": background + 0.25 * (observed - background),
        }
    )
    # The last two corners differ from their background by under half a crash and are skipped.
    ranking.loc[3, "expected_bike_crashes"] = 99.0
    assert new_city.own_count_weight(ranking) == pytest.approx(0.25)


def test_a_ranking_with_no_background_has_no_weight() -> None:
    blend = pd.DataFrame(
        {
            "background_bike_crashes": [None, None],
            "observed_bike_crashes": [3, 0],
            "expected_bike_crashes": [None, None],
        }
    )
    assert new_city.own_count_weight(blend) is None


@pytest.mark.parametrize(
    ("text", "counts"),
    [
        ("1,203 of the 1,250 crashes that match the filters are in view. 900 at", (1203, 1250)),
        ("1 of the 3 crashes that match the filters is in view.", (1, 3)),
        ("1 of the 1 crash that matches the filters is in view.", (1, 1)),
        ("0 of the 0 crashes that match the filters are in view.", (0, 0)),
        ("12 of the 40 crashes that\nmatch the  filters are\nin view.", (12, 40)),
        ("no count here", None),
    ],
)
def test_the_print_count_is_read_from_the_map_text(
    text: str, counts: tuple[int, int] | None
) -> None:
    assert new_city.print_coverage(text) == counts


def _export(folder: Path, layers: list[str], credits: list[str], **more: str) -> Path:
    folder.mkdir()
    (folder / "site.json").write_text(
        json.dumps({"crash_layers": layers, "credits": credits, **more})
    )
    return folder


def test_route_exports_need_crash_layers_and_the_current_credit(tmp_path: Path) -> None:
    now = "Crash forecast: the crash model on bikesafetyca.org, a made-up layer."
    streets = "Streets: OpenStreetMap contributors"
    ready = _export(tmp_path / "ready", ["forecast", "recorded"], [streets, now])
    old = _export(tmp_path / "old", ["forecast"], [streets, "Crash forecast: bike-safety-ca, x"])
    bare = _export(tmp_path / "bare", [], [streets, now])
    # The wording elsewhere in the file is not a credit.
    elsewhere = _export(
        tmp_path / "elsewhere", ["forecast"], [streets], study=f"Missing citation: {now}"
    )
    assert new_city.routes_problems(ready) == []
    assert new_city.routes_problems(old) == ["crash credits still say 'bike-safety-ca, '"]
    assert new_city.routes_problems(bare) == ["no crash_layers"]
    assert new_city.routes_problems(elsewhere) == [
        "no credit names 'the crash model on bikesafetyca.org'"
    ]
    missing = tmp_path / "missing" / "site.json"
    assert new_city.routes_problems(missing.parent) == [f"{missing} is missing"]


def test_the_command_prints_the_figures(
    demo_city: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    out = tmp_path / "out"
    (out / "ranking").mkdir(parents=True)
    pd.DataFrame(
        {
            "background_bike_crashes": [1.0],
            "observed_bike_crashes": [3.0],
            "expected_bike_crashes": [1.5],
            "method": ["street-length model"],
            "fallback_reason": [None],
        }
    ).to_csv(out / new_city.RANKING, index=False)
    export = _export(tmp_path / "export", ["forecast"], ["Crash forecast: bike-safety-ca, x"])
    arguments = ["--config", str(DEMO), "--processed", str(demo_city), "--out", str(out)]

    assert new_city.main([*arguments, "--routes", str(export)]) == 1
    printed = capsys.readouterr().out
    assert "cyclist crashes on the map inside the city limit" in printed
    assert "{name: city}" in printed
    assert "no count found in city.pdf" in printed
    assert "own-count weight: 0.250" in printed
    assert "crash credits still say" in printed


def test_the_command_names_a_fallback_ranking_and_goes_on(
    demo_city: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    out = tmp_path / "out"
    (out / "ranking").mkdir(parents=True)
    pd.DataFrame(
        {
            "background_bike_crashes": [None],
            "observed_bike_crashes": [2],
            "expected_bike_crashes": [None],
            "method": ["hand-built blend"],
            "fallback_reason": ["too few crashes"],
        }
    ).to_csv(out / new_city.RANKING, index=False)
    export = _export(
        tmp_path / "export", ["forecast"], ["Crash forecast: the crash model on bikesafetyca.org"]
    )
    arguments = ["--config", str(DEMO), "--processed", str(demo_city), "--out", str(out)]

    assert new_city.main([*arguments, "--routes", str(export)]) == 0
    printed = capsys.readouterr().out
    assert "own-count weight: none; the ranking has no background: hand-built blend" in printed
    assert "(too few crashes)" in printed
    assert "ready" in printed


@pytest.mark.parametrize(
    ("sentence", "said"),
    [
        ("0 of the 0 crashes that match the filters are in view.", "no crash matches"),
        (
            "40 of the 50 crashes that match the filters are in view.",
            "not every crash is on the map",
        ),
        ("1 of the 1 crash that matches the filters is in view.", "1 of 1 crashes in view (100%)"),
    ],
)
def test_the_command_reads_the_city_print(
    demo_city: Path,
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
    monkeypatch: pytest.MonkeyPatch,
    sentence: str,
    said: str,
) -> None:
    monkeypatch.setattr(new_city, "_pdf_text", lambda pdf: f"Cyclist crashes\n{sentence}")
    arguments = ["--config", str(DEMO), "--processed", str(demo_city), "--out", str(tmp_path)]
    assert new_city.main(arguments) == 1  # no ranking yet
    assert said in capsys.readouterr().out


def test_a_fitted_ranking_with_no_corner_far_from_its_background_says_so(
    demo_city: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    out = tmp_path / "out"
    (out / "ranking").mkdir(parents=True)
    pd.DataFrame(
        {
            "background_bike_crashes": [1.2],
            "observed_bike_crashes": [1],
            "expected_bike_crashes": [1.15],
            "method": ["street-length model"],
            "fallback_reason": [None],
        }
    ).to_csv(out / new_city.RANKING, index=False)
    arguments = ["--config", str(DEMO), "--processed", str(demo_city), "--out", str(out)]
    assert new_city.main(arguments) == 0
    printed = capsys.readouterr().out
    assert "no corner's count differs from its background by more than half a crash" in printed
    assert "has no background" not in printed
