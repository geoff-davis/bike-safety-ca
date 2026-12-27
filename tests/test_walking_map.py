"""The walking map: its words, the switch beside the crash map, and how the site publishes both."""

from __future__ import annotations

import json
import re
from pathlib import Path
from types import SimpleNamespace

import pandas as pd
import pytest
from test_movement_page import _node, _page_script

from bike_safety_ca import config
from bike_safety_ca.model import street_note
from bike_safety_ca.model.ranking import WALKING_COLUMNS
from bike_safety_ca.report import __main__ as command
from bike_safety_ca.report import changed, codes, corner_states, movement, ranking, walking
from bike_safety_ca.report.places import CALIFORNIA
from bike_safety_ca.site import build as site

ROOT = Path(__file__).resolve().parents[1]
SETTINGS = config.load(ROOT / "config" / "demo_claremont.yaml")
CORNER = {
    "c": 1, "si": None, "n": "Ash St & 1st Ave", "lat": 34.1, "lon": -117.7, "x": 3.0, "v": True,
    "o": 4, "t": 1.0,
    "w": "4 bike crashes recorded in 2015 to 2025, where a similar intersection would usually "
    "have about 1.0 over those years. Hard to explain by chance.",
}  # fmt: skip


def _page(walk: bool = False, other: dict[str, list[str]] | None = None) -> str:
    location = walking.place(CALIFORNIA) if walk else CALIFORNIA
    odd = {"y": "2015 to 2025", "c": [CORNER]}
    return movement.page(
        [], {}, [], SETTINGS, (34.1, -117.7), unusual=odd, location=location, walking=walk, other=other
    )  # fmt: skip


def test_a_map_alone_has_no_switch_and_reads_a_place_after_the_word() -> None:
    page = _page()
    assert "bwsw" not in page and "BWHERE" not in page
    # Nothing says "for biking" where there is no other map to tell it from.
    assert 'const MODE="";' in page
    # A link made for a map with the switch still opens at its place.
    assert r'.replace(/^(biking|walking)(,|$)/,"")' in page


def test_each_map_marks_itself_and_the_other_ones_corners() -> None:
    lists = {"risk": [], "unusual": ["34.100000,-117.700000"]}
    bike, walk = _page(other=lists), _page(True, lists)
    for page, here, word in ((bike, "biking", "b"), (walk, "walking", "w")):
        assert f'const BWHERE="{here}"' in page
        nav = re.search(r'<nav id="bwsw".*?</nav>', page, re.DOTALL)
        assert nav and re.findall(r"<span>(\w+)</span>", nav[0]) == ["Biking", "Walking"]
        assert re.findall(r'data-m="(\w)" href="#\w+" aria-current', nav[0]) == [word]
        assert f"const OTHER={json.dumps(lists, separators=(',', ':'))};" in page
    assert "shops, services and bus stops nearby" in walk and "shops, services" not in bike


def test_the_walking_page_speaks_of_pedestrians() -> None:
    walk = _page(True, {"risk": [], "unusual": []})
    assert '<h1 id="title">Pedestrian crashes, ' in walk and "walking_model.md" in walk
    prose = walk.replace("bike-safety-ca", "").replace("Biking: bike", "")
    assert not re.search(r"\b[Bb]ike (crash|injur)|\b[Cc]yclist", prose)


def test_the_walking_streets_are_counts_and_never_an_estimate() -> None:
    street = {"n": 1, "name": "Ash Street", "km": 1.6, "mi": 1.0, "past": 4, "l": [[[34.1, -117.7], [34.11, -117.7]]]}  # fmt: skip
    both: dict[str, list[str]] = {"risk": [], "unusual": []}

    def drawn(walk: bool, row: dict[str, object]) -> str:
        location = walking.place(CALIFORNIA) if walk else CALIFORNIA
        return movement.page(
            [], {}, [], SETTINGS, (34.1, -117.7), location=location, walking=walk, other=both, study=[row]
        )  # fmt: skip

    walk, bike = drawn(True, {**street, "pm": 4}), drawn(False, {**street, "exp": 5.0, "btw": 1.0})
    assert "Long, busy streets tend to come first." in walk and '"pm":4' in walk
    assert not re.search(r"to study|street model \$|STEXP\}|s\.exp", walk)
    assert "Streets with the most recorded crashes" in walk
    assert (
        "Streets to study" in bike and "most recorded pedestrian" not in bike and "s.pm" not in bike
    )


