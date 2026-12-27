"""The city page's "Show more" folds, its "Changed, still watching" section, the sentence
above its stand-out table and its lines to the crash map's other views (Geoff,
2026-12-19). Every corner, crash and change here is made up."""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

import pandas as pd
import pytest
from test_few_crashes import CORNERS, _crashes, _numbers, _ranking, _rows
from test_site import _outputs

from bike_safety_ca.report import changed, ranking
from bike_safety_ca.site import build as site

# Made-up stand-out corners past ``CORNERS``, each with 4 crashes, fewer extra crashes
# than any of them, and the next rank: enough for both lists to run past their folds.
MANY = [
    (100 + i, f"Street {chr(65 + i)}{chr(65 + i)} / First Street", 4, 1.9 - i * 0.05, 0.99)
    for i in range(20)
]


def _at(si: int) -> list[float]:
    """Where ``_ranking`` puts the corner of intersection ``si``."""
    return [37.0 + si / 1000, -122.0 - si / 1000]


def _change(si: int, state: str = "watching", **more: Any) -> dict[str, Any]:
    """A listed change at the corner of ``si``, in ``state``, as ``checks.rough_change``
    writes it."""
    return {
        "at": _at(si),
        "state": state,
        "reason": "watch_years",
        "month": "2022-05",
        "changes": [{"month": "2022-05", "label": f"Protected bike lane {si}"}],
        "watch_years": 4,
    } | more


def _town(
    tmp_path: Path,
    corners: list[tuple[int, str, int, float, float]],
    *,
    changes: list[dict[str, Any]] = (),  # type: ignore[assignment]
    script: str = "",
    streets: list[str] | None = None,
    methods: tuple[str, str] | None = ("model", "model"),
    blank: tuple[str, ...] = (),
) -> tuple[str, Path]:
    """Exampleton's built city page and folder, with ``corners`` its ranked corners (in
    rank order), the listed ``changes``, more of its crash map's script (``script``) and
    its streets to study (``streets``, the corridor table's names) with how each part of
    their figures was made (``methods``: at corners, between them); the ranking's
    ``blank`` columns emptied."""
    config = _outputs(tmp_path)
    folder = tmp_path / "out" / "exampleton"
    ranked = _ranking(corners)
    for column in blank:
        ranked[column] = float("nan")
    ranked.to_csv(folder / "ranking" / "intersection_ranking.csv", index=False)
    held = _crashes() + [{"si": None, "y": 2020, "sv": "4", "la": True}] * 13
    (folder / "exampleton-crash-map.html").write_text(
        f"<html><body>map<script>{script}const DATA={json.dumps(held)};</script></body></html>"
    )
    if changes:
        (folder / changed.FILE).write_text(json.dumps({"corners": list(changes)}))
    if streets is not None:
        (folder / "corridors").mkdir()
        pd.DataFrame(
            {
                "name": streets,
                "km": 1.0,
                "past crashes": 3,
                "expected": [5.0 - i for i in range(len(streets))],
                "between corners": 1.0,
            }
        ).set_index("name").to_csv(folder / "corridors" / "corridor_forecast_cyclists_city.csv")
    if streets is not None and methods is not None:
        pd.DataFrame(
            {
                "outcome": ["all cyclists", "all cyclists, 17 or under"],
                "at corners": [methods[0], "past crashes"],
                "between corners": [methods[1], "past crashes"],
            }
        ).to_csv(folder / "corridors" / "corridor_forecast_methods.csv", index=False)
    out = tmp_path / "site"
    site.build(site.load(config, tmp_path), out, thumbnails=False)
    return (out / "exampleton" / "index.html").read_text(), out / "exampleton"


def _fold(page: str, summary: str) -> str:
    """The fold whose summary starts with ``summary``: its body."""
    at = page.index(f'<details class="fold"><summary>{summary}')
    return page[at : page.index("</details>", at)]


def _risky_numbers(part: str) -> list[int]:
    return [int(n) for n in re.findall(r'<tr><td class="n"[^>]*>(\d+)</td>', part)]


