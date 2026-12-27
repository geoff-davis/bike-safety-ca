"""One corner-state file per city (``report.corner_states``), read by every page.

Every page and list that names stand-out corners or risky intersections takes them from
the file written beside the ranking: the crash map's lists, the printed lists, the city
page, the corner pages, the region page and the search. The file here is written by hand
with decisions the rules would not make (a strong corner called weak, a corner moved up
the risky list), so a page that decided for itself would be caught. Every corner,
crash and change here is made up."""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

import pandas as pd
import pytest
from test_few_crashes import CORNERS, _crashes, _ranking, _states
from test_site import _outputs

from bike_safety_ca.report import changed, corner_states, ranking
from bike_safety_ca.site import build as site

YEARS = (2019, 2020)
# Two corners on the risky list only (chance too low to stand out), below the others.
RISKY_ONLY = [
    (21, "Juniper Street / First Street", 3, 1.9, 0.5),
    (22, "Kapok Street / First Street", 3, 1.8, 0.5),
]
CHANGE = [{"month": "2021-03", "label": "Protected bike lane"}]


def _change(si: int, state: str) -> dict[str, Any]:
    """A made-up change at the corner of intersection ``si`` (as ``_ranking`` places it)."""
    return {
        "name": f"corner {si}",
        "month": "2021-03",
        "changes": CHANGE,
        "state": state,
        "reason": "x",
        "at": [37.0 + si / 1000, -122.0 - si / 1000],
    }


def _site(
    tmp_path: Path,
    edit: Any = None,
    published: str = "",
    corners: list[tuple[int, str, int, float, float]] | None = None,
    crashes: list[dict[str, Any]] | None = None,
    school: dict[int, int] | None = None,
    patterns: dict[str, list[Any]] | None = None,
    keys: dict[str, str] | None = None,
) -> tuple[Path, corner_states.States, site.City]:
    """Exampleton built with its corner states written beside its ranking: decided from
    its crash map and changes (Elder still watched, Juniper cleared), then changed by
    ``edit`` if given. Other ``corners`` with their ``crashes`` and the students at each
    weak corner (``school``) may be given in place of the usual ones, and what the
    crash map says a corner's crashes share (``patterns``) and its street keys (``keys``),
    each by its streets. The built city's
    folder, the states written and the city."""
    config = _outputs(tmp_path)
    folder = tmp_path / "out" / "exampleton"
    path = folder / "ranking" / "intersection_ranking.csv"
    table = _ranking(CORNERS + RISKY_ONLY if corners is None else corners)
    if keys:
        table["street_keys"] = table.streets.map(keys).fillna("FIRST STREET")
    table.to_csv(path, index=False)
    held = (
        _crashes() + [{"si": 21, "y": 2020, "sv": "4"}] * 3 + [{"si": 22, "y": 2020, "sv": "4"}] * 3
        if crashes is None
        else list(crashes)
    )
    held += [{"si": None, "y": 2020, "sv": "4", "la": True}] * 7  # the summary's 13 in all
    changes = [_change(15, "watching"), _change(21, "cleared")]
    (folder / changed.FILE).write_text(json.dumps({"corners": changes}))
    city = next(c for c in site.load(config, tmp_path).cities if c.id == "exampleton")
    data = corner_states.decide(
        path,
        crashes=held,
        years=YEARS,
        changes=changed.load(folder / changed.FILE),
        changes_digest=corner_states.digest(folder / changed.FILE),
        routes=corner_states.route_names(city.routes),
        school=(lambda points: school) if school is not None else None,
    )
    if edit is not None:
        edit(data)
    corner_states.write(path, data)
    # The map, made with the file, lists the risky corners as it does; it lists every
    # stand-out corner in order of extra crashes, as maps made before the states did,
    # and the site lists them as the states do.
    risky = [m | {"c": i} for i, m in enumerate(ranking.markers(ranking.top(path)), 1)]
    unusual = ranking.standouts(path, YEARS)
    for corner in unusual["c"]:
        if corner["n"] in (patterns or {}):
            corner["p"] = (patterns or {})[corner["n"]]
    (folder / "exampleton-crash-map.html").write_text(
        "<html><head><meta name='crash-map-links' content='corner'></head><body>map"
        f"<script>const RANKED={json.dumps(risky)};const UNUSUAL={json.dumps(unusual)};"
        f"const DATA={json.dumps(held)};</script></body></html>"
    )
    if published:
        (config.parent / site.PUBLISHED_CORNERS).write_text(published)
    out = tmp_path / "site"
    site.build(site.load(config, tmp_path), out, thumbnails=False)
    found = corner_states.load(path)
    assert found is not None
    return out / "exampleton", found, city


