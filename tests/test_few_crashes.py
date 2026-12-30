"""A stand-out corner resting on too few crashes (Geoff, 2026-12-18): 2 or fewer bike
crashes, however serious (Geoff, 2026-12-19), is weak evidence; a serious or fatal one
among them is said as a fact of its own. The city page, the crash map, the corner pages
and the printed reports list it after the others and say "Only 2 crashes: too few to be
sure" (the reports since Geoff, 2026-12-20: "match the site's order"). One rule, ``few_crashes.weak``,
for all of them. Every corner and crash here is made up."""

from __future__ import annotations

import json
import re
import types
from pathlib import Path
from typing import Any, cast

import pandas as pd
from test_movement_page import AWAY, _node, _page_script
from test_site import _outputs

from bike_safety_ca.actions import facts
from bike_safety_ca.model import few_crashes
from bike_safety_ca.report import changed, corner_states, ranking
from bike_safety_ca.site import build as site

FEW_SAID = "Only 2 crashes: too few to be sure"
FEW, MAYBE, CLEAR = "2 crashes", "could be chance", "clear"  # a city page row (``_rows``)


def test_the_one_rule_for_too_few_crashes() -> None:
    assert few_crashes.FEW == facts.FEW == 2
    assert few_crashes.SEVERE == facts.SEVERE == ("1", "2")
    assert few_crashes.weak(2, 0) and few_crashes.weak(1, 0)
    # A serious or fatal crash among them does not make so few stronger (Geoff,
    # 2026-12-19: in a split-half check such corners came in under the others).
    assert few_crashes.weak(2, 1) and few_crashes.weak(2, 2)
    assert not few_crashes.weak(3, 0) and not few_crashes.weak(3, 1)
    # It is said on its own, after "too few to be sure".
    assert few_crashes.severe_words(0, 0, 2) == ""
    assert few_crashes.severe_words(1, 0, 2) == "One was serious."
    assert few_crashes.severe_words(2, 0, 2) == "Both were serious."
    assert few_crashes.severe_words(1, 1, 2) == "One was fatal."
    assert few_crashes.severe_words(2, 1, 2) == "One was fatal and one serious."
    assert few_crashes.severe_phrase(0, 0, 2) == "none serious or fatal"
    assert few_crashes.severe_phrase(1, 0, 2) == "one serious"


def _corner(bike: int, crashes: list[dict[str, Any]]) -> facts.Corner:
    row = pd.Series(
        {"streets": "A / B", "observed_bike_crashes": bike}
        | {"background_bike_crashes": 0.1, "place": 1, "latitude": 37.0, "longitude": -122.0}
    )
    return facts.Corner(row, crashes)


def test_the_report_lists_the_corners_the_rule_calls_weak_after_the_others() -> None:
    weak = _corner(2, [{"sv": "3"}, {"sv": "4"}])
    serious = _corner(2, [{"sv": "2"}, {"sv": "4"}])
    strong = _corner(3, [{"sv": "3"}, {"sv": "4"}, {"sv": "4"}])
    kept, left = facts.choose([weak, serious, strong])
    # Both 2-crash corners follow the stronger one, the one with a serious crash first, as
    # the site's order puts them (none here is on a school route).
    assert kept == [strong, serious, weak] and left == []


# Made-up stand-out corners, in the order of their extra crashes: (intersection, streets,
# bike crashes, expected, chance). Every one is above the test (2 or more, chance 0.9).
CORNERS = [
    (11, "Alder Street / First Street", 2, 2.6, 0.99),  # weak: 2, none serious
    (12, "Birch Street / First Street", 5, 2.5, 0.99),
    (13, "Cedar Street / First Street", 3, 2.4, 0.97),  # 3, one serious: not weak
    (14, "Dogwood Street / First Street", 4, 2.3, 0.92),
    (15, "Elder Street / First Street", 6, 2.2, 0.99),
    (16, "Fir Street / First Street", 3, 2.1, 0.99),
    (17, "Gum Street / First Street", 4, 2.0, 0.99),
]