def test_the_risky_list_folds_ranks_6_to_20_with_their_change_notes(tmp_path: Path) -> None:
    # 27 corners: the table has the first five, the fold ranks 6 to 20 as the crash map
    # and the printed list have them, and no more. Rank 8, changed and still watched,
    # keeps its rank with its dated note.
    corners = [*CORNERS, *MANY]
    eighth = corners[7][0]
    page, city = _town(tmp_path, corners, changes=[_change(eighth)])
    model = page[page.index('<h2 id="model"') : page.index('<h2 id="crashes"')]
    assert _risky_numbers(model[: model.index("</table>")]) == [1, 2, 3, 4, 5]
    fold = _fold(model, "Show ranks 6 to 20")
    assert _risky_numbers(fold) == list(range(6, 21))
    assert '<table class="corners"><thead><tr><th class="n">Rank</th>' in fold
    row = fold[fold.index(corners[7][1]) :].split("</tr>")[0]
    assert (
        f'<span class="sub change-note">Changed: Protected bike lane {eighth}, May 2022.</span>'
        in row
    )
    # Each folded row is labelled for a phone, as the table's are.
    assert 'data-label="Expected per 10 years"' in fold and "Recorded" not in fold
    # Gum, 7th, has no page: its row has no page link, and the fold makes none.
    gum = fold[fold.index("Gum Street") :].split("</tr>")[0]
    assert "corner-page" not in gum and not (city / "corner" / "gum-street-first-street").exists()
    # Alder, 1st on the risky list and with a page, keeps its link in the table.
    assert "corner/alder-street-first-street/index.html" in model[: model.index("</table>")]


def test_a_short_risky_list_has_a_fold_only_past_five(tmp_path: Path) -> None:
    page, _ = _town(tmp_path / "five", CORNERS[:5])
    assert '<details class="fold"><summary>Show rank' not in page.split('id="unusual"')[0]
    page, _ = _town(tmp_path / "six", CORNERS[:6])
    assert _risky_numbers(_fold(page, "Show rank 6</summary>")) == [6]


def test_the_stand_out_fold_stops_at_the_crash_map_s_tenth(tmp_path: Path) -> None:
    # 27 stand-out corners: the table has five, the fold the map's 6 to 10, and the link
    # leads to all 27 on the map (a big city's 260 are capped the same way).
    page, _ = _town(tmp_path, [*CORNERS, *MANY], script='const UNUSUAL={"y":"x","c":[{"c":1}]};')
    assert _numbers(page) == [1, 2, 3, 4, 5]
    assert _numbers(page, folded=True) == [6, 7, 8, 9, 10]
    fold = _fold(page[page.index('id="unusual"') :], "Show ranks 6 to 10")
    assert '<th class="n">Rank</th>' in fold
    assert "See all 27 on the map" in page
    assert "The table shows the first 5 of " in page
    # Alder, weak, is the map's 27th: past the fold, said to be left out.
    assert "Alder" not in [name for name, _ in _rows(page, folded=True)]
    assert "Another intersection has only 2 bike crashes. It is at the end" in page


def test_the_finding_above_the_stand_out_table_is_the_test_s_not_a_city_total(
    tmp_path: Path,
) -> None:
    # Seven stand-out corners, one of them (2 crashes) on too few to be sure: the test's
    # figure leads, and the list's crashes are not totalled against the usual count.
    page, _ = _town(tmp_path, CORNERS)
    said = (
        f"{ranking.UNUSUAL_RESULT}. The evidence is stronger at 6 of these 7"
        " intersections. The other one has had only 2 bike crashes, too few to be sure it"
        " stands out."
    )
    # What it says of this list stands above it; the test's figure is with the method.
    result, _, here = said.partition(". ")
    section = page[page.index('<h2 id="unusual"') : page.index('<h2 id="model"')]
    assert section.index(here) < section.index('<table class="corners"')
    assert section.index("<summary>How this is worked out</summary>") < section.index(result)
    assert "Together, the" not in page
    # The figure once, its range in the caveat below; the line above the list counts the six.
    assert page.count("2.7 times") == 1
    assert f"The test's figure is {ranking.UNUSUAL_RANGE}." in page
    assert (
        "The evidence is stronger at 6 of these 7 intersections. The other one has had only"
        " 2 bike crashes" in section
    )
    # One corner on enough crashes, with and without one on too few: "1 intersection".
    for n, (corners, more) in enumerate(
        (
            (CORNERS[1:2], "The one intersection on this list has had at least 3 bike crashes."),
            (CORNERS[:2], "The evidence is stronger at 1 of these 2 intersections. The other one"),
        )
    ):
        page, _ = _town(tmp_path / str(n), corners)
        assert f"not a finding that an intersection is unsafe. {more}" in page
    # A city with no stand-out corner has no sentence.
    quiet = [(c[0], c[1], c[2], c[3], 0.5) for c in CORNERS]
    page, _ = _town(tmp_path / "quiet", quiet)
    assert "Places to look first, not a finding" not in page
    assert "on this list have" not in page and "The evidence is stronger" not in page
    assert "No intersection in the city has more crashes than similar" in page


