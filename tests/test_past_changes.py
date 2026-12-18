"""How past street changes have gone (``checks.past_changes``) and the full report's
section from it. Made-up corners and crashes only."""

from __future__ import annotations

from typing import Any

import pandas as pd
import pytest

from bike_safety_ca.actions import facts as F
from bike_safety_ca.checks import past_changes as pc
from bike_safety_ca.checks.before_after import month_number as m
from bike_safety_ca.site import city_report

FIRST, LAST = m("2015-01"), m("2026-09")


def _item(streets: list[str], at: tuple[float, float], *changes: dict[str, Any]) -> dict:
    return {"city": "town", "streets": streets, "at": list(at), "changes": list(changes)}


def _change(month: str, cutoff: str = "confirmed", label: str = "new lane") -> dict:
    return {"month": month, "cutoff": cutoff, "map_label": label, "source": "https://x.test/a"}


def _events(rows: list[tuple[Any, str, bool]]) -> pd.DataFrame:
    return pd.DataFrame(
        {
            "site": [r[0] for r in rows],
            "month": [m(r[1]) for r in rows],
            "bike": [r[2] for r in rows],
        }
    )


def test_corners_gather_confirmed_changes_by_intersection() -> None:
    items = [
        _item(["Elm Street", "Oak Avenue"], (1.0, 1.0), _change("2020-03")),
        # A second item at the same intersection joins it, in month order.
        _item(
            ["Elm Street", "Oak Avenue"],
            (1.0, 1.0001),
            _change("2019-05", label="paint"),
            _change("2022-01", cutoff="planned"),
        ),
        _item(["Pine Street", "Ash Way"], (5.0, 5.0), _change("2021-01")),  # no corner near
        _item(["Fir Street", "Ash Way"], (2.0, 2.0), _change("2021-01", cutoff="planned")),
        {**_item(["Main Street"], (1.0, 1.0), _change("2018-01")), "city": "elsewhere"},
    ]
    found, missed = pc.corners(items, "town", lambda lat, lon: None if lat > 4 else round(lat))
    assert missed == 1
    (corner,) = found
    assert corner["site"] == 1 and corner["name"] == "Elm Street at Oak Avenue"
    assert [c["month"] for c in corner["changes"]] == ["2019-05", "2020-03"]
    assert corner["changes"][0]["label"] == "paint"
    assert corner["planned"] == ["2022-01"]
    assert all("note_only" not in c for c in corner["changes"])


def test_corners_keep_a_note_only_setting_and_refuse_another() -> None:
    paint = {**_change("2020-03"), "note_only": "paint_only"}
    found, _ = pc.corners(
        [_item(["Elm Street", "Oak Avenue"], (1.0, 1.0), paint)], "town", lambda a, b: 1
    )
    assert found[0]["changes"][0]["note_only"] == "paint_only"
    odd = {**_change("2020-03"), "note_only": "partly"}
    with pytest.raises(ValueError, match="note_only"):
        pc.corners([_item(["Elm Street", "Oak Avenue"], (1.0, 1.0), odd)], "town", lambda a, b: 1)


def test_periods_count_before_the_first_change_and_since_the_last() -> None:
    corner = {
        "site": 7,
        "name": "Elm Street at Oak Avenue",
        "changes": [{"month": "2017-03", "label": "a", "source": ""}, {"month": "2020-06"}],
        "planned": [],
    }
    late = {**corner, "site": 8, "changes": [{"month": "2026-08", "label": "b", "source": ""}]}
    bike = _events(
        [
            (7, "2015-01", True),  # the records' first month: before
            (7, "2017-02", True),  # before
            (7, "2018-01", True),  # between the changes: neither
            (7, "2020-07", True),  # the month after the last change: neither
            (7, "2020-08", True),  # since
            (7, "2026-09", True),  # since
            (9, "2020-08", True),  # another corner
        ]
    )
    (one, two) = pc.periods([corner, late], bike, FIRST, LAST)
    # Only 26 months of records before March 2017.
    assert one["before"] == {"crashes": 2, "months": 26}
    assert one["since"] == {"crashes": 2, "months": LAST - m("2020-08") + 1}
    # Before is at most four years; since starts two months after the change, past the records.
    assert two["before"]["months"] == pc.BEFORE_MONTHS
    assert two["since"] is None


def _panel(n: int, before: int, after: int) -> tuple[list[dict], pd.DataFrame]:
    """``n`` corners changed in January 2020, each with ``before`` bike crashes a year
    in 2016-2019 and ``after`` in 2020-2023, and an unchanged corner with 100 bike and
    100 car crashes every year."""
    changed = [
        {"site": s, "name": f"corner {s}", "changes": [{"month": "2020-01"}], "planned": []}
        for s in range(n)
    ]
    rows: list[tuple[Any, str, bool]] = []
    for year in range(2015, 2026):
        for k in range(100):
            month = f"{year}-{k % 12 + 1:02d}"
            rows += [("unchanged", month, True), ("unchanged", month, False)]
        count = before if year < 2020 else after
        # March onwards, so year 0 (from March 2020) holds all of its year's crashes.
        rows += [(s, f"{year}-{k % 10 + 3:02d}", True) for s in range(n) for k in range(count)]
    return changed, _events(rows)


