"""The cities named across the city line (made-up places and corners)."""

import csv
import dataclasses
import json
import sys
from pathlib import Path

import geopandas as gpd
import pytest
from shapely.geometry import box

from bike_safety_ca import config as settings
from bike_safety_ca.model import __main__ as command
from bike_safety_ca.model import line_names, ranking

ROOT = Path(__file__).resolve().parents[1]
HOME = dataclasses.replace(settings.load(ROOT / "config" / "demo_claremont.yaml"), city="Hometown")


def _places(folder: Path) -> Path:
    """Hometown and Westfield meet at 117.70 W; nothing is east of Hometown."""
    towns = {
        "Hometown": box(-117.70, 34.0, -117.60, 34.1),
        "Westfield": box(-117.8, 34, -117.7, 34.1),
    }
    path = folder / "places.geojson"
    gpd.GeoDataFrame(
        {"NAME": list(towns), "LSAD": ["25", "25"], "STATEFP": ["06", "06"]},
        geometry=list(towns.values()), crs=4326,
    ).to_file(path)  # fmt: skip
    return path


@pytest.mark.parametrize("file", ["intersection_ranking", "intersection_ranking_walking"])
def test_a_corner_on_the_line_gets_its_neighbour_s_name(tmp_path: Path, file: str) -> None:
    corners = [("1", -117.7001, "True"), ("2", -117.65, "False"), ("3", -117.6001, "True")]
    rows = [
        {"intersection": n, "on_city_line": on, "shared_with": "", "score": "1.50",
         "longitude": str(x), "latitude": "34.05"}
        for n, x, on in corners
    ]  # fmt: skip
    held = tmp_path / "held"
    held.mkdir()
    with (held / f"{file}.csv").open("w", newline="") as out:
        writer = csv.DictWriter(out, list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    features = [{"properties": {"intersection": int(n), "shared_with": ""}} for n, *_ in corners]
    (held / f"{file}.geojson").write_text(json.dumps({"features": features}))
    new = tmp_path / "new"
    places = _places(tmp_path)
    assert line_names.name(held / f"{file}.csv", new, HOME, places) == (2, 1)
    with (new / f"{file}.csv").open(newline="") as made:
        got = list(csv.DictReader(made))
    assert got == [rows[0] | {"shared_with": "Westfield"}, *rows[1:]]
    shapes = json.loads((new / f"{file}.geojson").read_text())["features"]
    assert [f["properties"]["shared_with"] for f in shapes] == ["Westfield", "", ""]
    with pytest.raises(FileExistsError):
        line_names.name(held / f"{file}.csv", new, HOME, places)


@pytest.mark.parametrize(("exact", "named"), [(True, 1), (False, 0)])
def test_the_corner_s_own_point_decides_at_the_30_m_limit(
    tmp_path: Path, exact: bool, named: int
) -> None:
    """The CSV's six decimals put this corner just past the limit, its GeoJSON inside it."""
    held = tmp_path / "intersection_ranking.csv"
    held.write_text(
        "intersection,on_city_line,shared_with,longitude,latitude\n1,True,,-117.699675,34.01\n"
    )
    if exact:
        corner = {
            "properties": {"intersection": 1, "shared_with": ""},
            "geometry": {"type": "Point", "coordinates": [-117.6996754, 34.01]},
        }
        held.with_suffix(".geojson").write_text(json.dumps({"features": [corner]}))
    assert line_names.name(held, tmp_path / "new", HOME, _places(tmp_path)) == (1, named)


def test_a_folder_with_no_ranking_is_an_error(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(line_names.census, "names", lambda: {"places": "places"})
    (tmp_path / "places.zip").touch()
    demo = str(ROOT / "config" / "demo_claremont.yaml")
    for folder in (tmp_path / "missing", tmp_path):
        argv = ["line_names", "--config", demo, "--ranking", str(folder)]
        argv += ["--boundaries", str(tmp_path), "--out", str(tmp_path / "new")]
        monkeypatch.setattr(sys, "argv", argv)
        with pytest.raises(SystemExit, match=f"no intersection_ranking.*{folder}$"):
            line_names.main()


def test_a_ranking_is_not_made_without_the_place_outlines_unless_asked(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    here = {"ways": tmp_path, "area": tmp_path, "city_limit": tmp_path}
    monkeypatch.setattr(ranking, "inputs", lambda *_: here)

    given: list[object] = []

    def stop(*args: object) -> None:
        given.append(args[7])
        raise ranking.RankingError("ranked")

    monkeypatch.setattr(ranking, "rank", stop)
    argv = ["model", "--config", str(ROOT / "config" / "demo_claremont.yaml")]
    argv += ["--boundaries", str(tmp_path / "none")]
    monkeypatch.setattr(sys, "argv", argv)
    with pytest.raises(SystemExit, match="no neighbour's name. Give their folder"):
        command.main()
    monkeypatch.setattr(sys, "argv", [*argv, "--no-neighbours"])
    with pytest.raises(SystemExit, match="error: ranked"):
        command.main()
    assert "would have no neighbour's name" in capsys.readouterr().out
    # Outlines that are there are not read either.
    monkeypatch.setattr(command.census, "names", lambda: {"places": "places"})
    (tmp_path / "places.zip").touch()
    here_too = [*argv, "--boundaries", str(tmp_path)]
    for last in ([], ["--no-neighbours"]):
        monkeypatch.setattr(sys, "argv", [*here_too, *last])
        with pytest.raises(SystemExit, match="error: ranked"):
            command.main()
    assert given == [None, tmp_path / "places.zip", None]