def _crashes(years: tuple[int, int] = (2019, 2020)) -> list[dict[str, Any]]:
    """Each corner's bike crashes as a crash map holds them: Cedar's first serious, the
    rest minor; and a serious one at Alder outside the ranking's years, which does not
    count."""
    rows = []
    for site_id, _, bike, _, _ in CORNERS:
        for n in range(bike):
            serious = site_id == 13 and n == 0
            rows.append({"si": site_id, "y": years[n % 2], "sv": "2" if serious else "4"})
    rows.append({"si": 11, "y": 2015, "sv": "1"})
    return rows


def _ranking(corners: list[tuple[int, str, int, float, float]]) -> pd.DataFrame:
    return pd.DataFrame(
        {
            "rank": range(1, len(corners) + 1),
            "intersection": [c[0] for c in corners],
            "streets": [c[1] for c in corners],
            "latitude": [37.0 + c[0] / 1000 for c in corners],
            "longitude": [-122.0 - c[0] / 1000 for c in corners],
            "in_city": True,
            "major": "Arterial",
            "minor": "Local",
            "observed_bike_crashes": [c[2] for c in corners],
            "car_crashes": 5,
            "expected_bike_crashes": [c[3] for c in corners],
            "background_bike_crashes": 0.2,
            "chance_above_background": [c[4] for c in corners],
            "first_year": 2019,
            "last_year": 2020,
        }
    )


def _states(
    path: Path,
    crashes: list[dict[str, Any]] | None,
    years: tuple[int, int] | None,
    school: dict[int, int] | None = None,
) -> corner_states.States:
    """The corner states decided from the ranking at ``path`` and ``crashes``, with the
    students at each weak corner (``school``) as the route studies would give them."""
    return corner_states.States(
        corner_states.decide(
            path,
            crashes=crashes,
            years=years,
            school=(lambda points: school) if school is not None else None,
        )
    )


def _judged(
    path: Path,
    crashes: list[dict[str, Any]] | None,
    years: tuple[int, int] | None,
    school: dict[int, int] | None = None,
) -> pd.DataFrame:
    """Every stand-out corner as the pages list them, from those states."""
    found = corner_states.listing_rows(
        ranking.read(path), _states(path, crashes, years, school), watched=True
    )
    assert found is not None
    return found


def _relisted(
    path: Path,
    held: dict[str, Any],
    crashes: list[dict[str, Any]],
    years: tuple[int, int] | None,
    school: dict[int, int] | None = None,
) -> dict[str, Any]:
    """A crash map's stand-out list (``held``) as those states list it."""
    out, _ = corner_states.map_lists(_states(path, crashes, years, school), held, (), years)
    assert out is not None
    return out


def test_a_weak_corner_goes_last_and_says_it_has_too_few_crashes(tmp_path: Path) -> None:
    path = tmp_path / "intersection_ranking.csv"
    _ranking(CORNERS).to_csv(path, index=False)
    listed = ranking.unusual(path)
    assert listed is not None
    judged = _judged(path, _crashes(), (2019, 2020))
    names = [ranking.label(row).split(" ")[0] for _, row in judged.iterrows()]
    assert names == ["Birch", "Cedar", "Dogwood", "Elder", "Fir", "Gum", "Alder"]
    assert judged.weak.tolist() == [False] * 6 + [True]
    alder, cedar = judged.iloc[-1], judged.iloc[1]
    assert ranking.chance(alder) == FEW_SAID
    assert ranking.chance(cedar) == "Hard to explain by chance"  # 3 crashes, one serious
    assert ranking.stands_out(alder, (2019, 2020)).endswith(f"over those years. {FEW_SAID}.")
    assert ranking.stands_out(cedar, (2019, 2020)).endswith("Hard to explain by chance.")
    # Without the map's crashes the count still judges Alder (review SL-02): it goes last
    # and says too few, and its severity is unknown, not none.
    unjudged = _judged(path, None, (2019, 2020))
    assert unjudged.streets.tolist() == judged.streets.tolist()
    assert unjudged.weak.tolist() == [False] * 6 + [True]
    assert unjudged.severe.isna().all() and unjudged.fatal.isna().all()
    assert ranking.chance(unjudged.iloc[-1]) == FEW_SAID
    assert ranking.chance(unjudged.iloc[0]) == "Hard to explain by chance"
    # The ranking alone, with no states, judges by the count too.
    assert "weak" not in listed and ranking.chance(listed.iloc[0]) == FEW_SAID
    # A serious crash outside the ranking's years counts with no years to hold it to,
    # though it does not make Alder stronger.
    assert alder.severe == 0
    every_year = _judged(path, _crashes(), None)
    assert every_year.iloc[-1].severe == 1 and every_year.iloc[-1].weak
    assert ranking.chance(every_year.iloc[-1]) == f"{FEW_SAID}. One was fatal."