def test_profile_measures_against_the_unchanged_intersections() -> None:
    changed, events = _panel(3, before=2, after=1)
    found = pc.profile(changed, events, FIRST, LAST, minimum=3)
    assert found is not None and found["corners"] == 3
    # 3 corners x 2 crashes against 3 x 100 at the unchanged corner: 20 per 1,000.
    assert found["bike_before"] == 20.0
    # Year 0 runs March to December: each corner's 1 crash against the city's 82 then.
    assert found["years"][4] == {"year": 0, "bike": 12.195, "car": 0.0}
    assert found["car_before"] == 0.0 and found["later_work"] == 0
    # Fewer corners with every year than the least: no profile.
    assert pc.profile(changed, events, FIRST, LAST, minimum=4) is None
    # A corner changed too late for four years after is left out of it.
    late = [*changed, {"site": 9, "name": "late", "changes": [{"month": "2023-01"}]}]
    assert pc.profile(late, events, FIRST, LAST, minimum=3)["corners"] == 3  # type: ignore[index]


def _held(**past: Any) -> dict[str, Any]:
    corner = {
        "corner": "Elm Street at Oak Avenue",
        "changes": [{"month": "2020-03", "label": "New lane", "source": "https://x.test/a"}],
        "planned": [],
        "before": {"crashes": 8, "months": 48},
        "since": {"crashes": 2, "months": 20},
    }
    return {
        "past_changes": {
            "records_from": "2015-01",
            "records_through": "2026-09",
            "before_months": 48,
            "settle_months": 2,
            "rate_min": 10,
            "unplaced": 0,
            "sources": ["the city"],
            "corners": [corner],
            "profile": None,
        }
        | past
    }


def test_periods_keep_to_the_records_and_leave_out_flagged_years() -> None:
    def corner(month: str, site: int = 7) -> dict[str, Any]:
        return {"site": site, "name": "c", "changes": [{"month": month}], "planned": []}

    bike = _events([(7, "2016-03", True), (7, "2024-05", True), (7, "2025-05", True)])
    bike["agency"] = ["A", "A", "B"]
    early, late = pc.periods([corner("2014-01"), corner("2027-03")], bike, FIRST, LAST)
    # A change before the records: no before period, and since starts with the records.
    assert early["before"] is None
    assert early["since"] == {"crashes": 3, "months": LAST - FIRST + 1}
    # A change after them: before ends with the records, and no months since.
    assert late["before"] == {"crashes": 2, "months": m("2026-09") - m("2023-03") + 1}
    assert late["since"] is None
    # Agency A (most of the corner's crashes) changed its reporting in 2024: the year is
    # left out of the corner's periods and named, and so is A's flagged crash.
    (one,) = pc.periods([corner("2016-01")], bike, FIRST, LAST, {("A", 2024)})
    assert one["since"]["crashes"] == 2 and one["since"]["years_left_out"] == [2024]
    assert one["since"]["months"] == LAST - m("2016-03") + 1 - 12
    # Police records only ever miss crashes: the whole span's count is kept as a floor.
    assert one["since"]["at_least"] == {"crashes": 3, "months": LAST - m("2016-03") + 1}


def test_profile_weights_year_zero_and_keeps_empty_comparisons_apart() -> None:
    changed, events = _panel(10, before=2, after=1)
    # Year 0's ten months count as a year on both sides before pooling.
    after = pc.profile(changed, events, FIRST, LAST)["bike_after"]  # type: ignore[index]
    assert after == round(1000 * (10 * 1.2 + 30) / (10 * 82 * 1.2 + 3000), 3)
    # No car crashes at the unchanged corner: nothing to compare with, not zero.
    found = pc.profile(changed, events[events.bike], FIRST, LAST)
    assert found is not None and found["car_before"] is None
    assert all(y["car"] is None for y in found["years"])


def test_the_main_agency_is_chosen_from_the_crashes_kept() -> None:
    corner = {"site": 7, "name": "c", "changes": [{"month": "2020-01"}], "planned": []}
    # Three crashes by A in its flagged 2020 and two by B: B is the corner's agency.
    bike = _events([(7, "2020-05", True)] * 3 + [(7, "2018-05", True), (7, "2022-05", True)])
    bike["agency"] = ["A", "A", "A", "B", "B"]
    (one,) = pc.periods([corner], bike, FIRST, LAST, {("A", 2020)})
    assert "years_left_out" not in one["since"] and one["since"]["crashes"] == 1
    # Every month since left out: the years are kept, and no rate is given.
    flags = {("A", 2020), ("B", 2020)}
    (two,) = pc.periods([corner], bike, FIRST, m("2020-12"), flags)
    assert two["since"] == {
        "crashes": 0,
        "months": 0,
        "years_left_out": [2020],
        "at_least": {"crashes": 3, "months": 10},
    }
    # A city with no bike crashes and a flagged year still gives its periods.
    cars = _events([(7, "2018-05", False)])
    cars["agency"] = ["A"]
    found = pc.summary([corner], cars, FIRST, LAST, flagged={("A", 2020)})
    assert found["corners"][0]["before"]["crashes"] == 0


