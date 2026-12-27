"""Which street-change lists each city uses (``checks.change_files``), and the site
build's stop when a city's folder was made without them. Made-up places only."""

from __future__ import annotations

import dataclasses
import json
import os
from pathlib import Path

import pytest
import yaml
from test_site import _outputs

from bike_safety_ca.checks import change_files as cf
from bike_safety_ca.checks import past_changes, rough_change
from bike_safety_ca.report import changed
from bike_safety_ca.site import build as site

REPO = Path(__file__).parent.parent


def _item(city: str, month: str = "2023-05", cutoff: str = "confirmed") -> dict:
    change = {"month": month, "cutoff": cutoff, "label": "new lane"}
    return {"city": city, "streets": ["Elm", "Oak"], "at": [37.0, -122.0], "changes": [change]}


def _lists(folder: Path, mapping: dict[str, list[str]], **files: list[dict]) -> Path:
    folder.mkdir(parents=True, exist_ok=True)
    (folder / cf.MAPPING).write_text(yaml.safe_dump(mapping))
    for name, items in files.items():
        (folder / f"{name}.yaml").write_text(yaml.safe_dump(items))
    return folder


def _made(path: Path, files: list[Path], city: str, corners: int = 1) -> Path:
    path.write_text(
        json.dumps({"corners": [{}] * corners, cf.RECORD: cf.record(files, cf.items(files), city)})
    )
    return path


def test_the_repositorys_lists_are_all_named() -> None:
    lists = cf.load(REPO / cf.STREETS)
    for city in (
        "los-altos",
        "berkeley",
        "cupertino",
        "oakland",
        "palo-alto",
        "mountain-view",
        "menlo-park",
        "san-francisco",
    ):
        assert any(item["city"] == city for item in cf.items(lists[city])), city
    # San Francisco's changes are in two files; the check needs both.
    assert [path.name for path in lists["san-francisco"]] == [
        "sf_quick_builds.yaml",
        "san_francisco_changes.yaml",
    ]
    # The site looks a city's lists up by its id, ``rough_change`` by its config's name.
    raw = yaml.safe_load((REPO / "site/cities.yaml").read_text())["cities"]
    names = {
        c["id"]: yaml.safe_load((REPO / "site" / c["config"]).read_text())["city"] for c in raw
    }
    assert set(lists) <= set(names)
    assert {city: cf.slug(names[city]) for city in lists} == {city: city for city in lists}


def test_a_list_left_out_of_the_mapping_is_an_error(tmp_path: Path) -> None:
    folder = _lists(tmp_path, {"town": ["town_changes.yaml"]}, town_changes=[_item("town")])
    assert cf.chosen(None, "town", folder) == [folder / "town_changes.yaml"]
    assert cf.chosen(None, "elsewhere", folder) == []
    assert cf.chosen([Path("other.yaml")], "town", folder) == [Path("other.yaml")]
    _lists(tmp_path, {"town": ["town_changes.yaml"]}, port_changes=[_item("port")])
    with pytest.raises(ValueError, match=r"port_changes\.yaml has entries for port"):
        cf.load(folder)
    _lists(tmp_path, {"town": ["town_changes.yaml", "gone.yaml"], "port": ["port_changes.yaml"]})
    with pytest.raises(ValueError, match=r"town: no file .*gone\.yaml"):
        cf.load(folder)
    _lists(tmp_path, {"town": []})
    with pytest.raises(ValueError, match="give each city a list"):
        cf.load(folder)


def test_a_folder_made_from_other_lists_is_a_problem(tmp_path: Path) -> None:
    folder = _lists(
        tmp_path / "streets",
        {"town": ["town_changes.yaml"], "port": ["changes.yaml"]},
        town_changes=[_item("town")],
        changes=[_item("port")],
    )
    right, wrong = [folder / "town_changes.yaml"], [folder / "changes.yaml"]
    made = tmp_path / changed.FILE
    assert "has no changed corners" in (cf.problem(made, "town", right) or "")  # no file at all
    assert cf.problem(_made(made, right, "town"), "town", right) is None
    # What went wrong on 2026-12-21: only the default list was read, which has none of them.
    assert "has no changed corners" in (
        cf.problem(_made(made, wrong, "town", 0), "town", right) or ""
    )
    said = cf.problem(_made(made, wrong, "town"), "town", right) or ""
    assert "was made from changes.yaml, not from town_changes.yaml" in said
    made.write_text(json.dumps({"corners": [{}]}))  # made before the lists were recorded
    assert "lists it does not name" in (cf.problem(made, "town", right) or "")
    # Changed corners in a city with no list, or none and no list.
    assert "names no change list" in (cf.problem(made, "town", []) or "")
    assert cf.problem(tmp_path / "none.json", "town", []) is None


