"""The rough before/after screen, on made-up crashes."""

import json
import math
from typing import Any

import numpy as np
import pandas as pd
import pytest
from scipy.stats import betabinom, binom

from bike_safety_ca.checks import before_after as ba
from bike_safety_ca.checks import rough_change as rc


def test_binomial_when_no_scatter():
    assert np.allclose(rc.probabilities(7, 0.3, 0.0), binom.pmf(np.arange(8), 7, 0.3))


def test_beta_binomial_matches_scipy():
    rho, p = 0.1, 0.4
    s = (1 - rho) / rho
    assert np.allclose(
        rc.probabilities(9, p, rho), betabinom.pmf(np.arange(10), 9, p * s, (1 - p) * s)
    )


def test_tiny_scatter_matches_the_binomial():
    p = 44 / 46
    rho = 3.552713678800501e-17
    assert rc.tails(0, 1, p, rho)[0] == pytest.approx(2 / 46)
    assert np.allclose(rc.probabilities(40, 0.3, 1e-15), binom.pmf(np.arange(41), 40, 0.3))
    assert np.allclose(rc.probabilities(1, 0.3, 0.2), [0.7, 0.3])  # N = 1: Bernoulli for any rho


def test_study_with_near_zero_estimate_keeps_the_tail():
    rows = []
    for i in range(200):
        rows.append((f"u{i}", 12 * (i % 5) + 1, "A", True))
        rows.append((f"u{i}", 12 * ((i + int(i >= 40)) % 5) + 2, "A", True))
    rows.append(("x", 1, "A", True))
    rows += [("bg", m, "A", True) for m in (14, 26, 38, 50)]
    changed = [{"site": "x", "name": "X", "changes": [{"month": "2001-03"}], "planned": []}]
    found = rc.study(_events(rows), changed, [f"u{i}" for i in range(200)], 0, 59, set())
    row = found["corners"][0]
    assert found["scatter"] == pytest.approx(0.0, abs=1e-9)
    assert row["chance_this_low"] == pytest.approx(1 - row["share"], abs=1e-4)


def test_fewer_needs_six_crashes_before():
    # Four years before and three since, the same rate throughout: 0 since with 5
    # before is not unusual enough at 5%, with 6 before it is.
    p = 36 / 84
    assert rc.word(0, 5, p, 0.0) == rc.UNCLEAR
    assert rc.word(0, 6, p, 0.0) == rc.FEWER
    assert rc.word(9, 9, p, 0.0) == rc.MORE


def test_scatter_widens_the_range():
    p = 0.5
    assert rc.tails(2, 20, p, 0.1)[0] > rc.tails(2, 20, p, 0.0)[0]


def _found(result):
    assert result is not None
    return result


def test_split_leaves_out_gap_and_drop_months():
    months = np.arange(0, 48)
    weights = np.ones(48)
    crashes = np.array([5, 20, 23, 24, 25, 26, 40])
    # Change at month 24, 12 months before left out: before is 0..11, since is 26..47.
    since, total, share, before, after = _found(rc.split(crashes, months, weights, 24, drop=12))
    assert (since, total, before, after) == (2, 3, 12, 22)
    assert share == pytest.approx(22 / 34)
    assert _found(rc.split(crashes, months, weights, 24, drop=0))[:2] == (2, 5)


def test_split_weights_follow_the_city():
    months = np.arange(0, 24)
    weights = np.r_[np.ones(12), 3 * np.ones(12)]  # the city's crashes tripled in year two
    _, _, share, _, _ = _found(rc.split(np.array([1]), months, weights, 11, drop=0))
    # Before: months 0-10; since: 13-23 (the change month and the one after left out).
    assert share == pytest.approx(3 * 11 / (11 + 3 * 11))


def test_split_with_no_months_after():
    # No months after: the counts are kept, the share is undefined.
    assert rc.split(np.array([1, 9]), np.arange(10), np.ones(10), 9, drop=0) == (0, 1, None, 9, 0)


