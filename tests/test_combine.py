from __future__ import annotations

import json
import logging
from pathlib import Path

import geopandas as gpd
import pandas as pd
import pytest
from shapely.geometry import Point

from bike_safety_ca.crashes import combine
from bike_safety_ca.io import write_dual


def _county(folder: Path, ids: list[int], crs: str = "EPSG:26910", extra: bool = False) -> Path:
    folder.mkdir(parents=True)
    points = [Point(500_000 + i, 4_100_000) for i in ids]
    crashes = gpd.GeoDataFrame({"merged_id": ids}, geometry=points, crs=26910).to_crs(crs)
    write_dual(crashes, folder, "crashes_merged", crs)
    pd.DataFrame({"merged_id": ids, "party": 1}).to_parquet(folder / "parties_merged.parquet")
    pd.DataFrame({"ccrs_collision_id": [i * 100 for i in ids]}).to_parquet(
        folder / "ccrs_crashes.parquet"
    )
    if extra:
        pd.DataFrame({"x": [1]}).to_parquet(folder / "only_here.parquet")
    return folder


def test_two_counties_are_joined_table_by_table(
    tmp_path: Path, caplog: pytest.LogCaptureFixture
) -> None:
    a = _county(tmp_path / "a", [1, 2, 3], extra=True)
    # PAM-01: the other county written in another local system, under its own names.
    b = _county(tmp_path / "b", [10, 11], crs="EPSG:26911")
    out = tmp_path / "out"
    with caplog.at_level(logging.WARNING):
        counts = combine.combine([a, b], out)
    assert counts["crashes_merged_26910.parquet"] == [3, 2]
    assert counts["crashes_merged_4326.parquet"] == [3, 2]
    assert counts["parties_merged.parquet"] == [3, 2]
    crashes = gpd.read_parquet(out / "crashes_merged_26910.parquet")
    assert crashes.crs is not None and crashes.crs.to_epsg() == 26910
    assert crashes.merged_id.tolist() == [1, 2, 3, 10, 11]
    assert crashes.geometry.x.iloc[-1] == pytest.approx(500_011, abs=0.01)
    assert not (out / "crashes_merged_26911.parquet").exists()
    assert len(pd.read_parquet(out / "parties_merged.parquet")) == 5
    # A table missing from one folder is left out, and named.
    assert not (out / "only_here.parquet").exists()
    assert "only_here is not in every folder" in caplog.text
    assert json.loads((out / "combine_manifest.json").read_text())["folders"] == [str(a), str(b)]


def test_overlapping_folders_are_refused(tmp_path: Path) -> None:
    a = _county(tmp_path / "a", [1, 2])
    b = _county(tmp_path / "b", [2, 3])
    with pytest.raises(ValueError, match="1 crashes are in more than one folder"):
        combine.combine([a, b], tmp_path / "out")


def test_one_folder_or_writing_over_an_input_is_refused(tmp_path: Path) -> None:
    a = _county(tmp_path / "a", [1])
    b = _county(tmp_path / "b", [2])
    with pytest.raises(ValueError, match="two folders"):
        combine.combine([a], tmp_path / "out")
    with pytest.raises(ValueError, match="folder of their own"):
        combine.combine([a, b], a)
    (tmp_path / "empty").mkdir()
    with pytest.raises(ValueError, match="no tables in"):
        combine.combine([a, tmp_path / "empty"], tmp_path / "out")


def test_a_ccrs_crash_in_both_folders_is_refused(tmp_path: Path) -> None:
    # PAM-03: distinct merged ids, one CCRS crash in both.
    a = _county(tmp_path / "a", [1, 2])
    b = _county(tmp_path / "b", [3, 4])
    pd.DataFrame({"ccrs_collision_id": [100, 999]}).to_parquet(b / "ccrs_crashes.parquet")
    with pytest.raises(ValueError, match="ccrs_crashes.parquet: 1 crashes"):
        combine.combine([a, b], tmp_path / "out")


def test_a_failed_join_leaves_nothing_and_a_used_folder_is_refused(tmp_path: Path) -> None:
    # PAM-02: a join that fails writes nothing; an earlier result is never written over.
    a = _county(tmp_path / "a", [1, 2])
    b = _county(tmp_path / "b", [2, 3])
    out = tmp_path / "out"
    with pytest.raises(ValueError, match="overlap"):
        combine.combine([a, b], out)
    assert not out.exists() and not list(tmp_path.glob("out.partial*"))
    c = _county(tmp_path / "c", [7])
    combine.combine([a, c], out)
    with pytest.raises(ValueError, match="not empty"):
        combine.combine([a, c], out)


def test_a_folder_named_like_the_staging_folder_is_left_alone(tmp_path: Path) -> None:
    # PAM-04: an input called "<out>.partial" is read, never removed.
    a = _county(tmp_path / "a", [1])
    b = _county(tmp_path / "out.partial", [2])
    combine.combine([a, b], tmp_path / "out")
    assert (b / "crashes_merged_26910.parquet").exists()
    assert len(pd.read_parquet(tmp_path / "out" / "parties_merged.parquet")) == 2


def test_a_join_that_cannot_move_into_place_leaves_no_staging_folder(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    # PAM-05: another run fills the output first; this run removes only its own copy.
    a = _county(tmp_path / "a", [1])
    b = _county(tmp_path / "b", [2])
    out = tmp_path / "out"

    def taken(self: Path, target: Path) -> Path:
        raise OSError("output taken")

    monkeypatch.setattr(Path, "rename", taken)
    with pytest.raises(OSError, match="output taken"):
        combine.combine([a, b], out)
    assert not list(tmp_path.glob("out.partial*"))