@pytest.mark.parametrize(
    ("about", "ages"),
    [(codes.PEDESTRIAN, ["18 or under", ""]), (codes.BICYCLE, ["", "adult"])],
)
def test_a_pop_up_gives_the_age_of_the_kind_of_person_the_map_is_about(
    about: str, ages: list[str]
) -> None:
    child = {"kind": codes.PEDESTRIAN, "age_min": 12, "age_max": 12}
    rider = {"kind": codes.BICYCLE, "age_min": 41, "age_max": 41}
    rest = {"heading": None, "movement": None, "at_fault": None}
    said = [
        movement.party_entry(SimpleNamespace(**who, **rest), [], 18, about=about)["a"]
        for who in (child, rider)
    ]
    assert said == ages


def test_two_corners_very_close_together_are_not_taken_for_one(tmp_path: Path) -> None:
    _, walk = _rankings(tmp_path)
    table = pd.read_csv(walk).assign(latitude=34.05, longitude=[-118.05, -118.049999])
    table.to_csv(walk, index=False)
    assert walking.both(walk, 10)["risk"] == ["34.050000,-118.049999", "34.050000,-118.050000"]
    near = [{**CORNER, "c": n, "lat": 34.05, "lon": lon} for n, lon in ((1, -118.05), (2, -118.049999))]  # fmt: skip
    script = _page_script(
        [], unusual={"y": "2015 to 2025", "c": near}, other={"risk": [], "unusual": ["34.050000,-118.050000"]}
    )  # fmt: skip
    # The stand-in browser has no switch or mode note of its own to find.
    page = "T_.meta={'#bwsw a[aria-current]':T_.el('a'),'.bwp':T_.el('i')};T_.ids.bwboth=T_.el('b');Object.getPrototypeOf(T_.el('i')).remove=()=>{};"
    assert _node(page, script, "console.log(JSON.stringify(BWBOTH.unusual.length));") == 1


def test_the_switch_and_the_key_keep_what_the_reader_set() -> None:
    page = _page(other={"risk": [], "unusual": []})
    # Filters that mean the same on both maps go along; the box is set, never drawn again.
    kept = re.search(r"BWKEEP=new Set\((\[.*?\])\)", page)
    assert kept and {"who", "sev", "com", "dk"} <= set(json.loads(kept[1]))
    assert 'id="bwrings">' in page and 'k.querySelector("input").checked=bwRings' in page


def test_on_a_phone_both_waits_in_the_key() -> None:
    script = _page_script(
        [], unusual={"y": "2015 to 2025", "c": [CORNER]}, other={"risk": [], "unusual": ["34.100000,-117.700000"]}
    )  # fmt: skip
    page = "T_.meta={'#bwsw a[aria-current]':T_.el('a'),'.bwp':T_.el('i')};T_.ids.bwboth=T_.el('b');Object.getPrototypeOf(T_.el('i')).remove=()=>{};"
    said = _node(page, script, "bwFlip();const on=bwOnly;bwFlip();console.log(JSON.stringify([on,bwOnly]));")  # fmt: skip
    assert said == [False, False]  # no list is showing: there is nothing to pick out
    drawn = _page(other={"risk": [], "unusual": []})
    # The chip is off a phone's map until it is on, and the key's button turns it on.
    assert "body:not(.printing) #bwboth[aria-pressed=false]" in drawn
    assert 'class="bwk1">Show only these ${BWBOTH[v].length}</button>' in drawn
    # None of it reaches a map without the switch.
    assert "bwk1" not in _page() and "setPrefix" not in _page()


