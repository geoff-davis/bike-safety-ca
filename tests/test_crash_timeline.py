"""The corner timeline (#242): its city-wide marks and how the page draws it.

Made-up crashes only.
"""

from __future__ import annotations

import json
import re
import shutil
import subprocess
from pathlib import Path
from typing import Any

import pandas as pd
import pytest

from bike_safety_ca import config as settings
from bike_safety_ca.report import movement
from bike_safety_ca.report.places import CALIFORNIA

NODE = shutil.which("node")
# The page as California has it: the template also marks what other places leave out.
TEMPLATE = movement.for_place(
    (Path(movement.__file__).parent / "movement_map.html").read_text(), CALIFORNIA
)


def _crashes(per_year: dict[int, int], last: str | None = None) -> pd.DataFrame:
    """``per_year`` crashes in each year, spread over its months; ``last`` adds one crash then."""
    dates = [
        pd.Timestamp(year=y, month=1 + (i % 12), day=15)
        for y, n in per_year.items()
        for i in range(n)
    ]
    if last:
        dates.append(pd.Timestamp(f"{last}-15"))
    return pd.DataFrame({"date": dates})


# Full years to 2025; a test adds the months of 2026 its records reach.
STEADY = dict.fromkeys(range(2015, 2026), 100)


def test_the_axis_runs_from_the_first_year_to_the_last_crash_and_shades_covid() -> None:
    marks = movement.timeline(_crashes(STEADY, last="2026-09"), None, 2015)
    assert marks is not None
    assert (marks["a"], marks["b"]) == ("2015-01", "2026-09")
    assert marks["s"] == [["2020-03", "2021-12", "covid"]]


def test_covid_is_clipped_to_the_records_and_left_out_when_they_miss_it() -> None:
    late = movement.timeline(_crashes(dict.fromkeys(range(2021, 2025), 100)), None, 2021)
    assert late is not None and late["s"][0] == ["2021-01", "2021-12", "covid"]
    early = movement.timeline(_crashes(dict.fromkeys(range(2015, 2019), 100)), None, 2015)
    assert early is not None and early["s"] == []


def test_low_years_are_marked_and_joined_when_consecutive() -> None:
    # 2023 and 2024 far under the usual 100 a year (Los Altos's kind of dip, which recovers);
    # 2017 at 70 is above LOW_SHARE of the usual and not marked.
    counts = {**STEADY, 2017: 70, 2023: 40, 2024: 30}
    marks = movement.timeline(_crashes(counts), None, 2015)
    assert marks is not None
    assert ["2023-01", "2024-12", "low"] in marks["s"]
    assert not any(s[2] == "low" and s[0] == "2017-01" for s in marks["s"])


def test_covid_years_are_not_low_years_and_do_not_set_the_usual_year() -> None:
    counts = {**STEADY, 2020: 30, 2021: 30}
    marks = movement.timeline(_crashes(counts), None, 2015)
    assert marks is not None and [s[2] for s in marks["s"]] == ["covid"]


def test_an_unfinished_last_year_is_not_judged_low() -> None:
    # The records end in March 2026: 2026's few crashes are a short year, not a low one.
    short = pd.DataFrame({"date": [pd.Timestamp(f"2026-0{1 + i % 3}-10") for i in range(20)]})
    marks = movement.timeline(pd.concat([_crashes(STEADY), short], ignore_index=True), None, 2015)
    assert marks is not None and not any(s[2] == "low" for s in marks["s"])


def test_a_department_s_fall_and_stop_run_to_the_end_of_the_records() -> None:
    drops = pd.DataFrame(
        [
            {"from_year": 2019, "after": 10.0, "to_month": ""},
            {"from_year": 2025, "after": 0.0, "to_month": "2026-06"},
            {"from_year": 2025, "after": 3.0, "to_month": "2026-06"},
        ]
    )
    marks = movement.timeline(_crashes(STEADY, last="2026-09"), drops, 2015)
    assert marks is not None
    spans = marks["s"]
    assert ["2019-01", "2026-09", "drop"] in spans
    # A stop is placed by the first month of the year judged: eleven months before its last.
    assert ["2025-07", "2026-09", "stop"] in spans
    assert ["2025-07", "2026-09", "drop"] in spans


