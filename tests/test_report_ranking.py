"""The model's top corners for the crash map and the one-pager, on a made-up ranking."""

from __future__ import annotations

from pathlib import Path

import pandas as pd

from bike_safety_ca import links
from bike_safety_ca.hospital import pdf
from bike_safety_ca.report import movement, ranking
from bike_safety_ca.report.places import CALIFORNIA


def _ranking(path: Path) -> Path:
    pd.DataFrame(
        {
            "rank": [1, 2, 3, 4],
            "streets": ["Elm Street / Oak Avenue", "Far Road / Main Street", "Ash Lane", "B / C"],
            "major": ["Major arterial", "Arterial", "Collector", "Local"],
            "minor": ["Arterial", "Arterial", None, "Local"],
            "in_city": [True, False, True, True],
            "expected_bike_crashes": [4.25, 3.0, None, 1.0],
            "observed_bike_crashes": [1, 5, 2, 0],
            "car_crashes": [16, 3, 1, 1],
            "method": "street-length model",
            "longitude": [-118.05, -118.06, -118.04, -118.03],
            "latitude": [34.05, 34.06, 34.04, 34.03],
        }
    ).to_csv(path, index=False)
    return path


def test_the_top_corners_are_the_citys_highest_ranked(tmp_path: Path) -> None:
    top = ranking.top(_ranking(tmp_path / "r.csv"), 2)
    assert top["rank"].tolist() == [1, 3]  # rank 2 lies outside the city


def test_a_city_limit_with_no_corners_inside_keeps_none(tmp_path: Path) -> None:
    path = _ranking(tmp_path / "r.csv")
    table = pd.read_csv(path)
    table.assign(in_city=False).to_csv(path, index=False)
    assert ranking.top(path, 2).empty
    # No city limit: the model leaves the column empty; the whole area is kept.
    table.assign(in_city=None).to_csv(path, index=False)
    assert ",," in path.read_text()
    assert ranking.top(path, 2)["rank"].tolist() == [1, 2]
    table.drop(columns="in_city").to_csv(path, index=False)
    assert ranking.top(path, 2)["rank"].tolist() == [1, 2]


def test_a_corner_on_the_city_line_is_listed_and_says_so(tmp_path: Path) -> None:
    path = _ranking(tmp_path / "r.csv")
    table = pd.read_csv(path)
    table.assign(
        on_city_line=[False, True, True, False], shared_with=["", "Westfield", float("nan"), ""]
    ).to_csv(path, index=False)
    top = ranking.top(path, 3)
    assert top["rank"].tolist() == [1, 2, 3]  # rank 2 is outside, but on the line
    # The lists tag it, after its name, and their words do not repeat it.
    tags = [ranking.line_tag(row) for _, row in top.iterrows()]
    assert tags == [
        "",
        ' <span class="tag">On the boundary with Westfield</span>',
        ' <span class="tag">On the city boundary</span>',
    ]
    assert all("boundary" not in ranking.why(row).lower() for _, row in top.iterrows())
    listed = ranking.markdown(top, "Alder", None)
    assert (
        f'{ranking.label(top.iloc[1])} <span class="tag">On the boundary with Westfield</span> |'
        in listed
    )
    # The crash map tags the corner instead of saying so (``l``: the cities across).
    marks = ranking.markers(top)
    assert [m.get("l") for m in marks] == [None, ["Westfield"], []]
    assert all("boundary" not in m["w"] for m in marks)
    # So does every circle on the line, listed or not; rank 3 has no estimate, no circle.
    assert ranking.circles(path, (2015, 2024))["l"] == [[34.06, -118.06, ["Westfield"]]]