def test_the_crash_map_s_data_puts_weak_corners_last_numbered_again(tmp_path: Path) -> None:
    path = tmp_path / "intersection_ranking.csv"
    _ranking(CORNERS).to_csv(path, index=False)
    held = ranking.standouts(path, (2019, 2020))
    assert [c["n"].split(" ")[0] for c in held["c"]][:2] == ["Alder", "Birch"]
    out = _relisted(path, held, _crashes(), (2019, 2020))
    assert [c["c"] for c in out["c"]] == list(range(1, 8))
    alder, cedar = out["c"][-1], out["c"][1]
    assert alder["n"].startswith("Alder") and alder["f"] is True
    assert alder["w"] == (
        "2 bike crashes recorded in 2019–2020, where a similar intersection would usually have"
        f" about 0.2 over those years. {FEW_SAID}."
    )
    assert cedar["n"].startswith("Cedar") and "f" not in cedar
    assert cedar["w"].endswith("Hard to explain by chance.")
    # The list the report prints from the map's own crashes is numbered as the map is.
    page = f"<script>const DATA={json.dumps(_crashes())};</script>"
    assert ranking.held_crashes(page) == _crashes()
    assert ranking.held_crashes("<html>no crashes</html>") is None
    assert ranking.held_crashes("<script>const DATA={broken</script>") is None
    judged = corner_states.listing_rows(
        ranking.read(path), _states(path, ranking.held_crashes(page), (2019, 2020))
    )
    assert judged is not None
    text = ranking.unusual_markdown(judged, "Exampleton", (2019, 2020))
    assert f"| 7 | Alder Street / First Street | 2 | about 0.2 | {FEW_SAID} |" in text
    assert "| 2 | Cedar Street / First Street | 3 | about 0.2 | Hard to explain by chance |" in text
    assert "then any with only 2 bike crashes last: too few to be sure" in text
    assert "with the most extra" not in text


def test_the_crash_map_says_a_weak_corner_has_too_few_crashes() -> None:
    base = {"si": 7, "lat": 34.05, "lon": -118.05, "x": 1.2, "v": True, "t": 0.4}
    corners = {
        "y": "2019–2024",
        "c": [
            base | {"c": 1, "n": "A / B", "o": 3, "w": "3 bike crashes recorded."},
            base
            | {"c": 2, "si": 8, "n": "C / D", "lat": 34.06, "o": 2, "f": True}
            | {"w": f"2 bike crashes recorded. {FEW_SAID}. One was serious."}
            | {"sx": "One was serious."},
        ],
    }
    found = _node(
        _page_script([AWAY], unusual=corners),
        "const t=s=>s.replace(/<[^>]*>/g,' ').replace(/\\s+/g,' ');"
        "console.log(JSON.stringify({list:t(unusualTable()),key:t(unusualLegend()),"
        "pop:t(unPop(UNUSUAL.c[1])),tier:UNUSUAL.c.map(UTIER)}));",
    )
    # Its badge and circle take the weakest colour, though its chance is "very likely".
    assert found["tier"] == [1, 0]
    assert "C / D · only 2 crashes: too few to be sure. One was serious." in found["list"]
    assert "2 , hard to explain by chance C / D" not in found["list"]
    assert "1 , hard to explain by chance A / B" in found["list"]
    assert "Listed last, in light purple: those with only 2 bike crashes" in found["list"]
    assert "only 2 crashes: too few to be sure" in found["key"]
    # The card says it straight after the count, and has no bars for so few.
    assert "Too few to be sure." in found["pop"] and "This corner" not in found["pop"]
    # A map with no weak corner says nothing of them.
    plain = {"y": "2019–2024", "c": corners["c"][:1]}
    none = _node(
        _page_script([AWAY], unusual=plain),
        "console.log(JSON.stringify([unusualTable(),unusualLegend()]));",
    )
    assert not any("too few" in part for part in none)