def test_only_the_citys_own_entries_count(tmp_path: Path) -> None:
    folder = _lists(tmp_path, {"town": ["changes.yaml"], "port": ["changes.yaml"]})
    path = folder / "changes.yaml"
    path.write_text(yaml.safe_dump([_item("town"), _item("port")]))
    made = _made(tmp_path / changed.FILE, [path], "town")
    path.write_text("# a note\n" + yaml.safe_dump([_item("town"), _item("port", "2024-01")]))
    assert cf.problem(made, "town", [path]) is None
    path.write_text(yaml.safe_dump([_item("town", "2024-01"), _item("port")]) + "\n")
    assert "as it is now" in (cf.problem(made, "town", [path]) or "")
    # A list with only a planned change has no changed corner to expect.
    path.write_text(yaml.safe_dump([_item("town", cutoff="planned")]) + "\n\n")
    assert cf.problem(_made(made, [path], "town", 0), "town", [path]) is None


def test_the_record_is_of_the_entries_that_were_read(tmp_path: Path) -> None:
    # CF-02: a list edited while the corners were being studied must show as another list.
    path = tmp_path / "changes.yaml"
    path.write_text(yaml.safe_dump([_item("town")]))
    read = cf.items([path])
    before = path.stat()
    path.write_text(yaml.safe_dump([_item("town", "2024-01")]))
    os.utime(path, ns=(before.st_atime_ns, before.st_mtime_ns))  # nor may a cache hide it (CF-03)
    made = tmp_path / changed.FILE
    made.write_text(json.dumps({"corners": [{}], cf.RECORD: cf.record([path], read, "town")}))
    assert "as it is now" in (cf.problem(made, "town", [path]) or "")


def _answer(counts: object = True, **given: object) -> dict:
    return {"month": "2023-05", "label": "new lane", "counts": counts, "why": "said so"} | given


def test_every_change_says_whether_it_counts_for_people_walking() -> None:
    """One answer for each confirmed change in the repository's lists, and none left over."""
    folder = REPO / cf.STREETS
    for city, files in cf.load(folder).items():
        listed = {
            (str(c["month"]), str(c.get("label", "")))
            for item in cf.items(files)
            if item["city"] == city
            for c in item.get("changes", [])
            if c.get("cutoff") == "confirmed"
        }
        answers = cf.counted(cf.walking_answers(city, folder))
        assert listed <= set(answers), (city, listed - set(answers))
        assert set(answers) <= listed, (city, set(answers) - listed)


def test_walking_answers_are_whole_and_given_once(tmp_path: Path) -> None:
    assert cf.walking_answers("town", tmp_path) == []
    file = tmp_path / cf.WALKING
    file.write_text(yaml.safe_dump({"town": [_answer()]}))
    assert cf.counted(cf.walking_answers("town", tmp_path)) == {("2023-05", "new lane"): True}
    assert cf.walking_answers("port", tmp_path) == []
    for wrong in ([_answer(why="")], [_answer(counts="yes")], [_answer(), _answer(False)]):
        file.write_text(yaml.safe_dump({"town": wrong}))
        with pytest.raises(ValueError, match=r"needs month|two answers"):
            cf.walking_answers("town", tmp_path)


def test_a_change_counts_for_walking_only_by_its_answer() -> None:
    items = [_item("town")]
    key = ("2023-05", "new lane")

    def notes(answers: dict | None) -> list[str | None]:
        found, _ = past_changes.corners(items, "town", lambda lat, lon: 1, answers)
        return [c.get("note_only") for c in found[0]["changes"]]

    assert notes(None) == [None] and notes({key: True}) == [None]
    assert notes({key: False}) == [past_changes.NOT_WALKING]
    with pytest.raises(ValueError, match="has no answer"):
        notes({})
    # Nor may one go unanswered because it is at no intersection, or has no place.
    placeless = [{k: v for k, v in items[0].items() if k != "at"}]
    for these in (items, placeless):
        with pytest.raises(ValueError, match="has no answer"):
            past_changes.corners(these, "town", lambda lat, lon: None, {})
    assert past_changes.corners(items, "port", lambda lat, lon: None, {}) == ([], 0)
    # A list's own reason stays, whatever the answer; no list may give the walking one.
    items[0]["changes"][0]["note_only"] = "paint_only"
    assert notes({key: False}) == ["paint_only"] == notes({key: True})
    items[0]["changes"][0]["note_only"] = past_changes.NOT_WALKING
    with pytest.raises(ValueError, match="note_only must be"):
        notes({key: False})


