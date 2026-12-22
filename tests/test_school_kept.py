"""A stand-out corner resting on too few crashes but heavily used on routes to school
(Geoff, 2026-12-18): 50 or more students a school day on its modeled routes, in the mode
with more, as the report's "heavy school use" counts them. On the city page it may fill
the top rows left after every stronger corner, the most students first, with "Only 2
crashes: too few to be sure" and a line for its school routes. Every corner, crash and
student count here is made up."""

from __future__ import annotations

import json
import types
from pathlib import Path
from typing import Any, cast

import pandas as pd
import pytest
from test_few_crashes import (
    CORNERS,
    FEW_SAID,
    _alder_changed,
    _city,
    _crashes,
    _judged,
    _ranking,
    _relisted,
    _rows,
)

from bike_safety_ca.actions import facts
from bike_safety_ca.report import ranking
from bike_safety_ca.site import build as site

# Two more weak corners (2 crashes, none serious), below the others in extra crashes.
MORE = [
    (18, "Hazel Street / First Street", 2, 1.9, 0.95),
    (19, "Ivy Street / First Street", 2, 1.8, 0.95),
]
YEARS = (2019, 2020)


def _crashes_more() -> list[dict[str, Any]]:
    return _crashes() + [{"si": si, "y": y, "sv": "4"} for si in (18, 19) for y in YEARS]


def test_a_weak_corner_on_busy_school_routes_comes_after_the_stronger_ones(
    tmp_path: Path,
) -> None:
    path = tmp_path / "intersection_ranking.csv"
    _ranking(CORNERS + MORE).to_csv(path, index=False)
    school = {11: 60, 19: 120}  # Ivy the busier; Hazel not heavily used
    judged = _judged(path, _crashes_more(), YEARS, school)
    names = [ranking.label(row).split(" ")[0] for _, row in judged.iterrows()]
    assert names == ["Birch", "Cedar", "Dogwood", "Elder", "Fir", "Gum", "Ivy", "Alder", "Hazel"]
    assert judged.school_trips.tolist() == [0] * 6 + [120, 60, 0]
    ivy = judged.iloc[6]
    assert ranking.chance(ivy) == FEW_SAID and ranking.school_trips(ivy) == 120
    assert (
        ranking.school_words(120)
        == "On school routes used by about 120 students a day (modeled, not counted)"
    )
    # A strong corner on busy school routes is not moved: only weak ones are kept.
    strong = _judged(path, _crashes_more(), YEARS, {12: 500})
    assert strong.iloc[0].school_trips == 0
    # Without a school mapping the order is as before.
    plain = _judged(path, _crashes_more(), YEARS)
    assert not plain.school_trips.any()
    assert [ranking.label(r).split(" ")[0] for _, r in plain.iterrows()][6:] == [
        "Alder", "Hazel", "Ivy"
    ]  # fmt: skip

    # The crash map's list in the same order, the kept corners saying both lines.
    held = ranking.standouts(path, YEARS)
    out = _relisted(path, held, _crashes_more(), YEARS, school)
    assert [c["n"].split(" ")[0] for c in out["c"]] == names
    assert [c["c"] for c in out["c"]] == list(range(1, 10))
    ivy_map = out["c"][6]
    assert ivy_map["f"] is True and ivy_map["sd"] == 120
    assert ivy_map["w"].endswith(
        f"{FEW_SAID}. On school routes used by about 120 students a day (modeled, not counted)."
    )
    assert "sd" not in out["c"][8] and "school routes" not in out["c"][8]["w"]