def _city(
    tmp_path: Path,
    corners: list[tuple[int, str, int, float, float]],
    unusual: dict[str, Any] | None = None,
) -> Path:
    """The made-up site with ``corners`` as Exampleton's stand-out corners, and its crash
    map holding their crashes and, where given, the stand-out corners as ``unusual``
    (with links that open a corner); the built city's folder."""
    config = _outputs(tmp_path)
    folder = tmp_path / "out" / "exampleton"
    _ranking(corners).to_csv(folder / "ranking" / "intersection_ranking.csv", index=False)
    # As many crashes in the city as its summary counts (13), none at a corner, so the
    # site's check of the map against the summary passes.
    held = _crashes() + [{"si": None, "y": 2020, "sv": "4", "la": True}] * 13
    head = '<head><meta name="crash-map-links" content="corner"></head>' if unusual else ""
    listed = f"const UNUSUAL={json.dumps(unusual)};" if unusual else ""
    (folder / "exampleton-crash-map.html").write_text(
        f"<html>{head}<body>map<script>{listed}const DATA={json.dumps(held)};</script>"
        "</body></html>"
    )
    out = tmp_path / "site"
    site.build(site.load(config, tmp_path), out, thumbnails=False)
    return out / "exampleton"


def _rows(page: str, folded: bool = False) -> list[tuple[str, str]]:
    """The stand-out table's rows (``folded``: those under its "Show more" fold): each
    corner's first street, and ``FEW`` for 2 crashes, ``MAYBE`` where "Why here" says it
    could still be chance, else ``CLEAR``. The section's opening gives the one caution for
    the corners with 2 crashes."""
    table = page[page.index('<h2 id="unusual"') :]
    if folded:
        table = table[table.index('<details class="fold">') :]
    table = table[: table.index("</table>")]
    found = []
    for row in table.split("<tr>")[2:]:
        cell = row.split('data-label="Intersection">')[1]
        name = cell.removeprefix("<a ").split(">", 1)[1] if cell.startswith("<a ") else cell
        why = row.split('<b class="why-label">Why here:</b> ')[1].split("</td>")[0]
        few, maybe = why.startswith("2 bike crashes"), "Could still be chance." in why
        assert not (few and ("Worth looking at" in why or maybe))
        found.append((name.split(" ")[0], FEW if few else MAYBE if maybe else CLEAR))
    return found


# Four more stronger corners, with fewer extra crashes than any of ``CORNERS``.
MORE = [
    (18, "Hazel Street / First Street", 4, 1.9, 0.99),
    (19, "Ivy Street / First Street", 4, 1.8, 0.99),
    (20, "Juniper Street / First Street", 4, 1.7, 0.99),
    (21, "Kapok Street / First Street", 4, 1.6, 0.99),
]


def _numbers(page: str, folded: bool = False) -> list[int]:
    """The stand-out table's numbers (the crash map's), or its fold's."""
    table = page[page.index('<h2 id="unusual"') :]
    if folded:
        table = table[table.index('<details class="fold">') :]
    table = table[: table.index("</table>")]
    return [int(n) for n in re.findall(r'<tr><td class="n"[^>]*>(\d+)</td>', table)]