def _first(name: str) -> str:
    return name.split(" ")[0]


def _table(page: str, heading: str) -> list[str]:
    """The first street of each corner in the city page's table under ``heading``."""
    part = page[page.index(heading) :]
    part = part[: part.index("</table>")]
    names = []
    for row in part.split("<tr>")[2:]:
        cell = row.split('data-label="Intersection">')[1]
        text = cell.removeprefix("<a ").split(">", 1)[1] if cell.startswith("<a ") else cell
        names.append(_first(text))
    return names


def _pages_agree(city: Path, states: corner_states.States, path: Path) -> None:
    """Every page's risky and stand-out lists are the states', in their order."""
    table = ranking.read(path).set_index("rank")
    risky = [_first(ranking.label(table.loc[c["rank"]])) for c in states.risky()]
    listed = [_first(c["name"]) for c in states.listing()]
    shown = [_first(c["name"]) for c in states.listing() if not c.get("weak") or c.get("school")][
        : site.TOP
    ]
    page = (city / "index.html").read_text()
    assert _table(page, 'id="model"') == risky[: site.TOP]
    assert _table(page, '<h2 id="unusual"') == shown
    # The site's copy of the crash map lists the stand-out corners as the states do.
    copied = ranking.held_unusual((city / "crash-map.html").read_text())
    assert [_first(c["n"]) for c in copied] == listed
    assert [c["c"] for c in copied] == list(range(1, len(listed) + 1))
    # Each corner page gives the corner its number on each list.
    for corner in states.listing():
        slug = site._slug(corner["name"])
        page_ = city / "corner" / slug / "index.html"
        if page_.exists() and _first(corner["name"]) in shown:
            number = shown.index(_first(corner["name"])) + 1
            assert f"More crashes than similar intersections #{number}<" in page_.read_text()
    # The region page's columns and the search's corners.
    region = (city.parent / "region" / "index.html").read_text()
    card = region[region.index(">Exampleton<") :].split("</section>")[0]
    cols = [
        re.findall(r"<li value=\"\d+\">(?:<a [^>]*>)?([^<]*)", col)
        for col in card.split("<h3>")[1:]
    ]
    assert [_first(x) for x in cols[0]] == risky[: site.REGION_TOP]
    assert [_first(x) for x in cols[1]] == shown[: site.REGION_TOP]
    found = json.loads((city.parent / "search.json").read_text())
    opened = [_first(x[0]) for x in found["corners"] if x[1] == "Exampleton"]
    assert opened == list(dict.fromkeys(risky[: site.TOP] + shown))
    # The ranking's own readers.
    odd = ranking.unusual(path)
    assert odd is not None
    assert [_first(ranking.label(r)) for _, r in odd.iterrows()] == [
        _first(c["name"]) for c in states.standouts()
    ]
    assert [_first(ranking.label(r)) for _, r in ranking.top(path, 99).iterrows()] == risky


def test_every_page_lists_the_corners_as_the_file_decides(tmp_path: Path) -> None:
    city, states, _ = _site(tmp_path)
    path = tmp_path / "out" / "exampleton" / "ranking" / "intersection_ranking.csv"
    # Elder is watched, Juniper cleared: off the stand-out list (Juniper was never on
    # it), both still on the risky list; Alder weak and last.
    assert [_first(c["name"]) for c in states.listing()] == [
        "Birch", "Cedar", "Dogwood", "Fir", "Gum", "Alder"
    ]  # fmt: skip
    assert states.state(5) == "watching" and states.state(8) == "cleared"
    _pages_agree(city, states, path)


