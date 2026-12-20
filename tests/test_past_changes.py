"""The change lists' corners (``checks.past_changes``) and the full report's dated
notes on changed corners. Made-up corners only."""

from __future__ import annotations

from typing import Any

import pandas as pd
import pytest

from bike_safety_ca.actions import facts as F
from bike_safety_ca.checks import past_changes as pc
from bike_safety_ca.checks.before_after import month_number as m
from bike_safety_ca.site import city_report


def _item(streets: list[str], at: tuple[float, float], *changes: dict[str, Any]) -> dict:
    return {"city": "town", "streets": streets, "at": list(at), "changes": list(changes)}


def _change(month: str, cutoff: str = "confirmed", label: str = "new lane") -> dict:
    return {"month": month, "cutoff": cutoff, "map_label": label, "source": "https://x.test/a"}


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


def test_the_records_start_at_the_configured_first_year() -> None:
    assert pc.start_month(pd.Timestamp("2013-01-04"), 2015) == m("2015-01")
    assert pc.start_month(pd.Timestamp("2016-03-02"), 2015) == m("2016-03")


def _line(**over: Any) -> dict[str, Any]:
    line = {
        "name": "Elm / Oak",
        "state": "noted",
        "reason": "listed_since",
        "month": "2022-05",
        "changes": [{"month": "2022-05", "label": "Protected bike lane on Elm Street"}],
        "still_seeing": False,
        "serious_years": [],
        "watch_years": 4,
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
        # "Changed." (report-wording pass, 2026-12-20): a change's own words often hold a
        # colon, and two in a row read badly.
        '<p class="change-note"><strong>Changed.</strong> Protected bike lane on Elm Street,'
        " May 2022.</p>"
    )
    paint = _line(
        reason="paint_only",
        changes=[{"month": "2022-05", "label": "Green paint", "note_only": "paint_only"}],
    )
    assert "Green paint, May 2022 (paint only).</p>" in city_report._change_note(paint)
    for reason in ("unmeasured", "ends_here", "paint_only"):
        _plain(city_report._change_note(_line(reason=reason)))
    assert city_report._change_note(_line(state="watching")) == ""
    many = city_report._change_notes({"corners": [{"name": "A / B", "change_note": _line()}] * 2})
    assert many.count("<strong>Changed at A / B.</strong>") == 2


def test_the_watching_section_lists_what_was_built_and_when_only() -> None:
    rows = [
        _line(name="Elm / Oak", state="watching", reason="watch_years", month="2025-08"),
        _line(name="Ash / Fir", state="watching", reason="watch_years"),
        _line(name="Bay / Fir", state="watching", reason="no_record"),
    ]
    page = city_report._changed_watching({"changed_watching": rows})
    assert "<h2>Changed, still watching</h2>" in page
    assert "<th>Intersection</th><th>What was built, and when</th></tr>" in page
    assert "<tr><td>Ash / Fir</td><td>Protected bike lane on Elm Street, May 2022</td></tr>" in page
    # Reworded as a full sentence (Geoff, 2026-12-20: plain section openings).
    assert "No crash counts from before and since the change are given" in page
    _plain(page.replace("No crash counts from before and since the change are given", ""))
    assert city_report._changed_watching({}) == ""
    # A full stop after the date where more follows it (coordinator, 2026-12-20: "May
    # 2021 Only 2 crashes" read as one run-on phrase).
    few = _line(name="Gum / Ivy", state="watching", reason="watch_years")
    few |= {"few": "Only 2 crashes: too few to be sure.", "severe_said": "One was serious."}
    cell = city_report._watched_cell(few)
    assert cell == (
        "Protected bike lane on Elm Street, May 2022. Only 2 crashes: too few to be sure."
        " One was serious."
    )


def test_the_report_has_no_section_on_how_past_changes_have_gone() -> None:
    assert not hasattr(city_report, "_past_changes")
    assert not hasattr(F, "past_changes")