def test_the_city_page_keeps_weak_corners_out_of_its_top_five(tmp_path: Path) -> None:
    city = _city(tmp_path, CORNERS)
    page = (city / "index.html").read_text()
    # Alder has the most extra crashes but rests on 2, none serious: not among the five.
    # Cedar, with 3 and one serious, keeps its place and its wording.
    assert _rows(page) == [
        ("Birch", CLEAR),
        ("Cedar", CLEAR),
        ("Dogwood", MAYBE),
        ("Elder", CLEAR),
        ("Fir", CLEAR),
    ]
    assert "Alder" not in page[page.index('<h2 id="unusual"') :].split("</table>")[0]
    # Under "Show more", the rest of the crash map's first 10, numbered as on the map:
    # Gum, then Alder with its words for too few crashes (Geoff, 2026-12-19).
    assert _rows(page, folded=True) == [("Gum", CLEAR), ("Alder", FEW)]
    assert _numbers(page) == [1, 2, 3, 4, 5] and _numbers(page, folded=True) == [6, 7]
    assert '<th class="n">Map #</th>' not in page
    assert "One intersection with only 2 bike crashes is not listed here" not in page
    # Off the city page's list, its page (it is the top risky intersection) gives it no
    # place among these, but says, where the stand-out text goes, it has too few crashes.
    alder = (city / "corner" / "alder-street-first-street" / "index.html").read_text()
    assert "Risky intersection #1" in alder
    assert "More crashes than similar intersections #" not in alder
    assert f"{FEW_SAID}." in alder and "by chance" not in alder
    assert alder.index(FEW_SAID) < alder.index("What the estimate is based on")
    # Gum, a stronger corner below the five and not on the risky list's five, has none:
    # its folded row has no page link, and the fold makes no page (Geoff, 2026-12-19).
    assert not (city / "corner" / "gum-street-first-street").exists()
    fold = page[
        page.index('<details class="fold"><summary>Show rank', page.index('id="unusual"')) :
    ]
    gum = fold[fold.index("Gum Street") :].split("</tr>")[0]
    assert "corner-page" not in gum


def test_a_weak_corner_never_fills_a_top_five_place(tmp_path: Path) -> None:
    # Two stronger corners and one weak: the page lists the two, and says why not the
    # third, which stays on the crash map's list, last.
    city = _city(tmp_path, CORNERS[:3])
    page = (city / "index.html").read_text()
    assert _rows(page) == [
        ("Birch", CLEAR),
        ("Cedar", CLEAR),
    ]
    # Alder has the most extra crashes of the three, so the page does not say these two
    # have the most (FW-03).
    assert "with the most extra crashes are in the table, of 3" not in page
    assert (
        "The table shows the first 2 of 3. Intersections with more than 2 crashes come first."
        " Those with only 2 come after." in page
    )
    assert _rows(page, folded=True) == [("Alder", FEW)]
    assert "See all 3 on the map" not in page  # this map has no stand-out view
    cedar = (city / "corner" / "cedar-street-first-street" / "index.html").read_text()
    assert "Hard to explain by chance." in cedar and "too few" not in cedar
    assert "More crashes than similar intersections #2" in cedar
    # Every corner weak: none listed, and the page says why.
    only = _city(tmp_path / "weak", CORNERS[:1])
    alone = (only / "index.html").read_text()
    assert "Every intersection that met this test has only 2 bike crashes" in alone
    assert "No intersection in the city has more crashes" not in alone


def test_a_map_made_before_weak_corners_went_last_keeps_its_links(tmp_path: Path) -> None:
    # The map lists Alder first, as maps made before this change do. The site numbers the
    # corners as the page does, in the page's links and in its copy of the map.
    path = tmp_path / "intersection_ranking.csv"
    _ranking(CORNERS).to_csv(path, index=False)
    old = ranking.standouts(path, (2019, 2020))
    assert old["c"][0]["n"].startswith("Alder") and "f" not in old["c"][0]
    city = _city(tmp_path / "site_root", CORNERS, old)
    page = (city / "index.html").read_text()
    table = page[page.index('<h2 id="unusual"') :].split("</table>")[0]
    assert table.count("crash-map.html?view=unusual&amp;corner=") == 5
    assert "Birch Street / First Street</a>" in table  # number 1 on the page and the map
    copied = ranking.held_unusual((city / "crash-map.html").read_text())
    assert [c["n"].split(" ")[0] for c in copied] == [
        "Birch", "Cedar", "Dogwood", "Elder", "Fir", "Gum", "Alder"
    ]  # fmt: skip
    assert [c["c"] for c in copied] == list(range(1, 8)) and copied[-1]["f"] is True
    assert copied[-1]["w"].endswith(f"{FEW_SAID}.")
    found = json.loads((city.parent / "search.json").read_text())
    # Search finds the five the page lists, each opening the map's stand-out view there.
    opened = [x[0].split(" ")[0] for x in found["corners"] if "view=unusual" in x[2]]
    assert opened == ["Birch", "Cedar", "Dogwood", "Elder", "Fir"]
    cedar = (city / "corner" / "cedar-street-first-street" / "index.html").read_text()
    assert "crash-map.html?corner=" in cedar
    # A map made since is left as it was.
    new = _relisted(path, old, _crashes(), (2019, 2020))
    again = _city(tmp_path / "again", CORNERS, new)
    assert ranking.held_unusual((again / "crash-map.html").read_text()) == new["c"]