def test_a_walking_event_is_a_dated_note_alone() -> None:
    items = [_item("town")]
    found, _ = past_changes.corners(
        items, "town", lambda lat, lon: lat, {("2023-05", "new lane"): False}
    )
    event = {"corner": "Elm / Oak", "date": "2020-08-09", "label": "Bus line opened"}
    events = [event | {"at": [lat, -122.0]} for lat in (37.0, 38.0, 38.0, 39.0)]
    missed = past_changes.add_events(found, events, lambda lat, lon: lat if lat < 39 else None)
    assert missed == 1 and [c["site"] for c in found] == [37.0, 38.0]
    assert [c["month"] for c in found[0]["changes"]] == ["2020-08", "2023-05"]
    assert [c["note_only"] for c in found[1]["changes"]] == [past_changes.EVENT]
    for corner in found:
        assert rough_change.watch(corner["changes"], 1, (99, 1.0, 1.0))[0] == rough_change.NOTED
    assert changed.note({"state": "noted", **found[1]}) == "Changed: Bus line opened, August 2020."
    assert "(no change confirmed for people walking)" in changed.short(found[0])


def test_a_walking_map_made_before_an_answer_changed_is_a_problem(tmp_path: Path) -> None:
    folder = _lists(tmp_path, {"town": ["town_changes.yaml"]}, town_changes=[_item("town")])
    files, was = [folder / "town_changes.yaml"], [_answer()]
    record = cf.record(files, cf.items(files), "town", was)
    made = tmp_path / changed.WALKING_FILE
    made.write_text(json.dumps({"corners": [{}], cf.RECORD: record}))
    page = f"const EVENTS_FROM={json.dumps(record)};"
    for answers, wrong in ((was, None), ([_answer(why="x")], None), ([_answer(False)], cf.ANSWERS)):
        assert cf.problem(made, "town", files, answers) == wrong
        assert cf.map_problem(page, "town", files, answers) == wrong
    assert cf.problem(_made(made, files, "town"), "town", files, was) == cf.ANSWERS


def test_the_site_build_checks_a_walking_map_s_changes_too(tmp_path: Path) -> None:
    loaded = site.load(_outputs(tmp_path), tmp_path)
    city = loaded.cities[0]
    repo = tmp_path / "repo"
    folder = _lists(
        repo / cf.STREETS, {city.id: ["town_changes.yaml"]}, town_changes=[_item(city.id)]
    )
    (folder / cf.WALKING).write_text(yaml.safe_dump({city.id: [_answer()]}))
    ours = dataclasses.replace(loaded, repo=repo)
    lists = [folder / "town_changes.yaml"]
    _made(city.folder / changed.FILE, lists, city.id)
    record = cf.record(lists, cf.items(lists), city.id, [_answer()])
    page = city.folder / "walking_map.html"
    biking = site.found(city, "crash-map.html")
    assert biking is not None
    before = biking.read_text()
    made = city.folder / changed.WALKING_FILE

    def draw(*maps: Path) -> None:
        kept = record | {cf.DECIDED: cf.decided([city.folder / changed.FILE, made])}
        for drawn in maps:
            start = before if drawn == biking else ""
            drawn.write_text(f"{start}const EVENTS_FROM={json.dumps(kept)};")

    draw(page, biking)
    site.check_change_lists(ours)  # no walking ranking: its map lists no corners
    (city.folder / rough_change.WALKING_RANKING).write_text("intersection\n")
    with pytest.raises(ValueError, match="rough_change_walking.json has no changed corners"):
        site.check_change_lists(ours)
    made.write_text(json.dumps({"corners": [{}], cf.RECORD: record}))
    # Both maps were drawn before the file was there, then before it was made again (WW-02).
    for corners in (1, 2):
        made.write_text(json.dumps({"corners": [{}] * corners, cf.RECORD: record}))
        with pytest.raises(ValueError, match="was drawn before rough_change_walking") as stopped:
            site.check_change_lists(ours)
        assert str(stopped.value).count("was drawn before") == 2
        draw(page)
        with pytest.raises(ValueError, match="crash.* was drawn before") as stopped:
            site.check_change_lists(ours)
        assert str(stopped.value).count("was drawn before") == 1
        draw(page, biking)
        site.check_change_lists(ours)
    (folder / cf.WALKING).write_text(yaml.safe_dump({city.id: [_answer(False)]}))
    with pytest.raises(ValueError, match="other answers") as stopped:
        site.check_change_lists(ours)
    assert str(stopped.value).count("other answers") == 2