def test_the_pages_follow_the_file_not_their_own_rules(tmp_path: Path) -> None:
    # The file says Birch rests on too few crashes and Kapok tops the risky list: no rule
    # would, so a page that decided for itself would list Birch first and Alder's rank
    # first; each must follow the file.
    def edit(data: dict[str, Any]) -> None:
        for corner in data["corners"]:
            if corner.get("name", "").startswith("Birch"):
                corner["weak"] = True
            if corner["rank"] == 9:  # Kapok
                corner["risky"] = 0
        stand = [c for c in data["corners"] if "standout" in c]
        number = 0
        for corner in sorted(stand, key=corner_states._listing):
            if corner.get("listed") is not None:
                number += 1
                corner["listed"] = number
        inside = sorted((c for c in data["corners"] if "risky" in c), key=lambda c: c["risky"])
        for place, corner in enumerate(inside, start=1):
            corner["risky"] = place

    city, states, _ = _site(tmp_path, edit)
    path = tmp_path / "out" / "exampleton" / "ranking" / "intersection_ranking.csv"
    assert _first(states.listing()[-1]["name"]) == "Birch"
    assert states.risky()[0]["rank"] == 9
    _pages_agree(city, states, path)
    page = (city / "index.html").read_text()
    assert _table(page, 'id="model"')[0] == "Kapok"


def test_a_watched_or_cleared_corner_keeps_its_risky_rank_with_its_note(tmp_path: Path) -> None:
    # Geoff, 2026-12-19: a corner still watched or cleared after a change keeps its place
    # on the risky list, and wherever that list appears says what was changed and when,
    # the date once.
    city, states, _ = _site(tmp_path)
    said = "Changed: Protected bike lane, March 2021."
    assert states.risky_notes() == {5: said, 8: said}
    page = (city / "index.html").read_text()
    risk = page[page.index('id="model"') :].split("</table>")[0]
    assert _table(page, 'id="model"')[4] == "Elder" and risk.count(said) == 1
    assert risk.count("March 2021") == 1
    elder = (city / "corner" / "elder-street-first-street" / "index.html").read_text()
    # Its page says it once, in the longer note a watched corner's page gives.
    assert "Risky intersection #5" in elder and elder.count("Protected bike lane, March 2021") == 1
    found = json.loads((city.parent / "search.json").read_text())
    (entry,) = [x for x in found["corners"] if x[0].startswith("Elder")]
    assert entry[3] == said
    # The printed list says it under the corner's name.
    path = tmp_path / "out" / "exampleton" / "ranking" / "intersection_ranking.csv"
    text = ranking.markdown(ranking.top(path, 20), "Exampleton", YEARS, states.risky_notes())
    (row,) = [line for line in text.splitlines() if "Juniper Street" in line]
    assert f"<br><em>{said}</em>" in row and row.startswith("| 8 |")
    # A noted change keeps its note on the stand-out list only.
    noted = corner_states.States(
        corner_states.decide(path, changes=[_change(12, "noted")], years=YEARS)
    )
    assert noted.risky_notes() == {} and noted.state(2) == "noted"


def test_a_file_from_another_ranking_or_change_file_stops_the_build(tmp_path: Path) -> None:
    _, _, stand_in = _site(tmp_path)
    folder = tmp_path / "out" / "exampleton"
    path = folder / "ranking" / "intersection_ranking.csv"
    (folder / changed.FILE).write_text(json.dumps({"corners": [_change(12, "noted")]}))
    site._STATES.clear()
    with pytest.raises(corner_states.StaleStates, match="rough_change.json"):
        site.states(stand_in)
    table = pd.read_csv(path)
    table.loc[0, "car_crashes"] = 99
    table.to_csv(path, index=False)
    with pytest.raises(corner_states.StaleStates, match="another ranking"):
        corner_states.load(path)
    # No file: decided where it is read, by the same rule.
    corner_states.path_for(path).unlink()
    assert corner_states.load(path) is None
    assert site.states(stand_in) is not None