def test_each_corner_says_what_the_model_saw(tmp_path: Path) -> None:
    top = ranking.top(_ranking(tmp_path / "r.csv"), 3)
    # Wording changed on purpose (Geoff, 2026-12-02): the estimate is a rate per 10
    # years at a corner like this, which reads as one and not as a forecast; earlier
    # it was dated by the ranking's years and not called an expectation at all.
    # 2015–2024 is ten years, so the estimate is shown as the model gives it.
    assert ranking.why(top.iloc[0], (2015, 2024)) == (
        "A major road meets a main road. Recorded in 2015–2024: 1 bike crash and "
        "16 car-only crashes. Our estimate for this intersection: about 4.2 bike crashes "
        "per 10 years. Over the same years, the estimate is higher than the recorded count"
        " because it also uses the car crashes here, the size of the roads and the bike"
        " crashes along these streets."
    )
    # Five years of records: the estimate over them is doubled to make ten.
    assert "about 8.5 bike crashes per 10 years." in ranking.why(top.iloc[0], (2020, 2024))
    # Years unknown: nothing to scale by, so the estimate is over the years used.
    assert "about 4.2 bike crashes over the years used." in ranking.why(top.iloc[0])
    # As many bike crashes recorded as expected: the rank needs no word on its streets.
    busy = top.iloc[0].copy()
    busy["observed_bike_crashes"] = 5
    assert "along these streets" not in ranking.why(busy, (2015, 2024))
    # No estimate (the blend) and no second road class: none is made up.
    assert ranking.why(top.iloc[1], (2015, 2024)) == (
        "Connecting streets meet. Recorded in 2015–2024: 2 bike crashes and 1 car-only crash."
    )
    assert "Recorded in the years used:" in ranking.why(top.iloc[1])
    marks = ranking.markers(top, (2015, 2024))
    assert [m["c"] for m in marks] == [1, 2, 3]  # the city's own ranks
    assert [m["r"] for m in marks] == [1, 3, 4]  # the area's
    assert marks[0] == {
        "r": 1,
        "c": 1,
        "si": None,  # the fixture's corners have no intersection number
        "n": "Elm Street / Oak Avenue",
        "lat": 34.05,
        "lon": -118.05,
        "o": 1,  # the bike crashes recorded over the years
        "e": 4.2,  # per 10 years (these are ten), rounded as the pop-up's "about 4.2" is
        "w": ranking.why(top.iloc[0], (2015, 2024)),
        # #308: the same sentences, one a line in the pop-up; ten years need no conversion.
        "wl": ranking.why_lines(top.iloc[0], (2015, 2024)),
    }
    assert " ".join(marks[0]["wl"]) == marks[0]["w"]
    assert marks[1]["e"] is None  # the blend makes no estimate
    # Five years of records: the panel's expected figure is per 10 years, as the pop-up's.
    five = ranking.markers(top, (2020, 2024))[0]
    assert five["e"] == 8.5
    # A count over five years and an estimate per 10 do not compare as they stand: the
    # pop-up's estimate also says what it comes to over the count's own years (#308). The
    # city page's words (w) are unchanged.
    assert five["wl"][2] == (
        "Our estimate for this intersection: about 8.5 bike crashes per 10 years."
        " That is about 4.2 over 2020–2024, the years of the count."
    )
    assert "the years of the count" not in five["w"]
    # One rule for the figure on every page: a tie rounds as the words do, and a tiny
    # estimate is "under 0.1" in the words as the map's table writes it (REW-01).
    assert ranking.shown(4.25) == "about 4.2" and ranking.shown(0.04) == "under 0.1"
    tiny = top.iloc[0].copy()
    tiny["expected_bike_crashes"] = 0.04
    assert "Our estimate for this intersection: under 0.1 bike crashes" in ranking.why(
        tiny, (2015, 2024)
    )
    assert ranking.markers(top.assign(expected_bike_crashes=0.04), (2015, 2024))[0]["e"] == 0.04


def test_the_one_pager_lists_the_corners_with_the_credits(tmp_path: Path) -> None:
    top = ranking.top(_ranking(tmp_path / "r.csv"), 3)
    (written,) = ranking.write(top, "Example", (2015, 2024), tmp_path / "out", pdf=False)
    text = written.read_text()
    assert text.startswith("# Risky intersections: Example")
    # Numbered 1 to 3 in the city, with the area's ranks 1, 3 and 4 beside them.
    assert "| 1 | 1 | Elm Street / Oak Avenue |" in text and "| 3 | 4 | B / C |" in text
    assert "| Rank | Rank in area |" in text
    assert "|---:|---:|:---|:---|" in text  # the words left, the ranks right
    assert "Far Road" not in text and "2015–2024" in text and "TIMS" in text and "CCRS" in text
    assert "rank in area" in text
    # The estimate's period and meaning, and how the order was tested, are stated.
    assert "It uses the car crashes there, the size of the roads" in text
    assert (
        "own bike crashes, all recorded in 2015–2024." in text and "street-length model" not in text
    )
    assert "not a forecast" in text and ranking.TESTED in text
    assert text.count("Recorded in 2015–2024:") == 3
    # The reader can find how the model works, and the project that made the page.
    assert f"]({links.MODEL_DOC})" in text and f"]({links.REPO})" in text
    # By what the address leads to: readers do not know the project's name.
    assert "*Source code, free and open source:" in text and "Made with" not in text
    whole = ranking.markdown(top.assign(rank=[1, 2, 3]), "Example", (2015, 2024))
    assert "in area" not in whole and "| 2 | Ash Lane |" in whole