def test_a_stand_in_city_with_no_crash_map_judges_by_the_count(tmp_path: Path) -> None:
    # No crash map to read severity from: a 2-crash corner is still too few to be sure
    # and goes last (review SL-02), with its severity unknown rather than none.
    folder = tmp_path / "ranking"
    folder.mkdir()
    _ranking(CORNERS).to_csv(folder / "intersection_ranking.csv", index=False)
    city = cast(site.City, types.SimpleNamespace(folder=tmp_path, files="town"))
    assert site.map_crashes(city) is None
    listed = site.unusual(city)
    assert listed is not None
    assert listed.streets.iloc[-1] == "Alder Street / First Street"
    assert listed.weak.tolist() == [False] * 6 + [True]
    assert listed.severe.isna().all()
    assert ranking.chance(listed.iloc[-1]) == FEW_SAID
    (tmp_path / "town-crash-map.html").write_text("<html>no data</html>")
    assert site.map_crashes(city) is None


def test_a_weak_corner_s_page_says_it_has_too_few_crashes(tmp_path: Path) -> None:
    # Alder is the top risky intersection and a weak stand-out: its page, from the risky
    # list, gives the stand-out line as "too few to be sure"; Cedar, 2 crashes with one
    # serious, keeps the usual words.
    city = _city(tmp_path, CORNERS[:3])
    alder = (city / "corner" / "alder-street-first-street" / "index.html").read_text()
    assert "Risky intersection #1" in alder and "More crashes than similar" not in alder
    assert (
        "2 bike crashes recorded in 2019–2020, where a similar intersection would usually"
        f" have about 0.2 over those years. {FEW_SAID}." in alder
    )
    cedar = (city / "corner" / "cedar-street-first-street" / "index.html").read_text()
    assert "Hard to explain by chance." in cedar and FEW_SAID not in cedar


def test_a_weak_corner_keeps_the_page_it_had_at_the_same_address(tmp_path: Path) -> None:
    # Before weak corners went last, Alder, with the most extra crashes, was first on the
    # list and had a page. Not on the risky list here, it is now on neither list the page
    # shows, but keeps its page at the same address, saying it has too few crashes, and
    # the city page links it under the list. Gum, sixth before and now, has none. Four
    # more stronger corners put Alder past the crash map's tenth, so past the city page's
    # "Show more" fold too.
    corners = [(11, "Alder Street / First Street", 2, 2.6, 0.99), *CORNERS[1:], *MORE]
    path = tmp_path / "intersection_ranking.csv"
    ranked = _ranking(corners).assign(rank=[9, 1, 2, 3, 4, 5, 6, 7, 8, 10, 11])
    ranked.to_csv(path, index=False)
    config = _outputs(tmp_path / "root")
    folder = tmp_path / "root" / "out" / "exampleton"
    ranked.to_csv(folder / "ranking" / "intersection_ranking.csv", index=False)
    held = _crashes() + [{"si": None, "y": 2020, "sv": "4", "la": True}] * 13
    (folder / "exampleton-crash-map.html").write_text(
        f"<html><body>map<script>const DATA={json.dumps(held)};</script></body></html>"
    )
    out = tmp_path / "site"
    site.build(site.load(config, tmp_path / "root"), out, thumbnails=False)
    city = out / "exampleton"
    page = (city / "index.html").read_text()
    assert "Alder" not in page[page.index('<h2 id="unusual"') :].split("</table>")[0]
    assert _numbers(page, folded=True) == [6, 7, 8, 9, 10]
    assert "Alder" not in _rows(page, folded=True)
    assert (
        'Their pages: <a href="corner/alder-street-first-street/index.html">'
        "Alder Street / First Street</a>." in page
    )
    alder = (city / "corner" / "alder-street-first-street" / "index.html").read_text()
    assert f"{FEW_SAID}." in alder and "by chance" not in alder
    assert "Risky intersection #" not in alder and "More crashes than similar" not in alder
    assert not (city / "corner" / "gum-street-first-street").exists()