def test_the_few_crash_corners_have_one_order_on_the_map_and_the_printed_list(
    tmp_path: Path,
) -> None:
    # Hazel and Ivy rest on 2 crashes, none serious, as Alder does; Ivy, with the fewest
    # extra crashes, is on routes heavily used to school. The map and the printed list
    # both put it first of the three, then the others by extra crashes (Geoff,
    # 2026-12-19: one order for those corners everywhere).
    more = [
        (18, "Hazel Street / First Street", 2, 1.95, 0.99),
        (19, "Ivy Street / First Street", 2, 1.9, 0.99),
    ]
    path = tmp_path / "intersection_ranking.csv"
    _ranking(CORNERS + more).to_csv(path, index=False)
    crashes = _crashes() + [{"si": si, "y": y, "sv": "4"} for si in (18, 19) for y in YEARS]
    states = _states(path, crashes, YEARS, {19: 60})
    order = ["Birch", "Cedar", "Dogwood", "Elder", "Fir", "Gum", "Ivy", "Alder", "Hazel"]
    assert states.data["order"] == corner_states.ORDER  # written once, in the file
    assert [_first(c["name"]) for c in states.listing()] == order
    listed, _ = corner_states.map_lists(states, ranking.standouts(path, YEARS), (), YEARS)
    assert listed is not None
    assert [_first(c["n"]) for c in listed["c"]] == order
    rows = corner_states.listing_rows(ranking.read(path), states)
    assert rows is not None
    text = ranking.unusual_markdown(rows, "Exampleton", YEARS)
    printed = [line.split(" | ")[1] for line in text.splitlines() if re.match(r"\| \d+ \|", line)]
    assert [_first(n) for n in printed] == order
    assert "those on routes to school used by 50 or more students a day first" in text
    # The file keeps each corner's serious or fatal crashes in the ranking's years:
    # Cedar has one, Alder's is out of range.
    by = {_first(c["name"]): c for c in states.standouts()}
    assert (by["Cedar"]["severe"], by["Cedar"]["weak"]) == (1, False)
    assert (by["Alder"]["severe"], by["Alder"]["weak"]) == (0, True)


def test_a_two_crash_corner_with_a_serious_crash_is_weak_and_says_so(tmp_path: Path) -> None:
    # Geoff, 2026-12-19: a serious or fatal crash does not make 2 crashes stronger
    # evidence; the corner has too few to be sure, and the serious crash is said after.
    laurel = (20, "Laurel Street / First Street", 2, 1.97, 0.99)
    path = tmp_path / "intersection_ranking.csv"
    _ranking(CORNERS + [laurel]).to_csv(path, index=False)
    crashes = _crashes() + [{"si": 20, "y": 2019, "sv": "2"}, {"si": 20, "y": 2020, "sv": "4"}]
    states = _states(path, crashes, YEARS)
    by = {_first(c["name"]): c for c in states.standouts()}
    assert (by["Laurel"]["severe"], by["Laurel"]["fatal"], by["Laurel"]["weak"]) == (1, 0, True)
    said = "Only 2 crashes: too few to be sure. One was serious."
    # The crash map: last, marked weak, its record and its list line say both.
    listed, _ = corner_states.map_lists(states, ranking.standouts(path, YEARS), (), YEARS)
    assert listed is not None
    (entry,) = [c for c in listed["c"] if c["n"].startswith("Laurel")]
    assert entry["f"] is True and entry["sx"] == "One was serious."
    assert entry["w"].endswith(f"over those years. {said}")
    # The printed list and the pages' tables.
    rows = corner_states.listing_rows(ranking.read(path), states)
    assert rows is not None
    row = rows[rows.streets.str.startswith("Laurel")].iloc[0]
    assert ranking.chance(row) == said
    assert ranking.stands_out(row, YEARS).endswith(f"over those years. {said}")
    text = ranking.unusual_markdown(rows, "Exampleton", YEARS)
    assert f"| Laurel Street / First Street | 2 | about 0.2 | {said} |" in text
    # Alder, with none, says only that it has too few.
    alder = rows[rows.streets.str.startswith("Alder")].iloc[0]
    assert ranking.chance(alder) == "Only 2 crashes: too few to be sure"


def test_a_kept_page_says_where_the_file_lists_its_corner(tmp_path: Path) -> None:
    # Juniper, cleared, is off the city page's lists, so its published page is kept; the
    # file says it is still 8th of the 9 risky intersections the crash map shows.
    city, states, _ = _site(tmp_path, published="exampleton/corner/juniper-street-first-street\n")
    assert states.on_map(8) == {"risk": (8, 9)}
    assert states.on_map(2) == {"risk": (2, 9), "unusual": (1, 6)}  # Birch
    assert states.on_map(5) == {"risk": (5, 9)}  # Elder, watched: off the stand-out list
    page = (city / "corner" / "juniper-street-first-street" / "index.html").read_text()
    assert "This is #8 of the 9 risky intersections on the" in page
    assert "It is not on the list of intersections with more crashes than similar ones." in page