def test_the_map_carries_the_corners_and_a_switch_only_when_given() -> None:
    from bike_safety_ca import config as settings

    config = settings.load(Path("config/los_altos.yaml"))
    marks = [{"r": 1, "n": "A </script> B", "lat": 34.0, "lon": -118.0, "w": "why"}]
    plain = movement.page([], {k: [] for k in "MTLSP"}, [], config, (34.0, -118.0), [])
    ranked = movement.page(
        [], {k: [] for k in "MTLSP"}, [], config, (34.0, -118.0), [], ranked=marks
    )
    assert "const RANKED=[];" in plain
    # The credit says where the records end, when known.
    assert "(CCRS), California Highway Patrol, via data.ca.gov." in plain
    dated = movement.page(
        [], {k: [] for k in "MTLSP"}, [], config, (34.0, -118.0), [], records_to="May 2026"
    )
    assert dated.count("via data.ca.gov, records to May 2026") == 3
    # A fall in police reporting goes to the page's script, which shows it at the top of
    # the side panel (redesign); none, an empty list.
    warned = movement.page(
        [], {k: [] for k in "MTLSP"}, [], config, (34.0, -118.0), [], warnings=["Fell <a>"]
    )
    assert 'const REPORTING=["Fell \\u003ca\\u003e"];' in warned
    assert "const REPORTING=[];" in plain and "rwarn" not in warned
    crashes = pd.DataFrame({"date": pd.to_datetime(["2025-01-03", "2026-05-30", "2024-02-01"])})
    assert movement.records_to(crashes) == "May 2026"
    assert movement.records_to(crashes.iloc[:0]) == ""
    assert '"r":1' in ranked and "</script> B" not in ranked  # script-safe
    assert (
        '<span id="rkw" hidden>' in ranked
    )  # the view switch (a span since the redesign), shown by the page's script when there are corners
    # Every map credits the project; the risk view links how the model works.
    for page in (plain, ranked):
        assert f'href="{links.REPO}"' in page and f'href="{links.MODEL_DOC}"' in page
        assert "/*REPO*/" not in page and "/*MODEL_DOC*/" not in page


def test_a_corner_of_streets_without_names_is_unnamed_wherever_it_is_listed(
    tmp_path: Path,
) -> None:
    # A ranking's corner of streets with no name on the map has no streets; read back
    # from the file that is a missing value, which as text would be "nan".
    path = _ranking(tmp_path / "r.csv")
    names: list[str | None] = [None, "Far Road / Main Street", "Ash Lane", None]
    pd.read_csv(path).assign(streets=pd.Series(names, dtype=object)).to_csv(path, index=False)
    top = ranking.top(path, 3)
    assert [k["n"] for k in ranking.markers(top)] == ["unnamed", "Ash Lane", "unnamed"]
    assert [row[3] for row in ranking.circles(path, (2015, 2024))["c"]] == ["unnamed", "unnamed"]
    (written,) = ranking.write(top, "Example", (2015, 2024), tmp_path / "out", pdf=False)
    text = written.read_text()
    assert "| 1 | 1 | unnamed |" in text and "| 3 | 4 | unnamed |" in text
    assert "nan" not in text.split("| Rank |")[1].split("Recorded")[0]
    # Text is kept as it is; an empty name is no name.
    assert ranking.named("Elm Street / Oak Avenue") == "Elm Street / Oak Avenue"
    assert ranking.named("  ") == "unnamed" and ranking.named(float("nan")) == "unnamed"


def test_risk_circles_are_the_citys_corners_expecting_half_a_crash_or_more(tmp_path: Path) -> None:
    path = _ranking(tmp_path / "r.csv")
    found = ranking.circles(path, (2015, 2024))
    # Rank 2 is outside the city, rank 3 has no expected count, rank 4 expects 1.0.
    assert found == {
        "y": "2015–2024",
        "u": "per 10 years",
        "c": [[34.05, -118.05, 4.25, "Elm Street / Oak Avenue"], [34.03, -118.03, 1.0, "B / C"]],
        "l": [],  # none on the city line
    }
    assert ranking.circles(path, (2015, 2024), floor=2)["c"] == [
        [34.05, -118.05, 4.25, "Elm Street / Oak Avenue"]
    ]
    # Over twenty years the estimates halve, and B / C (0.5 per 10 years) is at the floor.
    assert ranking.circles(path, (2005, 2024))["c"] == [
        [34.05, -118.05, 2.12, "Elm Street / Oak Avenue"],
        [34.03, -118.03, 0.5, "B / C"],
    ]
    assert ranking.circles(path, (2005, 2024), floor=0.6)["c"] == [
        [34.05, -118.05, 2.12, "Elm Street / Oak Avenue"]
    ]