def test_years_after_a_fall_in_reporting_are_not_also_marked_low() -> None:
    # The fall explains them, and they do not lower the usual year either.
    counts = {**STEADY, **dict.fromkeys(range(2022, 2026), 20)}
    drops = pd.DataFrame([{"from_year": 2022, "after": 20.0, "to_month": ""}])
    marks = movement.timeline(_crashes(counts), drops, 2015)
    assert marks is not None
    assert [s[2] for s in marks["s"]] == ["covid", "drop"]


def test_a_gap_that_ended_is_shaded_to_its_last_year_and_later_years_count_again() -> None:
    # Reports fell in 2022-2023 and came back in 2024 (``until_year``): the shading stops at
    # the end of 2023, and a low year after it (2025) is marked low again.
    counts = {**STEADY, 2022: 20, 2023: 20, 2025: 30}
    drops = pd.DataFrame([{"from_year": 2022, "after": 20.0, "to_month": "", "until_year": 2023}])
    marks = movement.timeline(_crashes(counts), drops, 2015)
    assert marks is not None
    assert ["2022-01", "2023-12", "drop"] in marks["s"]
    assert ["2025-01", "2025-12", "low"] in marks["s"]
    # As read back from a CSV, a blank year is NaN and the fall lasts to the end.
    lasting = drops.assign(until_year=[float("nan")])
    marks = movement.timeline(_crashes(counts), lasting, 2015)
    assert marks is not None
    assert ["2022-01", "2025-12", "drop"] in marks["s"]


def test_the_months_only_ccrs_has_are_shaded_from_the_month_after_tims_ends() -> None:
    def source(dates: pd.Series) -> pd.Series:
        return dates.map(lambda d: "ccrs" if d >= pd.Timestamp("2026-07-01") else "tims")

    spring = pd.DataFrame({"date": [pd.Timestamp(f"2026-0{m}-10") for m in range(1, 7)]})
    crashes = pd.concat([_crashes(STEADY, last="2026-10"), spring], ignore_index=True)
    crashes["source"] = source(crashes.date)
    marks = movement.timeline(crashes, None, 2015)
    assert marks is not None and marks["s"][-1] == ["2026-07", "2026-10", "ccrs"]
    # Without the column (a table built before it was kept) there is no such mark.
    plain = movement.timeline(_crashes(STEADY, last="2026-10"), None, 2015)
    assert plain is not None and not any(s[2] == "ccrs" for s in plain["s"])


def test_no_crash_to_date_gives_no_timeline() -> None:
    assert movement.timeline(pd.DataFrame({"date": []}), None, 2015) is None


def test_the_page_carries_the_marks() -> None:
    marks = {"a": "2015-01", "b": "2026-09", "s": [["2020-03", "2021-12", "covid"]]}
    page = movement.page(
        [], {key: [] for key in "MTLSP"}, [], _config(), (34.0, -118.0), marks=marks
    )
    found = re.search(r"const TIMELINE=(.*?);const ", page)
    assert found and json.loads(found.group(1)) == marks
    bare = movement.page([], {key: [] for key in "MTLSP"}, [], _config(), (34.0, -118.0))
    assert "const TIMELINE=null;" in bare


def _config() -> Any:
    return settings.load(Path("config/los_altos.yaml"))


def _timeline_js() -> str:
    start = TEMPLATE.index("function timeline(")
    end = TEMPLATE.index("${list}</div>`;}", start) + len("${list}</div>`;}")
    esc = re.search(r"^const esc=.*$", TEMPLATE, re.M)
    assert esc
    return esc.group(0) + "\n" + TEMPLATE[start:end]