@pytest.mark.parametrize(
    ("weak", "said"),
    [
        ([], ""),
        ([False], " The one intersection on this list has had at least 3 bike crashes."),
        (
            [True],
            " The one intersection on this list has had only 2 bike crashes, too few to be sure"
            " it stands out.",
        ),
        (
            [True] * 3,
            " All 3 intersections on this list have had only 2 bike crashes each, too few to be"
            " sure they stand out.",
        ),
        ([False] * 2, " Both intersections on this list have had at least 3 bike crashes."),
        ([False] * 3, " All 3 intersections on this list have had at least 3 bike crashes."),
        (
            [False, True, True],
            " The evidence is stronger at 1 of these 3 intersections. The other 2 have had only"
            " 2 bike crashes each, too few to be sure they stand out.",
        ),
        (
            [False, False, True],
            " The evidence is stronger at 2 of these 3 intersections. The other one has had only"
            " 2 bike crashes, too few to be sure it stands out.",
        ),
    ],
)
def test_the_finding_says_how_many_rest_on_too_few_crashes(weak: list[bool], said: str) -> None:
    found = site.listed_finding(pd.DataFrame({"weak": weak}))
    assert found == (f"{ranking.UNUSUAL_RESULT}.{said}" if weak else "")


def test_changed_corners_still_watched_are_listed_with_their_notes(tmp_path: Path) -> None:
    # Seven watched corners, one still seeing crashes, one with a serious crash since; one
    # cleared (on no list) and one only noted (still listed). The section lists the seven
    # in the map's order, five shown and two under a fold, with no counts.
    watched = [c[0] for c in MANY[:7]]
    rows = [_change(si) for si in watched]
    rows[0]["still_seeing"] = True
    rows[1]["serious_years"] = [2024]
    rows += [_change(MANY[7][0], "cleared"), _change(MANY[8][0], "noted")]
    page, _ = _town(tmp_path, [*CORNERS, *MANY], changes=rows)
    section = page[page.index('<h3 id="watching">Changed, still watching</h3>') :]
    section = section[: section.index('id="routes"') if 'id="routes"' in section else None]
    shown = section[: section.index("</ul>")]
    names = re.findall(r"<li>(?:<a [^>]*>)?([^<]*)", section)
    assert names == [c[1] for c in MANY[:7]]
    assert len(re.findall(r"<li>", shown)) == 5
    folded = _fold(section, "Show 2 more")
    assert MANY[5][1] in folded and MANY[6][1] in folded
    first = shown[shown.index(MANY[0][1]) :].split("</li>")[0]
    assert (
        f'<span class="sub">Changed: Protected bike lane {MANY[0][0]}, May 2022.</span>'
        '<span class="sub"><strong>Still seeing crashes.</strong></span>' in first
    )
    second = shown[shown.index(MANY[1][1]) :].split("</li>")[0]
    assert '<span class="sub">A serious crash was recorded here in 2024.</span>' in second
    assert "Still seeing" not in second
    # The date once, no counts, no verdict.
    assert first.count("May 2022") == 1
    for said in ("fixed", "worked", "fewer", "Recorded", "per year", "before"):
        assert said not in shown.split("</p>", 1)[1], said
    assert "We leave each one off the list for four years" in section
    assert "“Still seeing crashes” means there have already been enough since" in section
    # The cleared one is on no list; the noted one stays on the stand-out list.
    assert MANY[7][1] not in section and MANY[8][1] not in section
    # None of them has a page: named, not linked.
    assert "<a " not in shown.split("</p>", 1)[1]


def test_a_city_with_no_watched_corner_has_no_section(tmp_path: Path) -> None:
    page, _ = _town(tmp_path, CORNERS, changes=[_change(CORNERS[1][0], "noted")])
    assert 'id="watching"' not in page and "Changed, still watching" not in page