def test_only_street_changes_for_walking_are_marked() -> None:
    entries = [
        {"id": 1, "changes": [{"kind": "bike_lane"}, {"kind": "crossing"}]},
        {"id": 2, "changes": [{"kind": "bike_lane"}]},
    ]
    assert walking.changes(entries, {}) == [{"id": 1, "changes": [{"kind": "crossing"}]}]
    # A bike project that also counts for people walking is marked too.
    lane = {"kind": "bike_lane", "month": "2024-05", "label": "Elm rebuilt"}
    both = [{"id": 3, "changes": [lane]}]
    assert walking.changes(both, {("2024-05", "Elm rebuilt"): True}) == both
    assert walking.changes(both, {("2024-05", "Elm rebuilt"): False}) == []


def test_a_crash_is_described_by_the_driver_and_the_pedestrian() -> None:
    parties = pd.DataFrame(
        [("a", "car or truck", "left turn"), ("a", "car or truck", "parked")]
        + [("b", "car or truck", "parked"), ("c", "car or truck", "straight")] * 1
        + [("c", "car or truck", "straight")],
        columns=["crash_id", "kind", "movement"],
    )
    still = pd.DataFrame(
        [("e", "car or truck", "parked"), ("e", "car or truck", "stopped")], columns=parties.columns
    )
    parties = pd.concat([parties, still])
    said = walking.kinds(pd.Series(list("abcde")), pd.Series(["B", None, "D", "E", "F"]), parties)
    assert said.tolist() == [
        "driver turning left; pedestrian in a crosswalk at an intersection",
        "vehicle parked; pedestrian action not stated",
        "more than one moving vehicle; pedestrian crossing outside a crosswalk",
        "no motor vehicle recorded; pedestrian in the road or on its shoulder",
        "more than one parked or stopped vehicle; pedestrian not in the road",
    ]
    # A table built before the action was kept has no such column.
    older = walking.label(pd.DataFrame({"crash_id": ["a"]}), pd.DataFrame({"x": [1]}), parties)  # type: ignore[arg-type]
    assert older.tolist() == ["driver turning left; pedestrian action not stated"]


def _rankings(folder: Path) -> tuple[Path, Path]:
    """A made-up city's two rankings in one folder, as the docs put them."""
    held = pd.DataFrame(
        {
            "rank": [1, 2], "intersection": [7, 8], "streets": ["Ash St / 1st Ave", "Elm St / 1st Ave"],
            "latitude": [34.1, 34.2], "longitude": [-117.7, -117.8],
            "observed_bike_crashes": [9, 1], "expected_bike_crashes": [6.0, 1.0],
            "background_bike_crashes": [1.0, 1.0], "chance_above_background": [0.99, 0.4],
            "major": ["Arterial", "Collector"], "minor": ["Local", "Local"], "arms": [4, 4], "in_city": [True, True], "car_crashes": [3, 2], "score": [2.0, 1.0],
        }
    )  # fmt: skip
    bike, walk = folder / "intersection_ranking.csv", folder / "intersection_ranking_walking.csv"
    held.to_csv(bike, index=False)
    held.assign(rank=[2, 1]).rename(columns=WALKING_COLUMNS).to_csv(walk, index=False)
    return bike, walk


def test_each_map_s_marks_of_the_other_list_leave_out_changed_corners(tmp_path: Path) -> None:
    """A corner still watched or cleared after a change is not marked as on the other map's
    list, by that list's changed corners as they are now: not by the biking states an earlier
    run left (WW-03)."""
    bike, walk = _rankings(tmp_path)
    changes = tmp_path / changed.WALKING_FILE
    change = {"month": "2024-05", "label": "Elm rebuilt"}
    row = {"at": [34.1, -117.7], "month": "2024-05", "changes": [change]}
    here = "34.100000,-117.700000"
    corner_states.write(bike, corner_states.decide(bike))
    assert walking.both(bike, 1)["unusual"] == [here]
    for state, listed in (("watching", []), ("cleared", []), ("noted", [here])):
        changes.write_text(json.dumps({"corners": [row | {"state": state}]}))
        assert walking.both(walk, 1, changes) == {
            "risk": ["34.200000,-117.800000"], "unusual": listed, "n": {"risk": [1], "unusual": [9] * len(listed)}
        }  # fmt: skip
        assert walking.both(bike, 1, changes) == {
            "risk": [here], "unusual": listed, "n": {"risk": [9], "unusual": [9] * len(listed)}
        }  # fmt: skip
    changes.unlink()  # no changed corners
    for other in (walk, bike):
        assert walking.both(other, 1, changes)["unusual"] == [here]


