"""The demo city's made-up pedestrian crashes, for a config with ``walking: true``."""

import dataclasses
from pathlib import Path

import geopandas as gpd
import pandas as pd
import pytest

from bike_safety_ca import config, demo

SETTINGS = config.load(Path(__file__).parents[1] / "config" / "demo_claremont.yaml")


@pytest.fixture(scope="module")
def tables(tmp_path_factory: pytest.TempPathFactory) -> dict[bool, dict[str, Path]]:
    """The demo's tables without walking and with it."""
    return {
        walking: demo.build(
            dataclasses.replace(SETTINGS, walking=walking), tmp_path_factory.mktemp("demo")
        )
        for walking in (False, True)
    }


def test_walking_adds_pedestrian_crashes_and_leaves_the_rest(
    tables: dict[bool, dict[str, Path]],
) -> None:
    assert "nearby" in tables[True] and "nearby" not in tables[False]
    plain, both = (gpd.read_parquet(tables[w]["crashes"]) for w in (False, True))
    assert not plain.ped_involved.any()
    old, new = both[~both.ped_involved], both[both.ped_involved]
    # The demo's own crashes are the same, in the same order, with or without walking.
    pd.testing.assert_frame_equal(
        pd.DataFrame(old[plain.columns]).reset_index(drop=True), pd.DataFrame(plain)
    )
    assert len(new) > 100 and not new.bike_involved.any()
    assert both.merged_id.is_unique and new.merged_id.str.startswith(demo.PREFIX).all()
    # A crash moved to another day stays in its year and its month's form of record.
    assert (new.collision_date.dt.year == new.year).all()
    late = new.collision_date >= pd.Timestamp(demo.CCRS_ONLY_FROM)
    assert late.any() and (new.CASE_ID.isna() == late).all()


def test_each_pedestrian_crash_has_a_driver_and_a_person_on_foot(
    tables: dict[bool, dict[str, Path]],
) -> None:
    crashes = gpd.read_parquet(tables[True]["crashes"])
    parties = pd.read_parquet(tables[True]["parties"])
    on_foot = crashes[crashes.ped_involved]
    theirs = parties[parties.CASE_ID.isin(on_foot.merged_id)]
    kinds = theirs.groupby("CASE_ID").PARTY_TYPE.agg(lambda p: "".join(sorted(p)))
    assert len(kinds) == len(on_foot) and kinds.eq("12").all()