def _draw(
    rows: list[dict[str, Any]], marks: dict[str, Any] | None, ev: list[list[Any]] | None = None
) -> str:
    script = "\n".join(
        [
            _timeline_js(),
            f"console.log(JSON.stringify(timeline({json.dumps(rows)},{json.dumps(marks)},"
            f'v=>"#"+(v||"0"),v=>"#000",{json.dumps(ev)})));',
        ]
    )
    out = subprocess.run([NODE or "node", "-"], input=script, capture_output=True, text=True)
    assert out.returncode == 0, out.stderr[-2000:]
    return str(json.loads(out.stdout))


MARKS = {
    "a": "2015-01",
    "b": "2026-09",
    "s": [["2020-03", "2021-12", "covid"], ["2026-07", "2026-09", "ccrs"]],
}


@pytest.mark.skipif(NODE is None, reason="needs node")
def test_each_crash_is_a_dot_at_its_month_and_crashes_of_one_month_stack() -> None:
    rows = [
        {"ym": "Mar 2019", "sv": "3"},
        {"ym": "Mar 2019", "sv": "2"},
        {"ym": "Jan 2025", "sv": "4"},
    ]
    svg = _draw(rows, MARKS)
    # Dots come in the rows' order; read them by severity (one dot each).
    dots = {sv: (x, y) for x, y, sv in _dots(svg)}
    assert len(dots) == 3
    # Same month: same place along the line, one above the other, the worse injury lowest.
    assert dots["2"][0] == dots["3"][0] and dots["2"][1] > dots["3"][1]
    assert dots["4"][0] > dots["2"][0]
    assert 'aria-label="Bike crashes at this intersection by year: 2019: 2; 2025: 1."' in svg


@pytest.mark.skipif(NODE is None, reason="needs node")
def test_the_city_wide_marks_are_shaded_and_named_in_the_key() -> None:
    svg = _draw([{"ym": "Mar 2019", "sv": "3"}], MARKS)
    assert svg.count("<rect ") == 2
    assert "COVID-19" in svg and "reports still coming in" in svg
    assert "police reporting fell" not in svg
    # The years at the ends are labelled, and the round years between.
    labels = re.findall(r">(\d{4})</text>", svg)
    assert labels[:2] == ["2015", "2026"] and "2020" in labels


@pytest.mark.skipif(NODE is None, reason="needs node")
def test_nothing_is_drawn_without_marks_or_crashes_in_the_records() -> None:
    assert _draw([{"ym": "Mar 2019", "sv": "3"}], None) == ""
    assert _draw([], MARKS) == ""
    assert _draw([{"ym": "Mar 2012", "sv": "3"}, {"ym": "", "sv": "3"}], MARKS) == ""


def test_only_ranked_and_stand_out_corners_pop_ups_draw_it() -> None:
    calls = re.findall(r"\$\{(k\?)?timeline\(crashesAt\(at\(([^)]*)\)\),TIMELINE", TEMPLATE)
    # A ranked corner (k) in the risk view; every stand-out corner.
    assert sorted(calls) == [("", "k.lat,k.lon"), ("k?", "la,lo")]


def test_a_fall_placed_after_the_city_s_records_end_is_left_off() -> None:
    # CT-03: city_drops reads a wider table, which can run past the city's last crash.
    drops = pd.DataFrame([{"from_year": 2024, "after": 0.0, "to_month": "2025-08"}])
    marks = movement.timeline(_crashes(dict.fromkeys(range(2015, 2024), 100)), drops, 2015)
    assert marks is not None and marks["b"] == "2023-12"
    assert [s[2] for s in marks["s"]] == ["covid"]


def test_an_undated_tims_row_does_not_end_tims() -> None:
    # CT-05: it used to raise while naming the month after NaT.
    crashes = pd.DataFrame(
        {"date": [pd.NaT, pd.Timestamp("2024-05-10")], "source": ["tims", "ccrs"]}
    )
    marks = movement.timeline(crashes, None, 2015)
    assert marks is not None and not any(s[2] == "ccrs" for s in marks["s"])