def test_split_rejects_negative_drop():
    with pytest.raises(ValueError):
        rc.split(np.array([1]), np.arange(10), np.ones(10), 5, drop=-1)


def test_kept_leaves_out_flagged_years():
    months = rc.kept("A", 0, 35, {("A", 2001), ("B", 2002)})
    assert list(months) == [*range(12), *range(24, 36)]


def test_agency_rates_per_observed_month():
    months = pd.Series([0, 1, 13, 14, 15])
    agencies = pd.Series(["A", "A", "A", "B", "B"])
    rates = rc.agency_rates(months, agencies, 0, 17)
    assert rates[("A", 2000)] == pytest.approx(2 / 12)
    assert rates[("A", 2001)] == pytest.approx(1 / 6)  # six months observed in 2001
    assert rates[("B", 2001)] == pytest.approx(2 / 6)


def test_scatter_near_zero_for_poisson_and_positive_for_swings():
    rng = np.random.default_rng(1)
    months = np.arange(120)
    weights = np.ones(120)

    def corners(swing):
        for _ in range(400):
            rate = rng.gamma(1 / swing, swing, 10) if swing else np.ones(10)
            counts = rng.poisson(0.6 * rate)
            yield np.repeat(np.arange(10) * 12, counts), months, weights

    calm, used = rc.scatter(corners(0))
    swinging, _ = rc.scatter(corners(1.0))
    assert used > 100
    assert calm < 0.03
    # Independent gamma swings of shape 1 in each of 10 years: given the total, the
    # years are Dirichlet-multinomial with alpha 1 each, so rho = 1 / (10 + 1).
    assert swinging == pytest.approx(1 / 11, abs=0.03)


def test_scatter_skips_single_crashes():
    rho, used = rc.scatter([(np.array([3]), np.arange(24), np.ones(24))])
    assert math.isnan(rho) and used == 0


def _events(rows):
    return pd.DataFrame(rows, columns=["site", "month", "agency", "bike"])


def test_study_reads_a_fall_and_respects_flags():
    rows = []
    # The city: steady bike crashes at background corners, one a month, agency A.
    for m in range(0, 120):
        rows.append((f"bg{m % 40}", m, "A", True))
    # The changed corner: 12 bike crashes before month 60, none after.
    rows += [("x", m, "A", True) for m in range(0, 48, 4)]
    events = _events(rows)
    changed = [{"site": "x", "name": "X at Y", "changes": [{"month": "2005-01"}], "planned": []}]
    found = rc.study(
        events, changed, [f"bg{i}" for i in range(40)], 0, 119, set(), drop=12, rho=0.0
    )
    row = found["corners"][0]
    assert row["since"] == 0 and row["total"] == 12
    assert row["word"] == rc.FEWER
    assert found["city"]["corners"] == 1 and found["city"]["since"] == 0
    # Flag the agency's years after the change: no months since, nothing to test.
    gone = {("A", y) for y in range(2005, 2010)}
    row = rc.study(events, changed, [], 0, 119, gone, drop=12, rho=0.0)["corners"][0]
    assert row["word"] == rc.NONE
    assert row["flagged_since"] == list(range(2005, 2010))


def test_study_too_soon_and_default_scatter():
    rows = [(f"bg{m % 10}", m, "A", True) for m in range(0, 60)]
    rows += [("x", m, "A", True) for m in (3, 10, 50)]
    changed = [{"site": "x", "name": "X", "changes": [{"month": "2003-06"}], "planned": []}]
    found = rc.study(_events(rows), changed, [f"bg{i}" for i in range(10)], 0, 59, set())
    assert found["corners"][0]["word"] == rc.SOON
    assert found["scatter"] == rc.DEFAULT_SCATTER
    assert found["scatter_from"].startswith("default")
    assert found["city"]["corners"] == 0


