"""The written passages' check, plan references and fallback (made-up facts, no API)."""

from __future__ import annotations

import copy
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


def claim(fact: str, value: float, words: str, place: str = "", time: str = "") -> dict:
    """A structured claim: the number ``value`` of ``fact``, given by ``words``."""
    return {"fact": fact, "value": value, "words": words, "place": place, "time": time}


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
                "facts": ["corner.2"],
                "claims": [
                    claim("corner.2.bike_crashes", 3, "Pine Avenue / Ash Lane had 3 bike crashes")
                ],
            }
        ],
        "corners": [
            {
                "id": "corner.1",
                "text": "Elm Road / Oak Street had 5 bike crashes.",
                "facts": ["corner.1"],
                "claims": [claim("corner.1.bike_crashes", 5, "5 bike crashes")],
            },
            {
                "id": "corner.2",
                "text": "Pine Avenue / Ash Lane had 4 bike crashes.",
                "facts": ["corner.2"],
                "claims": [claim("corner.2.bike_crashes", 4, "4 bike crashes")],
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
            "facts": ["corner.2"],
            "claims": [
                claim("corner.2.bike_crashes", 3, "Pine Avenue / Ash Lane had 3 bike crashes")
            ],
        }
    ],
    "corners": [
        {
            "id": "corner.1",
            "text": "Elm Road / Oak Street had 5 bike crashes.",
            "facts": ["corner.1"],
            "claims": [claim("corner.1.bike_crashes", 5, "5 bike crashes")],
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
    assert nv.check("50% were broadside.", cited, index, "patterns") == []
    # "Half" in words cannot be tied to the share it stands for (NAR-04, narrative-3).
    assert nv.check("Half were broadside, 50% of them.", cited, index, "patterns")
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


def richer() -> dict[str, Any]:
    """The made-up city with the kinds of facts the real reports carry."""
    facts = made_up()
    corner = facts["entries"][0]
    corner["shared_conflict"] = {"conflict": "car or truck left turn"}
    corner.setdefault("routes", {})["schools"] = ["Georgina P. Blach Junior High School"]
    corner["recent_redesigns"] = [
        {"changes": [{"month": "2023-08"}, {"month": "2024-08", "label": "planned for 2024"}]}
    ]
    facts["patterns"].append({"id": "pattern.2", "label": "3 to 7 pm"})
    facts["next_steps"] += [
        {
            "id": "step.pattern_review",
            "text": "Ask city staff to look at the crash pattern repeated here.",
        },
        {
            "id": "step.plan_check",
            "text": "Check the list against the city's adopted active transportation plan and"
            " capital improvement program, and ask how each corner is covered.",
        },
    ]
    facts["route_findings"] = {
        "places": [{"where": "Maple Road from Cedar Avenue to Larch Street"}],
        "barriers": [],
    }
    facts["numbers"].update(
        {
            "corner.1.severe_crashes": {"value": 0, "text": "0"},
            "corner.1.injury_crashes": {"value": 5, "text": "5"},
            "corner.1.first_year": {"value": 2015, "text": "2015"},
            "corner.1.last_year": {"value": 2026, "text": "2026"},
            "corner.1.shared_conflict_crashes": {"value": 4, "text": "4"},
            "watch.1.bike_crashes": {"value": 2, "text": "2"},
            "watch.1.trips": {"value": 1372, "text": "1,372"},
            "patterns.total_crashes": {"value": 8, "text": "8"},
            "pattern.2.crashes": {"value": 3, "text": "3"},
            "pattern.2.corners": {"value": 2, "text": "2"},
            "routes.place.1.people": {"value": 190, "text": "190"},
        }
    )
    return facts


def rich_problems(text: str, facts: list[str], field: str = "corners") -> list[str]:
    return nv.check(text, facts, nv.Index(nv.writer_input(richer(), {})), field)


@pytest.mark.parametrize(
    ("text", "facts", "field"),
    [
        (
            "Birch Way / Fir Drive had 2 bike crashes, with 1,372 potential walking and cycling"
            " trips a day (modelled, not counted); this is weak evidence on its own.",
            ["watch.1", "watch.1.bike_crashes", "watch.1.trips"],
            "watch",
        ),
        (
            "Elm Road / Oak Street had 5 bike crashes, none serious or fatal.",
            ["corner.1", "corner.1.bike_crashes", "corner.1.severe_crashes"],
            "corners",
        ),
        (
            "Elm Road / Oak Street lies on heavy children's routes to school and had 5 bike crashes.",
            ["corner.1", "corner.1.bike_crashes"],
            "summary",
        ),
        (
            "3 crashes happened from 3 to 7 pm, at 2 corners.",
            ["pattern.2.crashes", "pattern.2.corners"],
            "patterns",
        ),
        (
            "Of the 8 bike crashes at the listed corners, 3 involved a child cyclist.",
            ["patterns.total_crashes", "pattern.1.crashes"],
            "patterns",
        ),
        (
            "Elm Road / Oak Street had 5 bike crashes; Elm Road was redesigned in August 2023,"
            " with a second redesign planned for August 2024.",
            ["corner.1", "corner.1.bike_crashes"],
            "corners",
        ),
        (
            "Check this list against the city's adopted active transportation plan and capital"
            " improvement program, and ask how each corner is covered.",
            ["step.plan_check"],
            "next_steps",
        ),
        (
            "For Elm Road / Oak Street, ask city staff to look at the crash pattern repeated there,"
            " where 4 bike crashes involved a car or truck left turn.",
            ["step.pattern_review", "corner.1", "corner.1.shared_conflict_crashes"],
            "next_steps",
        ),
        (
            "Elm Road / Oak Street, on routes to Georgina P. Blach Junior High School, had 5 bike crashes.",
            ["corner.1", "corner.1.bike_crashes"],
            "corners",
        ),
        (
            "Elm Road / Oak Street had 5 bike crashes from 2015 to 2026, all 5 injury crashes.",
            [
                "corner.1",
                "corner.1.bike_crashes",
                "corner.1.first_year",
                "corner.1.last_year",
                "corner.1.injury_crashes",
            ],
            "corners",
        ),
        (
            "In the schools route study, the first priority street for cycling is Maple Road from"
            " Cedar Avenue to Larch Street, with 190 potential trips.",
            ["routes.place.1.people"],
            "routes",
        ),
    ],
)
def test_sentences_the_real_reports_wrote_correctly_pass(
    text: str, facts: list[str], field: str
) -> None:
    # Made-up versions of correct sentences the first live runs refused.
    assert rich_problems(text, facts, field) == []


@pytest.mark.parametrize(
    ("text", "facts", "why"),
    [
        (  # NAR-03: the total given as the serious or fatal count
            "At Elm Road / Oak Street 0 crashes were serious and the serious or fatal crash count was 5.",
            ["corner.1", "corner.1.bike_crashes", "corner.1.severe_crashes"],
            "severe_crashes",
        ),
        (
            "Elm Road / Oak Street had 0 fatal crashes.",
            ["corner.1", "corner.1.severe_crashes"],
            "fatal_crashes",
        ),
        ("One of the cyclists was injured at Elm Road / Oak Street.", ["corner.1"], "in words"),
        ("Maple Road and Elm Road / Oak Street had crashes.", ["corner.1"], "Maple Road"),
        ("The redesign made Elm Road / Oak Street less hazardous.", ["corner.1"], "did"),
    ],
)
def test_round_3_findings_are_refused(text: str, facts: list[str], why: str) -> None:
    assert any(why in p for p in rich_problems(text, facts)), rich_problems(text, facts)


@pytest.mark.parametrize(
    ("text", "facts", "field", "why"),
    [
        (  # NAR-03: a count bound by the words before it, far from the number
            "The number of recorded crashes that caused a serious injury at Elm Road / Oak Street"
            " was 5, alongside 0 serious or fatal crashes.",
            [
                "corner.1",
                "corner.1.bike_crashes",
                "corner.1.injury_crashes",
                "corner.1.severe_crashes",
            ],
            "corners",
            "severe_crashes",
        ),
        (  # NAR-03: a time of day the cited pattern does not give
            "3 crashes happened from 11 pm to 12 am, at 2 corners.",
            ["pattern.2.crashes", "pattern.2.corners"],
            "patterns",
            "time",
        ),
        ("Only one was injured at Elm Road / Oak Street.", ["corner.1"], "corners", "in words"),
        (  # NAR-07: a claim of plan coverage dressed as the plan-check step
            "The city's adopted active transportation plan covered Elm Road / Oak Street.",
            ["step.plan_check", "corner.1"],
            "next_steps",
            "beside a plan",
        ),
        (
            "The redesign was a success at Elm Road / Oak Street.",
            ["corner.1"],
            "corners",
            "did",
        ),
    ],
)
def test_narrative_2_round_1_findings_are_refused(
    text: str, facts: list[str], field: str, why: str
) -> None:
    found = rich_problems(text, facts, field)
    assert any(why in p for p in found), found


def test_a_route_street_is_its_own_places() -> None:
    # NAR-05: Alder Street cannot take Maple Road's count.
    facts = richer()
    facts["route_findings"]["places"].append({"where": "Alder Street"})
    facts["numbers"]["routes.place.2.people"] = {"value": 75, "text": "75"}
    index = nv.Index(nv.writer_input(facts, {}))
    found = nv.check(
        "Alder Street has 190 potential trips.", ["routes.place.1.people"], index, "routes"
    )
    assert any("Alder Street" in p for p in found), found
    assert (
        nv.check("Alder Street has 75 potential trips.", ["routes.place.2.people"], index, "routes")
        == []
    )


def test_a_longer_street_name_in_lower_case_is_not_the_corner() -> None:
    # NAR-06: "ash lane extension" is another place's street, whatever its case.
    facts = made_up()
    other = copy.deepcopy(facts["watch"][0])
    other["id"] = "watch.9"
    other["name"] = "Ash Lane Extension / Birch Way"
    other["corners"] = [
        {**c, "name": other["name"], "roads": ["Ash Lane Extension", "Birch Way"]}
        for c in other.get("corners", [])
    ]
    facts["watch"].append(other)
    index = nv.Index(nv.writer_input(facts, {}))
    found = nv.check(
        "pine avenue / ash lane extension had 3 bike crashes.",
        ["corner.2", "corner.2.bike_crashes"],
        index,
        "corners",
    )
    assert any("does not name" in p for p in found), found


def test_a_written_corner_line_keeps_the_typical_count_and_the_conflict() -> None:
    # NAR-09: only figures the written sentence gives are left out below it.
    facts = city_report.Facts(
        {
            "years": "2015–2026",
            "numbers": {
                "c.bike": {"value": 5, "text": "5"},
                "c.injury": {"value": 5, "text": "5"},
                "c.severe": {"value": 0, "text": "0"},
                "c.child": {"value": 0, "text": "0"},
                "c.typical": {"value": 0.48, "text": "about 0.5"},
                "c.conflict": {"value": 4, "text": "4"},
            },
        }
    )
    entry = {
        "kind": "corner",
        "figures": {
            "bike_crashes": "c.bike",
            "injury_crashes": "c.injury",
            "severe_crashes": "c.severe",
            "child_crashes": "c.child",
            "typical_crashes": "c.typical",
        },
        "shared_conflict": {"conflict": "car or truck left turn", "crashes": "c.conflict"},
    }
    page = city_report._figures(facts, entry, "Elm Road / Oak Street had 5 bike crashes.")
    assert "about 0.5" in page and "4 of the bike crashes involved a car or truck left turn" in page
    full = (
        "Elm Road / Oak Street had 5 bike crashes, where about 0.5 would be typical;"
        " 4 involved a car or truck left turn."
    )
    assert "<p>" not in city_report._figures(facts, entry, full)
    # NAR-09, round 2: an injury count of 3 is not a typical count of about 3.
    facts.numbers["c.typical"]["text"] = "about 3"  # type: ignore[index]
    facts.numbers["c.injury"]["text"] = "3"  # type: ignore[index]
    page = city_report._figures(
        facts, entry, "Elm Road / Oak Street had 5 bike crashes, with 3 injury crashes."
    )
    assert "typically see about 3" in page


@pytest.mark.parametrize(
    ("text", "facts", "field", "why"),
    [
        (  # NAR-03: the cited interval, meridiem and all
            "3 crashes happened from 3 to 7 am, at 2 corners.",
            ["pattern.2.crashes", "pattern.2.corners"],
            "patterns",
            "time",
        ),
        (
            "3 crashes happened from 2 to 7 pm, at 2 corners.",
            ["pattern.2.crashes", "pattern.2.corners"],
            "patterns",
            "time",
        ),
        ("One of those was injured at Elm Road / Oak Street.", ["corner.1"], "corners", "in words"),
        (
            "The redesign fixed the safety problem at Elm Road / Oak Street.",
            ["corner.1"],
            "corners",
            "did",
        ),
    ],
)
def test_narrative_2_round_2_findings_are_refused(
    text: str, facts: list[str], field: str, why: str
) -> None:
    found = rich_problems(text, facts, field)
    assert any(why in p for p in found), found


def test_route_counts_cannot_be_swapped() -> None:
    # NAR-05, round 2: each count belongs to the street named just before it.
    facts = richer()
    facts["route_findings"]["places"].append({"where": "Alder Street"})
    facts["numbers"]["routes.place.2.people"] = {"value": 75, "text": "75"}
    index = nv.Index(nv.writer_input(facts, {}))
    both = ["routes.place.1.people", "routes.place.2.people"]
    swapped = nv.check(
        "Alder Street has 190 potential trips and Maple Road has 75.", both, index, "routes"
    )
    assert any("route count" in p for p in swapped), swapped
    assert (
        nv.check(
            "Maple Road has 190 potential trips and Alder Street has 75.", both, index, "routes"
        )
        == []
    )


def test_a_street_inside_a_longer_street_name_is_not_the_corner() -> None:
    # NAR-06, round 2: "Ash Lane" inside "North Ash Lane".
    facts = made_up()
    other = copy.deepcopy(facts["watch"][0])
    other["id"] = "watch.9"
    other["name"] = "North Ash Lane / Birch Way"
    other["corners"] = [
        {**c, "name": other["name"], "roads": ["North Ash Lane", "Birch Way"]}
        for c in other.get("corners", [])
    ]
    facts["watch"].append(other)
    index = nv.Index(nv.writer_input(facts, {}))
    found = nv.check(
        "Pine Avenue at North Ash Lane had 3 bike crashes.",
        ["corner.2", "corner.2.bike_crashes"],
        index,
        "corners",
    )
    assert any("does not name" in p for p in found), found


def test_a_plan_check_step_may_ask_but_a_plan_must_be_the_one_referenced() -> None:
    # NAR-07, round 2.
    assert (
        rich_problems(
            "Check the city's adopted active transportation plan and ask how"
            " Elm Road / Oak Street is covered.",
            ["step.plan_check", "corner.1"],
            "next_steps",
        )
        == []
    )
    plans = {"corner.1": {"name": "Testville Active Transportation Plan", "page": 7}}
    index = nv.Index(nv.writer_input(made_up(), plans))
    found = nv.check(
        "Elm Road / Oak Street is in the Testville Housing Plan.",
        ["corner.1", "corner.1.plan"],
        index,
        "summary",
    )
    assert any("not the referenced plan" in p for p in found), found
    assert (
        nv.check(
            "Elm Road / Oak Street is in the Testville Active Transportation Plan.",
            ["corner.1", "corner.1.plan"],
            index,
            "summary",
        )
        == []
    )


@pytest.mark.parametrize(
    ("text", "facts", "field", "why"),
    [
        (  # NAR-03: an endpoint is not the cited interval
            "3 crashes happened at 7 pm, at 2 corners.",
            ["pattern.2.crashes", "pattern.2.corners"],
            "patterns",
            "time",
        ),
        (
            "One-half of the crashes at Elm Road / Oak Street involved a child cyclist.",
            ["corner.1"],
            "corners",
            "in words",
        ),
        (  # NAR-07: the asking clause does not excuse a claim beside it
            "The city's adopted active transportation plan covered Elm Road / Oak Street,"
            " and ask how each corner is covered.",
            ["step.plan_check", "corner.1"],
            "next_steps",
            "beside a plan",
        ),
        (  # NAR-08: any verb acting on crashes or safety
            "The redesign stopped crashes at Elm Road / Oak Street.",
            ["corner.1"],
            "corners",
            "did",
        ),
        (
            "The redesign curbed bike crashes at Elm Road / Oak Street.",
            ["corner.1"],
            "corners",
            "do not give: curbed",
        ),
    ],
)
def test_narrative_2_round_3_findings_are_refused(
    text: str, facts: list[str], field: str, why: str
) -> None:
    found = rich_problems(text, facts, field)
    assert any(why in p for p in found), found


def test_route_counts_are_bound_clause_by_clause() -> None:
    # NAR-05, round 3: a count and its street in the same clause, in either order.
    facts = richer()
    facts["route_findings"]["places"].append({"where": "Alder Street"})
    facts["numbers"]["routes.place.2.people"] = {"value": 75, "text": "75"}
    index = nv.Index(nv.writer_input(facts, {}))
    both = ["routes.place.1.people", "routes.place.2.people"]
    swapped = nv.check(
        "An estimated 190 potential trips use Alder Street, and 75 use Maple Road.",
        both,
        index,
        "routes",
    )
    assert any("route count" in p for p in swapped), swapped
    assert (
        nv.check(
            "An estimated 190 potential trips use Maple Road, and 75 use Alder Street.",
            both,
            index,
            "routes",
        )
        == []
    )
    # Two places that really share a count.
    facts["numbers"]["routes.place.2.people"] = {"value": 190, "text": "190"}
    index = nv.Index(nv.writer_input(facts, {}))
    assert (
        nv.check(
            "Maple Road has 190 potential trips and Alder Street has 190.", both, index, "routes"
        )
        == []
    )


def test_a_plan_reference_missing_from_the_facts_is_refused_not_a_crash() -> None:
    # NAR-10: a stored draft citing an unknown plan reference.
    found = rich_problems(
        "Elm Road / Oak Street is in the Testville Plan.", ["corner.1", "corner.1.plan"], "summary"
    )
    assert any("unknown fact corner.1.plan" in p for p in found), found


def test_the_report_keeps_the_typical_count_unless_given_as_such() -> None:
    # NAR-09, round 3: "expected" in the clause, but 3 counts injuries.
    facts = city_report.Facts(
        {
            "years": "2015–2026",
            "numbers": {
                "c.bike": {"value": 5, "text": "5"},
                "c.injury": {"value": 3, "text": "3"},
                "c.severe": {"value": 0, "text": "0"},
                "c.child": {"value": 0, "text": "0"},
                "c.typical": {"value": 3.0, "text": "about 3"},
            },
        }
    )
    entry = {
        "kind": "corner",
        "figures": {
            "bike_crashes": "c.bike",
            "injury_crashes": "c.injury",
            "severe_crashes": "c.severe",
            "child_crashes": "c.child",
            "typical_crashes": "c.typical",
        },
    }
    written = (
        "Elm Road / Oak Street had 5 bike crashes, of which 3 were injury crashes at a corner"
        " expected to see fewer."
    )
    assert "typically see about 3" in city_report._figures(facts, entry, written)
    # NAR-09, narrative-3: a difference of 3 is not the typical count of about 3.
    facts.numbers["c.bike"]["value"] = 6  # type: ignore[index]
    facts.numbers["c.bike"]["text"] = "6"  # type: ignore[index]
    difference = "Elm Road / Oak Street had 3 more crashes than expected."
    assert "typically see about 3" in city_report._figures(facts, entry, difference)
    later = "Elm Road / Oak Street was expected to have 3 fewer bike crashes than were recorded."
    assert "typically see about 3" in city_report._figures(facts, entry, later)
    # NAR-09, round 3: the baseline named in a comparison is given.
    named = "At Elm Road / Oak Street the 6 recorded crashes were more than the expected 3."
    assert "<p>" not in city_report._figures(facts, entry, named)
    named = (
        "At Elm Road / Oak Street the 6 recorded crashes were more than the 3 bike crashes"
        " that would be typical."
    )
    assert "<p>" not in city_report._figures(facts, entry, named)
    # NAR-09, narrative-4 round 2: an injury count beside "typical", and "3.0" for "about 3".
    injuries = "Elm Road / Oak Street had 3 injury crashes at this typical corner."
    assert "typically see about 3" in city_report._figures(facts, entry, injuries)
    decimal = "Elm Road / Oak Street had 6 bike crashes, where about 3.0 would be typical."
    assert "<p>" not in city_report._figures(facts, entry, decimal)
    group = (
        "Elm Road / Oak Street had 6 bike crashes, where the typical total for a similar"
        " corner was 3."
    )
    assert "<p>" not in city_report._figures(facts, entry, group)
    given = "Elm Road / Oak Street had 5 bike crashes, where about 3 would be typical."
    assert "<p>" not in city_report._figures(facts, entry, given)


def narrative_3_facts() -> dict[str, Any]:
    """The richer city with a second time pattern and a second route place."""
    facts = richer()
    facts["patterns"].append({"id": "pattern.3", "label": "9 am to 12 pm"})
    facts["numbers"]["pattern.3.crashes"] = {"value": 5, "text": "5"}
    facts["route_findings"]["places"].append({"where": "Alder Street"})
    facts["numbers"]["routes.place.2.people"] = {"value": 75, "text": "75"}
    return facts


@pytest.mark.parametrize(
    ("text", "facts", "field", "why"),
    [
        (  # NAR-03: each count with its own time
            "3 crashes happened from 9 am to 12 pm, and 5 from 3 to 7 pm.",
            ["pattern.2.crashes", "pattern.3.crashes"],
            "patterns",
            "not a cited count at",
        ),
        (  # NAR-05: the nearest count, within one clause
            "Alder Street has 190 potential trips versus 75 on Maple Road.",
            ["routes.place.1.people", "routes.place.2.people"],
            "routes",
            "route count",
        ),
        (  # NAR-05: a trailing street with no number of its own
            "An estimated 190 potential trips use this route, which runs along Alder Street.",
            ["routes.place.1.people"],
            "routes",
            "route count",
        ),
        (  # NAR-07: only the asking clause itself is let off
            "Ask how each corner is covered and check the city's adopted active transportation"
            " plan that covered Elm Road / Oak Street.",
            ["step.plan_check", "corner.1"],
            "next_steps",
            "beside a plan",
        ),
        (  # NAR-08: no words for an effect, whatever the verb
            "The redesign brought crashes to an end at Elm Road / Oak Street.",
            ["corner.1"],
            "corners",
            "do not give",
        ),
    ],
)
def test_narrative_3_round_1_findings_are_refused(
    text: str, facts: list[str], field: str, why: str
) -> None:
    found = nv.check(text, facts, nv.Index(nv.writer_input(narrative_3_facts(), {})), field)
    assert any(why in p for p in found), found


@pytest.mark.parametrize(
    ("text", "facts", "field"),
    [
        (
            "3 crashes happened from 3 pm to 7 pm, at 2 corners.",
            ["pattern.2.crashes", "pattern.2.corners"],
            "patterns",
        ),
        (
            "Elm Road / Oak Street had 5 documented bike crashes.",
            ["corner.1", "corner.1.bike_crashes"],
            "corners",
        ),
        (
            "5 crashes happened from 9 am to 12 pm, and 3 from 3 to 7 pm.",
            ["pattern.2.crashes", "pattern.3.crashes"],
            "patterns",
        ),
    ],
)
def test_narrative_3_round_1_correct_sentences_pass(
    text: str, facts: list[str], field: str
) -> None:
    assert nv.check(text, facts, nv.Index(nv.writer_input(narrative_3_facts(), {})), field) == []


@pytest.mark.parametrize(
    ("text", "facts", "field", "why"),
    [
        (  # NAR-03: the time's corner count is not its crash count
            "2 crashes happened from 3 to 7 pm.",
            ["pattern.2.crashes", "pattern.2.corners"],
            "patterns",
            "not a cited count at",
        ),
        (  # NAR-08: no words for an effect
            "The redesign was the end of bike crashes at Elm Road / Oak Street.",
            ["corner.1"],
            "corners",
            "do not give",
        ),
    ],
)
def test_narrative_3_round_2_findings_are_refused(
    text: str, facts: list[str], field: str, why: str
) -> None:
    found = nv.check(text, facts, nv.Index(nv.writer_input(narrative_3_facts(), {})), field)
    assert any(why in p for p in found), found


@pytest.mark.parametrize(
    ("text", "facts", "field"),
    [
        (
            "Maple Road has 190 potential trips and Alder Street has an estimated 75 potential"
            " trips.",
            ["routes.place.1.people", "routes.place.2.people"],
            "routes",
        ),
        (
            "Check if the city's adopted active transportation plan covered Elm Road / Oak Street.",
            ["step.plan_check", "corner.1"],
            "next_steps",
        ),
        (
            "Police reported 5 bike crashes at Elm Road / Oak Street.",
            ["corner.1", "corner.1.bike_crashes"],
            "corners",
        ),
        (
            "3 of the 8 crashes happened from 3 to 7 pm, at 2 corners.",
            ["pattern.2.crashes", "pattern.2.corners", "patterns.total_crashes"],
            "patterns",
        ),
    ],
)
def test_narrative_3_round_2_correct_sentences_pass(
    text: str, facts: list[str], field: str
) -> None:
    assert nv.check(text, facts, nv.Index(nv.writer_input(narrative_3_facts(), {})), field) == []


def test_a_plan_named_in_lower_case_must_be_the_referenced_one() -> None:
    # NAR-07, narrative-3 round 2.
    plans = {"corner.1": {"name": "Testville Complete Streets Master Plan", "page": 7}}
    index = nv.Index(nv.writer_input(made_up(), plans))
    cited = ["corner.1", "corner.1.plan"]
    wrong = nv.check(
        "Elm Road / Oak Street is in the active transportation plan.", cited, index, "summary"
    )
    assert any("not the referenced plan" in p for p in wrong), wrong
    right = "Elm Road / Oak Street is in the city's complete streets master plan."
    assert nv.check(right, cited, index, "summary") == []


def test_narrative_3_round_3_findings() -> None:
    facts = narrative_3_facts()
    index = nv.Index(nv.writer_input(facts, {}))
    # NAR-03: each number with its own measure.
    found = nv.check(
        "2 bike crashes happened at 2 corners from 3 to 7 pm.",
        ["pattern.2.crashes", "pattern.2.corners"],
        index,
        "patterns",
    )
    assert any("not a cited count at" in p for p in found), found
    # NAR-07: "it covered" is a claim of coverage; a negation is never a fact.
    found = nv.check(
        "Check if the city's adopted active transportation plan covered each corner and it"
        " covered Elm Road / Oak Street.",
        ["step.plan_check", "corner.1"],
        index,
        "next_steps",
    )
    assert any("beside a plan" in p for p in found), found
    plans = {"corner.1": {"name": "Testville Complete Streets Master Plan", "page": 7}}
    planned = nv.Index(nv.writer_input(made_up(), plans))
    found = nv.check(
        "Elm Road / Oak Street is not in the city's complete streets master plan.",
        ["corner.1", "corner.1.plan"],
        planned,
        "summary",
    )
    assert any("not in a plan" in p for p in found), found
    # NAR-08: a conflict's word only as its whole phrase.
    rear = richer()
    rear["entries"][0]["shared_conflict"] = {"conflict": "car or truck rear end"}
    found = nv.check(
        "The redesign was the end of bike crashes at Elm Road / Oak Street.",
        ["corner.1"],
        nv.Index(nv.writer_input(rear, {})),
        "corners",
    )
    assert any("do not give: end" in p for p in found), found
    # NAR-05: a crossing named "X and Y" stays whole.
    crossing = narrative_3_facts()
    crossing["route_findings"]["places"][0] = {
        "where": "the crossing at Maple Road and Cedar Avenue"
    }
    assert (
        nv.check(
            "190 potential trips use the crossing at Maple Road and Cedar Avenue, with 75 on"
            " Alder Street.",
            ["routes.place.1.people", "routes.place.2.people"],
            nv.Index(nv.writer_input(crossing, {})),
            "routes",
        )
        == []
    )


def test_narrative_4_round_1_findings() -> None:
    index = nv.Index(nv.writer_input(narrative_3_facts(), {}))
    timed = ["pattern.2.crashes", "pattern.2.corners", "patterns.total_crashes"]
    for text in (
        "2 of the 8 crashes happened from 3 to 7 pm.",  # NAR-03: the share's part
        "3 of the 2 crashes happened from 3 to 7 pm.",  # NAR-03: the share's whole
    ):
        assert any("not a cited count at" in p for p in nv.check(text, timed, index, "patterns"))
    found = nv.check(  # NAR-08: "changed" is not a word the facts give
        "The redesign changed the crash pattern at Elm Road / Oak Street.",
        ["corner.1"],
        index,
        "corners",
    )
    assert any("do not give: changed" in p for p in found), found
    # NAR-05: a crossing's second street may start with a digit or an accent.
    for second in ("7th Avenue", "Élan Avenue"):
        facts = narrative_3_facts()
        facts["route_findings"]["places"][0] = {"where": f"the crossing at Maple Road and {second}"}
        text = f"190 potential trips use the crossing at Maple Road and {second}, with 75 on Alder Street."
        cited = ["routes.place.1.people", "routes.place.2.people"]
        assert nv.check(text, cited, nv.Index(nv.writer_input(facts, {})), "routes") == []
    # NAR-07: "no" about crashes is not a negated plan reference.
    plans = {"corner.1": {"name": "Testville Complete Streets Master Plan", "page": 7}}
    facts = richer()
    planned = nv.Index(nv.writer_input(facts, plans))
    text = (
        "Elm Road / Oak Street is in the city's complete streets master plan, with no serious"
        " or fatal crashes."
    )
    assert (
        nv.check(text, ["corner.1", "corner.1.plan", "corner.1.severe_crashes"], planned, "summary")
        == []
    )


def test_narrative_4_round_2_findings() -> None:
    index = nv.Index(nv.writer_input(narrative_3_facts(), {}))
    timed = ["pattern.2.crashes", "pattern.2.corners", "patterns.total_crashes"]
    found = nv.check(  # NAR-03: only the denominator is exempt, not another 8
        "3 of the 8 crashes happened at 8 corners from 3 to 7 pm.", timed, index, "patterns"
    )
    assert any("not a cited count at" in p for p in found), found
    found = nv.check(  # NAR-08: a comparison without its counts
        "After the redesign, Elm Road / Oak Street had fewer bike crashes.",
        ["corner.1"],
        index,
        "corners",
    )
    assert any("comparison without" in p for p in found), found
    plans = {"corner.1": {"name": "Testville Complete Streets Master Plan", "page": 7}}
    planned = nv.Index(nv.writer_input(richer(), plans))
    text = (  # NAR-07: "no" in the crash clause after "and"
        "Elm Road / Oak Street is in the city's complete streets master plan and had no"
        " serious or fatal crashes."
    )
    cited = ["corner.1", "corner.1.plan", "corner.1.severe_crashes"]
    assert nv.check(text, cited, planned, "summary") == []


def test_narrative_5_round_2_findings() -> None:
    index = nv.Index(nv.writer_input(narrative_3_facts(), {}))
    subset = "8 bike crashes were recorded, including 3 from 3 to 7 pm."  # NAR-03
    cited = ["patterns.total_crashes", "pattern.2.crashes"]
    assert nv.check(subset, cited, index, "patterns") == []
    swapped = "3 crashes were recorded from 9 am to 12 pm while 5 were recorded from 3 to 7 pm."
    cited = ["pattern.2.crashes", "pattern.3.crashes"]
    assert any("not a cited count" in p for p in nv.check(swapped, cited, index, "patterns"))
    # NAR-07: a "'s" in the name itself stays.
    facts = json.loads(json.dumps(richer()).replace("Elm Road", "King's Road"))
    kings = nv.Index(nv.writer_input(facts, {}))
    text = "King's Road / Oak Street had 5 bike crashes."
    assert nv.check(text, ["corner.1", "corner.1.bike_crashes"], kings, "corners") == []
    rich = nv.Index(nv.writer_input(richer(), {}))  # NAR-08
    cited = ["corner.1", "corner.1.bike_crashes"]
    unsupported = "a comparison its numbers do not support"
    gap = "Elm Road / Oak Street had 5 bike crashes, 1 more than the expected 4."
    assert unsupported not in nv.check(gap, cited, rich, "corners")
    gap = "Elm Road / Oak Street had 5 bike crashes, 3 more than the expected 4."
    assert unsupported in nv.check(gap, cited, rich, "corners")
    bound = "Elm Road / Oak Street had fewer than 3 bike crashes."
    assert unsupported in nv.check(bound, cited, rich, "corners")
    assert city_report._typical_given(  # NAR-09
        "Elm Road / Oak Street had 6 bike crashes, where the typical total was under 0.10.",
        "under 0.1",
        0.04,
    )
    assert not city_report._typical_given(  # NAR-09, open gap
        "Elm Road / Oak Street had 6 bike crashes and 3 expected walking trips a day.",
        "about 3.0",
        3.0,
    )


def test_narrative_5_round_1_findings() -> None:
    index = nv.Index(nv.writer_input(narrative_3_facts(), {}))
    timed = ["pattern.2.crashes", "pattern.2.corners"]
    found = nv.check("From 3 to 7 pm, there were 2 recorded crashes.", timed, index, "patterns")
    assert any("not a cited count at" in p for p in found), found  # NAR-03
    plans = {"corner.1": {"name": "Testville Complete Streets Master Plan", "page": 7}}
    planned = nv.Index(nv.writer_input(richer(), plans))
    text = "Elm Road / Oak Street is in Testville's Complete Streets Master Plan."
    assert nv.check(text, ["corner.1", "corner.1.plan"], planned, "summary") == []  # NAR-07
    rich = nv.Index(nv.writer_input(richer(), {}))
    cited = ["corner.1", "corner.1.bike_crashes", "corner.1.typical_crashes"]
    wrong = "Elm Road / Oak Street had 6 bike crashes, fewer than the expected 3."
    assert "a comparison its numbers do not support" in nv.check(wrong, cited, rich, "corners")
    right = "Elm Road / Oak Street had 6 bike crashes, more than the expected 3."
    assert "a comparison its numbers do not support" not in nv.check(right, cited, rich, "corners")


def test_the_typical_count_is_given_by_its_display_text_or_stored_value() -> None:
    assert city_report._typical_given(
        "Elm Road / Oak Street had 6 bike crashes, where the typical total was under 0.1.",
        "under 0.1",
        0.04,
    )
    assert city_report._typical_given(
        "Elm Road / Oak Street had 6 bike crashes, where the typical total was 3.04.",
        "about 3.0",
        3.04,
    )
    assert not city_report._typical_given(
        "Elm Road / Oak Street had 6 bike crashes, 3 more than typical.", "about 3.0", 3.04
    )


def test_narrative_4_round_3_findings() -> None:
    index = nv.Index(nv.writer_input(narrative_3_facts(), {}))
    timed = ["pattern.2.crashes", "pattern.2.corners"]
    found = nv.check("2 recorded bike crashes happened from 3 to 7 pm.", timed, index, "patterns")
    assert any("not a cited count at" in p for p in found), found  # NAR-03
    found = nv.check(  # NAR-08: a difference with nothing it is compared with
        "After the redesign in 2024, Elm Road / Oak Street had 5 fewer bike crashes.",
        ["corner.1", "corner.1.bike_crashes"],
        index,
        "corners",
    )
    assert any("comparison without" in p for p in found), found
    plans = {"corner.1": {"name": "Testville Complete Streets Master Plan", "page": 7}}
    planned = nv.Index(nv.writer_input(richer(), plans))
    text = (  # NAR-07: "while" separates the crash clause
        "Elm Road / Oak Street is in the city's complete streets master plan while no serious"
        " or fatal crashes were recorded there."
    )
    cited = ["corner.1", "corner.1.plan", "corner.1.severe_crashes"]
    assert nv.check(text, cited, planned, "summary") == []


def test_a_longer_name_or_a_reversed_plan_is_refused() -> None:
    plans = {"corner.2": {"name": "Testville Plan", "page": 7}}
    index = nv.Index(nv.writer_input(made_up(), plans))
    longer = nv.check(
        "Pine Avenue / Ash Lane Extension had 3 bike crashes.",
        ["corner.2", "corner.2.bike_crashes"],
        index,
        "corners",
    )
    assert any("does not name" in p for p in longer)
    reversed_ = nv.check(
        "Elm Road / Oak Street is in the Testville Plan, unlike Pine Avenue / Ash Lane.",
        ["corner.1", "corner.2", "corner.2.plan"],
        index,
        "summary",
    )
    assert any("not in" in p for p in reversed_)


def test_a_damaged_stored_draft_is_written_again() -> None:
    assert nv._whole({"draft": None, "stop_reason": "refusal"})
    assert not nv._whole({"draft": {"summary": 3}})
    # A record holding only the hash has no answer in it: ask again (NAR-02).
    assert not nv._whole({"input_hash": "abc"})


def test_a_pattern_listing_its_corners_by_name_is_read() -> None:
    facts = made_up()
    facts["patterns"][0]["corners"] = ["Elm Road / Oak Street"]
    assert "elm road / oak street" in nv.Index(nv.writer_input(facts, {})).names(["pattern.1"])


# --- structured claims ---------------------------------------------------------------


def claim_problems(text: str, claims: list[dict], line: str = "") -> list[str]:
    index = nv.Index(nv.writer_input(narrative_3_facts(), {}))
    return nv.check_claims(text, claims, index, line)


C = claim


@pytest.mark.parametrize(
    ("text", "claims", "line"),
    [  # made-up versions of sentences the real reports wrote correctly
        (
            "Elm Road / Oak Street had 5 police-recorded bike crashes from 2015 to 2026 against"
            " about 0.5 typical for similar corners; 0 were serious or fatal and 4 involved a car"
            " or truck left turn.",
            [
                C("corner.1.bike_crashes", 5, "5 police-recorded bike crashes"),
                C("corner.1.typical_crashes", 0.5, "about 0.5 typical for similar corners"),
                C("corner.1.severe_crashes", 0, "0 were serious or fatal"),
                C("corner.1.shared_conflict_crashes", 4, "4 involved a car or truck left turn"),
            ],
            "corner.1",
        ),
        (
            "Birch Way / Fir Drive had 2 bike crashes, with 1,372 potential walking and cycling"
            " trips a day (modelled, not counted); this is weak evidence on its own.",
            [
                C("watch.1.bike_crashes", 2, "2 bike crashes"),
                C("watch.1.trips", 1372, "1,372 potential walking and cycling trips"),
            ],
            "watch.1",
        ),
        (
            "Of the 8 bike crashes at the listed corners, 3 crashes were from 3 to 7 pm, at 2 corners.",
            [
                C("patterns.total_crashes", 8, "8 bike crashes"),
                C("pattern.2.crashes", 3, "3 crashes were from 3 to 7 pm", time="3 to 7 pm"),
                C("pattern.2.corners", 2, "3 to 7 pm, at 2 corners"),
            ],
            "",
        ),
        (
            "In the schools route study, the first priority street is Maple Road from Cedar Avenue"
            " to Larch Street, with 190 potential trips on modelled routes, not counted.",
            [
                C(
                    "routes.place.1.people",
                    190,
                    "Maple Road from Cedar Avenue to Larch Street, with 190 potential trips",
                )
            ],
            "",
        ),
    ],
)
def test_claims_of_correct_sentences_hold(text: str, claims: list[dict], line: str) -> None:
    assert claim_problems(text, claims, line) == []


@pytest.mark.parametrize(
    ("text", "claims"),
    [
        # A number with no claim.
        (
            "Elm Road / Oak Street had 5 bike crashes and 2 more.",
            [C("corner.1.bike_crashes", 5, "Elm Road / Oak Street had 5 bike crashes")],
        ),
        # The claim's words are not the sentence's.
        (
            "Elm Road / Oak Street had 5 bike crashes.",
            [C("corner.1.bike_crashes", 5, "Elm Road had 5 crashes")],
        ),
        # The value is not the fact's.
        (
            "Elm Road / Oak Street had 4 bike crashes.",
            [C("corner.1.bike_crashes", 4, "Elm Road / Oak Street had 4 bike crashes")],
        ),
        # Another place's count (NAR-01, NAR-05).
        (
            "Pine Avenue / Ash Lane had 5 bike crashes.",
            [C("corner.1.bike_crashes", 5, "Pine Avenue / Ash Lane had 5 bike crashes")],
        ),
        # NAR-03, open gap: a corner count of another time across a comma.
        (
            "3 crashes were recorded from 9 am to 12 pm, at 2 corners.",
            [
                C("pattern.2.crashes", 3, "3 crashes were recorded from 9 am to 12 pm"),
                C("pattern.2.corners", 2, "at 2 corners"),
            ],
        ),
        (
            "5 crashes were recorded from 9 am to 12 pm, at 2 corners.",
            [
                C("pattern.3.crashes", 5, "5 crashes were recorded from 9 am to 12 pm"),
                C("pattern.2.corners", 2, "from 9 am to 12 pm, at 2 corners"),
            ],
        ),
        # Times swapped between two patterns.
        (
            "3 crashes were from 9 am to 12 pm while 5 were from 3 to 7 pm.",
            [
                C("pattern.2.crashes", 3, "3 crashes were from 9 am to 12 pm"),
                C("pattern.3.crashes", 5, "5 were from 3 to 7 pm"),
            ],
        ),
        # NAR-08, open gap: a difference and a city-wide whole given as a place's counts.
        (
            "Elm Road / Oak Street had 5 bike crashes, 3 fewer than the 8 before the redesign.",
            [
                C("corner.1.bike_crashes", 5, "Elm Road / Oak Street had 5 bike crashes"),
                C("pattern.2.crashes", 3, "3 fewer than the 8"),
                C("patterns.total_crashes", 8, "the 8 before the redesign"),
            ],
        ),
        # A count in the wrong measure ("2 recorded bike crashes" as corners, NAR-03).
        (
            "2 recorded bike crashes happened from 3 to 7 pm.",
            [C("pattern.2.corners", 2, "2 recorded bike crashes happened from 3 to 7 pm")],
        ),
        # NAR-09, open gap: an expected count of another measure.
        (
            "Elm Road / Oak Street had 5 bike crashes and 0.5 expected walking trips.",
            [
                C("corner.1.bike_crashes", 5, "Elm Road / Oak Street had 5 bike crashes"),
                C(
                    "corner.1.typical_crashes",
                    0.5,
                    "Elm Road / Oak Street had 5 bike crashes and 0.5 expected walking trips",
                ),
            ],
        ),
        # A route count bound to another street (NAR-04).
        (
            "Alder Street has 190 potential trips.",
            [C("routes.place.1.people", 190, "Alder Street has 190 potential trips")],
        ),
        # A city-wide figure given as a corner's.
        (
            "Elm Road / Oak Street had 8 bike crashes.",
            [C("patterns.total_crashes", 8, "Elm Road / Oak Street had 8 bike crashes")],
        ),
    ],
)
def test_claims_that_do_not_hold_are_refused(text: str, claims: list[dict]) -> None:
    assert claim_problems(text, claims)


def test_a_route_name_with_an_apostrophe_is_a_name() -> None:
    facts = narrative_3_facts()  # NAR-07, open gap
    facts["route_findings"]["places"][0]["where"] = "King's Road"
    index = nv.Index(nv.writer_input(facts, {}))
    text = "King's Road has 190 potential trips."
    claims = [C("routes.place.1.people", 190, "King's Road has 190 potential trips")]
    assert nv.check_claims(text, claims, index) == []
    assert nv.check(text, ["routes.place.1.people"], index, "routes") == []


def test_run_sends_refused_and_flagged_parts_back_and_drops_what_stays_flagged(
    tmp_path: Path, monkeypatch: Any
) -> None:
    folder = write_city(tmp_path, GOOD, digest="old")
    first = copy.deepcopy(GOOD)
    first["corners"].append(
        {
            "id": "corner.2",
            "text": "Pine Avenue / Ash Lane had 4 bike crashes.",
            "facts": ["corner.2"],
            "claims": [claim("corner.2.bike_crashes", 4, "4 bike crashes")],
        }
    )
    fixed = {
        "corners": [
            {
                "id": "corner.2",
                "text": "Pine Avenue / Ash Lane had 3 bike crashes.",
                "facts": ["corner.2"],
                "claims": [claim("corner.2.bike_crashes", 3, "3 bike crashes")],
            }
        ]
    }
    asked: list[Any] = []
    monkeypatch.setattr(
        nv, "ask", lambda given: (first, {"stop_reason": "end_turn", "cost_usd": 1})
    )

    def revise(given: Any, draft: Any, todo: Any) -> Any:
        asked.append(todo)
        return fixed, {"stop_reason": "end_turn", "cost_usd": 0.5}

    def review(given: Any, kept: Any) -> Any:  # flags the summary every time
        flag = {"field": "summary", "part": "", "guideline": "tone", "reason": "made up"}
        return ([flag] if "summary" in kept else []), {"stop_reason": "end_turn", "cost_usd": 0.25}

    monkeypatch.setattr(nv, "revise", revise)
    monkeypatch.setattr(nv, "review", review)
    held = nv.run(folder, tmp_path, force=True)
    # Round 1 sends the refused corner and the flagged summary, with their reasons.
    assert {(t["field"], t["part"]) for t in asked[0]} == {("corners", "corner.2"), ("summary", "")}
    assert any("not corner.2.bike_crashes" in r for t in asked[0] for r in t["reasons"])
    assert len(asked) == nv.MOST_REVISIONS and len(held["rounds"]) == nv.MOST_REVISIONS + 1
    assert held["kept"] == ["corners"]  # the summary stayed flagged
    assert ("summary", "") in {(x["field"], x["part"]) for x in held["left_out"]}
    assert held["cost_usd"] == 1 + 2 * 0.5 + 3 * 0.25
    kept = nv.load(made_up(), folder, tmp_path)
    assert (
        kept is not None
        and "summary" not in kept
        and set(kept["corners"]) == {"corner.1", "corner.2"}
    )


def test_a_patterns_corner_count_id_and_a_route_place_with_a_colon_are_read_right() -> None:
    facts = narrative_3_facts()
    facts["patterns"][0]["corners"] = "pattern.1.corners"  # a fact id, not a list of names
    facts["route_findings"]["places"][0]["where"] = "Maple Road: Cedar Avenue to Larch Street"
    index = nv.Index(nv.writer_input(facts, {}))
    assert all(len(n) > 1 for n in index.all_names if n)
    text = (
        "The first priority street is Maple Road from Cedar Avenue to Larch Street, with 190"
        " potential trips."
    )
    claims = [
        C(
            "routes.place.1.people",
            190,
            "Maple Road from Cedar Avenue to Larch Street, with 190 potential trips",
        )
    ]
    assert nv.check_claims(text, claims, index) == []
    text = "At the listed corners, 3 bike crashes involved a child cyclist."
    claims = [
        C("pattern.1.crashes", 3, "At the listed corners, 3 bike crashes involved a child cyclist")
    ]
    assert nv.check_claims(text, claims, index) == []


@pytest.mark.parametrize(
    ("text", "claims"),
    [
        # NAR-03: the time carries to a corner count after it.
        (
            "3 crashes were recorded from 3 to 7 pm, at 4 corners.",
            [
                C("pattern.2.crashes", 3, "3 crashes were recorded from 3 to 7 pm"),
                C("city.listed", 4, "4 corners"),
            ],
        ),
        # NAR-08: a period count and a comparison with something other than typical.
        (
            "After the redesign, Elm Road / Oak Street had 5 bike crashes.",
            [C("corner.1.bike_crashes", 5, "Elm Road / Oak Street had 5 bike crashes")],
        ),
        (
            "Elm Road / Oak Street had 5 bike crashes before the redesign.",
            [C("corner.1.bike_crashes", 5, "Elm Road / Oak Street had 5 bike crashes before")],
        ),
        (
            "Elm Road / Oak Street had 8 bike crashes, 3 more than the 5 bike crashes.",
            [
                C("patterns.total_crashes", 8, "8 bike crashes"),
                C("corner.1.extra_crashes", 3, "3 more than the 5"),
                C("corner.1.bike_crashes", 5, "5 bike crashes"),
            ],
        ),
        # NAR-09: an expected count of another measure, past an adjective.
        (
            "Elm Road / Oak Street had 5 bike crashes and 0.5 expected potential walking trips.",
            [
                C("corner.1.bike_crashes", 5, "Elm Road / Oak Street had 5 bike crashes"),
                C("corner.1.typical_crashes", 0.5, "0.5 expected potential walking trips"),
            ],
        ),
        # NAR-12: one count given for two places.
        (
            "Elm Road / Oak Street and Pine Avenue / Ash Lane each had 5 bike crashes.",
            [
                C(
                    "corner.1.bike_crashes",
                    5,
                    "Elm Road / Oak Street and Pine Avenue / Ash Lane each had 5 bike crashes",
                )
            ],
        ),
    ],
)
def test_narrative_6_round_1_claims_are_refused(text: str, claims: list[dict]) -> None:
    facts = narrative_3_facts()
    facts["numbers"]["city.listed"] = {"value": 4, "text": "4", "unit": "corners in the report"}
    facts["numbers"]["corner.1.extra_crashes"] = {"value": 3, "text": "3"}
    index = nv.Index(nv.writer_input(facts, {}))
    assert nv.check_claims(text, claims, index)


def test_a_later_claim_in_a_list_after_its_place_holds() -> None:
    text = (
        "Pine Avenue / Ash Lane had 3 bike crashes, and Elm Road / Oak Street had 5 bike crashes."
    )
    claims = [
        C("corner.2.bike_crashes", 3, "Pine Avenue / Ash Lane had 3 bike crashes"),
        C("corner.1.bike_crashes", 5, "5 bike crashes"),
    ]
    assert claim_problems(text, claims) == []


def test_the_typical_count_past_an_adjective_is_another_measure() -> None:
    assert not city_report._typical_given(  # NAR-09
        "Elm Road / Oak Street had 6 bike crashes and 3 expected potential walking trips a day.",
        "about 3.0",
        3.0,
    )
    assert city_report._typical_given(
        "Elm Road / Oak Street had 6 bike crashes against about 3.0 typical for similar corners.",
        "about 3.0",
        3.0,
    )


def test_a_flag_stands_when_a_later_review_fails(tmp_path: Path, monkeypatch: Any) -> None:
    folder = write_city(tmp_path, GOOD, digest="old")  # NAR-11
    monkeypatch.setattr(nv, "ask", lambda given: (copy.deepcopy(GOOD), {"stop_reason": "end_turn"}))
    monkeypatch.setattr(nv, "revise", lambda *a: (None, {"stop_reason": "refusal"}))
    answers = iter(
        [
            (
                [{"field": "summary", "part": "", "guideline": "tone", "reason": "x"}],
                {"stop_reason": "end_turn"},
            ),
            ([], {"stop_reason": "refusal"}),
            ([], {"stop_reason": "refusal"}),
        ]
    )
    monkeypatch.setattr(nv, "review", lambda given, kept: next(answers))
    held = nv.run(folder, tmp_path, force=True)
    assert "summary" not in held["kept"]
    kept = nv.load(made_up(), folder, tmp_path)
    assert kept is not None and "summary" not in kept


def test_a_finished_review_with_no_answer_is_no_review(monkeypatch: Any) -> None:
    monkeypatch.setattr(nv, "_call", lambda *a: (None, {"stop_reason": "end_turn"}))
    flags, record = nv.review({}, {"summary": [{"text": "x", "facts": []}]})
    assert flags == [] and record["stop_reason"] != "end_turn"


def test_an_expected_count_past_several_modifiers_is_another_measure() -> None:
    assert not city_report._typical_given(  # NAR-09
        "Elm Road / Oak Street had 6 bike crashes and 3 expected potential school walking trips.",
        "about 3.0",
        3.0,
    )
    text = (
        "Elm Road / Oak Street had 5 bike crashes and 0.5 expected potential school walking trips."
    )
    claims = [
        C("corner.1.bike_crashes", 5, "Elm Road / Oak Street had 5 bike crashes"),
        C("corner.1.typical_crashes", 0.5, "0.5 expected potential school walking trips"),
    ]
    assert claim_problems(text, claims)


def test_a_redesign_count_is_the_count_of_the_period_named() -> None:
    facts = narrative_3_facts()  # NAR-08
    head = "corner.1.redesign.9.1.period."
    facts["numbers"][head + "1.crashes"] = {"value": 5, "text": "5"}
    facts["numbers"][head + "2.crashes"] = {"value": 2, "text": "2"}
    index = nv.Index(nv.writer_input(facts, {}))
    wrong = "After the redesign, Elm Road / Oak Street had 5 bike crashes."
    claims = [C(head + "1.crashes", 5, "Elm Road / Oak Street had 5 bike crashes")]
    assert nv.check_claims(wrong, claims, index)
    right = "After the redesign, Elm Road / Oak Street had 2 bike crashes."
    claims = [C(head + "2.crashes", 2, "Elm Road / Oak Street had 2 bike crashes")]
    assert nv.check_claims(right, claims, index) == []


@pytest.mark.parametrize(
    ("text", "claims", "ok"),
    [
        (
            "3 crashes were recorded, at 4 corners, from 3 to 7 pm.",
            [
                C("pattern.2.crashes", 3, "3 crashes were recorded"),
                C("city.listed", 4, "4 corners"),
            ],
            False,
        ),
        (
            "3 crashes were recorded from 3 to 7 pm, while 8 bike crashes were recorded across all"
            " times.",
            [
                C("pattern.2.crashes", 3, "3 crashes were recorded from 3 to 7 pm"),
                C("patterns.total_crashes", 8, "8 bike crashes"),
            ],
            False,  # narrative-8: a time and all times are two sentences
        ),
        (
            "Pine Avenue / Ash Lane and Elm Road / Oak Street each had 5 bike crashes.",
            [C("corner.1.bike_crashes", 5, "5 bike crashes")],
            False,
        ),
    ],
)
def test_narrative_6_round_2_clauses(text: str, claims: list[dict], ok: bool) -> None:
    facts = narrative_3_facts()  # NAR-03, NAR-12
    facts["numbers"]["city.listed"] = {"value": 4, "text": "4", "unit": "corners in the report"}
    found = nv.check_claims(text, claims, nv.Index(nv.writer_input(facts, {})))
    assert (found == []) == ok, found


def test_a_redesign_period_is_read_by_its_bounds_with_no_after_count() -> None:
    facts = narrative_3_facts()  # NAR-08, narrative-7
    head = "corner.1.redesign.9.1.period."
    facts["entries"][0]["recent_redesigns"] = [
        {
            "changes": [{"month": "2023-08"}],
            "periods": [
                {"from": None, "before": "2023-08", "crashes": head + "1.crashes"},
                {"from": "2023-08", "before": None, "covered": "none"},
            ],
        }
    ]
    facts["numbers"][head + "1.crashes"] = {"value": 5, "text": "5"}
    index = nv.Index(nv.writer_input(facts, {}))
    claims = [C(head + "1.crashes", 5, "Elm Road / Oak Street had 5 bike crashes")]
    after = "After the redesign, Elm Road / Oak Street had 5 bike crashes."
    assert nv.check_claims(after, claims, index)
    before = "Before the redesign, Elm Road / Oak Street had 5 bike crashes."
    assert nv.check_claims(before, claims, index) == []


def test_the_study_expected_a_count_of_trips_is_not_the_typical_count() -> None:
    assert not city_report._typical_given(  # NAR-09, narrative-7
        "Elm Road / Oak Street had 6 bike crashes and the study expected 3 potential school"
        " walking trips a day.",
        "about 3.0",
        3.0,
    )
    assert city_report._typical_given(
        "Elm Road / Oak Street had 6 bike crashes; a corner like this is expected 3 bike crashes.",
        "about 3.0",
        3.0,
    )


@pytest.mark.parametrize(
    ("text", "claims", "ok"),
    [
        (
            "From 3 to 7 pm, 3 crashes were recorded, while 8 bike crashes were recorded across"
            " all times.",
            [
                C("pattern.2.crashes", 3, "3 crashes were recorded"),
                C("patterns.total_crashes", 8, "8 bike crashes"),
            ],
            False,  # narrative-8: a time and all times are two sentences
        ),
        (
            "Pine Avenue / Ash Lane and Elm Road / Oak Street together had 5 bike crashes.",
            [C("corner.1.bike_crashes", 5, "5 bike crashes")],
            False,
        ),
        (
            "Pine Avenue / Ash Lane had 3 bike crashes, and Elm Road / Oak Street had 5 bike"
            " crashes.",
            [
                C("corner.2.bike_crashes", 3, "3 bike crashes"),
                C("corner.1.bike_crashes", 5, "5 bike crashes"),
            ],
            True,
        ),
    ],
)
def test_narrative_7_round_1_clauses(text: str, claims: list[dict], ok: bool) -> None:
    facts = narrative_3_facts()  # NAR-03, NAR-12
    found = nv.check_claims(text, claims, nv.Index(nv.writer_input(facts, {})))
    assert (found == []) == ok, found


@pytest.mark.parametrize(
    ("text", "claims"),
    [
        (  # NAR-03: a time beside all times is refused, whatever the words take in
            "From 3 to 7 pm, 3 crashes were recorded, while 2 corners had crashes across all"
            " times.",
            [
                C("pattern.2.crashes", 3, "3 crashes were recorded"),
                C("pattern.2.corners", 2, "From 3 to 7 pm, 3 crashes were recorded, while 2"),
            ],
        ),
        (  # with two times, a count takes only the time in its own clause
            "3 crashes were recorded, at 2 corners, from 3 to 7 pm, and 5 crashes were from 9 am"
            " to 12 pm.",
            [
                C("pattern.2.crashes", 3, "3 crashes were recorded"),
                C("pattern.2.corners", 2, "2 corners"),
                C("pattern.3.crashes", 5, "5 crashes were from 9 am to 12 pm"),
            ],
        ),
        (  # NAR-08: a period word after the claim's words is read
            "After the redesign was planned, Elm Road / Oak Street had 5 bike crashes after the"
            " redesign.",
            [C("corner.1.redesign.9.1.period.1.crashes", 5, "5 bike crashes")],
        ),
        (  # NAR-12: a corner in the words does not narrow the subject
            "Pine Avenue / Ash Lane and Elm Road / Oak Street together had 5 bike crashes.",
            [C("corner.1.bike_crashes", 5, "Elm Road / Oak Street together had 5 bike crashes")],
        ),
    ],
)
def test_narrative_7_round_2_scope_comes_from_the_sentence(text: str, claims: list[dict]) -> None:
    facts = narrative_3_facts()
    head = "corner.1.redesign.9.1.period."
    facts["numbers"][head + "1.crashes"] = {"value": 5, "text": "5"}
    facts["numbers"][head + "2.crashes"] = {"value": 2, "text": "2"}
    facts["numbers"].setdefault("pattern.2.corners", {"value": 2, "text": "2"})
    assert nv.check_claims(text, claims, nv.Index(nv.writer_input(facts, {})))


def test_a_bracket_does_not_hide_the_measure() -> None:
    assert not city_report._typical_given(  # NAR-09, narrative-7 round 2
        "Elm Road / Oak Street had 6 bike crashes and the study expected 3 (modelled) school"
        " walking trips a day.",
        "about 3.0",
        3.0,
    )


def test_a_heavy_childrens_route_is_a_fact_the_writer_can_cite() -> None:
    facts = narrative_3_facts()
    facts["entries"][0].setdefault("routes", {})["kid_route"] = True
    given = nv.writer_input(facts, {})
    first = given["entries"][0]["id"]
    assert given["children_first"][0] == first
    key = f"{first}.heavy_school_route"
    assert given["numbers"][key]["text"] == "on a route the city marks for children"
    assert given["numbers"]["city.heavy_school_trips"]["value"] == nv.HEAVY_SCHOOL_TRIPS
    index = nv.Index(given)
    assert index.known(key) and index.known("city.heavy_school_trips")


def test_a_list_of_counts_each_with_its_own_time_holds() -> None:
    facts = narrative_3_facts()
    text = "5 crashes were from 3 to 7 pm, and 5 crashes were from 9 am to 12 pm."
    claims = [
        C("pattern.2.crashes", 5, "5 crashes were from 3 to 7 pm"),
        C("pattern.3.crashes", 5, "5 crashes were from 9 am to 12 pm"),
    ]
    facts["numbers"]["pattern.2.crashes"] = {"value": 5, "text": "5"}
    assert nv.check_claims(text, claims, nv.Index(nv.writer_input(facts, {}))) == []


@pytest.mark.parametrize(
    ("text", "claims", "ok"),
    [
        (  # NAR-03: a time phrase right before its count
            "From 3 to 7 pm, 3 crashes were recorded, and from 9 am to 12 pm, 5 crashes were"
            " recorded.",
            [
                C("pattern.2.crashes", 3, "3 crashes were recorded"),
                C("pattern.3.crashes", 5, "5 crashes were recorded"),
            ],
            True,
        ),
        (  # NAR-08: a period past a comma
            "Elm Road / Oak Street had 5 bike crashes, all after the redesign.",
            [C("corner.1.redesign.9.1.period.1.crashes", 5, "5 bike crashes")],
            False,
        ),
        (
            "Elm Road / Oak Street had 5 bike crashes before the redesign and 2 bike crashes after"
            " it.",
            [
                C("corner.1.redesign.9.1.period.1.crashes", 5, "5 bike crashes"),
                C("corner.1.redesign.9.1.period.2.crashes", 2, "2 bike crashes after"),
            ],
            True,
        ),
        (  # NAR-12: every place listed after "at"
            "5 bike crashes were recorded at Elm Road / Oak Street and Pine Avenue / Ash Lane.",
            [C("corner.1.bike_crashes", 5, "5 bike crashes")],
            False,
        ),
        (
            "Elm Road / Oak Street had 5 bike crashes, and Pine Avenue / Ash Lane had 3 bike"
            " crashes.",
            [
                C("corner.1.bike_crashes", 5, "5 bike crashes"),
                C("corner.2.bike_crashes", 3, "3 bike crashes"),
            ],
            True,
        ),
    ],
)
def test_narrative_8_round_1(text: str, claims: list[dict], ok: bool) -> None:
    facts = narrative_3_facts()
    head = "corner.1.redesign.9.1.period."
    facts["numbers"][head + "1.crashes"] = {"value": 5, "text": "5"}
    facts["numbers"][head + "2.crashes"] = {"value": 2, "text": "2"}
    facts["numbers"]["pattern.2.crashes"] = {"value": 3, "text": "3"}
    found = nv.check_claims(text, claims, nv.Index(nv.writer_input(facts, {})))
    assert (found == []) == ok, found


def test_a_text_fact_is_not_a_number_to_claim() -> None:
    facts = narrative_3_facts()  # NAR-13
    facts["entries"][0].setdefault("routes", {})["kid_route"] = False
    facts["numbers"][f"{facts['entries'][0]['id']}.school_walk_trips"] = {"value": 60, "text": "60"}
    given = nv.writer_input(facts, {})
    key = f"{given['entries'][0]['id']}.heavy_school_route"
    assert not any(ch.isdigit() for ch in given["numbers"][key]["text"])
    given["numbers"][key]["text"] = "at least 50 a day"
    found = nv.check_claims(
        "Elm Road / Oak Street had 50 bike crashes.",
        [C(key, 50, "Elm Road / Oak Street had 50 bike crashes")],
        nv.Index(given),
    )
    assert any("not a number fact" in p for p in found)


def test_a_hyphenated_modifier_does_not_hide_the_measure() -> None:
    assert not city_report._typical_given(  # NAR-09, narrative-8
        "Elm Road / Oak Street had 6 bike crashes and the study expected 3 school-day walking"
        " trips.",
        "about 3.0",
        3.0,
    )
    claims = [
        C("corner.1.bike_crashes", 5, "Elm Road / Oak Street had 5 bike crashes"),
        C("corner.1.typical_crashes", 0.5, "0.5 expected school-day walking trips"),
    ]
    text = "Elm Road / Oak Street had 5 bike crashes and 0.5 expected school-day walking trips."
    assert claim_problems(text, claims)