def test_the_crash_map_s_other_views_are_pointed_to_where_the_city_has_them(
    tmp_path: Path,
) -> None:
    kinds = [{"c": 1, "n": "Birch Street / First Street"}, {"c": 2, "n": "Cedar Street / First"}]
    study = [{"n": 1, "name": "Alder Street"}]
    streets = [f"{s} Street (Exampleton)" for s in ("Alder", "Birch", "Cedar", "Dogwood")]
    page, _ = _town(
        tmp_path,
        CORNERS,
        script=f"const KINDS={json.dumps(kinds)};const STUDY={json.dumps(study)};",
        streets=streets,
    )
    assert (
        "<p>At 2 intersections one kind of crash is unusually common, compared with the"
        ' city\'s other intersections. <a href="crash-map.html?marks=kinds">See them on the'
        " crash map</a>.</p>" in page
    )
    assert (
        '<h3 id="streets">Streets to study</h3><p>The 3 streets to look at'
        ' first for bike crashes:</p><ol class="streets"><li>Alder Street</li>'
        "<li>Birch Street</li><li>Cedar Street</li></ol>"
        '<p><a href="crash-map.html?view=streets">See the streets to study on the crash'
        " map</a>.</p>" in page
    )
    assert "<li>Dogwood Street</li>" not in page
    # The crash map with a stand-out view opens the kinds on it.
    page, _ = _town(
        tmp_path / "unusual",
        CORNERS,
        script=f'const UNUSUAL={{"y":"x","c":[{{"c":1}}]}};const KINDS={json.dumps(kinds[:1])};',
    )
    assert (
        "At one intersection one kind of crash is unusually common" in page
        and 'href="crash-map.html?view=unusual&amp;marks=kinds">See it on the crash map' in page
    )
    # Neither without them.
    page, _ = _town(tmp_path / "none", CORNERS)
    assert "kind of crash is unusually common" not in page and "Streets to study" not in page


def test_the_folds_print_open_without_their_summary() -> None:
    css = (Path(site.__file__).parent / "style.css").read_text()
    printed = css[css.index("@media print {") :]
    printed = printed[: printed.index("\n}\n")]
    assert "details.fold > summary { display: none; }" in printed
    assert "details.fold::details-content { content-visibility: visible; }" in printed


def test_stacked_on_a_phone_the_rank_reads_as_on_the_risky_list() -> None:
    """The stand-out numbers no longer skip (one order everywhere, Geoff 2026-12-19), so
    the "Map #" column and its stacked "#" mark are gone: a plain rank, as the risky
    list's."""
    css = (Path(site.__file__).parent / "style.css").read_text()
    assert "Map #" not in css


def test_a_streets_list_partly_on_recorded_crashes_does_not_credit_the_model(
    tmp_path: Path,
) -> None:
    streets = [f"{s} Street (Exampleton)" for s in ("Alder", "Birch", "Cedar")]
    # One part fell back on recorded crashes: ranked, with no model credited and no reason.
    page, _ = _town(tmp_path, CORNERS, streets=streets, methods=("past crashes", "model"))
    assert "The 3 streets to look at first for bike crashes:</p>" in page
    assert "street model" not in page and "too few" not in page.split("Streets to study")[1]
    # Both parts did: the streets with the most recorded crashes.
    page, _ = _town(tmp_path / "past", CORNERS, streets=streets, methods=("past crashes",) * 2)
    assert "The 3 streets with the most recorded bike crashes:</p>" in page
    # No record of how they were made: said neutrally.
    page, _ = _town(tmp_path / "old", CORNERS, streets=streets, methods=None)
    assert "The 3 streets to look at first for bike crashes:</p>" in page
    assert "street model" not in page


def test_the_other_views_stand_without_a_stand_out_test(tmp_path: Path) -> None:
    # A ranking with no background to judge stand-outs by: no stand-out section, but the
    # crash map's kinds and streets to study are still pointed to.
    kinds = [{"c": 1, "n": "Birch Street / First Street"}]
    study = [{"n": 1, "name": "Alder Street"}]
    page, _ = _town(
        tmp_path,
        CORNERS,
        script=f"const KINDS={json.dumps(kinds)};const STUDY={json.dumps(study)};",
        streets=["Alder Street (Exampleton)"],
        blank=("background_bike_crashes", "chance_above_background"),
    )
    assert 'id="unusual"' not in page
    assert 'href="crash-map.html?marks=kinds">See it on the crash map</a>' in page
    assert 'href="crash-map.html?view=streets">See the streets to study' in page