def test_a_watched_corner_that_is_not_weak_is_not_among_the_weak_pages(
    tmp_path: Path,
) -> None:
    # Birch, 5 crashes, has been changed and is still being watched: off the numbered
    # list with a page of its own, but not resting on too few crashes, so not under
    # "Their pages", nor in the stand-out table or its fold, but under "Changed, still
    # watching", linked to its page. Alder, weak and once first, is now in the fold, its
    # page linked there. Neither is on the risky list's five.
    corners = [(11, "Alder Street / First Street", 2, 2.6, 0.99), *CORNERS[1:]]
    ranked = _ranking(corners).assign(rank=[9, 8, 1, 2, 3, 4, 5])
    config = _outputs(tmp_path)
    folder = tmp_path / "out" / "exampleton"
    ranked.to_csv(folder / "ranking" / "intersection_ranking.csv", index=False)
    held = _crashes() + [{"si": None, "y": 2020, "sv": "4", "la": True}] * 13
    (folder / "exampleton-crash-map.html").write_text(
        f"<html><body>map<script>const DATA={json.dumps(held)};</script></body></html>"
    )
    watched = {
        "name": "Birch Street at First Street",
        "month": "2022-05",
        "changes": [{"month": "2022-05", "label": "Protected bike lane on Birch Street"}],
        "rate": {"before": {"per_year": 1.5}, "since": {"per_year": 0.2}},
        "state": "watching",
        "reason": "too_soon",
        "word": "fewer",
        "since": 1,
        "flagged_since": [],
        "at": [37.012, -122.012],
    }
    (folder / changed.FILE).write_text(json.dumps({"corners": [watched]}))
    out = tmp_path / "site"
    site.build(site.load(config, tmp_path), out, thumbnails=False)
    city = out / "exampleton"
    assert (city / "corner" / "birch-street-first-street" / "index.html").exists()
    page = (city / "index.html").read_text()
    assert "Their pages:" not in page
    assert _rows(page, folded=True) == [("Alder", FEW)]
    assert _numbers(page, folded=True) == [6]
    fold = page[
        page.index('<details class="fold"><summary>Show rank', page.index('id="unusual"')) :
    ]
    fold = fold[: fold.index("</details>")]
    assert 'href="corner/alder-street-first-street/index.html">Page for' in fold
    assert "Birch" not in page[page.index('<h2 id="unusual"') : page.index('<h2 id="model"')]
    watching = page[page.index('<h2 id="watching">Changed, still watching</h2>') :]
    watching = watching[: watching.index("</ul>")]
    assert (
        '<li><a href="corner/birch-street-first-street/index.html">Birch Street / First'
        ' Street</a><span class="sub">Changed: Protected bike lane on Birch Street, May'
        " 2022.</span></li>" in watching
    )
    assert "We leave each one off the list for a few years" in watching


def _alder_changed(tmp_path: Path, state: str, published: bool = False) -> tuple[str, str]:
    """Exampleton with Alder, weak and first before weak corners went last, off the risky
    list's five, changed in January 2020 and in ``state``: the city page and Alder's
    page ("" without one). ``published``: Alder's page was on the published site."""
    corners = [(11, "Alder Street / First Street", 2, 2.6, 0.99), *CORNERS[1:]]
    ranked = _ranking(corners).assign(rank=[9, 1, 2, 3, 4, 5, 6])
    config = _outputs(tmp_path)
    folder = tmp_path / "out" / "exampleton"
    ranked.to_csv(folder / "ranking" / "intersection_ranking.csv", index=False)
    held = _crashes() + [{"si": None, "y": 2020, "sv": "4", "la": True}] * 13
    (folder / "exampleton-crash-map.html").write_text(
        f"<html><body>map<script>const DATA={json.dumps(held)};</script></body></html>"
    )
    row = {
        "name": "Alder Street at First Street",
        "month": "2020-01",
        "changes": [{"month": "2020-01", "label": "New lane"}],
        "rate": {"before": {"per_year": 1.5}, "since": {"per_year": 0.2}},
        "state": state,
        "reason": "too_soon",
        "word": "fewer",
        "since": 1,
        "flagged_since": [],
        "at": [37.011, -122.011],
    }
    (folder / changed.FILE).write_text(json.dumps({"corners": [row]}))
    if published:
        (config.parent / site.PUBLISHED_CORNERS).write_text(
            "exampleton/corner/alder-street-first-street\n"
        )
    out = tmp_path / "site"
    site.build(site.load(config, tmp_path), out, thumbnails=False)
    city = out / "exampleton"
    alder = city / "corner" / "alder-street-first-street" / "index.html"
    return (city / "index.html").read_text(), alder.read_text() if alder.exists() else ""