def test_the_period_is_the_rankings_own_where_it_records_one(tmp_path: Path) -> None:
    path = _ranking(tmp_path / "r.csv")
    # A ranking written before it recorded its years: the caller's years stand.
    assert ranking.period(path, (2015, 2024)) == (2015, 2024)
    assert ranking.period(path, None) is None
    pd.read_csv(path).assign(first_year=2016, last_year=2023).to_csv(path, index=False)
    assert ranking.period(path, (2015, 2024)) == (2016, 2023)
    # Recorded but empty (no crash was placed): the caller's years again.
    pd.read_csv(path).assign(first_year=None, last_year=None).to_csv(path, index=False)
    assert ranking.period(path, (2015, 2024)) == (2015, 2024)


def test_the_risk_key_names_the_period_and_does_not_promise_a_forecast() -> None:
    page = Path(movement.__file__).with_name("movement_map.html").read_text()
    template = movement.for_place(page, CALIFORNIA)
    # A rate per 10 years, said to be one, with how the order was tested.
    assert "Expected bike crashes ${esc(PER)}" in template
    assert "<p>Our estimate: ${whole(est)} " in template and "${esc(PER)}.</p>" in template
    # (Said once now, at the head of the list, where it starts a sentence: it used to be
    # in the key as well, after a colon.)
    assert "A rate for comparing intersections, not a forecast" in template
    assert "Tested on later years" in template


def test_the_printed_list_credits_the_crash_records_at_the_foot_of_each_page() -> None:
    # The list borrows the hospital reports' printer, whose footer named the hospital
    # data on a page of police crash records.
    page = pdf.page("# Risky intersections\n", {}, ranking.FOOTER)
    assert f'content: "{ranking.FOOTER}"' in page and "EpiCenter" not in page
    assert "EpiCenter" in pdf.page("# A hospital report\n", {})


def test_a_ranking_without_its_years_is_not_dated_by_the_crash_table(tmp_path: Path) -> None:
    # SN-1 (Codex, site-nav round 1): the report command filled a ranking's missing
    # years with the crash table's, which the 10-year scale turned into a made-up
    # rate (4.25 shown as 8.5 per 10 years with a 2020–2024 crash table).
    path = _ranking(tmp_path / "r.csv")  # records no years
    years = ranking.ranked_years(path, (2020, 2024))
    assert years is None
    assert ranking.circles(path, years)["c"][0][2] == 4.25
    assert ranking.circles(path, years)["u"] == "over the years used"
    pd.read_csv(path).assign(first_year=2020, last_year=2024).to_csv(path, index=False)
    assert ranking.ranked_years(path, (2015, 2024)) == (2020, 2024)
    # No ranking: the crash table's years date the map.
    assert ranking.ranked_years(None, (2015, 2024)) == (2015, 2024)


