"""The written passages' check, plan references and fallback (made-up facts, no API)."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest

from bike_safety_ca.actions import narrative as nv
from bike_safety_ca.site import city_report


def made_up() -> dict[str, Any]:
    """A small fact file for an invented city."""
    corner = {"name": "Elm Road / Oak Street", "roads": ["Elm Road", "Oak Street"], "lat": 1}
    return {
        "city": {"id": "testville", "name": "Testville"},
        "records_through": "November 2026",
        "years": "2015–2026",
        "entries": [
            {
                "id": "corner.1",
                "place": 1,
                "kind": "corner",
                "name": "Elm Road / Oak Street",
                "corners": [corner],
                "routes": {"kid_route": False},
            },
            {
                "id": "corner.2",
                "place": 2,
                "kind": "corner",
                "name": "Pine Avenue / Ash Lane",
                "corners": [{"name": "Pine Avenue / Ash Lane", "roads": ["Pine Avenue"]}],
                "routes": {"kid_route": False},
            },
        ],
        "watch": [{"id": "watch.1", "place": 1, "name": "Birch Way / Fir Drive"}],
        "patterns": [{"id": "pattern.1", "label": "child cyclist"}],
        "next_steps": [{"id": "step.srts_funding", "text": "Bring it to the team."}],
        "numbers": {
            "corner.1.bike_crashes": {"value": 5, "text": "5"},
            "corner.1.typical_crashes": {"value": 0.48, "text": "about 0.5"},
            "corner.2.bike_crashes": {"value": 3, "text": "3"},
            "corner.2.school_walk_trips": {"value": 40, "text": "40"},
            "corner.2.school_bike_trips": {"value": 25, "text": "25"},
            "pattern.1.crashes": {"value": 3, "text": "3"},
            "pattern.1.share": {"value": 0.6, "text": "60%"},
        },
        "credits": ["made up"],
    }


def given(plans: dict[str, Any] | None = None) -> dict[str, Any]:
    return nv.writer_input(made_up(), plans or {})


def problems(text: str, facts: list[str], field: str = "corners", **kw: Any) -> list[str]:
    return nv.check(text, facts, nv.Index(given(**kw)), field)


def test_a_sentence_backed_by_its_facts_passes() -> None:
    text = "Elm Road / Oak Street had 5 bike crashes, where about 0.5 would be typical."
    assert problems(text, ["corner.1", "corner.1.bike_crashes", "corner.1.typical_crashes"]) == []


@pytest.mark.parametrize(
    ("text", "facts", "why"),
    [
        ("Elm Road / Oak Street had 6 bike crashes.", ["corner.1.bike_crashes"], "number 6"),
        (
            "Elm Road / Oak Street had six bike crashes.",
            ["corner.1.bike_crashes"],
            "count in words",
        ),
        ("Main Street had 5 bike crashes.", ["corner.1.bike_crashes"], "street Main Street"),
        ("Pine Avenue had 3 bike crashes.", ["corner.1"], "number 3"),
        ("Elm Road is the deadliest corner.", ["corner.1"], "alarm word"),
        ("Elm Road is the most dangerous corner.", ["corner.1"], "alarm word"),
        ("Drivers were at fault at Elm Road.", ["corner.1"], "fault or blame"),
        ("Elm Road had 1 fatal or serious crash.", ["corner.1"], "serious or fatal"),
        ("Elm Road is project S41.", ["corner.1"], "internal code"),
        ("Elm Road is in the city's plan.", ["corner.1"], "without a plan reference"),
        ("Elm Road had 5 crashes. Most were in daylight.", ["corner.1.bike_crashes"], "one sen"),
        ("Elm Road had crashes.", ["corner.9"], "unknown fact corner.9"),
        ("Elm Road had crashes.", [], "cites no fact"),
        ("The redesign of Elm Road worked.", ["corner.1"], "says what a change"),
    ],
)
def test_a_sentence_breaking_a_rule_is_refused(text: str, facts: list[str], why: str) -> None:
    assert any(why in p for p in problems(text, facts)), problems(text, facts)


def test_percentages_need_at_least_5_crashes() -> None:
    text = "60% of the crashes involved a child cyclist."
    assert any("not a cited share" in p for p in problems(text, ["pattern.1", "pattern.1.share"]))


def test_next_steps_name_no_design_and_watch_lines_say_weak_evidence() -> None:
    step = "Install a protected bike lane on Elm Road."
    assert "prescribes a design" in problems(step, ["corner.1"], "next_steps")
    watch = "Birch Way / Fir Drive stood out too."
    assert any("weak evidence" in p for p in problems(watch, ["watch.1"], "watch"))
    watch = "Birch Way / Fir Drive stood out too, on weak evidence."
    assert problems(watch, ["watch.1"], "watch") == []


def test_a_plan_mention_needs_a_cited_plan_reference() -> None:
    plans = {"corner.1": {"name": "Testville Plan", "url": "https://x.test/p.pdf", "page": 12}}
    text = "Elm Road / Oak Street is in the Testville Plan."
    assert problems(text, ["corner.1", "corner.1.plan"], plans=plans) == []
    assert problems(text, ["corner.1"], plans=plans)


def test_plan_references_need_an_address_a_page_and_a_corner_in_the_plan() -> None:
    check: dict[str, Any] = {
        "corners": [
            {"entry": "corner.1", "tag": "in plan", "nearest": {"plan_id": "PP12-B"}},
            {"entry": "corner.2", "tag": "near plan", "nearest": {"plan_id": "PP12"}},
            {"entry": "corner.3", "tag": "in plan", "nearest": {"plan_id": "PP99"}},
        ]
    }
    source = {"name": "Plan", "url": "https://x.test/p.pdf", "pages": {"PP12": 113}}
    assert nv.plan_refs(check, source) == {
        "corner.1": {"name": "Plan", "url": "https://x.test/p.pdf", "page": 113}
    }
    assert nv.plan_refs(check, dict(source, url="")) == {}


def test_children_first_takes_kid_routes_and_busy_school_routes() -> None:
    assert nv.children_first(made_up()) == ["corner.2"]  # 40 + 25 school trips


def test_accept_keeps_what_passes_and_says_why_the_rest_was_left_out() -> None:
    draft = {
        "summary": [
            {
                "text": "Pine Avenue / Ash Lane had 3 bike crashes.",
                "facts": ["corner.2", "corner.2.bike_crashes"],
            }
        ],
        "corners": [
            {
                "id": "corner.1",
                "text": "Elm Road / Oak Street had 5 bike crashes.",
                "facts": ["corner.1", "corner.1.bike_crashes"],
            },
            {
                "id": "corner.2",
                "text": "Pine Avenue / Ash Lane had 4 bike crashes.",
                "facts": ["corner.2", "corner.2.bike_crashes"],
            },
        ],
        "watch": [],
        "routes": [],
        "patterns": [],
        "next_steps": [{"text": "Install signals at Elm Road.", "facts": ["corner.1"]}],
    }
    kept, left = nv.accept(draft, given())
    assert kept["summary"][0]["text"].startswith("Pine Avenue")
    assert list(kept["corners"]) == ["corner.1"]
    assert {(x["field"], x["part"]) for x in left} == {("corners", "corner.2"), ("next_steps", "")}


def test_the_summary_leads_with_the_childrens_route_corners() -> None:
    draft = {
        "summary": [
            {
                "text": "Elm Road / Oak Street had 5 bike crashes.",
                "facts": ["corner.1", "corner.1.bike_crashes"],
            }
        ],
    }
    kept, left = nv.accept(draft, given())
    assert "summary" not in kept
    assert "children" in left[0]["reasons"][-1]


def write_city(tmp_path: Path, draft: dict[str, Any], digest: str | None = None) -> Path:
    folder = tmp_path / "output" / "reports" / "testville"
    folder.mkdir(parents=True)
    facts = made_up()
    (folder / "facts.json").write_text(json.dumps(facts))
    held = {
        "input_hash": digest or nv.input_hash(nv.given_for(facts, folder, tmp_path)),
        "draft": draft,
    }
    (folder / nv.NAME).write_text(json.dumps(held))
    return folder


GOOD = {
    "summary": [
        {
            "text": "Pine Avenue / Ash Lane had 3 bike crashes.",
            "facts": ["corner.2", "corner.2.bike_crashes"],
        }
    ],
    "corners": [
        {
            "id": "corner.1",
            "text": "Elm Road / Oak Street had 5 bike crashes.",
            "facts": ["corner.1", "corner.1.bike_crashes"],
        }
    ],
}


def test_load_uses_a_narrative_only_when_written_from_the_same_facts(tmp_path: Path) -> None:
    folder = write_city(tmp_path, GOOD)
    kept = nv.load(made_up(), folder, tmp_path)
    assert kept is not None and list(kept["corners"]) == ["corner.1"]
    changed = made_up()
    changed["numbers"]["corner.1.bike_crashes"]["value"] = 6
    assert nv.load(changed, folder, tmp_path) is None
    assert nv.load(made_up(), tmp_path, tmp_path) is None  # no narrative.json there


def test_run_does_not_ask_again_when_nothing_changed(tmp_path: Path, monkeypatch: Any) -> None:
    folder = write_city(tmp_path, GOOD)

    def no_call(given: Any) -> Any:
        raise AssertionError("asked the model")

    monkeypatch.setattr(nv, "ask", no_call)
    assert nv.run(folder, tmp_path)["skipped"]


def test_run_falls_back_on_a_refusal(tmp_path: Path, monkeypatch: Any) -> None:
    folder = write_city(tmp_path, GOOD, digest="old")
    monkeypatch.setattr(nv, "ask", lambda given: (None, {"stop_reason": "refusal", "cost_usd": 0}))
    held = nv.run(folder, tmp_path)
    assert held["draft"] is None and held["kept"] == []
    assert nv.load(made_up(), folder, tmp_path) is None


def test_the_report_uses_checked_passages_and_keeps_its_own_words_elsewhere() -> None:
    told: dict[str, Any] = {
        "summary": [{"text": "A <checked> summary.", "facts": ["corner.1", "corner.1.plan"]}],
        "plans": {"corner.1.plan": {"name": "Plan", "url": "https://x.test/p.pdf", "page": 7}},
    }
    page = city_report._written(told["summary"], told["plans"])
    assert "A &lt;checked&gt; summary." in page
    assert '<a href="https://x.test/p.pdf">Plan</a>, PDF page 7' in page
    assert city_report._after_heading("", told["summary"], {}) == ""
    section = "<section><h2>Next steps</h2><ol></ol></section>"
    assert city_report._after_heading(section, [], {}) == section


@pytest.mark.parametrize(
    ("text", "facts", "why"),
    [
        ("Elm Road had 5 serious or fatal crashes.", ["corner.1.bike_crashes"], "count of severe"),
        ("Elm Road had five hundred bike crashes.", ["corner.1.bike_crashes"], "in words"),
        ("Elm Road had one serious crash.", ["corner.1"], "in words"),
        ("Maple Terrace had 5 bike crashes.", ["corner.1.bike_crashes"], "Maple Terrace"),
        ("Crashes on maple road were counted.", ["corner.1"], "maple road"),
        ("The redesign reduced crashes at Elm Road.", ["corner.1"], "says what a change"),
    ],
)
def test_round_2_cases_are_refused(text: str, facts: list[str], why: str) -> None:
    assert any(why in p for p in problems(text, facts)), problems(text, facts)


def test_ordinary_street_words_and_measured_counts_pass() -> None:
    text = "Elm Road / Oak Street is a hard street to cross, with 5 bike crashes on the road."
    assert problems(text, ["corner.1", "corner.1.bike_crashes"]) == []


def test_a_percentage_must_match_a_share_of_at_least_5_crashes() -> None:
    facts = made_up()
    facts["patterns"].append({"id": "pattern.2", "label": "broadside"})
    facts["numbers"] |= {
        "pattern.2.crashes": {"value": 9, "text": "9"},
        "pattern.2.share": {"value": 0.5, "text": "50%"},
    }
    index = nv.Index(nv.writer_input(facts, {}))
    cited = ["pattern.1.share", "pattern.2.share"]
    assert nv.check("Half were broadside, 50% of them.", cited, index, "patterns") == []
    assert nv.check("60% were broadside.", cited, index, "patterns")


def test_next_steps_cite_a_step_and_name_no_design() -> None:
    step = "Ask for a pedestrian refuge island at Elm Road."
    assert "prescribes a design" in problems(step, ["corner.1", "step.srts_funding"], "next_steps")
    step = "Bring Elm Road / Oak Street to the team."
    assert any("cites none" in p for p in problems(step, ["corner.1"], "next_steps"))
    assert problems(step, ["corner.1", "step.srts_funding"], "next_steps") == []


def test_an_unused_citation_does_not_make_the_summary_lead_with_children() -> None:
    draft = {
        "summary": [
            {
                "text": "Elm Road / Oak Street had 5 bike crashes.",
                "facts": ["corner.1", "corner.1.bike_crashes", "corner.2"],
            }
        ]
    }
    kept, left = nv.accept(draft, given())
    assert "summary" not in kept


def test_a_stale_or_other_city_plan_check_gives_no_reference() -> None:
    source = {"name": "Plan", "url": "https://x.test/p.pdf", "pages": {"PP1": 3}}
    check: dict[str, Any] = {
        "city": {"id": "testville"},
        "corners": [
            {
                "entry": "corner.1",
                "name": "Pine Avenue / Ash Lane",
                "tag": "in plan",
                "nearest": {"plan_id": "PP1"},
            }
        ],
    }
    assert nv.plan_refs(check, source, made_up()) == {}
    check["corners"][0]["name"] = "Elm Road / Oak Street"
    assert list(nv.plan_refs(check, source, made_up())) == ["corner.1"]
    check["city"] = {"id": "elsewhere"}
    assert nv.plan_refs(check, source, made_up()) == {}


def test_a_damaged_narrative_file_leaves_the_template(tmp_path: Path) -> None:
    folder = write_city(tmp_path, GOOD)
    (folder / nv.NAME).write_text('{"input_hash":')
    assert nv.load(made_up(), folder, tmp_path) is None
    (folder / nv.NAME).write_text(json.dumps({"input_hash": "x", "draft": {"summary": 3}}))
    assert nv.load(made_up(), folder, tmp_path) is None


class _Parsed:
    def __init__(self, out: Any) -> None:
        self.parsed_output = out


def test_refused_cut_off_and_off_schema_answers_give_no_draft() -> None:
    usage = {"input_tokens": 1000, "output_tokens": 100}

    def broken() -> Any:
        return nv.Draft.model_validate({"summary": 3})

    for stop in ("refusal", "max_tokens"):
        draft, record = nv.answer({"stop_reason": stop, "usage": usage}, broken)
        assert draft is None and record["stop_reason"] == stop and record["cost_usd"] == 0.006
    draft, record = nv.answer({"stop_reason": "end_turn", "usage": usage}, broken)
    assert draft is None and "not in the schema" in record["stop_reason"]
    good = nv.Draft()
    draft, _ = nv.answer({"stop_reason": "end_turn", "usage": usage}, lambda: _Parsed(good))
    assert draft == good.model_dump()


def test_the_key_is_taken_from_a_env_file_only_when_missing(
    tmp_path: Path, monkeypatch: Any
) -> None:
    env = tmp_path / ".env"
    env.write_text("OTHER=1\nexport ANTHROPIC_API_KEY='made-up'\n")
    monkeypatch.delenv(nv.KEY, raising=False)
    nv.key_from(env)
    assert nv.os.environ[nv.KEY] == "made-up"
    monkeypatch.setenv(nv.KEY, "kept")
    nv.key_from(env)
    assert nv.os.environ[nv.KEY] == "kept"


@pytest.mark.parametrize(
    ("text", "facts", "field", "why"),
    [
        (
            "The serious or fatal crash count at Elm Road / Oak Street was 5.",
            ["corner.1", "corner.1.bike_crashes"],
            "corners",
            "names severe",
        ),
        (
            "Thirteen cyclists were hurt at Elm Road / Oak Street.",
            ["corner.1"],
            "corners",
            "in words",
        ),
        ("Crashes on main street were counted.", ["corner.1"], "corners", "main street"),
        (
            "Pine Avenue at Oak Street had 5 bike crashes.",
            ["corner.1.bike_crashes", "corner.2"],
            "corners",
            "does not name",
        ),
        (
            "The change cut the crash rate at Elm Road / Oak Street.",
            ["corner.1"],
            "corners",
            "says what",
        ),
        (
            "Ask for a pedestrian overpass at Elm Road / Oak Street.",
            ["corner.1", "step.srts_funding"],
            "next_steps",
            "words not in",
        ),
    ],
)
def test_round_3_cases_are_refused(text: str, facts: list[str], field: str, why: str) -> None:
    found = problems(text, facts, field)
    assert any(why in p for p in found), found


def test_a_plan_reference_must_belong_to_the_corner_named() -> None:
    plans = {"corner.2": {"name": "Testville Plan", "url": "https://x.test/p.pdf", "page": 12}}
    text = "Elm Road / Oak Street is in the Testville Plan."
    assert any(
        "does not name" in p for p in problems(text, ["corner.1", "corner.2.plan"], plans=plans)
    )