def test_a_table_left_empty_still_folds_the_crash_map_s_first(tmp_path: Path) -> None:
    # One stand-out corner, on too few crashes and on no school route: none in the table,
    # but the map's number 1 is under the fold, with the sentence counting it.
    page, _ = _town(tmp_path, CORNERS[:1], script='const UNUSUAL={"y":"x","c":[{"c":1}]};')
    section = page[page.index('<h2 id="unusual"') :]
    # The only stand-out table is the fold's.
    assert section.index('<details class="fold">') < section.index('<table class="corners"')
    assert _numbers(page, folded=True) == [1]
    assert "Show rank 1</summary>" in page
    assert "has only 2 bike crashes, so none is in the table.</p>" in page
    assert (
        " The one intersection on this list has had only 2 bike crashes, too few to be sure"
        " it stands out. Where nothing is suggested, start with the police reports and a"
        " visit.</p>" in page
    )
    assert "See these intersections on the map" in page
    assert "is not listed here" not in page


def test_a_city_with_no_ranked_corner_still_points_to_its_streets(tmp_path: Path) -> None:
    study = [{"n": 1, "name": "Elm Street"}]
    config = _outputs(tmp_path)
    folder = tmp_path / "out" / "exampleton"
    (folder / "exampleton-crash-map.html").write_text(
        f"<html><body>map<script>const STUDY={json.dumps(study)};</script></body></html>"
    )
    (folder / "corridors").mkdir()
    pd.DataFrame(
        {"name": ["Elm Street (Exampleton)"], "km": 1.0, "past crashes": 3, "expected": 5.0}
    ).set_index("name").to_csv(folder / "corridors" / "corridor_forecast_cyclists_city.csv")
    (folder / "ranking" / "intersection_ranking.csv").unlink()
    out = tmp_path / "site"
    site.build(site.load(config, tmp_path), out, thumbnails=False)
    page = (out / "exampleton" / "index.html").read_text()
    assert 'id="model"' not in page
    assert (
        '<h2 id="map-views">On the crash map</h2><h3 id="streets">Streets to study</h3>'
        "<p>The street to look at first for bike crashes:</p>"
        '<ol class="streets"><li>Elm Street</li></ol>' in page
    )
    assert 'href="crash-map.html?view=streets">See the streets to study' in page


def test_the_stand_out_corners_are_a_section_with_their_finding_first(tmp_path: Path) -> None:
    # The stand-out corners are a section of their own, listed among the page's sections,
    # opening on their finding; under them the streets to study, the corners where one
    # kind of crash is common, then the changed corners still watched, each headed.
    kinds = [{"c": 1, "n": "Birch Street / First Street"}]
    study = [{"n": 1, "name": "Alder Street"}]
    streets = [f"{s} Street (Exampleton)" for s in ("Alder", "Birch", "Cedar")]
    page, _ = _town(
        tmp_path,
        [*CORNERS, *MANY],
        changes=[_change(MANY[0][0])],
        script='const UNUSUAL={"y":"x","c":[{"c":1}]};'
        f"const KINDS={json.dumps(kinds)};const STUDY={json.dumps(study)};",
        streets=streets,
    )
    nav = page[page.index('id="sections"') : page.index("</nav>", page.index('id="sections"'))]
    links = re.findall(r'href="#([^"]+)"', nav)
    assert links[:3] == ["unusual", "model", "crashes"]
    assert "More crashes than similar intersections</a>" in nav
    model = page.index('<h2 id="model"')
    section = page.index('<h2 id="unusual"')
    # The two lists come first on the page (Geoff, 2026-12-22): the stand-out one, then the
    # risky one, then the menu of the page's other sections.
    assert section < model < page.index('id="sections"') < page.index('<h2 id="crashes"')
    order = [
        page.index(said, section)
        for said in (
            '<table class="corners"',
            '<details class="fold"><summary>Show rank',
            '<details class="fold how"><summary>How this is worked out</summary>',
            "<p>In a test on the later",
            '<p class="def"><b>More crashes than similar intersections (“Stand-out” for short):</b>',
            '<p class="caveat">',
            '<h3 id="streets">Streets to study</h3>',
            '<h3 id="kinds">Intersections where one kind of crash is unusually common</h3>',
            '<h3 id="watching">Changed, still watching</h3>',
            '<p class="to-sections">',
        )
    ]
    assert order == sorted(order)
    # Nothing else between the section's name and what the list says of itself.
    assert (
        page[section:]
        .split("</h2>", 1)[1]
        .startswith(
            '<p class="what">Places to look first, not a finding that an intersection is unsafe.'
        )
    )