def test_a_weak_corner_watched_keeps_its_page_and_a_cleared_one_is_on_no_list(
    tmp_path: Path,
) -> None:
    # FW-01: the old list passed Alder, first and off the numbered list, on its way to
    # five and gave it a page with no number. Still watched, it keeps that page, but is
    # off the list the city page's weak links follow.
    page, alder = _alder_changed(tmp_path / "watching", "watching")
    assert alder and f"{FEW_SAID}." in alder
    assert "More crashes than similar intersections #" not in alder
    links = page[page.index("Their pages:") :].split("</p>")[0] if "Their pages:" in page else ""
    assert "alder-street-first-street" not in links
    # Cleared, it is off the list altogether, as on the crash map (``changed.split``): no
    # list page, and none that says how it stood out. A page it had on the published site
    # stays there as the kept page, which says it is no longer on the city's lists.
    page, alder = _alder_changed(tmp_path / "cleared", "cleared")
    assert alder == "" and "alder-street-first-street" not in page
    page, alder = _alder_changed(tmp_path / "published", "cleared", published=True)
    assert "no longer on Exampleton" in alder
    # Its kept page is linked from its row in the risky list's fold (it is 7th there),
    # and nowhere else on the city page.
    assert page.count("alder-street-first-street") == 1
    risky = page[page.index('<h2 id="model"') :]
    risky = risky[risky.index('<details class="fold"><summary>Show rank') :]
    assert "alder-street-first-street" in risky[: risky.index("</details>")]
    assert 'id="watching"' not in page
    for said in (FEW_SAID, "chance", "Changed"):
        assert said not in alder


def test_a_kept_weak_page_keeps_its_change_note(tmp_path: Path) -> None:
    # FW-02: Alder, changed and noted (or still watched), keeps its note beside the words
    # for too few crashes; a noted one, still on the list, is among the weak links.
    page, alder = _alder_changed(tmp_path / "noted", "noted")
    assert "Changed: New lane, January 2020." in alder and f"{FEW_SAID}." in alder
    # Still on the list, now under the stand-out table's "Show more", its page linked there.
    fold = page[
        page.index('<details class="fold"><summary>Show rank', page.index('id="unusual"')) :
    ]
    assert "alder-street-first-street" in fold[: fold.index("</details>")]
    assert "Their pages:" not in page
    page, watched = _alder_changed(tmp_path / "watching", "watching")
    assert "Changed, still watching: New lane, January 2020." in watched
    assert "ranked list" not in watched
    assert f"{FEW_SAID}." in watched
    # The city page's section says the same, the date once.
    section = page[page.index('<h2 id="watching">') :]
    assert "Changed: New lane, January 2020.</span>" in section[: section.index("</ul>")]


def test_the_crash_map_does_not_say_its_list_is_in_order_of_extra_crashes() -> None:
    # FW-03: with weak corners last, the list is not in order of extra crashes overall.
    base = {"si": 7, "lat": 34.05, "lon": -118.05, "x": 1.2, "v": True, "t": 0.4, "o": 3}
    many = [base | {"c": n, "si": n, "n": f"A{n} / B", "w": "3."} for n in range(1, 52)]
    many[-1] |= {"o": 2, "f": True}
    found = _node(
        _page_script([AWAY], unusual={"y": "2019–2024", "c": many}),
        "const t=s=>s.replace(/<[^>]*>/g,' ').replace(/\\s+/g,' ');"
        "console.log(JSON.stringify({list:t(unusualTable()),tip:TIPS.unusual}));",
    )
    assert "with the most extra crashes are listed" not in found["list"]
    assert (
        "The first 50 are listed, those with more crashes by their extra crashes, then those"
        " with too few to be sure; the other 1 have a circle on the map." in found["list"]
    )
    assert "those with only two bike crashes come after all the others" in found["tip"]