def test_the_biking_ranking_s_files_are_not_read_for_the_walking_one(tmp_path: Path) -> None:
    bike, walk = _rankings(tmp_path)

    def decide(path: Path) -> corner_states.States:
        return corner_states.States(corner_states.decide(path, crashes=[], years=(2015, 2025)))

    notes = {"ranking": {"sha256": corner_states.digest(bike)}, "corners": []}
    (tmp_path / corner_states.NOTES).write_text(json.dumps(notes))
    corner_states.write(bike, decide(bike).data)
    for _ in range(2):  # and again with every file of the first run there
        assert corner_states.load(bike) is not None and corner_states.load(walk) is None
        assert walking.both(walk, 1) == {
            "risk": ["34.200000,-117.800000"], "unusual": ["34.100000,-117.700000"],
            "n": {"risk": [1], "unusual": [9]},
        }  # fmt: skip
        assert walking.both(bike, 1)["risk"] == ["34.100000,-117.700000"]
        assert decide(walk).data["corners"]
        corner_states.write(bike, decide(bike).data)
    # The biking ranking is still held to its own files.
    bike.write_text(bike.read_text().replace("6.0", "6.5"))
    for read in (corner_states.load, corner_states.street_notes):
        with pytest.raises(corner_states.StaleStates):
            read(bike)