def test_corners_with_unusually_many_crashes_are_listed_by_their_extra_crashes(
    tmp_path: Path,
) -> None:
    path = _ranking(tmp_path / "r.csv")
    # A ranking with no background (the blend, or one written before the column): no list.
    assert ranking.unusual(path) is None
    table = pd.read_csv(path)
    table.assign(background_bike_crashes=None, chance_above_background=None).to_csv(
        path, index=False
    )
    assert ranking.unusual(path) is None

    table = pd.concat([table, table.tail(1).assign(rank=5, streets="D / E")], ignore_index=True)
    table["observed_bike_crashes"] = [6, 5, 2, 1, 3]
    table["expected_bike_crashes"] = [4.25, 3.0, 0.6, 1.0, 1.4]
    table["background_bike_crashes"] = [3.6, 1.0, 0.04, 0.1, 0.5]
    table["chance_above_background"] = [0.91, 0.99, 0.97, 0.99, 0.85]
    table.to_csv(path, index=False)
    found = ranking.unusual(path)
    assert found is not None
    # Rank 2 is outside the city, rank 4 has one crash on record, rank 5 is not sure
    # enough.  Of the two left, the first has 0.65 extra crashes and the other 0.56.
    assert found["rank"].tolist() == [1, 3] and found.place.tolist() == [1, 2]
    assert ranking.stands_out(found.iloc[0]) == (
        "6 bike crashes recorded, where a similar intersection would usually have about 3.6."
    )
    # Two crashes are too few to be sure whatever the model says, even with no crash map
    # to judge them by (review SL-02), so that corner says so in place of the chance.
    assert ranking.stands_out(found.iloc[1]) == (
        "2 bike crashes recorded, where a similar intersection would usually have under 0.1. "
        "Only 2 crashes: too few to be sure."
    )
    # With the ranking's years, both figures are dated, so neither is read as a rate.
    assert ranking.stands_out(found.iloc[0], (2015, 2024)) == (
        "6 bike crashes recorded in 2015–2024, where a similar intersection would usually have "
        "about 3.6 over those years."
    )
    # As the crash map draws them: in the list's order, numbered, with the extra crashes
    # (the circle's size), how sure (its colour) and the page's words.  This ranking
    # does not record its intersections, so the map cannot say what their crashes share.
    drawn = ranking.standouts(path, (2019, 2024))
    assert drawn["y"] == "2019–2024"
    assert [(k["c"], k["n"], k["x"], k["v"], k["si"]) for k in drawn["c"]] == [
        (1, "Elm Street / Oak Avenue", 0.65, False, None),
        (2, "Ash Lane", 0.56, True, None),
    ]
    assert (drawn["c"][0]["lat"], drawn["c"][0]["lon"]) == (34.05, -118.05)
    assert drawn["c"][1]["w"] == ranking.stands_out(found.iloc[1], (2019, 2024))
    # Recorded and typical, for the side panel's columns: the figures the words give.
    assert drawn["c"][0]["o"] == int(found.iloc[0].observed_bike_crashes)
    assert drawn["c"][0]["t"] == float(found.iloc[0].background_bike_crashes)  # unrounded
    table.assign(intersection=[11, 12, 13, 14, 15]).to_csv(path, index=False)
    assert [k["si"] for k in ranking.standouts(path, None)["c"]] == [11, 13]
    assert ranking.standouts(path, None)["y"] == "the years used"
    # A corner of streets without names has none in the ranking: it is "unnamed" on the
    # map, as an intersection without a name is in the map's other lists, not "nan".
    table.assign(streets=None).to_csv(path, index=False)
    assert [k["n"] for k in ranking.standouts(path, None)["c"]] == ["unnamed", "unnamed"]
    # None stands out: an empty list, which is not the same as no background.
    table.assign(chance_above_background=0.5).to_csv(path, index=False)
    empty = ranking.unusual(path)
    assert empty is not None and empty.empty
    assert ranking.standouts(path, (2019, 2024)) == {"y": "2019–2024", "c": []}
    # No background at all: the map has no such corners either.
    table.drop(columns=["background_bike_crashes", "chance_above_background"]).to_csv(
        path, index=False
    )
    assert ranking.standouts(path, None)["c"] == []


def test_the_summary_records_the_months_the_crashes_cover() -> None:
    from bike_safety_ca.report import summary

    crashes = pd.DataFrame({"date": pd.to_datetime(["2015-01-02", "2026-09-30", "2020-05-05"])})
    assert list(summary.records(crashes).loc["all"]) == ["2015-01", "2026-09"]
    assert list(summary.records(crashes.iloc[:0]).loc["all"]) == ["", ""]


def test_a_blend_ranking_is_described_without_an_expected_count(tmp_path: Path) -> None:
    # The hand-built blend orders corners and gives no expected count: the list says so,
    # and promises no rate per 10 years.
    path = _ranking(tmp_path / "r.csv")
    table = pd.read_csv(path).assign(expected_bike_crashes=float("nan"), method="blend")
    table.to_csv(path, index=False)
    assert not ranking.has_estimates(table)
    (written,) = ranking.write(
        ranking.top(path, 3), "Example", (2015, 2024), tmp_path / "out", pdf=False
    )
    text = written.read_text()
    assert "The crash model could not be fitted here (too few bike crashes, or the fit" in text
    assert "an order, not an expected count" in text
    assert "expected per 10 years" not in text
    assert ranking.has_estimates(pd.read_csv(_ranking(tmp_path / "s.csv")))


def _corners(rows: list[tuple[int, object, float, float]]) -> pd.DataFrame:
    return pd.DataFrame(rows, columns=["intersection", "streets", "latitude", "longitude"])


