"""A person's edits to a city report's written passages (made-up city)."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from test_narrative import narrative_3_facts

from bike_safety_ca.actions import report_edits as re_

WRITER = {"corners": {"corner.1": {"text": "The writer's line.", "facts": ["corner.1"]}}}


def setup(tmp_path: Path, edits: str) -> tuple[dict[str, Any], Path, Path]:
    facts = narrative_3_facts()
    folder = tmp_path / "reports"
    folder.mkdir(parents=True)
    (folder / "facts.json").write_text(json.dumps(facts))
    path = re_.edits_path(tmp_path, "testville")
    path.parent.mkdir(parents=True)
    path.write_text(edits)
    return facts, folder, tmp_path


def test_an_edit_takes_the_writer_s_place_with_numbers_from_the_facts(tmp_path: Path) -> None:
    facts, folder, root = setup(
        tmp_path,
        "corner.1: '{corner.1} had {corner.1.bike_crashes}, against {corner.1.typical_crashes}.'\n",
    )
    kept, notes = re_.apply(WRITER, facts, folder, root)
    assert kept is not None
    line = kept["corners"]["corner.1"]
    assert line["text"].startswith("Elm Road / Oak Street had 5 bike crashes recorded by police")
    assert "corner.1.typical_crashes" in line["slots"]
    assert notes == ["testville.yaml, corner.1: not yet checked against the facts (run stamp)"]


def test_an_edit_applies_with_no_writer_text(tmp_path: Path) -> None:
    facts, folder, root = setup(
        tmp_path, "corner.1:\n  text: '{corner.1} had {corner.1.bike_crashes}.'\n"
    )
    kept, _ = re_.apply(None, facts, folder, root)
    assert kept is not None and "corner.1" in kept["corners"]


def test_a_refused_edit_is_left_out_with_its_reasons(tmp_path: Path) -> None:
    facts, folder, root = setup(tmp_path, "corner.1: 'Elm Road / Oak Street had 5 bike crashes.'\n")
    kept, notes = re_.apply(WRITER, facts, folder, root)
    assert kept is not None and kept["corners"]["corner.1"]["text"] == "The writer's line."
    assert notes[0].startswith("testville.yaml, corner.1: left out")
    assert any("digit outside a slot" in n for n in notes)


def test_keep_anyway_keeps_a_refused_edit_and_says_so(tmp_path: Path) -> None:
    facts, folder, root = setup(
        tmp_path,
        "corner.1:\n  text: '{corner.1} had {corner.1.bike_crashes}, a worry for parents.'\n"
        "  keep_anyway: true\n",
    )
    kept, notes = re_.apply(WRITER, facts, folder, root)
    assert kept is not None
    assert kept["corners"]["corner.1"]["text"].endswith("a worry for parents.")
    assert notes[0] == "testville.yaml, corner.1: kept anyway, though the checker refuses it:"
    # A slot that is not in the facts cannot be filled, so it is never kept.
    facts, folder, root = setup(
        tmp_path / "b",
        "corner.1:\n  text: '{corner.1} had {corner.1.nothing}.'\n  keep_anyway: true\n",
    )
    kept, notes = re_.apply(WRITER, facts, folder, root)
    assert kept is not None and kept["corners"]["corner.1"]["text"] == "The writer's line."
    assert any("cannot be kept anyway" in n for n in notes)


def test_a_paragraph_edit_takes_sentences(tmp_path: Path) -> None:
    facts, folder, root = setup(
        tmp_path,
        "patterns:\n  sentences:\n    - '{pattern.2.crashes} were recorded at the listed corners.'\n",
    )
    kept, notes = re_.apply({}, facts, folder, root)
    assert kept is not None and kept["patterns"][0]["text"].startswith("3 bike crashes")
    assert not any("left out" in n for n in notes), notes


def test_the_file_s_own_mistakes_are_named_one_by_one(tmp_path: Path) -> None:
    facts, folder, root = setup(
        tmp_path,
        "corner.9.x: 'a'\n"
        "corner.1:\n  txt: 'a'\n"
        "watch.1:\n  sentences: ['{watch.1} is weaker evidence.', 'Another.']\n"
        "summary: {}\n",
    )
    _, notes = re_.apply(WRITER, facts, folder, root)
    assert any("corner.9.x: not a part of the report" in n for n in notes)
    assert any("corner.1: unknown keys txt" in n for n in notes)
    assert any("watch.1: a corner or watch line is one sentence" in n for n in notes)
    assert any("summary: needs text" in n for n in notes)


def test_a_change_in_the_facts_behind_an_edit_is_reported(tmp_path: Path) -> None:
    facts, folder, root = setup(tmp_path, "corner.1: '{corner.1} had {corner.1.bike_crashes}.'\n")
    re_.stamp(folder, root)
    _, notes = re_.apply(WRITER, facts, folder, root)
    assert notes == []
    facts["numbers"]["corner.1.bike_crashes"] = {"value": 6, "text": "6"}
    kept, notes = re_.apply(WRITER, facts, folder, root)
    assert (
        kept is not None
        and "6 bike crashes recorded by police" in kept["corners"]["corner.1"]["text"]
    )
    assert notes == [
        "testville.yaml, corner.1: facts changed since it was checked; read it again:",
        "    corner.1.bike_crashes: 5 bike crashes recorded by police then, 6 bike crashes"
        " recorded by police now",
    ]


def test_building_never_writes_the_edits_file(tmp_path: Path) -> None:
    text = "corner.1: '{corner.1} had {corner.1.bike_crashes}.'  # my words\n"
    facts, folder, root = setup(tmp_path, text)
    re_.apply(WRITER, facts, folder, root)
    re_.stamp(folder, root)
    assert re_.edits_path(root, "testville").read_text() == text


def test_narrative_10_round_1(tmp_path: Path) -> None:
    # NAR-17: a new ranking that moves an edit to another place is reported.
    facts, folder, root = setup(
        tmp_path / "a", "corner.1: '{corner.1} had {corner.1.bike_crashes}.'\n"
    )
    re_.stamp(folder, root)
    facts["entries"][0]["name"] = "Cedar Road / Birch Street"
    _, notes = re_.apply(WRITER, facts, folder, root)
    assert "    corner.1: Elm Road / Oak Street then, Cedar Road / Birch Street now" in notes
    # NAR-19: a brace that is not a slot is never kept, even anyway.
    facts, folder, root = setup(
        tmp_path / "b",
        "corner.1:\n  text: '{corner.1} had {corner.1.BIKE_CRASHES}.'\n  keep_anyway: true\n",
    )
    kept, notes = re_.apply(WRITER, facts, folder, root)
    assert kept is not None and kept["corners"]["corner.1"]["text"] == "The writer's line."
    # NAR-20: a file that is not UTF-8 is reported, not a crash.
    facts, folder, root = setup(tmp_path / "c", "")
    re_.edits_path(root, "testville").write_bytes(b"corner.1: '\xff'\n")
    kept, notes = re_.apply(WRITER, facts, folder, root)
    assert kept == WRITER and "not readable" in notes[0]
    # NAR-21: a paragraph's facts go to the sentences that name their places.
    facts, folder, root = setup(
        tmp_path / "d",
        "patterns:\n  sentences:\n"
        "    - '{corner.2} is heavily used by children, by modelled school trips a day.'\n"
        "    - '{corner.1} had {corner.1.bike_crashes}.'\n"
        "  facts: [corner.2.heavy_school_route]\n",
    )
    kept, notes = re_.apply({}, facts, folder, root)
    assert kept is not None and len(kept.get("patterns", [])) == 2, notes


def test_narrative_10_round_2(tmp_path: Path) -> None:
    # NAR-21: a corner line's own sentence facts reach the checker.
    facts, folder, root = setup(
        tmp_path / "a",
        "corner.2:\n  sentences:\n    - text: '{corner.2} has {corner.2.school_walk_trips}.'\n"
        "      facts: [corner.2.heavy_school_route]\n",
    )
    kept, notes = re_.apply({}, facts, folder, root)
    assert kept is not None and "corner.2" in kept.get("corners", {}), notes
    # NAR-22: a sentence's facts that are not a list are a shape error, not a crash.
    facts, folder, root = setup(
        tmp_path / "b", "summary:\n  sentences:\n    - text: '{corner.1}.'\n      facts: 3\n"
    )
    _, notes = re_.apply({}, facts, folder, root)
    assert any("summary: needs text" in n for n in notes)
    # NAR-23: one place to watch reads as a count of places, not a comparison.
    facts, folder, root = setup(tmp_path / "c", "")
    shown, found, *_ = re_.nv._slotted(
        "There is {city.watch_places}, on weaker evidence.",
        re_.nv.Index(re_.nv.writer_input(facts, {})),
    )
    assert shown == "There is 1 place to watch, on weaker evidence." and found == []
    index = re_.nv.Index(re_.nv.writer_input(facts, {}))
    assert (
        re_.nv.check(shown, ["city.watch_places"], index, "patterns", lent="place to watch") == []
    )


def test_narrative_10_round_3(tmp_path: Path) -> None:
    # NAR-22: facts named as one id, or as false, are shape errors too.
    for i, value in enumerate(["corner.1", "false"]):
        for text in (
            f"summary:\n  sentences:\n    - text: '{{corner.1}}.'\n      facts: {value}\n",
            f"summary:\n  text: '{{corner.1}}.'\n  facts: {value}\n",
        ):
            facts, folder, root = setup(tmp_path / f"{i}-{len(text)}", text)
            kept, notes = re_.apply({}, facts, folder, root)
            assert kept is not None and "summary" not in kept, text
            assert any("summary: " in n and ("needs text" in n or "list" in n) for n in notes)
    # NAR-17: a plan's page and link are recorded, so a new page is noticed.
    plan = {"text": "Testville Plan", "page": 7, "url": "https://example.org/p.pdf"}
    before = re_._shown("corner.1.plan", {"numbers": {"corner.1.plan": plan}})
    after = re_._shown("corner.1.plan", {"numbers": {"corner.1.plan": {**plan, "page": 8}}})
    assert before != after and "page 7" in str(before) and "example.org" in str(before)


def test_the_writer_s_passages_stay_off_the_page_by_default(
    tmp_path: Path, monkeypatch: Any
) -> None:
    facts, folder, root = setup(tmp_path, "corner.1: '{corner.1} had {corner.1.bike_crashes}.'\n")

    def drafted(*_: Any) -> dict[str, Any]:
        return {"summary": [{"text": "The writer's summary.", "facts": []}]}

    monkeypatch.setattr(re_.nv, "load", drafted)
    kept = re_.load(facts, folder, root)
    assert kept is not None and "summary" not in kept and "corner.1" in kept["corners"]
    assert "summary" in (re_.load(facts, folder, root, writer=True) or {})