def test_a_school_kept_corner_fills_the_city_page_s_remaining_rows(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    # Two stronger corners and one weak: the weak one, on routes 80 students use a day,
    # takes the third row, saying both lines; its page says both too.
    monkeypatch.setattr(site, "_school_students", lambda city, points: {11: 80})
    path = tmp_path / "intersection_ranking.csv"
    _ranking(CORNERS[:3]).to_csv(path, index=False)
    made = _relisted(path, ranking.standouts(path, YEARS), _crashes(), YEARS)  # no school
    city = _city(tmp_path / "root", CORNERS[:3], made)
    page = (city / "index.html").read_text()
    assert _rows(page) == [
        ("Birch", "Hard to explain by chance"),
        ("Cedar", "Hard to explain by chance"),
        ("Alder", FEW_SAID),
    ]
    table = page[page.index('<h2 id="unusual"') :].split("</table>")[0]
    assert (
        '<br><span class="sub">On school routes used by about 80 students a day (modeled, not counted)</span>'
        in table
    )
    assert (
        " Listed: the 2 with the most extra crashes among those with enough crashes to be"
        " sure, then one with only 2 bike crashes on modeled routes to school"
        " used by 50 or more students a day." in page
    )
    assert "with the most extra crashes are listed" not in page
    assert "is not listed here" not in page and "Every intersection that met" not in page
    alder = (city / "corner" / "alder-street-first-street" / "index.html").read_text()
    assert "More crashes than similar intersections #3" in alder
    assert f"{FEW_SAID}." in alder
    assert "On school routes used by about 80 students a day (modeled, not counted)" in alder
    assert alder.index(FEW_SAID) < alder.index("On school routes")
    # The site's copy of the crash map numbers it third as well, and search opens it there.
    copied = ranking.held_unusual((city / "crash-map.html").read_text())
    assert [c["n"].split(" ")[0] for c in copied] == ["Birch", "Cedar", "Alder"]
    assert [c["c"] for c in copied] == [1, 2, 3] and copied[2]["sd"] == 80
    assert copied[2]["w"].endswith(
        "On school routes used by about 80 students a day (modeled, not counted)."
    )
    found = json.loads((city.parent / "search.json").read_text())
    opened = [x[0].split(" ")[0] for x in found["corners"] if "view=unusual" in x[2]]
    assert opened == ["Birch", "Cedar", "Alder"]
    assert "Page for this intersection" in table.split("Alder Street")[1]


def test_a_school_kept_corner_never_pushes_out_a_stronger_one(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    # Six stronger corners: the five rows are theirs, whatever the school routes.
    monkeypatch.setattr(site, "_school_students", lambda city, points: {11: 400})
    city = _city(tmp_path, CORNERS)
    page = (city / "index.html").read_text()
    assert [name for name, _ in _rows(page)] == ["Birch", "Cedar", "Dogwood", "Elder", "Fir"]
    assert "school routes" not in page[page.index('<h2 id="unusual"') :].split("</table>")[0]
    # Under "Show more", seventh as on the map, with both lines; its page (from the risky
    # list) says both too.
    assert _rows(page, folded=True) == [("Gum", "Hard to explain by chance"), ("Alder", FEW_SAID)]
    fold = page[page.index('<details class="fold"><summary>Show more: the rest') :]
    assert (
        "On school routes used by about 400 students a day (modeled, not counted)"
        in fold.split("</details>")[0]
    )
    assert "is not listed here" not in page
    assert "on routes to school used by 50 or more" not in page
    alder = (city / "corner" / "alder-street-first-street" / "index.html").read_text()
    assert "More crashes than similar intersections #" not in alder
    assert (
        f"{FEW_SAID}." in alder
        and "On school routes used by about 400 students a day (modeled, not counted)" in alder
    )


def _use(walk: float, bike: float) -> facts.RouteUse:
    key = ("made-up", "school")
    return facts.RouteUse(destinations={key: {"walk": walk, "bike": bike}}, schools={key})


class _Studies:
    """A made-up route study for Exampleton's weak corners: its files on disk (as
    ``build.school_kept`` keys its cache on them) and the students it finds at each
    corner, by place (``facts.route_use`` stood in for)."""

    def __init__(self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
        self.run = tmp_path / "routes" / "run"
        (self.run / "study").mkdir(parents=True)
        (self.run / "manifest.json").write_text(
            json.dumps({"settings": {"presets": {"walk": ["child"], "bike": ["child"]}}})
        )
        (self.run / "study" / "site.json").write_text("{}")
        self.flows = self.run / "school" / "walk-child" / "flows.parquet"
        self.flows.parent.mkdir(parents=True)
        self.flows.write_bytes(b"first")
        study = {"_folder": self.run / "study", "destinations": [{"id": "school"}]}
        # Alder: 30 walking and 49.6 cycling (50, never 79.6); Hazel 49.4; Ivy 120.
        self.at = {37.011: _use(30, 49.6), 37.018: _use(49.4, 10), 37.019: _use(120, 0)}
        self.asked: list[list[tuple[float, float]]] = []
        monkeypatch.setattr(site, "route_studies", lambda city: [study])
        monkeypatch.setattr(facts, "route_use", self.route_use)
        monkeypatch.setattr(site, "map_crashes", lambda city: _crashes_more())
        monkeypatch.setattr(site, "ranked_years", lambda city: YEARS)

    def route_use(self, studies: Any, points: list[tuple[float, float]]) -> list[facts.RouteUse]:
        self.asked.append(points)
        return [self.at.get(lat, _use(0, 0)) for lat, _ in points]


def _town(tmp_path: Path, ranked: pd.DataFrame, routes: list[str] | None = None) -> site.City:
    folder = tmp_path / "ranking"
    folder.mkdir(parents=True, exist_ok=True)
    ranked.to_csv(folder / "intersection_ranking.csv", index=False)
    held = {"folder": tmp_path, "files": "town"} | ({} if routes is None else {"routes": routes})
    return cast(site.City, types.SimpleNamespace(**held))


def test_school_kept_counts_students_as_the_report_does(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    studies = _Studies(tmp_path, monkeypatch)
    city = _town(tmp_path, _ranking(CORNERS + MORE), ["s"])
    assert site.school_kept(city) == {11: 50, 19: 120}
    # Only the weak corners are looked up, at their places.
    assert studies.asked == [[(37.011, -122.011), (37.018, -122.018), (37.019, -122.019)]]
    assert facts.heavy_school(_use(30, 49.6)) and not facts.heavy_school(_use(49.4, 10))
    # A city without a route study keeps nothing, and asks for none.
    assert site.school_kept(_town(tmp_path, _ranking(CORNERS + MORE), [])) == {}
    assert site.school_kept(_town(tmp_path, _ranking(CORNERS + MORE))) == {}
    assert len(studies.asked) == 1


def test_school_kept_without_usable_intersections(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    # SK-02: the intersection column is optional; without it nothing is kept, and a
    # corner with a blank one is left out while the others still match.
    studies = _Studies(tmp_path, monkeypatch)
    ranked = _ranking(CORNERS + MORE)
    assert site.school_kept(_town(tmp_path / "a", ranked.drop(columns="intersection"), ["s"])) == {}
    blank = ranked.astype({"intersection": "float"})
    blank.loc[blank.intersection == 11, "intersection"] = float("nan")
    assert site.school_kept(_town(tmp_path / "b", blank, ["s"])) == {19: 120}
    assert studies.asked[-1] == [(37.018, -122.018), (37.019, -122.019)]


def test_school_kept_reads_a_route_study_written_again(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    # SK-03: the study at the same path finds fewer students the second time; the next
    # look (as the next build in the same process makes it) reads it again.
    studies = _Studies(tmp_path, monkeypatch)
    city = _town(tmp_path, _ranking(CORNERS + MORE), ["s"])
    assert site.school_kept(city) == {11: 50, 19: 120}
    assert site.school_kept(city) == {11: 50, 19: 120} and len(studies.asked) == 1  # cached
    studies.at[37.019] = _use(20, 0)
    studies.flows.write_bytes(b"written again")
    assert site.school_kept(city) == {11: 50}
    # A build starts afresh in any case.
    studies.at[37.011] = _use(10, 0)
    site._STATES.clear()
    assert site.school_kept(city) == {}


def test_the_students_do_not_take_the_place_of_a_corner_s_own_streets(tmp_path: Path) -> None:
    # SK-01: ``s`` is a corner's streets as the map's other layers name it; the students
    # go in their own field, for a renamed corner and an ordinary one alike.
    base = {"lat": 37.0, "lon": -122.0, "x": 1.0, "v": True, "t": 0.2, "o": 2, "w": "2."}
    held = {
        "y": "2019–2020",
        "c": [
            base | {"c": 1, "si": 11, "n": "Alder Street / First Street"},
            base | {"c": 2, "si": 12, "n": "Old Mill Plaza", "s": "Birch Street / First Street"},
        ],
    }
    crashes = [{"si": si, "y": y, "sv": "4"} for si in (11, 12) for y in YEARS]
    path = tmp_path / "intersection_ranking.csv"
    _ranking(
        [(11, "Alder Street / First Street", 2, 2.6, 0.99), (12, "Old Mill", 2, 2.5, 0.99)]
    ).to_csv(path, index=False)
    out = _relisted(path, held, crashes, YEARS, {11: 60, 12: 90})
    birch, alder = out["c"]
    assert birch["s"] == "Birch Street / First Street" and birch["sd"] == 90
    assert "s" not in alder and alder["sd"] == 60


def test_a_school_heavy_weak_corner_left_out_keeps_its_page_rules(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    # Alder, weak and first before weak corners went last, on busy school routes but with
    # six stronger corners ahead of it: left out, it keeps its page as any weak corner
    # does (FW-01, FW-02), with the school line as well.
    monkeypatch.setattr(site, "_school_students", lambda city, points: {11: 80})
    school = "On school routes used by about 80 students a day (modeled, not counted)"
    page, alder = _alder_changed(tmp_path / "noted", "noted")
    assert "Changed: New lane, January 2020." in alder
    assert f"{FEW_SAID}." in alder and school in alder
    assert "More crashes than similar intersections #" not in alder
    # Seventh on the map's list: under the city page's "Show more", its page linked there.
    fold = page[page.index('<details class="fold"><summary>Show more: the rest') :]
    fold = fold[: fold.index("</details>")]
    assert "alder-street-first-street" in fold and school in fold
    page, alder = _alder_changed(tmp_path / "watching", "watching")
    assert alder and school in alder and f"{FEW_SAID}." in alder
    assert "Changed, still watching" in alder
    links = page[page.index("Their pages:") :].split("</p>")[0] if "Their pages:" in page else ""
    assert "alder-street-first-street" not in links
    # A cleared one is on no list (``changed.split``): no list page, school line or not.
    page, alder = _alder_changed(tmp_path / "cleared", "cleared")
    assert alder == "" and "alder-street-first-street" not in page