def _dots(svg: str) -> list[tuple[float, float, str]]:
    found = re.findall(r'<circle cx="([\d.]+)" cy="([\d.]+)" r="[\d.]+" fill="#(\d)"', svg)
    return [(float(x), float(y), sv) for x, y, sv in found]


@pytest.mark.skipif(NODE is None, reason="needs node")
def test_dots_that_stack_put_the_worst_injury_lowest_across_months_too() -> None:
    # CT-01: a pain-only crash in February and a fatal one in March sat in date order, the
    # fatal on top; and no injury (0) sorted below a fatal crash in the same month.
    near = {
        (sv): y
        for _, y, sv in _dots(
            _draw([{"ym": "Feb 2022", "sv": "4"}, {"ym": "Mar 2022", "sv": "1"}], MARKS)
        )
    }
    assert near["1"] > near["4"]
    same = {
        sv: y
        for _, y, sv in _dots(
            _draw([{"ym": "Mar 2022", "sv": "0"}, {"ym": "Mar 2022", "sv": "1"}], MARKS)
        )
    }
    assert same["1"] > same["0"]


@pytest.mark.skipif(NODE is None, reason="needs node")
def test_a_crash_after_the_city_s_records_end_is_still_drawn() -> None:
    # CT-02: a crash beyond the city line (at_edge) can be later than the city's last month.
    svg = _draw([{"ym": "Mar 2019", "sv": "3"}, {"ym": "Feb 2027", "sv": "3"}], MARKS)
    assert len(_dots(svg)) == 2
    assert re.findall(r">(\d{4})</text>", svg)[1] == "2027"
    assert "2027: 1." in svg


@pytest.mark.skipif(NODE is None, reason="needs node")
def test_overlapping_spans_each_have_their_own_bar_and_colour() -> None:
    # CT-04: a fall from 2022 and a stop from late 2025 both run to the end; shaded with one
    # colour, the later start could not be seen.
    marks = {
        "a": "2015-01",
        "b": "2026-09",
        "s": [["2022-01", "2026-09", "drop"], ["2025-10", "2026-09", "stop"]],
    }
    svg = _draw([{"ym": "Mar 2019", "sv": "3"}], marks)
    bars = re.findall(
        r'<rect x="([\d.]+)" y="([\d.]+)" width="[\d.]+" height="\d+" fill="(#\w+)"', svg
    )
    assert len(bars) == 2
    (x1, y1, c1), (x2, y2, c2) = bars
    assert float(x2) > float(x1) and y1 != y2 and c1 != c2
    assert "police reporting fell" in svg and "an agency stopped filing" in svg


@pytest.mark.skipif(NODE is None, reason="needs node")
def test_a_milder_crash_never_sits_under_a_worse_one_it_overlaps() -> None:
    # CT-01, round 2: a serious crash in May overlaps a pain-only one in September; the
    # September dot cleared the January fatal and took the bottom row, under May.
    rows = [
        {"ym": "Jan 2022", "sv": "1"},
        {"ym": "May 2022", "sv": "2"},
        {"ym": "Sep 2022", "sv": "4"},
    ]
    dots = {sv: (x, y) for x, y, sv in _dots(_draw(rows, MARKS))}
    for worse, milder in (("1", "2"), ("2", "4")):
        if abs(dots[worse][0] - dots[milder][0]) < 8.5:
            assert dots[worse][1] > dots[milder][1], (worse, milder)
    assert abs(dots["2"][0] - dots["4"][0]) < 8.5  # the case the finding names


@pytest.mark.skipif(NODE is None, reason="needs node")
def test_crashes_of_one_severity_share_rows_rather_than_climbing() -> None:
    # CT-06: 43 crashes a quarter apart, each overlapping only its neighbours, climbed to
    # 43 rows under the round 3 rule; two rows hold them.
    rows = [
        {"ym": f"{m} {2015 + i // 4}", "sv": "3"}
        for i, m in enumerate(["Jan", "Apr", "Jul", "Oct"] * 11)
    ][:43]
    heights = {y for _, y, _ in _dots(_draw(rows, MARKS))}
    assert len(heights) == 2