def test_the_site_build_stops_on_a_folder_made_without_its_lists(tmp_path: Path) -> None:
    loaded = site.load(_outputs(tmp_path), tmp_path)
    city = loaded.cities[0]
    repo = tmp_path / "repo"
    folder = _lists(
        repo / cf.STREETS, {city.id: ["town_changes.yaml"]}, town_changes=[_item(city.id)]
    )
    ours = dataclasses.replace(loaded, repo=repo)
    out = tmp_path / "built"
    with pytest.raises(ValueError, match=f"{city.name}: .* has no changed corners"):
        site.build(ours, out, thumbnails=False)
    assert not out.exists()
    # The same without a ranking: a map drawn without the city's changes is as wrong (CF-01).
    (city.folder / "ranking" / "intersection_ranking.csv").unlink()
    with pytest.raises(ValueError, match=f"{city.name}: .* has no changed corners"):
        site.check_change_lists(ours)
    _made(city.folder / changed.FILE, [folder / "town_changes.yaml"], city.id)
    site.check_change_lists(ours)


def test_a_map_s_timelines_are_checked_against_the_lists(tmp_path: Path) -> None:
    folder = _lists(tmp_path, {"town": ["town_changes.yaml"]}, town_changes=[_item("town")])
    files = cf.of("Town", folder)
    assert files == [folder / "town_changes.yaml"]
    assert cf.of("Port", folder) == [] and cf.of("Town", tmp_path / "none") == []

    def page(files: list[Path]) -> str:
        return f"const EVENTS_FROM={json.dumps(cf.record(files, cf.items(files), 'town'))};"

    assert cf.map_problem(page(files), "town", files) is None
    assert cf.map_problem(page([]), "town", []) is None
    assert "made from no list, not from town_changes" in (
        cf.map_problem(page([]), "town", files) or ""
    )
    assert "not from no list" in (cf.map_problem(page(files), "town", []) or "")
    old = cf.map_problem("const EVENTS=[];", "town", files) or ""
    assert old.startswith(cf.UNMARKED) and "town_changes.yaml" in old
    assert cf.map_problem("const EVENTS=[];", "town", []) is None
    drawn = page(files)
    _lists(tmp_path, {"town": ["town_changes.yaml"]}, town_changes=[_item("town", "2024-01")])
    assert "as it is now" in (cf.map_problem(drawn, "town", files) or "")


def test_the_site_build_stops_on_timelines_made_without_the_lists(
    tmp_path: Path, caplog: pytest.LogCaptureFixture
) -> None:
    loaded = site.load(_outputs(tmp_path), tmp_path)
    city = loaded.cities[0]
    repo = tmp_path / "repo"
    folder = _lists(
        repo / cf.STREETS, {city.id: ["town_changes.yaml"]}, town_changes=[_item(city.id)]
    )
    lists = [folder / "town_changes.yaml"]
    ours = dataclasses.replace(loaded, repo=repo)
    _made(city.folder / changed.FILE, lists, city.id)
    drawn = site.found(city, "crash-map.html")
    assert drawn is not None
    before = drawn.read_text()
    site.check_change_lists(ours)  # an old map: said, not stopped
    assert cf.UNMARKED in caplog.text
    drawn.write_text(before + f"const EVENTS_FROM={json.dumps(cf.record([], [], city.id))};")
    with pytest.raises(ValueError, match=f"{city.name}: .* has timelines made from no list"):
        site.check_change_lists(ours)
    caplog.clear()
    right = json.dumps(cf.record(lists, cf.items(lists), city.id))
    drawn.write_text(before + f"const EVENTS_FROM={right};")
    site.check_change_lists(ours)
    assert cf.UNMARKED not in caplog.text