# About 11 m of latitude.
STEP = 0.0001


def test_a_corner_of_one_street_is_named_by_the_nearest_cross_street() -> None:
    table = _corners(
        [
            (1, "Oak Road", 37.0, -122.0),
            (2, "Oak Road / Elm Street", 37.0 + 3 * STEP, -122.0),
            (3, "Oak Road / Ash Street", 37.0 + 6 * STEP, -122.0),
            (4, "Oak Road / Far Lane", 37.0 + 200 * STEP, -122.0),
            (5, "Pine Road / Fir Lane", 37.0 + 300 * STEP, -122.0),
        ]
    )
    name = ranking.namer(table)
    assert name(table.iloc[0]) == "Oak Road near Elm Street"
    # Two named streets keep their names; so does a corner with nothing named near it.
    assert name(table.iloc[1]) == "Oak Road / Elm Street"
    alone = _corners([(9, "Oak Road", 38.0, -122.0)])
    assert ranking.namer(pd.concat([table, alone]))(alone.iloc[0]) == "Oak Road"


def test_ramps_name_a_corner_at_an_interchange() -> None:
    table = _corners(
        [
            (1, "Big Expressway", 37.0, -122.0),
            (2, None, 37.0 + 6 * STEP, -122.0),
            (3, "Cross Avenue", 37.0 + 7 * STEP, -122.0),
            (4, "Cross Avenue / Side Road", 37.0 + 11 * STEP, -122.0),
        ]
    )
    assert (
        ranking.namer(table)(table.iloc[0])
        == "Big Expressway at the Cross Avenue exit, near Side Road"
    )


def test_read_gives_each_corner_its_reader_name(tmp_path: Path) -> None:
    path = tmp_path / "intersection_ranking.csv"
    _corners([(1, "Oak Road", 37.0, -122.0), (2, "Oak Road / Elm Street", 37.0003, -122.0)]).to_csv(
        path, index=False
    )
    table = ranking.read(path)
    assert [ranking.label(row) for _, row in table.iterrows()] == [
        "Oak Road near Elm Street",
        "Oak Road / Elm Street",
    ]
    # A table read without ``read`` is named by its streets.
    assert ranking.label(pd.Series({"streets": float("nan")})) == "unnamed"


def test_the_exit_is_the_street_of_the_corner_alone_in_range() -> None:
    # NN-03: the nearest name (Service Road, of a corner of two streets) is not the one tied
    # to the ramps; the corner of Cross Avenue alone is.
    table = _corners(
        [
            (1, "Big Expressway", 37.0, -122.0),
            (2, "Service Road / Birch Street", 37.0 + 2 * STEP, -122.0),
            (3, None, 37.0 + 4 * STEP, -122.0),
            (4, "Cross Avenue", 37.0 + 6 * STEP, -122.0),
        ]
    )
    assert ranking.namer(table)(table.iloc[0]) == "Big Expressway at the Cross Avenue exit"


def test_a_renamed_corner_keeps_its_streets_for_the_map(tmp_path: Path) -> None:
    # NN-01: the map joins a corner's layers by its streets, so a renamed one carries them.
    renamed = pd.Series({"streets": "Oak Road", "place_name": "Oak Road near Elm Street"})
    assert ranking._streets_if_renamed(renamed) == {"s": "Oak Road"}
    kept = pd.Series({"streets": "Oak Road / Elm Street", "place_name": "Oak Road / Elm Street"})
    assert ranking._streets_if_renamed(kept) == {}


def test_the_intersection_page_says_what_an_estimate_is_based_on(tmp_path: Path) -> None:
    row = ranking.top(_ranking(tmp_path / "r.csv"), 3).iloc[0]
    # The estimate is given over the count's own years first, so the two compare.
    assert ranking.basis(row, (2020, 2024)).startswith(
        "What the estimate is based on: a major road meets a main road, with 1 bike crash and"
        " 16 crashes involving only cars in 2020–2024. Our estimate for this intersection over"
        " the same years is about 4.2 bike crashes (8.5 per 10 years)."
    )
    assert "is about 4.2 bike crashes per 10 years." in ranking.basis(row, (2015, 2024))
    blend = row.copy()
    blend["expected_bike_crashes"] = float("nan")
    assert ranking.basis(blend, (2015, 2024)).startswith("What the rank is based on: ")
    assert "estimate" not in ranking.basis(blend, (2015, 2024))