def test_a_school_route_corner_comes_before_a_serious_one_and_numbers_have_no_gap(
    tmp_path: Path,
) -> None:
    # SL-01: five risky corners lead, none standing out. Then Elm, 2 crashes, one fatal,
    # and Oak, 2 crashes, on routes 80 students use to school. Both rest on too few to be
    # sure. Oak, on a busy school route, comes first on the shared list (#1), ahead of Elm
    # despite Elm's fatal crash (#2), so the city page's table (Oak, kept for its
    # students) and its fold (Elm) read 1 then 2, with no gap (Geoff, 2026-12-19: one
    # order everywhere). Every page gives Oak #1, with its link, pattern and road note.
    lead = [(30 + n, f"{s} Street / First Street", 3, 1.9, 0.5) for n, s in
            enumerate(["Aspen", "Beech", "Cherry", "Date", "Ebony"], start=1)]  # fmt: skip
    elm = (41, "Elm Street / First Street", 2, 1.9, 0.99)
    oak = (42, "Oak Street / First Street", 2, 1.8, 0.99)
    held = [{"si": si, "y": y, "sv": "4"} for si, *_ in lead for y in (2019, 2019, 2020)]
    held += [{"si": 41, "y": 2019, "sv": "1"}, {"si": 41, "y": 2020, "sv": "4"}]
    held += [{"si": 42, "y": y, "sv": "4"} for y in YEARS]
    shared = {"Oak Street / First Street": [2, 2, "broadside"]}
    on_a_highway = {"Oak Street / First Street": "RT 82; FIRST STREET"}
    city, states, _ = _site(
        tmp_path,
        corners=[*lead, elm, oak],
        crashes=held,
        school={42: 80},
        patterns=shared,
        keys=on_a_highway,
    )
    assert [(_first(c["name"]), c["listed"]) for c in states.listing()] == [
        ("Oak", 1), ("Elm", 2)
    ]  # fmt: skip
    assert states.on_map(7) == {"risk": (7, 7), "unusual": (1, 2)}
    page = (city / "index.html").read_text()
    part = page[page.index('<h2 id="unusual"') :].split("</table>")[0]
    assert _table(page, '<h2 id="unusual"') == ["Oak"]
    # The list's own number, under a plain rank heading.
    assert '<th class="n">Rank</th>' in part and "Map #" not in page
    assert '<td class="n" data-label="Rank">1</td>' in part
    assert "corner=37.04200,-122.04200" in part and "Elm Street" not in part
    # Elm, #2, the table leaves for "Show more", with its words.
    fold = page[
        page.index('<details class="fold"><summary>Show rank', page.index('id="unusual"')) :
    ]
    fold = fold[: fold.index("</details>")]
    assert '<td class="n" data-label="Rank">2</td>' in fold and "Elm Street" in fold
    # The caution for 2 crashes is said once, above the table; the row has the fatal one.
    assert "2 bike crashes, 1 fatal, where similar corners average" in fold
    assert "have had only 2 bike crashes each, too few to be sure they stand out." in page
    # 2 crashes are too few to say what they share, whatever the map holds.
    assert "broadside" not in part and "Worth looking at" not in part
    assert '<span class="sub">On a state highway</span>' in part
    oak_page = (city / "corner" / "oak-street-first-street" / "index.html").read_text()
    assert "More crashes than similar intersections #1<" in oak_page
    assert "crash-map.html?corner=37.04200,-122.04200" in oak_page
    region = (city.parent / "region" / "index.html").read_text()
    card = region[region.index(">Exampleton<") :].split("</section>")[0]
    assert re.findall(r"<li value=\"1\"><a [^>]*>([^<]*)", card.split("<h3>")[2]) == [
        "Oak Street / First Street"
    ]
    # Kept for its school routes, it says it rests on too few crashes there too.
    assert 'Oak Street / First Street</a><span class="sub">On a state highway</span>' in card
    assert '<span class="sub">Only 2 crashes: too few to be sure</span></li>' in card
    found = json.loads((city.parent / "search.json").read_text())
    named = [x[0] for x in found["corners"] if x[1] == "Exampleton"]
    assert "Oak Street / First Street" in named and "Elm Street / First Street" not in named