def test_a_map_is_not_drawn_from_the_other_kind_of_ranking(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    bike, walk = _rankings(tmp_path)
    assert walking.mixed_up(False, bike, walk, True) is None
    assert walking.mixed_up(True, walk, bike, True) is None
    for walks, own, other, allowed, said in (
        (True, bike, None, True, "ranks by bike"),
        (True, walk, walk, True, "ranks by pedestrian"),
        (False, walk, walk, True, "ranks by pedestrian"),
        (False, bike, bike, True, "ranks by bike"),
        (False, bike, walk, False, "walking: true"),
        (False, None, walk, True, "goes with --ranking"),
        (False, bike, tmp_path / "none.csv", True, "no file"),
    ):
        assert said in (walking.mixed_up(walks, own, other, allowed) or "")
    settings = str(ROOT / "config" / "oakland.yaml")
    out, before = tmp_path / "out", sorted(tmp_path.iterdir())
    for step, given, said in (
        ("map", ["--walking", "--ranking", str(bike)], "ranks by bike"),
        ("map", ["--ranking", str(walk)], "ranks by pedestrian"),  # neither walking option
        ("summary", ["--ranking", str(walk)], "ranks by pedestrian"),
    ):
        monkeypatch.setattr(
            "sys.argv", ["report", step, "--config", settings, "--out", str(out), *given]
        )
        with pytest.raises(SystemExit):
            command.main()
        assert said in capsys.readouterr().err
    # Nor are the street notes, which are of bike crashes, made from the walking one.
    files = dict.fromkeys(("ways", "area"), bike)
    monkeypatch.setattr(street_note.ranking, "inputs", lambda *_: files)
    monkeypatch.setattr("sys.argv", ["street_note", "--config", settings, "--ranking", str(walk)])
    with pytest.raises(SystemExit):
        street_note.main()
    assert "ranks by pedestrian" in capsys.readouterr().err
    assert sorted(tmp_path.iterdir()) == before and not ranking.walks(bike)


def test_the_two_maps_are_published_together(tmp_path: Path) -> None:
    source, out = tmp_path / "made", tmp_path / "site"
    source.mkdir()
    out.mkdir()
    city = SimpleNamespace(name="Alder", folder=source, files="alder")
    (out / "crash-map.html").write_text("<p>no switch</p>")
    assert not site.walking_map(city, out)  # type: ignore[arg-type]
    (source / walking.FILE).write_text("walking, with no switch")
    with pytest.raises(ValueError, match="lacks the switch"):
        site.walking_map(city, out)  # type: ignore[arg-type]
    (out / "crash-map.html").write_text('<script>const BWHERE="biking"</script>')
    with pytest.raises(ValueError, match="lacks the switch back"):
        site.walking_map(city, out)  # type: ignore[arg-type]
    assert not (out / site.WALKING_MAP).exists()
    page = '<script>const BWHERE="walking"</script>'
    (source / walking.FILE).write_text(page)
    assert site.walking_map(city, out)  # type: ignore[arg-type]
    assert (out / site.WALKING_MAP).read_text() == page
    (source / walking.FILE).unlink()
    with pytest.raises(ValueError, match="has the switch"):
        site.walking_map(city, out)  # type: ignore[arg-type]


def test_only_a_route_map_that_fills_the_mode_in_is_told_it(tmp_path: Path) -> None:
    older, newer = tmp_path / "older.html", tmp_path / "newer.html"
    older.write_text(r"const fill=u=>u.replace(/\{lat\}/g,lat);")
    newer.write_text(r"const word=u=>u.replace(/\{mode\}/g,w);")
    assert site.fills_mode(newer) and not site.fills_mode(older)
    assert not site.fills_mode(tmp_path / "none.html")


def test_route_maps_are_told_the_mode_where_there_are_two_maps(tmp_path: Path) -> None:
    page = tmp_path / "crash-map.html"
    page.write_text("<html></html>")
    assert "{mode}" not in site.host_links(page, "../m.html", "Alder")
    told = site.host_links(page, "../m.html", "Alder", modes=True)
    assert '"../m.html#{mode}"' in told and '"../m.html#{mode},{lat},{lng},{zoom}"' in told


def test_a_walking_map_without_a_ranking_has_no_ranked_views_and_says_why() -> None:
    why = "Too few crashes to rank them. This map shows recorded crashes and streets."
    drawn = movement.page([], {}, [], SETTINGS, (34.1, -117.7), walking=True, other=walking.NONE, notes=[why], warnings=["Reports fell. More."])  # fmt: skip
    assert "const NOTES=1;" in drawn and f'const REPORTING=["{why}","Reports fell. More."]' in drawn
    assert "const RANKED=[];" in drawn and 'if(!RISKY)byId("v-risk").style' in drawn
    # A phone shows the first sentence of the city's own note, not the one about reports.
    assert 'NOTES?`<p class="wshort"><b>⚠ ${esc(parts[0][0])}' in drawn and "NOTES" not in _page()


def test_the_citys_own_notes_keep_their_words() -> None:
    note = "Only bike crashes are ranked here. There are too few pedestrian crashes to rank."
    drawn = movement.page([], {}, [], SETTINGS, (34.1, -117.7), walking=True, notes=[note], warnings=["Some bike crash reports are missing."])  # fmt: skip
    assert f'const REPORTING=["{note}","Some pedestrian crash reports are missing."]' in drawn


def test_one_street_is_not_called_streets() -> None:
    drawn = _page(walk=True, other=walking.NONE)
    assert '} street${STUDY.length===1?"":"s"} with the most recorded crashes' in drawn
    assert 'STUDY.length===1?"street":STUDY.length+" streets"' in drawn
    assert "to study" not in drawn.lower()


def test_the_options_for_a_city_that_cannot_be_ranked(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    bike, walk = _rankings(tmp_path)
    assert walking.mixed_up(True, None, bike, True) is None
    assert "goes with --ranking" in (walking.mixed_up(False, None, walk, True) or "")
    on = str(ROOT / "config" / "oakland.yaml")
    for given, said in (
        (["map", "--walking"], "needs --ranking"),
        (["map", "--walking", "--other-unranked", "--other-ranking", str(bike)], "in place of"),
        (["map", "--other-unranked", "--ranking", str(bike), "--other-ranking", str(walk)], "in place of"),
        (["summary", "--other-unranked"], "goes with the map step"),
    ):  # fmt: skip
        monkeypatch.setattr("sys.argv", ["report", "--config", on, *given])
        with pytest.raises(SystemExit):
            command.main()
        assert said in capsys.readouterr().err