def test_city_line_adds_up():
    rows = [
        {"word": rc.UNCLEAR, "since": 3, "total": 10, "share": 0.4},
        {"word": rc.FEWER, "since": 1, "total": 10, "share": 0.5},
        {"word": rc.SOON, "since": 5, "total": 5, "share": 0.1},
    ]
    line = rc.city_line(rows, 0.0)
    assert (line["corners"], line["since"], line["expected"]) == (2, 4, 9.0)
    spread = 1.645 * math.sqrt(10 * 0.4 * 0.6 + 10 * 0.5 * 0.5)
    assert line["no_change_range90"] == [round(1 - spread / 9, 2), round(1 + spread / 9, 2)]


def test_city_line_range_never_below_zero():
    line = rc.city_line([{"word": rc.UNCLEAR, "since": 0, "total": 2, "share": 0.5}], 0.0)
    assert line["no_change_range90"][0] == 0.0


def test_city_line_uses_unrounded_shares():
    # Three background crashes in month 1, seven in month 48 and one at the corner in
    # month 48: p = 8/11, and the ratio is exactly 11/8.
    rows = [(f"bg{i}", 1, "A", True) for i in range(3)]
    rows += [(f"bg{i}", 48, "A", True) for i in range(7)]
    rows += [("x", 48, "A", True)]
    changed = [{"site": "x", "name": "X", "changes": [{"month": "2002-01"}], "planned": []}]
    found = rc.study(_events(rows), changed, [], 0, 59, set(), drop=12, rho=0.0)
    assert found["city"]["ratio"] == round(11 / 8, 2)


def test_probabilities_reject_bad_scatter():
    for rho in (1.0, 1.5, -0.1, float("nan")):
        with pytest.raises(ValueError):
            rc.probabilities(4, 0.5, rho)


def test_study_falls_back_when_the_estimate_is_out_of_range(monkeypatch):
    monkeypatch.setattr(rc, "scatter", lambda corners: (1.0, 500))
    rows = [(f"bg{m % 10}", m, "A", True) for m in range(60)] + [("x", 5, "A", True)]
    changed = [{"site": "x", "name": "X", "changes": [{"month": "2002-01"}], "planned": []}]
    found = rc.study(_events(rows), changed, ["bg1"], 0, 59, set())
    assert found["scatter"] == rc.DEFAULT_SCATTER
    assert "out of range" in found["scatter_from"]
    json.dumps(found, allow_nan=False)  # strict JSON: no NaN anywhere


def test_study_rejects_bad_settings():
    events = _events([("x", 1, "A", True)])
    with pytest.raises(ValueError):
        rc.study(events, [], [], 0, 59, set(), rho=1.0)
    with pytest.raises(ValueError):
        rc.study(events, [], [], 0, 59, set(), drop=-1)


def test_flagged_reports_neither_choose_the_agency_nor_count():
    # Agency B is flagged in 2003; its three reports at the corner then must not make
    # B the corner's agency, nor count as crashes since the change.
    rows = [(f"bg{m % 20}", m, "A", True) for m in range(60)]
    rows += [("x", 1, "A", True), ("x", 2, "A", True)]
    rows += [("x", 38, "B", True)] * 3
    changed = [{"site": "x", "name": "X", "changes": [{"month": "2002-01"}], "planned": []}]
    row = rc.study(_events(rows), changed, [], 0, 59, {("B", 2003)}, drop=0, rho=0.0)["corners"][0]
    assert (row["since"], row["total"]) == (0, 2)
    assert row["flagged_since"] == []


def test_nothing_to_test_keeps_the_counts():
    # A flagged in 2000: no baseline months, but the crash since is still counted.
    rows = [(f"bg{m % 20}", m, "A", True) for m in range(60)] + [("x", 40, "A", True)]
    changed = [{"site": "x", "name": "X", "changes": [{"month": "2001-06"}], "planned": []}]
    row = rc.study(_events(rows), changed, [], 0, 59, {("A", 2000)}, drop=12, rho=0.0)["corners"][0]
    assert row["word"] == rc.NONE
    assert (row["since"], row["total"], row["share"]) == (1, 1, None)