def test_with_no_crash_map_two_crashes_are_still_too_few(tmp_path: Path) -> None:
    # SL-02: a report run with no crash map to read (summary only) still judges each
    # corner by its count: Alder, 2 crashes, is too few to be sure and last. Its serious
    # and fatal crashes are not known, so the file says nothing of them, not none.
    path = tmp_path / "intersection_ranking.csv"
    _ranking(CORNERS).to_csv(path, index=False)
    data = corner_states.decide(path, crashes=None, years=YEARS)
    assert data["judged"] is True and data["severity"] is False
    states = corner_states.States(data)
    by = {_first(c["name"]): c for c in states.standouts()}
    assert by["Alder"]["weak"] is True and by["Birch"]["weak"] is False
    assert not any("severe" in c or "fatal" in c or "score" in c for c in by.values())
    assert _first(states.listing()[-1]["name"]) == "Alder"
    rows = corner_states.listing_rows(ranking.read(path), states)
    assert rows is not None
    text = ranking.unusual_markdown(rows, "Exampleton", YEARS)
    (line,) = [x for x in text.splitlines() if "Alder Street" in x]
    assert (
        "Only 2 crashes: too few to be sure |" in line and "Hard to explain by chance" not in line
    )
    # The crash map's list, made from those states, says so too.
    listed, _ = corner_states.map_lists(states, ranking.standouts(path, YEARS), (), YEARS)
    assert listed is not None
    (alder,) = [c for c in listed["c"] if c["n"].startswith("Alder")]
    assert alder["f"] is True and not alder.get("sx")


def test_the_crashes_are_read_once(tmp_path: Path) -> None:
    # SL-04: crashes given as an iterator, spent once read, decide as a list does.
    path = tmp_path / "intersection_ranking.csv"
    _ranking(CORNERS).to_csv(path, index=False)
    listed = corner_states.decide(path, crashes=_crashes(), years=YEARS)
    assert corner_states.decide(path, crashes=iter(_crashes()), years=YEARS) == listed
    by = {_first(c["name"]): c for c in listed["corners"] if "standout" in c}
    assert (by["Cedar"]["severe"], by["Cedar"]["fatal"]) == (1, 0)


def test_states_written_with_no_crash_map_stop_beside_a_map(tmp_path: Path) -> None:
    # SL-05: a summary-only run found no crash map under the name it looks for and wrote
    # states that do not know the serious crashes; the folder has the map under the
    # city's own name, which holds them. The site would list the few-crash corners
    # otherwise than that map: it stops. With no map at all, the states stand.
    _, _, city = _site(tmp_path)
    path = tmp_path / "out" / "exampleton" / "ranking" / "intersection_ranking.csv"
    folder = path.parent.parent
    blind = corner_states.decide(
        path,
        crashes=None,
        years=YEARS,
        changes=changed.load(folder / changed.FILE),
        changes_digest=corner_states.digest(folder / changed.FILE),
        routes=corner_states.route_names(city.routes),
    )
    corner_states.write(path, blind)
    site._STATES.clear()
    assert site.found(city, "crash-map.html") == folder / "exampleton-crash-map.html"
    with pytest.raises(corner_states.StaleStates, match="no crash map's crashes"):
        site.states(city)
    (folder / "exampleton-crash-map.html").unlink()
    held = site.states(city)
    assert held is not None and held.severity is False