def test_the_records_start_at_the_configured_first_year() -> None:
    assert pc.start_month(pd.Timestamp("2013-01-04"), 2015) == m("2015-01")
    assert pc.start_month(pd.Timestamp("2016-03-02"), 2015) == m("2016-03")


def test_a_possible_fall_between_two_falls_is_left_out_too() -> None:
    table = pd.DataFrame(
        {
            "reporting_agency": ["A"] * 4 + ["B"] * 3 + ["C"] * 3,
            "year": [2023, 2024, 2025, 2026, 2024, 2025, 2026, 2024, 2025, 2026],
            "change": [None, "fall", "possible fall", "fall", "fall", "possible fall", None]
            + ["rise", "possible rise", "rise"],
        }
    )
    # B's possible fall has a certain fall on one side only, so it stays in.
    assert pc.between_falls(table) == {("A", 2025), ("C", 2025)}


def _line(**over: Any) -> dict[str, Any]:
    line = {
        "name": "Elm / Oak",
        "state": "noted",
        "reason": "no_lower",
        "month": "2022-05",
        "changes": [{"month": "2022-05", "label": "Protected bike lane on Elm Street"}],
        "word": "no clear change",
        "since_crashes": 5,
        "at_least": False,
        "before": 0.8,
        "after": 1.1,
        "by_share": True,
        "per_year_before": 2.0,
        "per_year_after": 2.5,
        "margin": 0.1,
        "history": [{"month": "2017-12", "before": {"per_year": 1.5}, "since": {"per_year": 0.4}}],
    }
    return line | over


# Words and figures that would read as a before-and-after finding (Geoff, 2026-12-18).
VERDICT = (
    "before,",
    "since.",
    "since,",
    "a year",
    "%",
    "so far",
    "Too soon",
    "too few",
    "stays on the list",
    "Not called fixed",
    "December 2017",
    "Lower share",
    "Fewer",
    "\u2192",
)


def _plain(text: str) -> None:
    for said in VERDICT:
        assert said not in text, said


def test_a_ranked_changed_corner_gets_only_a_dated_note() -> None:
    note = city_report._change_note(_line())
    assert note == (
        '<p class="change-note"><strong>Changed:</strong> Protected bike lane on Elm Street,'
        " May 2022.</p>"
    )
    paint = _line(
        reason="paint_only",
        changes=[{"month": "2022-05", "label": "Green paint", "note_only": "paint_only"}],
    )
    assert "Green paint, May 2022 (paint only).</p>" in city_report._change_note(paint)
    for reason in ("unmeasured", "ends_here", "paint_only"):
        _plain(city_report._change_note(_line(reason=reason, by_share=False)))
    assert city_report._change_note(_line(state="watching")) == ""
    many = city_report._change_notes({"corners": [{"name": "A / B", "change_note": _line()}] * 2})
    assert many.count("<strong>Changed at A / B:</strong>") == 2


def test_the_watching_section_lists_what_was_built_and_when_only() -> None:
    rows = [
        _line(name="Elm / Oak", state="watching", reason="too_soon", month="2025-08"),
        _line(name="Ash / Fir", state="watching", reason="fewer", word="fewer", after=0.2),
        _line(name="Bay / Fir", state="watching", reason="fewer", by_share=False),
    ]
    page = city_report._changed_watching({"changed_watching": rows})
    assert "<h2>Changed, still watching</h2>" in page
    assert "<th>Intersection</th><th>What was built, and when</th></tr>" in page
    assert "<tr><td>Ash / Fir</td><td>Protected bike lane on Elm Street, May 2022</td></tr>" in page
    assert "no crash counts before and since are given" in page
    _plain(page.replace("no crash counts before and since are given", ""))
    assert city_report._changed_watching({}) == ""


def test_a_changed_place_to_watch_gets_only_a_dated_note() -> None:
    for line in (
        _line(state="watching", reason="too_soon", month="2025-08"),
        _line(state="watching", reason="fewer", word="fewer"),
        _line(),
    ):
        said = city_report._watch_change(line)
        assert said.endswith("Protected bike lane on Elm Street, May 2022.</p>")
        _plain(said)


def test_the_report_has_no_section_on_how_past_changes_have_gone() -> None:
    assert not hasattr(city_report, "_past_changes")
    assert not hasattr(F, "past_changes")
