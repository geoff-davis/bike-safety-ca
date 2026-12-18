"""How past street changes have gone (``checks.past_changes``) and the full report's
section from it. Made-up corners and crashes only."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pandas as pd
import pytest

from bike_safety_ca.actions import facts as F
from bike_safety_ca.checks import past_changes as pc
from bike_safety_ca.checks.before_after import month_number as m
from bike_safety_ca.site import build, city_report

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


def test_the_section_gives_rates_only_where_the_counts_bear_them() -> None:
    page = city_report._past_changes(_held())
    assert "<h2>How past changes have gone</h2>" in page
    assert "<td>2.0 (8 in 4 years)</td><td>1.2 (2 in 20 months)</td>" in page
    assert "One corner has a confirmed change so far, in 2020." in page
    fewer = _held(rate_min=11)
    assert "<td>8 in 4 years</td><td>2 in 20 months</td>" in city_report._past_changes(fewer)
    # No months since yet: plain counts, whatever the threshold.
    soon = _held(rate_min=1)
    soon["past_changes"]["corners"][0] |= {"since": None, "planned": ["2021-01"]}
    page = city_report._past_changes(soon)
    assert "<td>8 in 4 years</td><td>no months yet</td>" in page
    assert "Also planned: Jan 2021; not confirmed as finished" in page
    assert "falls in the period since" not in page
    # Without the comparison, no claim that citywide changes cancel.
    assert "cancels out" not in page and "set against the rest of the city" in page
    # A before period the records do not reach.
    gone = _held()
    gone["past_changes"]["corners"][0] |= {"before": None}
    assert "<td>no records</td><td>2 in 20 months</td>" in city_report._past_changes(gone)
    # Years left out for a reporting change are named.
    left = _held()
    left["past_changes"]["corners"][0]["since"] |= {"years_left_out": [2024, 2026]}
    assert "2 in 20 months, leaving out 2024 and 2026" in city_report._past_changes(left)
    # No verdict on any corner.
    assert not any(
        w in page for w in ("fewer than expected", "more than expected", "no clear change")
    )
    assert city_report._past_changes({"past_changes": None}) == ""
    assert city_report._past_changes({}) == ""


def test_the_section_pools_the_corners_with_every_year(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(city_report, "SHOW_PROFILE", True)
    years = [
        {"year": t, "bike": b, "car": 0.7}
        for t, b in zip(range(-4, 5), [1.3, 1.6, 1.4, 1.6, 1.2, 1.2, 1.1, 1.1, 1.3], strict=True)
    ]
    profile = {
        "corners": 12,
        "later_work": 2,
        "years": years,
        "bike_before": 1.5,
        "bike_after": 1.15,
        "car_before": 0.7,
        "car_after": 0.7,
    }
    many = _held(profile=profile)
    rows = many["past_changes"]["corners"]
    many["past_changes"]["corners"] = [
        {**rows[0], "corner": f"Corner {k}", "before": {"crashes": k, "months": 48}}
        for k in range(12)
    ]
    page = city_report._past_changes(many)
    assert "At the 12 with enough records, bike injury crashes were 23% lower" in page
    # The plain finding leads; the per-1,000 figures come after, in the method paragraph.
    first = page[page.index("<p>The listed changes") :]
    first = first[: first.index("</p>")]
    assert "compared with the rest of the city" in first
    assert "1,000" not in first
    assert "How this is measured" in page
    assert "with records from four years before their first change" in page
    assert "cancels out in the comparison" in page
    assert "between 0.70 and 0.70 per 1,000" in page
    # The bike figure rose before the changes: the after years set against the first.
    assert "Set against that earlier year alone, the four years after were 12% lower." in page
    assert '<svg class="past-chart"' in page
    assert "2 of these corners had later listed work" in page
    # The ten with most crashes before in the table, the other two under a summary.
    assert "<summary>The other 2 changed corners</summary>" in page
    assert page.index("Corner 11") < page.index("Corner 2") < page.index("<details")
    assert page.index("Corner 1<") > page.index("<details")
    assert "similar corners with no change can rise or fall as much" in page
    assert "past-note" not in page
    # The city's own note, as text, under the chart.
    many["past_changes"]["note"] = "Most are <downtown> & changed in 2020."
    noted = city_report._past_changes(many)
    shown = '<p class="past-note">Most are &lt;downtown&gt; &amp; changed in 2020.</p>'
    assert shown in noted
    assert noted.index('<svg class="past-chart"') < noted.index(shown)
    # Off by default, as in every city now: no chart and no pooled figure, the counts and
    # the note kept.
    monkeypatch.undo()
    assert city_report.SHOW_PROFILE is False
    plain = city_report._past_changes(many)
    assert "past-chart" not in plain and "23% lower" not in plain
    assert "12 corners have a confirmed change so far" in plain
    assert "similar corners with no change can rise or fall as much" in plain
    assert shown in plain and "Corner 11" in plain


def test_facts_carry_the_summary_from_the_output_folder(tmp_path: Path) -> None:
    city = build.City("town", "Town", "county", tmp_path, "town", "town")
    assert F.past_changes(city) is None
    (tmp_path / F.PAST_CHANGES).write_text(json.dumps(_held()["past_changes"]))
    assert F.past_changes(city) == _held()["past_changes"]
    noted = build.City("town", "Town", "county", tmp_path, "town", "town", past_note="Why.")
    assert F.past_changes(noted) == {**_held()["past_changes"], "note": "Why."}
    (tmp_path / F.PAST_CHANGES).write_text(json.dumps({"corners": []}))
    assert F.past_changes(city) is None
    assert F.past_changes(noted) is None


def test_a_city_config_note_is_text_and_reaches_the_site_city(tmp_path: Path) -> None:
    from bike_safety_ca.config import past_note_of

    config = tmp_path / "town.yaml"
    config.write_text("past_changes_note: >-\n  Most changes were\n  made in 2020.\n")
    assert past_note_of(config) == "Most changes were made in 2020."
    config.write_text("city: Town\n")
    assert past_note_of(config) == ""
    config.write_text("past_changes_note: [a list]\n")
    with pytest.raises(ValueError, match="past_changes_note: must be text"):
        past_note_of(config)
    cities = tmp_path / "cities.yaml"
    config.write_text("past_changes_note: Most changes were made in 2020.\n")
    folder = tmp_path / "out"
    folder.mkdir()
    cities.write_text(
        "title: T\nintro: I\nstate_reports: []\ncounties:\n  - {id: c, name: C County}\n"
        "cities:\n  - {id: town, name: Town, county: c, folder: out, files: town,"
        " summary: town, config: town.yaml}\n"
    )
    assert build.load(cities, tmp_path).cities[0].past_note == "Most changes were made in 2020."
    assert pc.FILE == F.PAST_CHANGES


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
    # A zero baseline is shown as numbers, never as a percentage change.
    zero = dict(found, bike_before=0.0, bike_after=10.0)
    told = city_report._change_profile(zero, 10, "in 2020")
    assert "can't be given as a change" in told and "%" not in told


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
    held = _held()
    held["past_changes"]["corners"][0] |= {"since": two["since"]}
    shown = city_report._past_changes(held)
    assert "<td>at least 3 in 10 months<span" in shown
    assert "police reporting in 2020 was flagged as unusual" in shown
    assert "a count on record is a floor" in shown
    del two["since"]["at_least"]  # a file written before floors were kept
    held["past_changes"]["corners"][0] |= {"since": two["since"]}
    shown = city_report._past_changes(held)
    assert "<td>none counted: 2020 left out</td>" in shown
    assert "a count on record is a floor" not in shown
    # A city with no bike crashes and a flagged year still gives its periods.
    cars = _events([(7, "2018-05", False)])
    cars["agency"] = ["A"]
    found = pc.summary([corner], cars, FIRST, LAST, flagged={("A", 2020)})
    assert found["corners"][0]["before"]["crashes"] == 0


def test_the_records_start_at_the_configured_first_year() -> None:
    assert pc.start_month(pd.Timestamp("2013-01-04"), 2015) == m("2015-01")
    assert pc.start_month(pd.Timestamp("2016-03-02"), 2015) == m("2016-03")


def test_a_year_with_nothing_to_compare_with_breaks_the_line() -> None:
    years = [{"year": t, "bike": None if t == 0 else 1.0, "car": 0.5} for t in range(-4, 5)]
    profile = {"years": years, "bike_before": 1.0, "car_before": 0.5}
    chart = city_report._change_chart(profile)
    assert chart.count('class="bike"') == 2 and chart.count('class="car"') == 1
    # The run-up is described only when every year before is held.
    years[1]["bike"] = None
    told = city_report._change_profile(
        {**profile, "corners": 10, "bike_after": 0.5, "years": years}, 10, "in 2020"
    )
    assert "three years just before" not in told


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


def test_a_count_over_flagged_years_is_given_as_a_floor_without_a_verdict() -> None:
    record: dict[str, Any] = {
        "corner": "c",
        "changes": [{"month": "2023-08", "label": "redesign", "source": ""}],
        "planned": [],
        "before": {"crashes": 2, "months": 48},
        "since": {
            "crashes": 0,
            "months": 3,
            "years_left_out": [2024, 2025, 2026],
            "at_least": {"crashes": 2, "months": 37},
        },
    }
    row = city_report._change_row(record, 10)
    assert "<td>at least 2 in 37 months<span" in row
    assert "police reporting in 2024, 2025 and 2026 was flagged as unusual" in row
    # Whatever the counts, the records are not said to be missing, and no direction is
    # read from a floor.
    record["since"] = {
        "crashes": 0,
        "months": 0,
        "years_left_out": [2024],
        "at_least": {"crashes": 30, "months": 12},
    }
    row = city_report._change_row(record, 10)
    assert "at least 30 in 12 months" in row
    assert not any(w in row for w in ("incomplete", "missing", "rule out", "rise", "drop"))
    # With a rate, the rate leaves the flagged years out and the floor follows it.
    record["before"] = {"crashes": 12, "months": 48}
    record["since"] = {
        "crashes": 6,
        "months": 24,
        "years_left_out": [2024],
        "at_least": {"crashes": 9, "months": 36},
    }
    row = city_report._change_row(record, 10)
    assert "3.0 (6 in 2 years, leaving out 2024)" in row
    assert "at least 9 in 3 years on record" in row
    record["since"]["at_least"] = {"crashes": 9, "months": 30}
    assert "at least 9 in 30 months on record" in city_report._change_row(record, 10)


def _line(**over: Any) -> dict[str, Any]:
    line = {
        "state": "noted",
        "reason": "no_lower",
        "month": "2022-05",
        "changes": [{"month": "2022-05", "label": "Protected bike lane on Elm Street"}],
        "word": "no clear change",
        "since_crashes": 5,
        "at_least": False,
        "before": 0.8,
        "after": 1.1,
    }
    return line | over


def test_a_ranked_changed_corner_gets_a_dated_note() -> None:
    note = city_report._change_note(_line())
    assert "Protected bike lane on Elm Street, May 2022" in note
    assert "About 0.8 bike crashes a year before, about 1.1 since." in note
    # The rough test's count is over other months than the decision, so it is not said.
    assert "expect" not in note
    assert "Bike crashes a year have not been lower since" in note
    share = city_report._change_note(_line(by_share=True, before=12.0, after=15.0, margin=0.2))
    assert (
        "share of the police's bike crashes in the city, which decides, was 1.2% before, 1.5% since"
        in share
    )
    assert "share of the police's bike crashes has not fallen by more than 20% since" in share
    assert "bike crashes a year" not in share
    paint = _line(
        reason="paint_only",
        changes=[{"month": "2022-05", "label": "Green paint", "note_only": "paint_only"}],
        word="fewer",
    )
    note = city_report._change_note(paint)
    assert "(paint only)" in note and "paint only, so the corner stays" in note
    assert "expect" not in note  # a "fewer" word is not said of a corner that stays
    floor = city_report._change_note(_line(at_least=True))
    assert "at least 1.1 since" in floor
    assert city_report._change_note(_line(state="watching")) == ""


def test_the_watching_section_says_too_soon_and_fewer_so_far() -> None:
    rows = [
        _line(name="Elm / Oak", state="watching", reason="too_soon", month="2025-08"),
        _line(name="Ash / Fir", state="watching", reason="fewer", word="fewer", after=0.2),
        _line(name="Bay / Fir", state="watching", reason="fewer", word="no clear change"),
    ]
    page = city_report._changed_watching({"changed_watching": rows})
    assert "<h2>Changed, still watching</h2>" in page
    assert "Too soon to tell; check again from Aug 2027" in page
    assert "<td>0.8 → 0.2</td><td>Fewer so far</td>" in page
    assert "Fewer so far, but too few crashes to tell" in page
    # A city judged by crashes a year says so, and says nothing of shares.
    assert "The figures are bike crashes a year." in page
    assert "Here the figures are" not in page
    share = _line(name="Elm / Ash", state="watching", reason="fewer", by_share=True)
    share |= {"before": 12.0, "after": 6.0, "word": "fewer"}
    shared = city_report._changed_watching({"changed_watching": [share]})
    assert "1.2% → 0.6% of the police's bike crashes" in shared
    assert "Each corner is judged by its share of the bike crashes recorded by the police" in shared
    assert "Lower share so far" in shared
    # A share city with only a corner too soon to judge (its share rose): the section
    # says too soon, and claims neither missing reports nor a lower share.
    soon = _line(name="Elm / Ash", state="watching", reason="too_soon", by_share=True)
    soon |= {"before": 16.0, "after": 143.0, "month": "2025-01"}
    page = city_report._changed_watching({"changed_watching": [soon]})
    assert "Too soon to tell" in page
    assert "went missing" not in page and "lower share" not in page.lower()
    assert city_report._changed_watching({}) == ""


def test_a_changed_place_to_watch_says_what_is_known_so_far() -> None:
    soon = city_report._watch_change(_line(state="watching", reason="too_soon", month="2025-08"))
    assert "Too soon to tell; check again from Aug 2027." in soon
    fewer = city_report._watch_change(_line(state="watching", reason="fewer", word="fewer"))
    assert "About 0.8 bike crashes a year before, about 1.1 since. Fewer so far." in fewer
    assert "Not called fixed" in fewer
    assert "stays on the list" in city_report._watch_change(_line())


def test_a_lower_share_is_said_as_a_lower_share() -> None:
    # CS-03: by share, a falling share with rising counts is "Lower share", not "Fewer",
    # under a heading that is not "Bike crashes a year".
    row = _line(name="Elm / Ash", state="watching", reason="fewer", by_share=True)
    row |= {"before": 58.8, "after": 20.4, "word": "no clear change"}
    page = city_report._changed_watching({"changed_watching": [row]})
    assert "5.9% → 2% of the police's bike crashes" in page
    assert "Lower share so far, but too few crashes to tell" in page
    assert "Fewer" not in page and "<th>Before → since</th>" in page
    assert "Lower share so far" in city_report._watch_change(row)


def test_an_earlier_change_shows_in_the_report_too() -> None:
    old = {"month": "2017-12", "before": {"per_year": 1.5}, "since": {"per_year": 0.4}}
    row = _line(name="Elm / Ash", state="watching", reason="too_soon", month="2025-08")
    row["history"] = [old]
    page = city_report._changed_watching({"changed_watching": [row]})
    assert "Before the December 2017 change, about 1.5 bike crashes a year" in page
    assert "Before the December 2017 change" in city_report._change_note(_line(history=[old]))


def test_a_report_shows_crashes_a_year_beside_the_deciding_share():
    line = _line(by_share=True, before=12.0, after=15.0) | {
        "per_year_before": 2.0,
        "per_year_after": 2.5,
    }
    note = city_report._change_note(line)
    assert (
        "(for reference, about 2 bike crashes a year before, about 2.5 since, over the months used)"
        in note
    )