# Made-up corners where the old order (a serious crash ahead of a school route) left a
# gap in the city page's numbers: (intersection, streets, bike crashes, expected,
# chance). By extra crashes: Ash, Beech, Cherry, Date, Elm, Fig, Gale, Hemlock.
MIXED = [
    (31, "Ash Street / Second Street", 2, 2.9, 0.99),  # 2 crashes, one fatal
    (32, "Beech Street / Second Street", 5, 2.8, 0.99),
    (33, "Cherry Street / Second Street", 2, 2.7, 0.99),  # 2 crashes, none serious
    (34, "Date Street / Second Street", 2, 2.6, 0.99),  # 2 crashes, on a school route
    (35, "Elm Street / Second Street", 4, 2.5, 0.99),
    (36, "Fig Street / Second Street", 2, 2.4, 0.99),  # 2, one serious, school route
    (37, "Gale Street / Second Street", 2, 2.3, 0.99),  # 2 crashes, none serious
    (38, "Hemlock Street / Second Street", 3, 2.2, 0.99),
]
# (A) the stronger corners by extra crashes; (B) 2-crash corners on routes to school used
# by 50 or more students a day, serious first, then by students; (C) the other 2-crash
# corners, serious first, then by extra crashes.
MIXED_ORDER = ["Beech", "Elm", "Hemlock", "Fig", "Date", "Ash", "Cherry", "Gale"]


def test_every_list_numbers_the_stand_outs_a_then_b_then_c_with_no_gap(tmp_path: Path) -> None:
    # Geoff, 2026-12-19: one order everywhere, numbered 1..N with no gaps. The map, the
    # city page (table and fold), the corner pages, the printed list, the region page and
    # the search all give each corner the same number.
    crashes = [
        {"si": si, "y": YEARS[n % 2], "sv": "4"}
        for si, _, bike, _, _ in MIXED
        for n in range(bike)
        if (si, n) not in ((31, 0), (36, 0))
    ]
    crashes += [{"si": 31, "y": 2019, "sv": "1"}, {"si": 36, "y": 2019, "sv": "2"}]
    city, states, _ = _site(tmp_path, corners=MIXED, crashes=crashes, school={34: 60, 36: 120})
    path = tmp_path / "out" / "exampleton" / "ranking" / "intersection_ranking.csv"
    listing = states.listing()
    assert [_first(c["name"]) for c in listing] == MIXED_ORDER
    assert [c["listed"] for c in listing] == list(range(1, len(MIXED_ORDER) + 1))
    number = {_first(c["name"]): c["listed"] for c in listing}
    # The crash map's list (the site's copy of it).
    copied = ranking.held_unusual((city / "crash-map.html").read_text())
    assert [(_first(c["n"]), c["c"]) for c in copied] == list(number.items())
    # The city page: the table the first five (A, then B), the fold the next ones (C).
    page = (city / "index.html").read_text()
    part = page[page.index('<h2 id="unusual"') :]
    table = part[: part.index("</table>")]
    fold = part[part.index('<details class="fold">') :]
    fold = fold[: fold.index("</details>")]
    rows = re.findall(
        r'data-label="Rank">(\d+)</td><td data-label="Intersection">(?:<a [^>]*>)?(\w+)', table
    )
    folded = re.findall(
        r'data-label="Rank">(\d+)</td><td data-label="Intersection">(?:<a [^>]*>)?(\w+)', fold
    )
    assert [(n, int(k)) for k, n in rows + folded] == list(number.items())
    # Each corner page gives the corner its number.
    for name, n in number.items():
        own = city / "corner" / site._slug(f"{name} Street / Second Street") / "index.html"
        if n <= site.TOP:
            assert f"More crashes than similar intersections #{n}<" in own.read_text()
    # The printed list.
    held = corner_states.listing_rows(ranking.read(path), states)
    assert held is not None
    text = ranking.unusual_markdown(held, "Exampleton", YEARS)
    printed = [line.split(" | ")[:2] for line in text.splitlines() if re.match(r"\| \d+ \|", line)]
    assert [(_first(s), int(n.strip("| "))) for n, s in printed] == list(number.items())
    # The region page's stand-out column and the search, by the same numbers.
    region = (city.parent / "region" / "index.html").read_text()
    card = region[region.index(">Exampleton<") :].split("</section>")[0]
    column = card.split("<h3>")[2]
    shown = re.findall(r"<li value=\"(\d+)\">(?:<a [^>]*>)?(\w+)", column)
    assert [(k, int(n)) for n, k in shown] == list(number.items())[: len(shown)]
    found = json.loads((city.parent / "search.json").read_text())
    opened = [_first(x[0]) for x in found["corners"] if x[1] == "Exampleton"]
    # The search opens the city page's rows (risky ones first, each name once).
    assert set(MIXED_ORDER[: site.TOP]) <= set(opened)
