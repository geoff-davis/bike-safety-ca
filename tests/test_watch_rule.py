"""The watching rule for changed corners (Geoff, 2026-12-18), with made-up corners."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pandas as pd
import pytest

from bike_safety_ca.checks import rough_change as rc
from bike_safety_ca.report import changed

PHYSICAL = [{"month": "2005-01", "label": "Protected bike lane"}]


@pytest.mark.parametrize(
    ("changes", "age", "since", "expected"),
    [
        (
            [{"month": "2005-01", "note_only": "paint_only"}],
            10,
            (9, 0.5, 2.0),
            ("noted", "paint_only", False),
        ),
        (PHYSICAL, 47, (9, 0.5, 2.0), ("watching", "watch_years", True)),
        (PHYSICAL, 47, (0, 0.5, 2.0), ("watching", "watch_years", False)),
        (PHYSICAL, 47, None, ("watching", "watch_years", False)),
        (PHYSICAL, 48, None, ("watching", "no_record", False)),
        (PHYSICAL, 48, (9, 0.5, 2.0), ("noted", "listed_since", False)),
        (PHYSICAL, 48, (1, 0.5, 2.0), ("cleared", "not_since", False)),
    ],
)
def test_watch_follows_the_rule(
    changes: list[dict[str, Any]], age: int, since: Any, expected: tuple[str, str, bool]
) -> None:
    assert rc.watch(changes, age, since) == expected


def test_listed_since_needs_two_crashes_and_a_high_chance() -> None:
    assert rc.listed_since(6, 0.5, 2.0)
    assert not rc.listed_since(1, 0.01, 2.0)  # one crash never lists a corner
    assert not rc.listed_since(2, 5.0, 2.0)  # fewer than its background
    assert not rc.listed_since(5, 0.0, 2.0)  # no background, no test


def test_ranking_fit_recovers_the_prior_shape_by_place(tmp_path: Path) -> None:
    alpha, power = 2.0, 1.5
    bg = pd.Series([0.5, 1.0, 2.0, 4.0, 0.0])
    ob = pd.Series([3.0, 0.0, 5.0, 1.0, 0.0])
    k = bg ** (2 - power) / alpha
    eb = (bg * (ob + k) / (bg + k)).fillna(0.0)
    path = tmp_path / "ranking.csv"
    places = [(37.0 + i / 100, -122.0) for i in range(5)]
    pd.DataFrame(
        {
            "intersection": [901, 902, 903, 904, 905],  # not the sites' own numbers
            "latitude": [p[0] for p in places],
            "longitude": [p[1] for p in places],
            "background_bike_crashes": bg,
            "expected_bike_crashes": eb,
            "observed_bike_crashes": ob,
            "spread_power": power,
        }
    ).to_csv(path, index=False)
    fit = rc.ranking_fit(path)
    assert set(fit) == set(places[:4])  # no background, no fit
    for place, b in zip(places[:4], bg, strict=False):
        assert fit[place][0] == pytest.approx(b)
        assert fit[place][1] == pytest.approx(b ** (2 - power) / alpha)
        assert fit[place][2] == power
    assert rc.ranking_fit(tmp_path / "missing.csv") == {}

    # Matched to sites by place, in metres from a made-up projection.
    def to_xy(lat: float, lon: float) -> tuple[float, float]:
        return ((lon + 122.0) * 88_000.0, (lat - 37.0) * 111_000.0)

    sites = {"b": to_xy(*places[1]), "c": to_xy(*places[2]), "far": (5_000.0, 5_000.0)}
    assert rc.by_site(fit, sites, to_xy) == {"b": fit[places[1]], "c": fit[places[2]]}


def test_by_site_keeps_the_nearest_ranked_intersection_whatever_the_order() -> None:
    # WR-06: two ranked intersections within the radius of one site, 20 m and 0 m away:
    # the exact one is kept in either table order.
    def to_xy(lat: float, lon: float) -> tuple[float, float]:
        return ((lon + 122.0) * 88_000.0, (lat - 37.0) * 111_000.0)

    near, exact = (37.00018, -122.0), (37.0, -122.0)
    for order in ((near, exact), (exact, near)):
        fit = {k: ((20.0, 20.0, 1.0) if k == near else (1.0, 1.0, 1.0)) for k in order}
        assert rc.by_site(fit, {"x": to_xy(*exact)}, to_xy) == {"x": (1.0, 1.0, 1.0)}
    # A tie is broken by place, not by table order.
    a, b = (37.0001, -122.0), (36.9999, -122.0)
    for order in ((a, b), (b, a)):
        fit = {k: ((2.0, 2.0, 1.0) if k == a else (3.0, 3.0, 1.0)) for k in order}
        assert rc.by_site(fit, {"x": to_xy(37.0, -122.0)}, to_xy) == {"x": (3.0, 3.0, 1.0)}


def _events(rows: list[tuple[Any, ...]]) -> pd.DataFrame:
    return pd.DataFrame(rows, columns=["site", "month", "agency", "bike", "serious"])


def _city(since: list[int], serious: int | None = None) -> pd.DataFrame:
    rows = [(f"bg{m % 40}", m, "A", True, False) for m in range(120)]
    rows += [("x", m, "A", True, False) for m in range(0, 48, 4)]
    rows += [("x", m, "A", True, m == serious) for m in since]
    return _events(rows)


CORNER = [{"site": "x", "name": "X at Y", "changes": PHYSICAL, "planned": []}]


def _study(events: pd.DataFrame, **options: Any) -> dict[str, Any]:
    found = rc.study(events, CORNER, [], 0, 119, set(), drop=12, rho=0.0, **options)
    return found["corners"][0]


def test_study_decides_by_the_record_since_once_the_watching_years_are_over() -> None:
    fit = {"x": (1.0, 2.0, 1.0)}
    busy = _study(_city([70, 80, 90, 100, 110]), ranking=fit)
    assert (busy["state"], busy["reason"], busy["watch_years"]) == ("noted", "listed_since", 4)
    quiet = _study(_city([]), ranking=fit)
    assert (quiet["state"], quiet["reason"]) == (rc.CLEARED, "not_since")
    # Still inside a longer window: watched, flagged only when the record since passes.
    long = _study(_city([70, 80, 90, 100, 110]), ranking=fit, watch_months=120)
    assert (long["state"], long["still_seeing"]) == ("watching", True)
    assert _study(_city([]), ranking=fit, watch_months=120)["still_seeing"] is False
    # No fit for the corner: nothing to test it on, so it stays watched.
    assert _study(_city([]), ranking={})["reason"] == "no_record"


def test_the_record_since_keeps_the_whole_records_prior_shape() -> None:
    # The background is scaled to the months since; the prior shape is not.  How far a
    # corner's own rate sits from its background does not depend on how long it is
    # watched, and scaling the shape by the share (as before December 2026) widened the
    # prior for a short record, letting a quiet corner back on with too few crashes.
    captured: list[Any] = []
    real = rc.watch

    def spy(changes: Any, age: int, since: Any, watch_months: int = 48) -> Any:
        captured.append(since)
        return real(changes, age, since, watch_months)

    rc.watch = spy
    try:
        _study(_city([70, 80]), ranking={"x": (0.6, 1.0, 1.0)})
    finally:
        rc.watch = real
    ((n, background, shape),) = captured
    share = background / 0.6
    assert n == 2 and 0 < share < 1
    assert shape == 1.0
    # Scaled by the share, the same record would have passed; unscaled, it does not.
    assert rc.listed_since(n, background, 1.0 * share)
    assert not rc.listed_since(n, background, shape)


def test_serious_crashes_since_the_change_give_their_years() -> None:
    row = _study(_city([70, 80], serious=80), ranking={"x": (1.0, 2.0, 1.0)})
    assert row["serious_years"] == [2006]
    # A serious crash before the change is not "since".
    rows = [*_city([]).itertuples(index=False), ("x", 20, "A", True, True)]
    assert _study(_events(rows), ranking={})["serious_years"] == []
    # Events without the column (an older table) give none.
    events = _city([70]).drop(columns="serious")
    assert _study(events, ranking={})["serious_years"] == []


def _row(at: list[float], state: str, **over: Any) -> dict[str, Any]:
    return {
        "name": "Elm Street at Oak Avenue",
        "month": "2022-05",
        "changes": [{"month": "2022-05", "label": "Protected bike lane on Elm Street"}],
        "state": state,
        "reason": "x",
        "at": at,
    } | over


def test_cleared_corners_leave_the_list_with_no_mark() -> None:
    standouts = {
        "c": [
            {"c": 1, "n": "A / B", "lat": 37.0, "lon": -122.0},
            {"c": 2, "n": "C / D", "lat": 37.01, "lon": -122.0},
        ]
    }
    kept, marks = changed.split(standouts, [_row([37.0, -122.0], rc.CLEARED)])
    assert kept is not None
    assert [(c["c"], c["n"]) for c in kept["c"]] == [(1, "C / D")]
    assert marks == []
    table = pd.DataFrame({"latitude": [37.0, 37.01], "longitude": [-122.0, -122.0]})
    left = changed.unwatched(table, [_row([37.0, -122.0], rc.CLEARED)])
    assert left is not None and list(left.latitude) == [37.01]


def test_watching_note_carries_the_flag_and_the_serious_line_without_counts() -> None:
    said = changed.note(_row([0, 0], "watching", still_seeing=True, serious_years=[2024, 2025]))
    assert said == (
        "Changed, still watching: Protected bike lane on Elm Street, May 2022."
        " Off the ranked list for now. Still seeing crashes."
        " A serious crash was recorded here in 2024 and 2025."
    )
    plain = changed.note(_row([0, 0], "watching"))
    assert "Still seeing" not in plain and "serious" not in plain
    # A corner kept on the list says what was changed and when, as before.
    assert changed.note(_row([0, 0], "noted", serious_years=[2025])) == (
        "Changed: Protected bike lane on Elm Street, May 2022."
    )
    assert changed.serious({"serious_years": [2023, 2024, 2025]}) == (
        "A serious crash was recorded here in 2023, 2024 and 2025."
    )


def test_the_watching_table_shows_the_flag_and_the_window() -> None:
    from bike_safety_ca.site import city_report

    line = {
        "name": "Elm Street at Oak Avenue",
        "month": "2022-05",
        "changes": [{"month": "2022-05", "label": "Protected bike lane"}],
        "still_seeing": True,
        "serious_years": [2025],
        "watch_years": 4,
    }
    html = city_report._changed_watching({"changed_watching": [line]})
    assert "for four years after the change" in html
    assert "<strong>Still seeing crashes.</strong>" in html
    assert "A serious crash was recorded here in 2025." in html
    quiet = city_report._changed_watching(
        {"changed_watching": [line | {"still_seeing": False, "serious_years": []}]}
    )
    assert "Still seeing crashes.</strong>" not in quiet.split("</p>", 1)[1]
    assert "serious crash was recorded" not in quiet


def test_serious_years_keep_flagged_and_late_years() -> None:
    # WR-01: a serious crash in a year of flagged police reporting is still on record.
    events = _city([80], serious=80)
    flagged = {("A", 2006)}
    found = rc.study(events, CORNER, [], 0, 119, flagged, drop=12, rho=0.0, ranking={})
    assert found["corners"][0]["serious_years"] == [2006]
    # And one after the last complete month too.
    late = _events([*_city([]).itertuples(index=False), ("x", 130, "A", True, True)])
    assert _study(late, ranking={})["serious_years"] == [2010]


def test_negative_watching_years_are_refused() -> None:
    with pytest.raises(ValueError, match="watch_months"):
        rc.watch(PHYSICAL, 4, None, -12)
    with pytest.raises(ValueError, match="watch_months"):
        _study(_city([]), ranking={}, watch_months=-12)
    with pytest.raises(SystemExit):
        rc.main(["--config", "x", "--processed", "x", "--out", "x", "--watch-years", "-1"])


def test_the_writer_gets_the_flag_for_watched_corners_only() -> None:
    from bike_safety_ca.actions import narrative

    def note(state: str) -> dict[str, Any]:
        return {
            "name": "X",
            "state": state,
            "month": "2022-05",
            "changes": [],
            "still_seeing": True,
            "serious_years": [2025],
            "before": 3,
        }

    held = {
        "entries": [{"corners": [{"change_note": note("noted")}]}],
        "watch": [{"change_note": note("watching")}],
        "changed_watching": [note("watching")],
    }
    out = narrative._no_before_after(held)
    kept = out["entries"][0]["corners"][0]["change_note"]
    assert "still_seeing" not in kept and "serious_years" not in kept and "before" not in kept
    for watched in (out["watch"][0]["change_note"], out["changed_watching"][0]):
        assert watched["still_seeing"] is True and watched["serious_years"] == [2025]


def test_the_watching_intro_says_a_corner_without_a_record_stays() -> None:
    from bike_safety_ca.site import city_report

    html = city_report._changed_watching(
        {"changed_watching": [{"name": "X", "changes": [], "watch_years": 4}]}
    )
    assert "no usable record since the change yet stays here" in html