def test_without_a_stand_out_test_the_streets_stay_with_the_risky_corners(
    tmp_path: Path,
) -> None:
    page, _ = _town(
        tmp_path,
        CORNERS,
        streets=["Alder Street (Exampleton)"],
        blank=("background_bike_crashes", "chance_above_background"),
    )
    assert 'href="#unusual"' not in page
    model = page[page.index('<h2 id="model"') :]
    model = model[: model.index('<p class="to-sections">')]
    assert '<h3 id="streets">Streets to study</h3>' in model
    assert 'id="kinds"' not in page


def test_the_switch_shows_one_list_and_both_are_there_without_it(tmp_path: Path) -> None:
    # Both lists are in the page and shown; the switch, hidden until its script runs, is
    # two buttons, the stand-out list pressed (Geoff, 2026-12-22).
    page, _ = _town(tmp_path / "both", CORNERS)
    top = page[page.index('<div class="toplists"') : page.index('id="sections"')]
    assert top.startswith('<div class="toplists" data-switch>')
    assert 'aria-label="Which intersections to show" hidden>' in top
    assert (
        '<button type="button" data-list="unusual" aria-pressed="true">Stand-out</button>'
        '<button type="button" data-list="model" aria-pressed="false">Risky</button>'
    ) in top
    assert re.findall(r'<section class="toplist" id="(.*?)"', top) == ["list-unusual", "list-model"]
    assert not re.search(r"<section class=\"toplist\"[^>]*hidden", top)
    assert '<script src="../city.js" defer></script>' in top
    # A city with nothing on the stand-out list shows both, with no switch.
    quiet = [(c[0], c[1], c[2], c[3], 0.5) for c in CORNERS]
    page, _ = _town(tmp_path / "quiet", quiet)
    assert "data-switch" not in page and "city.js" not in page
    assert page.index('id="list-unusual"') < page.index('id="list-model"')


def test_the_example_on_the_home_page_is_the_surest_record(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    # The top stand-out corner of the ranked city, with its own figures and a link to it.
    _town(tmp_path, CORNERS)
    home = (tmp_path / "site" / "index.html").read_text()
    assert home.count('<p class="example">') == 1
    said = home[home.index('<p class="example">') :]
    assert re.search(
        r"police recorded \d+ bike crashes at .+? in Exampleton in 2019–2020\. A similar"
        r' intersection would have .+? <a href="exampleton/corner/[a-z0-9-]+/index\.html">',
        said,
    )
    held = site.load(tmp_path / "cities.yaml", tmp_path).cities
    assert site._finding(held)
    # Not from a city whose police reports appear to be missing, nor on a record that
    # could still be chance.
    with monkeypatch.context() as m:
        m.setattr(site, "reporting_caution", lambda city: "Some are missing.")
        assert site._finding(held) == ""
    monkeypatch.setattr(site.ranking, "VERY_LIKELY", 1.1)
    assert site._finding(held) == ""


def test_a_street_to_study_opens_the_map_at_it_only_where_the_map_knows_it(
    tmp_path: Path,
) -> None:
    study = [{"c": n, "name": name} for n, name in enumerate(["Elm Street", "Route 9"], 1)]
    script = (
        f"const STUDY={json.dumps(study)};const LABELS="
        f"{json.dumps([['elm street', 37.0, -122.0], ['Route 90', 37.0, -122.0]])};"
    )
    page, _ = _town(tmp_path, CORNERS, script=script, streets=["Elm Street", "Route 9"])
    assert '<a href="crash-map.html?view=streets&amp;find=Elm%20Street">Elm Street</a>' in page
    # "Route 90" is not "Route 9": the map's search would only offer a guess.
    assert "<li>Route 9</li>" in page


def test_a_street_the_map_names_with_a_compass_word_is_linked_by_that_name(
    tmp_path: Path,
) -> None:
    study = [{"c": n, "name": name} for n, name in enumerate(["Elm Street", "Oak Street"], 1)]
    labels = ["West Elm Street", "North Oak Street", "South Oak Street", "Key West Elm Street"]
    script = (
        f"const STUDY={json.dumps(study)};const LABELS="
        f"{json.dumps([[name, 37.0, -122.0] for name in labels])};"
    )
    page, _ = _town(tmp_path, CORNERS, script=script, streets=["Elm Street", "Oak Street"])
    assert (
        '<a href="crash-map.html?view=streets&amp;find=West%20Elm%20Street">Elm Street</a>' in page
    )
    # The map has Oak Street in two parts, and a link to one would leave the other out.
    assert "<li>Oak Street</li>" in page