def test_crashes_in_months_without_weight_are_left_out():
    # Agency A recorded nothing anywhere in 2001 but this corner's crash: that year has
    # no weight for the background, and its months are left out with the crash.
    rows = [(f"bg{m % 20}", m, "A", True) for m in range(60) if m // 12 != 1]
    rows += [("x", 2, "A", True), ("x", 50, "A", True)]
    crashes_2001 = [("y", 14, "B", True)]  # another agency's crash in 2001
    changed = [{"site": "x", "name": "X", "changes": [{"month": "2003-01"}], "planned": []}]
    found = rc.study(_events(rows + crashes_2001), changed, [], 0, 59, set(), drop=0, rho=0.0)
    row = found["corners"][0]
    assert (row["since"], row["total"]) == (1, 2)
    assert row["months_before"] == 24  # 2000 and 2002; 2001 has no weight for A


def test_too_few_months_since_once_flagged_years_are_out_is_nothing_to_test():
    # Changed January 2003, records to December 2005, A flagged in 2004 and 2005: under
    # 12 months since are left, so no word, though the change is old enough for one.
    rows = [(f"bg{m % 20}", m, "A", True) for m in range(72)]
    rows += [("x", m, "A", True) for m in range(0, 36, 6)] + [("x", 40, "A", True)]
    changed = [{"site": "x", "name": "X", "changes": [{"month": "2003-01"}], "planned": []}]
    flagged = {("A", 2004), ("A", 2005)}
    row = rc.study(_events(rows), changed, [], 0, 71, flagged, drop=0, rho=0.0)["corners"][0]
    assert row["months_since"] < rc.MIN_SINCE and row["word"] == rc.NONE
    # The crash in May 2003 is in an unflagged year, so it still counts.
    assert row["expected"] is None and row["since"] == 1 and row["total"] == 7
    # Every year kept (the --keep-flagged reading): enough months, so a word.
    kept = rc.study(_events(rows), changed, [], 0, 71, set(), drop=0, rho=0.0)["corners"][0]
    assert kept["word"] != rc.NONE and kept["since"] == 1


def test_per_year_counts_the_change_month_as_since() -> None:
    months = np.arange(0, 48)
    crashes = np.array([1, 5, 23, 24, 30])
    rate = rc.per_year(crashes, months, 24)
    assert rate["before"] == {"crashes": 3, "months": 24, "per_year": 1.5}
    assert rate["since"] == {"crashes": 2, "months": 24, "per_year": 1.0}


def _rate(before: float | None, since: float | None) -> dict[str, dict[str, Any]]:
    def side(rate: float | None, months: int) -> dict[str, Any]:
        if rate is None:
            return {"per_year": None, "months": 0, "crashes": 0}
        return {"per_year": rate, "months": months, "crashes": rate * months / 12}

    return {"before": side(before, 40), "since": side(since, 30)}


def test_standing_follows_the_settled_rule() -> None:
    built = [{"month": "2020-05"}]
    assert rc.standing(built, _rate(1.0, 2.0), 12) == (rc.WATCHING, "too_soon")
    assert rc.standing(built, _rate(1.0, 0.5), 30) == (rc.WATCHING, "fewer")
    assert rc.standing(built, _rate(1.0, 1.0), 30) == (rc.NOTED, "no_lower")
    assert rc.standing(built, _rate(None, 1.0), 30) == (rc.NOTED, "unmeasured")
    # The two-year line itself: 24 months is old enough to read.
    assert rc.standing(built, _rate(1.0, 1.2), rc.TOO_SOON) == (rc.NOTED, "no_lower")


def test_note_only_changes_never_take_a_corner_off() -> None:
    paint = [{"month": "2025-01", "note_only": "paint_only"}]
    assert rc.standing(paint, _rate(2.0, 0.0), 3) == (rc.NOTED, "paint_only")
    # With a counted change too, the counted one decides.
    both = [*paint, {"month": "2025-06"}]
    assert rc.standing(both, _rate(2.0, 0.0), 3) == (rc.WATCHING, "too_soon")


def test_standing_by_share_and_with_too_few_months_since() -> None:
    built = [{"month": "2020-05"}]
    # Fewer a year, but a larger share of the city's (falling) bike crashes: stays.
    rate = {
        "before": {
            "per_year": 2.0,
            "share": 10.0,
            "months": 60,
            "crashes": 10,
            "agency_crashes": 10,
            "city": 1000,
        },
        "since": {
            "per_year": 1.0,
            "share": 12.0,
            "months": 30,
            "crashes": 3,
            "agency_crashes": 3,
            "city": 250,
        },
    }
    assert rc.standing(built, rate, 40, by_share=True) == (rc.NOTED, "no_lower")
    assert rc.standing(built, rate, 40) == (rc.WATCHING, "fewer")
    thin = {**rate, "since": {**rate["since"], "months": rc.MIN_SINCE - 1}}
    assert rc.standing(built, thin, 40) == (rc.NOTED, "unmeasured")


def test_per_year_gives_the_share_of_the_agency_crashes() -> None:
    months = np.arange(0, 48)
    rate = rc.per_year(np.array([1, 30]), months, 24, np.array([1, 2, 3, 4, 30, 31]))
    assert rate["before"]["share"] == 250.0 and rate["since"]["share"] == 500.0


def test_standing_compares_counts_not_rounded_rates() -> None:
    # 1 in 60 months and 1 in 61 both print as 0.2 a year: still fewer since (CS-01).
    rate = rc.per_year(np.array([5, 70]), np.arange(0, 121), 60)
    assert rate["before"]["per_year"] == rate["since"]["per_year"]
    assert rc.standing([{"month": "2020-01"}], rate, 61, margin=0) == (rc.WATCHING, "fewer")


def test_the_share_counts_only_the_same_agency_at_the_corner() -> None:
    # CS-02: crashes another agency reported at the corner do not raise its share.
    rate = rc.per_year(
        np.array([1, 2, 3, 48, 49, 50, 51]),
        np.arange(0, 96),
        48,
        np.arange(0, 96),
        np.array([1, 2, 3, 48]),
    )
    assert rate["before"]["agency_crashes"] == 3 and rate["since"]["agency_crashes"] == 1
    assert rc.standing([{"month": "2004-01"}], rate, 48, by_share=True) == (rc.WATCHING, "fewer")


def test_the_latest_physical_change_sets_the_clock_and_earlier_ones_are_history():
    # An old rebuild and a recent one at the same corner: the recent one is too soon to
    # tell; the old one is kept with its crashes a year around it, up to the recent one.
    # A later paint-only change does not reset the clock.
    rows = [(f"bg{m % 40}", m, "A", True) for m in range(0, 120)]
    rows += [("x", m, "A", True) for m in range(0, 12, 2)]  # 6 in the first year
    rows += [("x", m, "A", True) for m in range(12, 96, 12)]  # 7 over the next 7 years
    changes = [
        {"month": "2001-01", "label": "cycle track"},
        {"month": "2008-01", "label": "rebuild"},
        {"month": "2009-01", "label": "green paint", "note_only": "paint_only"},
    ]
    changed = [{"site": "x", "name": "X at Y", "changes": changes, "planned": []}]
    row = rc.study(_events(rows), changed, [], 0, 119, set(), drop=12, rho=0.0)["corners"][0]
    assert row["month"] == "2008-01"
    assert (row["state"], row["reason"]) == (rc.WATCHING, "too_soon")
    (old,) = row["history"]
    assert old["month"] == "2001-01"
    assert old["before"] == {"crashes": 6, "months": 12, "per_year": 6.0}
    assert old["since"] == {"crashes": 7, "months": 84, "per_year": 1.0}


def test_note_only_changes_never_reset_the_clock():
    # CS-10: a corner whose changes are all note-only is dated from the first, with no
    # history, however many there are.
    rows = [(f"bg{m % 40}", m, "A", True) for m in range(0, 120)]
    rows += [("x", m, "A", True) for m in range(0, 96, 8)]
    changes = [
        {"month": "2003-01", "label": "ends here", "note_only": "ends_here"},
        {"month": "2007-01", "label": "ends here too", "note_only": "ends_here"},
    ]
    changed = [{"site": "x", "name": "X at Y", "changes": changes, "planned": []}]
    row = rc.study(_events(rows), changed, [], 0, 119, set(), drop=12, rho=0.0)["corners"][0]
    assert row["month"] == "2003-01" and row["history"] == []


def _dates(per_month: dict[int, int]) -> pd.Series:
    """Made-up crash dates: ``per_month`` maps months since January 2000 to counts."""
    days = [
        pd.Timestamp(2000 + m // 12, m % 12 + 1, 1) for m, n in per_month.items() for _ in range(n)
    ]
    return pd.Series(pd.to_datetime(days))


def test_complete_through_drops_thin_months_at_the_end() -> None:
    months = dict.fromkeys(range(300, 330), 20)
    months.update({326: 15, 327: 10, 328: 4, 329: 1})
    assert ba.complete_through(ba.month_of(_dates(months)), 329) == 325


def test_complete_through_keeps_full_months_and_short_records() -> None:
    full = dict.fromkeys(range(300, 330), 20)
    assert ba.complete_through(ba.month_of(_dates(full)), 329) == 329
    short = dict.fromkeys(range(310, 330), 20) | {329: 1}
    assert ba.complete_through(ba.month_of(_dates(short)), 329) == 329


def test_complete_through_leaves_out_at_most_a_year() -> None:
    months = dict.fromkeys(range(290, 312), 20) | dict.fromkeys(range(312, 330), 2)
    assert ba.complete_through(ba.month_of(_dates(months)), 329) == 329 - ba.MAX_THIN


def test_complete_through_leaves_sparse_records_alone() -> None:
    months = dict.fromkeys(range(300, 330), 5) | {328: 0, 329: 1}
    assert ba.complete_through(ba.month_of(_dates(months)), 329) == 329


def test_a_share_only_a_hair_lower_stays_on_the_list() -> None:
    # One crash before and one since; the agency's total a little higher since: a share
    # about 1% lower is within the margin, so the corner stays (no lower).
    built = [{"month": "2020-01"}]
    rate = {
        "before": {"months": 60, "agency_crashes": 1, "city": 97},
        "since": {"months": 81, "agency_crashes": 1, "city": 98},
    }
    assert rc.standing(built, rate, 81, by_share=True) == (rc.NOTED, "no_lower")
    assert rc.standing(built, rate, 81, by_share=True, margin=0) == (rc.WATCHING, "fewer")
    # Lower by more than the margin (1 in 97 before, 1 in 120 since: about 19% lower).
    rate["since"]["city"] = 120
    assert rc.standing(built, rate, 81, by_share=True) == (rc.WATCHING, "fewer")


def test_a_fall_of_exactly_the_margin_is_not_more_than_it() -> None:
    # 3 of 27 before, 9 of 90 since: the share falls by exactly 10% (SE-05).
    built = [{"month": "2020-01"}]
    rate = {
        "before": {"months": 48, "agency_crashes": 3, "city": 27},
        "since": {"months": 48, "agency_crashes": 9, "city": 90},
    }
    assert rc.standing(built, rate, 48, by_share=True) == (rc.NOTED, "no_lower")
    rate["since"]["city"] = 91  # a hair more than 10% lower
    assert rc.standing(built, rate, 48, by_share=True) == (rc.WATCHING, "fewer")


def test_a_margin_outside_zero_to_one_is_refused(tmp_path) -> None:
    import pytest

    rate = {"before": {"months": 48, "crashes": 1}, "since": {"months": 48, "crashes": 1}}
    for bad in (-0.1, 1.0, float("nan"), float("inf")):
        with pytest.raises(ValueError, match="margin"):
            rc.standing([{"month": "2020-01"}], rate, 48, margin=bad)
    with pytest.raises(SystemExit):
        rc.main(
            [
                "--config",
                "x.yaml",
                "--processed",
                str(tmp_path),
                "--out",
                str(tmp_path),
                "--margin",
                "-0.1",
            ]
        )
