"""The per-corner before/after check, on made-up crashes."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
import pytest

from bike_safety_ca.checks import corner_change as cc
from bike_safety_ca.checks.before_after import month_number

MONTHS = 120  # ten years of made-up records


def city(
    seed: int = 7,
    rows: int = 20,
    columns: int = 30,
    later_factor: float = 1.0,
    changed: dict[int, tuple[int, float]] | None = None,
) -> tuple[pd.Index, dict[int, set[str]], pd.DataFrame]:
    """A grid of intersections with lasting rates that vary by street and by corner.

    ``later_factor`` multiplies every corner's rate from month 60 on (a city-wide
    trend); ``changed`` maps a corner to (month, factor): its rate times the factor
    from that month on."""
    rng = np.random.default_rng(seed)
    sites = pd.Index(range(rows * columns), name="site")
    streets = {s: {f"north {s // columns}", f"east {s % columns}"} for s in sites}
    row_effect = rng.gamma(2.0, 0.5, rows)
    column_effect = rng.gamma(2.0, 0.5, columns)
    corner = rng.gamma(1.5, 1 / 1.5, len(sites))
    yearly = 0.25 * row_effect[sites // columns] * column_effect[sites % columns] * corner
    events = []
    for month in range(MONTHS):
        rate = yearly / 12 * (later_factor if month >= 60 else 1.0)
        for site, (start, factor) in (changed or {}).items():
            if month >= start:
                rate[site] *= factor
        for site, n in zip(sites, rng.poisson(rate), strict=True):
            events += [(site, month, "A", True)] * int(n)
        for site, n in zip(sites, rng.poisson(yearly * 6 / 12), strict=True):
            events += [(site, month, "A", False)] * int(n)
    frame = pd.DataFrame(events, columns=["site", "month", "agency", "bike"])
    return sites, streets, frame


def labels_with_no_change(later_factor: float) -> tuple[pd.DataFrame, list[float]]:
    """Pretend changes at the 30 corners with most crashes before month 60, in four
    made-up cities where nothing changed at any corner."""
    tables, indexes = [], []
    for seed in range(4):
        sites, streets, events = city(seed=seed, later_factor=later_factor)
        chosen = cc.placebo(events, sites, 60, 30)
        table, total, skipped = cc.run(events, sites, streets, chosen, set(), too_soon=0)
        assert not skipped and len(table) == 30
        tables.append(table)
        indexes.append(total["index"])
    return pd.concat(tables, ignore_index=True), indexes


@pytest.mark.parametrize("later_factor", [1.0, 2.0])
def test_corners_picked_for_their_record_mostly_show_no_change(later_factor: float) -> None:
    # The corners with most crashes before a pretend change, as a list picks them,
    # where nothing changed (and with a city-wide doubling, where everything rose):
    # their own past overstates what comes after (regression to the mean), and the
    # labels must not read that as the change working, nor a city-wide rise as a
    # change at the corner.  Each label is meant to come up about 1 time in 40.
    table, indexes = labels_with_no_change(later_factor)
    shares = table.label.value_counts(normalize=True)
    assert shares.get(cc.FEWER, 0) <= 0.07
    assert shares.get(cc.MORE, 0) <= 0.07
    # The plain comparison with each corner's own past expects far more than came.
    assert table.naive_expected.sum() > 1.2 * table["after"].sum()
    assert 0.75 < float(np.mean(indexes)) < 1.25


def test_many_pretend_changes_do_not_bend_the_trend() -> None:
    # Half the city's corners, those with most crashes before: the trend still comes
    # from every other intersection, not from the quiet half left over, whose
    # crashes rise back toward the usual afterwards.
    sites, streets, events = city()
    chosen = cc.placebo(events, sites, 60, 300)
    table, total, _ = cc.run(events, sites, streets, chosen, set(), too_soon=0)
    assert (table.naive_expected / table.before).max() < 1.3  # equal periods, flat trend
    assert 0.8 < total["index"] < 1.2


def test_a_real_fall_at_busy_corners_reads_as_fewer() -> None:
    first, _, events = city()
    busiest = cc.placebo(events, first, 60, 8)
    changed = {c.site: (60, 0.1) for c in busiest}
    sites, streets, events = city(changed=changed)
    table, total, _ = cc.run(events, sites, streets, busiest, set(), too_soon=0)
    # One corner's few crashes often cannot show even a 90% fall: the pooled figure can.
    assert table.label.eq(cc.FEWER).sum() >= 3
    assert table.label.ne(cc.MORE).all()
    assert total["index"] < 0.4


def test_the_pooled_figure_takes_only_changes_with_enough_months_since() -> None:
    sites, streets, events = city()
    early = cc.placebo(events, sites, 60, 3)
    late = [cc.Change(f"late {c.name}", c.site, MONTHS - 20) for c in early]
    table, total, _ = cc.run(events, sites, streets, early + late, set())
    assert table.estimated.all() and len(table) == 6
    assert total["places"] == 3
    assert total["after"] == table[table.months_after >= cc.TOO_SOON]["after"].sum()


def test_the_trend_can_come_from_a_chosen_group_of_corners() -> None:
    # Only the first row's corners rise after month 60: a trend taken from them
    # expects more since than one from the whole city, and the corner itself
    # never sets its own trend.
    sites, streets, events = city()
    rising = events.site.lt(30) & events.month.ge(60)
    events = pd.concat([events, events[rising & events.bike]], ignore_index=True)
    chosen = cc.placebo(events, sites, 60, 5)
    everywhere, _, _ = cc.run(events, sites, streets, chosen, set(), too_soon=0)
    same, _, _ = cc.run(events, sites, streets, chosen, set(), too_soon=0, comparison=sites)
    pd.testing.assert_frame_equal(everywhere, same)
    group, _, _ = cc.run(events, sites, streets, chosen, set(), too_soon=0, comparison=sites[:30])
    assert (group.expected > everywhere.expected).all()
    alone = cc.Change("alone", 0, 60)
    with pytest.raises(ValueError, match="elsewhere"):
        cc.study(events, sites, streets, alone, MONTHS - 2, set(), "A", comparison=sites[:1])


def test_too_soon_until_the_months_are_there() -> None:
    sites, streets, events = city()
    chosen = cc.placebo(events, sites, MONTHS - 20, 5)
    table, _, _ = cc.run(events, sites, streets, chosen, set())
    assert table.label.eq(cc.SOON).all()
    assert (table.months_after < cc.TOO_SOON).all()
    # The counts and the expected count are still given.
    assert table.expected.gt(0).all()


@pytest.mark.parametrize(
    ("after", "label"),
    [(0, cc.FEWER), (10, cc.UNCLEAR), (30, cc.MORE)],
)
def test_the_label_follows_the_one_in_forty_rule(after: int, label: str) -> None:
    # A corner like its neighbours (10 expected before, 10 recorded) over equal
    # periods with a flat trend: about 10 are expected since.
    found = cc.verdict(
        after=after,
        background=10.0,
        before=10,
        shape=5.0,
        ref_before=2000,
        ref_after=2000,
        months_after=60,
        draws=50_000,
    )
    assert found["label"] == label
    assert found["expected"] == pytest.approx(10.0, rel=0.05)
    assert found["range_low"] < 10 < found["range_high"]


def test_a_corner_s_own_past_is_blended_with_corners_like_it() -> None:
    # Ten crashes where corners like it have two: the blend sits between them.
    found = cc.verdict(
        after=0, background=2.0, before=10, shape=2.0, ref_before=100, ref_after=100,
        months_after=60, draws=20_000,
    )  # fmt: skip
    assert 2.0 < found["blend"] < 10.0
    assert found["naive_expected"] == pytest.approx(10.0)


def test_changes_from_file_takes_confirmed_changes_only() -> None:
    items: list[dict[str, Any]] = [
        {
            "city": "exampleton",
            "streets": ["Main Street", "Oak Avenue"],
            "at": [37.0, -122.0],
            "changes": [
                {"month": "2021-03", "cutoff": "confirmed", "map_label": "Bike lanes"},
                {"month": "2022-08", "cutoff": "planned", "likely_done_by": "2022-12"},
                {"month": "2024-05", "cutoff": "confirmed", "map_label": "Signal"},
            ],
        },
        {"city": "exampleton", "streets": ["Elm Street"], "notes": [{"text": "x"}]},
        {"city": "elsewhere", "streets": ["X"], "at": [0, 0], "changes": [{"month": "2021-01"}]},
    ]
    found = cc.changes_from_file(items, "exampleton")
    assert [(m, u) for _, m, u, _ in found] == [
        (month_number("2021-03"), month_number("2024-05")),
        (month_number("2024-05"), None),
    ]
    assert found[0][0] == "Main Street / Oak Avenue: Bike lanes"
    assert found[0][3] == (37.0, -122.0)


def test_flagged_agency_years_are_left_out_of_both_periods() -> None:
    sites, streets, events = city()
    chosen = cc.placebo(events, sites, 60, 3)
    # Months 0-119 are 2000-2009; flag 2001 (before) and 2007 (after).
    flagged = {("A", 2001), ("A", 2007)}
    table, _, _ = cc.run(events, sites, streets, chosen, flagged, too_soon=0)
    plain, _, _ = cc.run(events, sites, streets, chosen, set(), too_soon=0)
    assert (table.months_before == plain.months_before - 12).all()
    assert (table.months_after == plain.months_after - 12).all()


def test_the_corner_s_agency_sets_the_trend() -> None:
    sites, streets, events = city()
    chosen = cc.placebo(events, sites, 60, 1)[0]
    # Another agency reports a burst of crashes elsewhere after the change: it is
    # not the corner's agency, so the trend, and the expected count, do not move.
    burst = pd.DataFrame(
        {"site": sites[-50:].repeat(20), "month": 100, "agency": "B", "bike": True}
    )
    before, _, _ = cc.run(events, sites, streets, [chosen], set(), too_soon=0)
    after, _, _ = cc.run(
        pd.concat([events, burst], ignore_index=True), sites, streets, [chosen], set(), too_soon=0
    )
    assert after.agency.iloc[0] == "A"
    assert after.expected.iloc[0] == pytest.approx(before.expected.iloc[0], rel=0.1)


def test_a_short_before_period_is_skipped() -> None:
    sites, streets, events = city()
    change = cc.Change("early", int(sites[0]), 6)
    table, total, skipped = cc.run(events, sites, streets, [change], set())
    assert table.empty and skipped and skipped[0].startswith("early")
    assert "index" not in total


def test_nearest_site_within_the_radius() -> None:
    points = pd.DataFrame({"x": [0.0, 100.0], "y": [0.0, 0.0]}, index=["a", "b"])
    assert cc.nearest_site(points, 95.0, 5.0) == "b"
    assert cc.nearest_site(points, 50.0, 0.0, radius=30.0) is None


def test_the_agency_comes_from_the_corner_s_own_periods() -> None:
    sites, streets, events = city()
    busiest = cc.placebo(events, sites, 60, 1)[0]
    change = cc.Change("x", busiest.site, 60, until=100)
    # Another agency's crashes at the corner after the next change, and in the gap
    # month, are outside both periods: they cannot choose the agency.
    extra = pd.DataFrame({"site": busiest.site, "month": [110] * 100 + [60] * 50, "agency": "B"})
    more = pd.concat([events, extra.assign(bike=True)], ignore_index=True)
    table, _, _ = cc.run(more, sites, streets, [change], set(), too_soon=0)
    assert table.agency.iloc[0] == "A"


def test_crashes_in_a_flagged_agency_year_cannot_move_the_label() -> None:
    sites, streets, events = city()
    busiest = cc.placebo(events, sites, 60, 1)
    extra = pd.DataFrame({"site": busiest[0].site, "month": [90] * 12, "agency": "B"})
    more = pd.concat([events, extra.assign(bike=True)], ignore_index=True)
    plain, _, _ = cc.run(events, sites, streets, busiest, {("B", 2007)}, too_soon=0)
    table, _, _ = cc.run(more, sites, streets, busiest, {("B", 2007)}, too_soon=0)
    assert table["after"].iloc[0] == plain["after"].iloc[0]
    assert table.label.iloc[0] == plain.label.iloc[0]


def test_no_months_since_gives_no_estimate_and_no_pooled_index() -> None:
    sites, streets, events = city()
    late = cc.placebo(events, sites, 118, 2)
    table, total, _ = cc.run(events, sites, streets, late, set(), too_soon=0)
    assert table.months_after.eq(0).all() and table.label.eq(cc.SOON).all()
    assert not table.estimated.any() and table.expected.isna().all()
    assert "index" not in total
    # A change after the last month counts only the months there are.
    future = [cc.Change("future", late[0].site, 150)]
    table, _, _ = cc.run(events, sites, streets, future, set(), too_soon=0)
    assert table.months_before.iloc[0] <= MONTHS - 1


def test_too_few_crashes_elsewhere_to_carry_the_trend() -> None:
    # Before: the change is skipped.  Since: no estimate, "too soon to tell".
    sites = pd.Index(range(6), name="site")
    streets = {s: {f"north {s // 3}", f"east {s % 3}"} for s in sites}
    rows = [(0, m, "A", True) for m in range(0, 48, 4)] + [(1, 5, "A", True)] * 3
    events = pd.DataFrame(
        rows + [(5, 100, "A", False)], columns=["site", "month", "agency", "bike"]
    )
    _, _, skipped = cc.run(events, sites, streets, [cc.Change("x", 0, 30)], set())
    assert skipped and "fewer than 20" in skipped[0]
    found = cc.verdict(1, 1.0, 1, 1.0, 100, 5, 48)
    assert found["label"] == cc.SOON and not found["estimated"]


def test_no_bike_crash_to_choose_an_agency_by_is_skipped() -> None:
    sites = pd.Index(range(4), name="site")
    streets = {s: {"main"} for s in sites}
    events = pd.DataFrame({"site": 0, "month": range(0, 60), "agency": "A", "bike": False})
    _, _, skipped = cc.run(events, sites, streets, [cc.Change("x", 0, 30)], set())
    assert skipped and "agency" in skipped[0]


def test_pretend_corners_are_ranked_by_the_crashes_counted() -> None:
    # Crashes in a flagged agency-year, and in the latest month, do not pick corners.
    sites, streets, events = city()
    plain = cc.placebo(events, sites, 60, 3, {("B", 2002)})
    extra = pd.DataFrame({"site": 599, "month": [30] * 100, "agency": "B", "bike": True})
    latest = pd.DataFrame({"site": 598, "month": [MONTHS - 1] * 100, "agency": "A", "bike": True})
    more = pd.concat([events, extra, latest], ignore_index=True)
    assert cc.placebo(more, sites, 200, 3, {("B", 2002)}) == cc.placebo(
        events, sites, 200, 3, {("B", 2002)}
    )
    assert cc.placebo(more, sites, 60, 3, {("B", 2002)}) == plain


def test_the_sf_quick_build_list_is_confirmed_and_sourced() -> None:
    import yaml

    items = yaml.safe_load(Path("config/streets/sf_quick_builds.yaml").read_text())
    assert items and all(item["city"] == "san-francisco" for item in items)
    for item in items:
        assert len(item["streets"]) == 2 and len(item["at"]) == 2
        for change in item["changes"]:
            assert change["cutoff"] == "confirmed" and change["source"].startswith("https://")
            assert 2016 <= int(str(change["month"])[:4]) <= 2023
    found = cc.changes_from_file(items, "san-francisco")
    assert len(found) == sum(len(item["changes"]) for item in items)
    # Corners a later project reaches are left out (their periods would end early).
    pairs = {tuple(item["streets"]) for item in items}
    assert ("Market Street", "Franklin Street") not in pairs
    assert ("Market Street", "Sansome Street") not in pairs
    # The 2019 Valencia pilot's period at 15th Street ends at the 2023 rebuild there.
    pilot = [f for f in found if f[0].startswith("Valencia Street / 15th Street")]
    assert [(m, u) for _, m, u, _ in pilot] == [
        (month_number("2019-02"), month_number("2023-08")),
        (month_number("2023-08"), None),
    ]


def test_the_lists_with_el_camino_real_and_later_sf_projects_load() -> None:
    """Each list loads under its city's name, San Francisco's second list starts where
    the quick-build list stops, and El Camino Real has one date in all four cities."""
    import yaml

    from bike_safety_ca.report import events

    folder = Path("config/streets")
    lists = {
        "San Francisco": "san_francisco_changes.yaml",
        "Mountain View": "mountain_view_changes.yaml",
        "Menlo Park": "menlo_park_changes.yaml",
        "Palo Alto": "palo_alto_changes.yaml",
        "Los Altos": "changes.yaml",
    }
    for city_name, name in lists.items():
        items = yaml.safe_load((folder / name).read_text())
        slug = events.city_id(city_name)
        changes = [c for item in items if item["city"] == slug for c in item.get("changes", [])]
        assert changes and len(events.load(folder / name, city=city_name)) == len(changes)
        if city_name == "San Francisco":
            # Later than the quick-build list, but for three projects that list lacks.
            early = {str(c["map_label"]).split(" (")[0] for c in changes if c["month"] < "2022-07"}
            assert early == {
                "2nd Street", "4th Street at Berry: no left turn northbound", "Divisadero Street"
            }  # fmt: skip
            continue
        rebuilt = [c for c in changes if c["map_label"].startswith("El Camino Real rebuilt")]
        assert rebuilt and {str(c["month"]) for c in rebuilt} == {"2025-10"}


def test_a_corner_in_both_sf_lists_has_each_change_once() -> None:
    """Valencia at 15th is in both San Francisco lists, with each change in one of them,
    and no other change is in both."""
    import yaml

    from bike_safety_ca.checks import past_changes
    from bike_safety_ca.report import changed, events

    folder = Path("config/streets")
    here = (37.76655, -122.42207)
    items = [
        item
        for name in ("sf_quick_builds.yaml", "san_francisco_changes.yaml")
        for item in yaml.safe_load((folder / name).read_text())
        if tuple(item["at"]) == here
    ]
    assert len(items) == 2
    found, missed = past_changes.corners(items, "san-francisco", lambda lat, lon: 1)
    assert missed == 0 and len(found) == 1
    assert [(c["month"], c.get("note_only")) for c in found[0]["changes"]] == [
        ("2019-02", None),
        ("2023-08", None),
        ("2025-05", "ends_here"),
    ]
    assert changed.note({"state": "watching", **found[0]}).count("August 2023") == 1
    listed = events.load(folder / "san_francisco_changes.yaml", city="San Francisco")
    assert [e.start[:7] for e in listed if (e.lat, e.lon) == here] == ["2025-05"]
    held = [
        {
            (tuple(item["at"]), str(c["month"]), c["label"])
            for item in yaml.safe_load((folder / name).read_text())
            for c in item.get("changes", [])
        }
        for name in ("sf_quick_builds.yaml", "san_francisco_changes.yaml")
    ]
    assert not held[0] & held[1]
