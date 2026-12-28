"""The plan items: extraction with a fake model client, and matching on made-up streets."""

from __future__ import annotations

import datetime as dt
import json
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pandas as pd
import pytest
import yaml

from bike_safety_ca import plan_items as PI

PAGES = [
    "Made-up Town Active Plan\nIntroduction to the plan.",
    "Table 9: Bikeway Projects\nB1 Maple Avenue Oak Street to Elm Road Class IV "
    "separated bikeway High $1.2M",
    "Table 10: Walkway Projects\nW4 Birch Lane, Oak Street to Made-up Town city limit "
    "(N of Elm Road) new sidewalk Medium",
]

GOOD = {
    "id": "B1",
    "what": "project",
    "type": "bike",
    "kind": "segment",
    "street": "Maple Avenue",
    "cross_a": "Oak Street",
    "cross_b": "Elm Road",
    "priority": "High",
    "cost": "$1.2M",
    "status": "proposed",
    "page": 2,
    "table": "Table 9: Project List",
    "quote": "B1 Maple Avenue Oak Street to Elm Road Class IV separated bikeway",
}
BAD = dict(GOOD, id="B2", quote="Maple Avenue gets a cycle track from end to end")


class FakeStream:
    def __init__(self, message: Any) -> None:
        self.message = message

    def __enter__(self) -> FakeStream:
        return self

    def __exit__(self, *exc: object) -> None:
        return None

    def get_final_message(self) -> Any:
        return self.message


class FakeClient:
    """Stands in for ``anthropic.Anthropic()``: each call returns the next answer."""

    def __init__(self, answers: list[dict], stop_reason: str = "end_turn") -> None:
        self.answers = list(answers)
        self.stop_reason = stop_reason
        self.calls: list[dict] = []
        self.beta = SimpleNamespace(messages=SimpleNamespace(stream=self.stream))

    def stream(self, **kwargs: Any) -> FakeStream:
        self.calls.append(kwargs)
        answer = self.answers.pop(0) if self.answers else {"items": []}
        return FakeStream(
            SimpleNamespace(
                content=[
                    SimpleNamespace(type="thinking", thinking="..."),
                    SimpleNamespace(type="text", text="Here:\n" + json.dumps(answer)),
                ],
                usage=SimpleNamespace(
                    input_tokens=100,
                    cache_creation_input_tokens=1000,
                    cache_read_input_tokens=0,
                    output_tokens=500,
                ),
                stop_reason=self.stop_reason,
            )
        )


@pytest.fixture
def town(tmp_path: Path) -> Path:
    (tmp_path / "data" / "plans").mkdir(parents=True)
    (tmp_path / "data" / "plans" / "made_up.pdf").write_bytes(b"%PDF-1.4 made up")
    (tmp_path / "sources.yaml").write_text(
        "- city: made-up-town\n  name: Made-up Town Active Plan\n"
        "  url: https://example.org/plan.pdf\n  pdf: data/plans/made_up.pdf\n"
    )
    return tmp_path


def _extract(town: Path, client: Any, **kw: Any) -> Path | None:
    return PI.extract(
        "made-up-town",
        root=town,
        sources=town / "sources.yaml",
        client=client,
        read_pages=lambda _: list(PAGES),
        today=dt.date(2026, 1, 2),
        say=lambda _: None,
        **kw,
    )


def test_a_quote_not_on_its_page_is_dropped(town: Path) -> None:
    out = _extract(town, FakeClient([{"items": [GOOD, BAD]}]), yes=True)
    assert out == town / "data" / "plans" / "made_up_town_plan_items.json"
    got = json.loads(out.read_text())
    assert [i["id"] for i in got["items"]] == ["B1"]
    assert [d["id"] for d in got["dropped"]] == ["B2"]
    assert "not on page 2" in got["dropped"][0]["reason"]
    assert got["pdf_sha256"] == PI.sha256(town / "data" / "plans" / "made_up.pdf")
    assert got["usage"]["output_tokens"] == 500 and got["cost_usd"] > 0
    assert got["model"] == PI.MODEL and got["extracted"] == "2026-01-02"


def test_a_quote_on_another_page_says_where() -> None:
    moved = dict(GOOD, page=3)
    kept, dropped = PI.verify([moved], PAGES)
    assert not kept and dropped[0]["reason"] == "quote not on page 3 (it is on page 2)"


def test_quotes_match_across_curly_quotes_dashes_and_broken_words() -> None:
    pages = ["Walk–bike: the “Oak Street” cross-\ning gets new\nlights soon"]
    item = dict(GOOD, page=1, id="", quote='walk-bike: the "Oak Street" crossing gets new lights')
    kept, dropped = PI.verify([item], pages)
    assert not dropped and kept[0]["id"] == "p1.1"


def test_nothing_is_sent_without_yes(town: Path) -> None:
    client = FakeClient([{"items": [GOOD]}])
    said: list[str] = []
    out = PI.extract(
        "made-up-town",
        root=town,
        sources=town / "sources.yaml",
        client=client,
        read_pages=lambda _: list(PAGES),
        say=said.append,
    )
    assert out is None and not client.calls
    assert "$" in said[0] and "--yes" in said[-1]


def test_an_unchanged_pdf_is_not_read_again_without_force(town: Path) -> None:
    _extract(town, FakeClient([{"items": [GOOD]}]), yes=True)
    again = FakeClient([{"items": [GOOD]}])
    assert _extract(town, again, yes=True) is not None
    assert not again.calls
    _extract(town, again, yes=True, force=True)
    assert again.calls


def test_a_changed_pdf_is_read_again(town: Path) -> None:
    _extract(town, FakeClient([{"items": [GOOD]}]), yes=True)
    (town / "data" / "plans" / "made_up.pdf").write_bytes(b"%PDF-1.4 revised")
    again = FakeClient([{"items": [GOOD]}])
    _extract(town, again, yes=True)
    assert again.calls


def test_an_answer_cut_off_at_max_tokens_fails(town: Path) -> None:
    with pytest.raises(RuntimeError, match="max_tokens"):
        _extract(town, FakeClient([{"items": [GOOD]}], stop_reason="max_tokens"), yes=True)
    assert not (town / "data" / "plans" / "made_up_town_plan_items.json").exists()


def test_long_plans_are_asked_about_in_page_ranges_with_the_text_cached(
    town: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    client = FakeClient([{"items": [GOOD]}, {"items": []}])
    monkeypatch.setattr(PI, "CHUNK_CHARS", 60)
    _extract(town, client, yes=True)
    assert len(client.calls) > 1
    first, second = (c["messages"][0]["content"] for c in client.calls[:2])
    assert first[0] == second[0] and first[0]["cache_control"] == {"type": "ephemeral"}
    assert first[1]["text"] != second[1]["text"]


def test_chunks_cover_every_page_once() -> None:
    pages = ["x" * 30] * 7
    ranges = PI.chunks(pages, size=100)
    assert ranges == [(1, 3), (4, 6), (7, 7)]


# --- matching ------------------------------------------------------------------------

# A made-up grid: Maple Avenue runs east-west, crossed by Oak Street, Ash Way and Elm
# Road about 400 m apart; Birch Lane runs north from Maple at Ash.
RANKING = pd.DataFrame(
    {
        "intersection": [1, 2, 3, 5],
        "street_keys": ["MAPLE; OAK", "ASH; BIRCH; MAPLE", "ELM; MAPLE", "BIRCH; PINE"],
        "latitude": [37.40, 37.40, 37.40, 37.41],
        "longitude": [-122.110, -122.105, -122.100, -122.105],
    }
)


def _facts() -> dict[str, Any]:
    def corner(i: int, name: str, lat: float, lon: float) -> dict[str, Any]:
        return {"name": name, "lat": lat, "lon": lon, "intersection": i}

    return {
        "city": {"id": "made-up-town", "name": "Made-up Town"},
        "entries": [
            {
                "id": "corner.1",
                "corners": [corner(2, "Ash Way / Maple Avenue / Birch Lane", 37.40, -122.105)],
            },
            {"id": "corner.2", "corners": [corner(5, "Birch Lane / Pine Street", 37.41, -122.105)]},
        ],
        "watch": [
            {
                "id": "watch.1",
                "name": "Maple Avenue / Oak Street",
                "lat": 37.40,
                "lon": -122.110,
                "intersection": 1,
            }
        ],
        "route_findings": {
            "places": [
                {
                    "mode": "walk",
                    "kind": "street",
                    "where": "Birch Lane: Maple Avenue to Pine Street",
                    "lat": 37.405,
                    "lon": -122.105,
                }
            ],
            "barriers": [],
        },
    }


def _sure(place: str, at: tuple[float, float], item: dict[str, Any]) -> dict[str, Any]:
    """A person's confirmation of an item at a place, as plan_confirm.yaml holds it."""
    return {"place": place, "at": list(at), "item": {k: item[k] for k in PI.ITEM_KEYS}}


def _items(*items: dict[str, Any]) -> dict[str, Any]:
    return {
        "city": "made-up-town",
        "plan": "Made-up Town Active Plan",
        "url": "https://example.org/plan.pdf",
        "items": list(items),
    }


SPOT = dict(GOOD, id="S7", kind="spot", street="Oak St", cross_a="Maple Ave", cross_b="")
SIDEWALK = dict(
    GOOD,
    id="W4",
    type="walk",
    kind="segment",
    street="Birch Lane",
    cross_a="Oak Street",
    cross_b="Made-up Town city limit (N of Elm Road)",
    page=3,
)


def test_a_spot_and_a_segment_are_placed() -> None:
    found = PI.match(_facts(), RANKING, _items(GOOD, SPOT))
    rows = {f["id"]: f for f in found["findings"]}
    assert found["placed"] == 2
    # The segment runs along Maple from Oak to Elm, through Ash.
    assert rows["corner.1"]["tag"] == "in plan"
    assert [m["id"] for m in rows["corner.1"]["items"]] == ["B1"]
    assert {m["id"] for m in rows["watch.1"]["items"]} == {"B1", "S7"}
    assert rows["corner.2"]["tag"] == "not in plan"


def test_an_unplaceable_limit_is_flagged_for_a_human_not_guessed() -> None:
    found = PI.match(_facts(), RANKING, _items(SIDEWALK))
    rows = {f["id"]: f for f in found["findings"]}
    assert found["placed"] == 0 and found["not_placed"] == 1
    route = PI.route_id(_facts()["route_findings"]["places"][0])
    for fid in ("corner.1", "corner.2", route):  # all on Birch Lane
        assert rows[fid]["tag"] == "needs a human look"
        assert rows[fid]["needs_a_human_look"][0]["id"] == "W4"
        assert "city limit" in rows[fid]["needs_a_human_look"][0]["why"]
    assert rows["watch.1"]["tag"] == "not in plan"  # not on Birch Lane


def test_a_walking_only_match_is_labelled() -> None:
    walkway = dict(SIDEWALK, cross_a="Maple Avenue", cross_b="Pine Street")
    found = PI.match(_facts(), RANKING, _items(walkway, GOOD))
    rows = {f["id"]: f for f in found["findings"]}
    assert rows["corner.2"]["walking_only"] and rows["corner.2"]["items"][0]["walking_only"]
    assert not rows["corner.1"]["walking_only"]  # the bikeway is there too
    text = PI.summary(found)
    assert "corner.2 Birch Lane / Pine Street: in plan (walking only)" in text
    assert "**walking only**" in text and "https://example.org/plan.pdf#page=3" in text


def test_match_writes_both_files_beside_the_facts(tmp_path: Path) -> None:
    (tmp_path / "facts.json").write_text(json.dumps(_facts()))
    RANKING.to_csv(tmp_path / "ranking.csv", index=False)
    (tmp_path / "items.json").write_text(json.dumps(_items(GOOD)))
    PI.main(
        [
            "match",
            str(tmp_path / "facts.json"),
            "--ranking",
            str(tmp_path / "ranking.csv"),
            "--items",
            str(tmp_path / "items.json"),
        ]
    )
    assert json.loads((tmp_path / "plan_match.json").read_text())["placed"] == 1
    assert "# Plan match: Made-up Town" in (tmp_path / "plan_match.md").read_text()


def test_an_answer_without_a_list_of_items_stops_the_run(town: Path) -> None:
    # PI-01: an error object is a failed range, never an empty one, and nothing is written.
    with pytest.raises(RuntimeError, match="no list of items"):
        _extract(town, FakeClient([{"error": "range could not be read"}]), yes=True)
    assert not (town / "data" / "plans" / "made_up_town_plan_items.json").exists()
    out = _extract(town, FakeClient([{"items": []}]), yes=True)  # an empty list is fine
    assert out is not None and json.loads(out.read_text())["items"] == []


def test_a_quote_must_start_and_end_on_whole_words() -> None:
    # PI-02: "complete street crossing at oak" is not in "Incomplete Street crossing at Oakville".
    pages = ["Incomplete Street crossing at Oakville is planned"]
    inside = dict(GOOD, page=1, quote="complete street crossing at oak")
    whole = dict(GOOD, page=1, quote="Incomplete Street crossing at Oakville")
    kept, dropped = PI.verify([inside, whole], pages)
    assert [k["quote"] for k in kept] == [whole["quote"]]
    assert dropped[0]["reason"] == "quote not on page 1"


def test_match_refuses_another_citys_items(tmp_path: Path) -> None:
    # PI-03: items for another city would be placed at this city's corners of the same name.
    (tmp_path / "facts.json").write_text(json.dumps(_facts()))
    RANKING.to_csv(tmp_path / "ranking.csv", index=False)
    (tmp_path / "items.json").write_text(json.dumps({**_items(GOOD), "city": "elsewhere"}))
    with pytest.raises(SystemExit, match="'elsewhere'"):
        PI.run_match(tmp_path / "facts.json", tmp_path / "ranking.csv", tmp_path / "items.json")
    assert not (tmp_path / "plan_match.md").exists()


def test_a_report_shows_items_in_plan_and_only_confirmed_nearer_looks() -> None:
    found = PI.match(_facts(), RANKING, _items(GOOD, SIDEWALK))
    lines = PI.report_lines(found, [])
    assert lines["plan"]["plan"] == "Made-up Town Active Plan"
    assert [m["id"] for m in lines["entries"]["corner.1"]] == ["B1"]
    # W4 needs a human look at corner.2: not said until a person confirms it.
    assert lines["entries"]["corner.2"] == []
    sure = PI.report_lines(found, [_sure("Birch Lane / Pine Street", (37.41, -122.105), SIDEWALK)])
    assert [m["id"] for m in sure["entries"]["corner.2"]] == ["W4"]
    # A confirmation names one place: corner.1 is unchanged.
    assert [m["id"] for m in sure["entries"]["corner.1"]] == ["B1"]
    # PL-02: a junction of the same name elsewhere is not the place checked, and an item
    # with other ends (read in another order, given the same id) is not the item checked.
    far = _sure("Birch Lane / Pine Street", (37.42, -122.105), SIDEWALK)
    assert PI.report_lines(found, [far])["entries"]["corner.2"] == []
    other = _sure("Birch Lane / Pine Street", (37.41, -122.105), dict(SIDEWALK, cross_b="Elm"))
    assert PI.report_lines(found, [other])["entries"]["corner.2"] == []


def test_an_item_that_does_not_say_what_it_is_is_set_aside(town: Path) -> None:
    unsaid = {k: v for k, v in GOOD.items() if k != "what"}
    answer = [dict(GOOD, what="Resident"), unsaid, dict(GOOD, what="a comment")]
    out = _extract(town, FakeClient([{"items": answer}]), yes=True)
    assert out is not None
    held = json.loads(out.read_text())
    assert [i["what"] for i in held["items"]] == ["resident"]
    assert [i["reason"][:17] for i in held["dropped"]] == ["what it is, '', i", "what it is, 'a co"]
    assert all(f'"{what}"' in PI.PROMPT for what in PI.WHAT)


# What the reports, briefing and deck say of a place the plan has a project at.
IN_PLAN = ("In the city's plan: ", "In the plan: ", "page 2")


@pytest.mark.parametrize("street", [GOOD, dict(GOOD, cross_a="", cross_b="", street="Birch Lane")])
@pytest.mark.parametrize(
    "said",
    [
        *({"what": what, "table": "Table 9: Project List"} for what in PI.WHAT),
        # Saved before an item said what it is: judged by its heading.
        {"what": "", "table": "Table 9: Project List"},
        {"what": "", "table": "Sample of What We Heard - Open House"},
        {"what": "", "table": "Notable Projects Built Since 2017"},
    ],
)
def test_only_a_project_is_called_the_citys_plan(
    said: dict[str, str], street: dict[str, Any]
) -> None:
    # Geoff, 2026-12-27: residents' comments and finished projects were printed as "In the
    # city's plan". Every page that says what the plan has at a place, for an item at the
    # place and for one that names its street alone.
    from bike_safety_ca.site import city_report as cr
    from bike_safety_ca.site import findings_deck

    is_project = said["what"] == "project" or said == {"what": "", "table": GOOD["table"]}
    at_place = bool(street["cross_a"])
    lines = PI.report_lines(PI.match(_facts(), RANKING, _items({**street, **said})), [])
    where = "corner.1" if at_place else "corner.2"
    held = {"city": {"id": "town"}, "numbers": {}, "entries": [{"id": where}], "plan_lines": lines}
    facts, entry = cr.Facts(held), {"id": where}
    pages = {
        "report": cr._in_plan(facts, entry),
        "briefing": cr._brief_facts(facts, entry),
        "table": cr._plan_cell(facts, entry),
        "route study": cr._plan_note(facts, [where]),
        "deck": findings_deck._plan_line(facts, entry),
    }
    mentions = "mention" if at_place else "not name"
    for page, text in pages.items():
        assert ("page 2" in text) is is_project or page == "briefing", (page, text)
        assert is_project or not any(x in text for x in IN_PLAN), (page, text)
        if not is_project and page not in ("table", "briefing"):
            assert mentions in text, (page, text)
    if not is_project:
        assert pages["table"] == ("No project" if at_place else "Not named")
        assert ("mentions this place, but not" in pages["briefing"]) is at_place
        assert "lists projects at no" in cr.plan_summary(facts) or not cr.plan_summary(facts)


def test_a_comment_at_a_place_and_a_project_elsewhere_are_told_apart() -> None:
    from bike_safety_ca.site import city_report as cr
    from bike_safety_ca.site import findings_deck

    # PF-01: a comment at Ash and Maple, and the nearest project a block away.
    ranking = RANKING.assign(longitude=[-122.106, -122.105, -122.100, -122.105])
    heard = dict(SPOT, street="Ash Way", cross_a="Maple Ave", what="resident")

    def pages(ranking: pd.DataFrame, *items: dict[str, Any]) -> list[str]:
        lines = PI.report_lines(PI.match(_facts(), ranking, _items(*items)), [])
        entry = {"id": "corner.1", "place": 1, "name": "Ash Way"}
        held = {"city": {"id": "town"}, "numbers": {}, "entries": [entry], "plan_lines": lines}
        facts = cr.Facts(held)
        return [
            cr._in_plan(facts, entry),
            cr._plan_note(facts, ["corner.1"]),
            cr._brief_facts(facts, entry),
            findings_deck._plan_line(facts, entry),
            findings_deck._plan(facts),
            cr._plan_cell(facts, entry),
        ]

    report, note, *_ = pages(ranking, heard, SPOT)
    for text in (report, note):
        assert "not among the projects it proposes. The nearest project in the plan is" in text
        assert "nearest item" not in text
    # PF-02: a comment there, and a project on its street with no limits: both are said.
    whole = dict(GOOD, id="P9", street="Birch Lane", cross_a="", cross_b="")
    *said, dots, cell = pages(RANKING, heard, whole)
    for text in said:
        assert "mentions this place, but not among the projects it proposes. It also" in text
        assert "lists a project on this street but does not say where along it" in text
    assert "Mentioned; a project on its street, not where along it (" in dots
    assert cell.startswith("Project on its street: ")
    *said, dots, cell = pages(RANKING, whole)
    assert all("names this street but does not say where along it" in text for text in said)
    assert "Street named, not where along it (" in dots
    assert cell.startswith("Street only: ")


def test_a_place_is_not_given_a_comment_as_its_nearest_item() -> None:
    heard = dict(SPOT, street="Ash Way", cross_a="Maple Ave", what="resident")
    lines = PI.report_lines(PI.match(_facts(), RANKING, _items(heard)), [])
    assert lines["nearest"] == {} and lines["street"] == {}
    assert "corner.1" in lines["mentioned"]


def test_a_report_says_the_plan_names_a_street_with_no_limits() -> None:
    # Geoff, 2026-12-14: an item naming a place's street with no limits at all is given
    # under "street" (the plan names the street, not where along it). One whose limits
    # could not be placed still waits for a person, and a place with items has no need.
    whole = dict(GOOD, id="P9", street="Birch Lane", cross_a="", cross_b="", page=4)
    found = PI.match(_facts(), RANKING, _items(GOOD, SIDEWALK, whole))
    lines = PI.report_lines(found, [])
    assert lines["entries"]["corner.2"] == []
    assert [m["id"] for m in lines["street"]["corner.2"]] == ["P9"]
    assert "corner.1" not in lines["street"]
    sure = PI.report_lines(found, [_sure("Birch Lane / Pine Street", (37.41, -122.105), SIDEWALK)])
    assert "corner.2" not in sure["street"]
    assert (
        "corner.2" not in PI.report_lines(PI.match(_facts(), RANKING, _items(GOOD)), [])["street"]
    )
    # PS-01: by the full name: an abbreviation is the same street, another street type
    # or another direction is not (it still waits for a person to look).
    for street, said in [
        ("Birch Ln", True),
        ("Birch Court", False),
        ("Birch Lane", True),
    ]:
        other = dict(whole, street=street)
        lines = PI.report_lines(PI.match(_facts(), RANKING, _items(GOOD, other)), [])
        assert ("corner.2" in lines["street"]) is said, street
    assert PI._named_alike(["South Birch Lane"], "S Birch Ln")
    assert not PI._named_alike(["South Birch Lane"], "North Birch Lane")
    south = json.loads(json.dumps(_facts()).replace("Birch Lane", "South Birch Lane"))
    north = dict(whole, street="North Birch Lane")
    assert PI.report_lines(PI.match(south, RANKING, _items(north)), [])["street"] == {}
    same = dict(whole, street="S Birch Ln")
    assert "corner.2" in PI.report_lines(PI.match(south, RANKING, _items(same)), [])["street"]
    # Every type the road key strips is a type here too (round 2).
    for short in ("Birch Expwy", "Birch Bl", "Birch Expr", "Birch Exp", "Birch Ex"):
        assert not PI._named_alike(["Birch Lane"], short), short
    assert PI._named_alike(["Birch Expressway"], "Birch Expwy")
    assert PI._named_alike(["Birch Boulevard"], "Birch Bl")
    lines = PI.report_lines(
        PI.match(_facts(), RANKING, _items(dict(whole, street="Birch Expwy"))), []
    )
    assert "corner.2" not in lines["street"]
    # A direction on one side only is no conflict: "Birch Lane" may be its north part.
    assert PI._named_alike(["Birch Lane"], "North Birch Lane")
    assert PI._named_alike(["Birch"], "Birch Court")  # no type given: not a conflict
    court = dict(whole, street="Maple Court")
    lines = PI.report_lines(PI.match(_facts(), RANKING, _items(court)), [])
    assert "watch.1" not in lines["street"]


def test_the_site_reads_items_from_the_data_root_and_confirmations_from_config(
    tmp_path: Path,
) -> None:
    from bike_safety_ca.site import build

    data, repo = tmp_path / "data_root", tmp_path / "repo"
    (data / "data" / "plans").mkdir(parents=True)
    (data / "data" / "plans" / "made_up_town_plan_items.json").write_text(
        json.dumps(_items(GOOD, SIDEWALK))
    )
    folder = data / "out" / "town"
    (folder / "ranking").mkdir(parents=True)
    RANKING.to_csv(folder / "ranking" / "intersection_ranking.csv", index=False)
    (repo / "config" / "plans").mkdir(parents=True)
    (repo / "config" / "plans" / "plan_confirm.yaml").write_text(
        yaml.safe_dump(
            {"made-up-town": [_sure("Birch Lane / Pine Street", (37.41, -122.105), SIDEWALK)]}
        )
    )
    sources = repo / "config" / "plans" / "plan_sources.yaml"
    sources.write_text(
        "- {city: made-up-town, name: Made-up Town Active Plan, pdf: data/plans/plan.pdf,"
        " url: 'https://example.org/plan.pdf', page_links: true}\n"
    )
    pdf = data / "data" / "plans" / "plan.pdf"
    pdf.write_bytes(b"%PDF made-up edition 1")
    edition = {"pdf": "data/plans/plan.pdf", "pdf_sha256": PI.sha256(pdf)}
    saved = data / "data" / "plans" / "made_up_town_plan_items.json"
    saved.write_text(json.dumps(dict(_items(GOOD, SIDEWALK), **edition)))
    made = build.Site("T", "", (), {}, (), repo=repo, plans=data / "data" / "plans")
    city = SimpleNamespace(id="made-up-town", folder=folder)
    lines = build.plan_lines(made, city, _facts())  # type: ignore[arg-type]
    assert lines is not None
    assert [m["id"] for m in lines["entries"]["corner.1"]] == ["B1"]
    assert [m["id"] for m in lines["entries"]["corner.2"]] == ["W4"]
    assert lines["plan"]["page_links"] is True
    # What config says a list is takes its items off the page.
    plain = {k: v for k, v in SIDEWALK.items() if k != "what"}
    saved.write_text(json.dumps(dict(_items(GOOD, plain), **edition)))
    fixes = repo / "config" / "plans" / "plan_corrections.yaml"
    fixes.write_text(
        yaml.safe_dump({"made-up-town": [{"table": SIDEWALK["table"], "what": "other"}]})
    )
    lines = build.plan_lines(made, city, _facts())  # type: ignore[arg-type]
    assert lines is not None and "W4" not in str(lines["entries"])
    fixes.unlink()
    # PL-04: the url is plan_sources.yaml's as it is now, not the one saved with the
    # items when they were extracted, so the page flag and the link agree.
    saved.write_text(
        json.dumps(dict(_items(GOOD, SIDEWALK), url="https://example.org/landing", **edition))
    )
    lines = build.plan_lines(made, city, _facts())  # type: ignore[arg-type]
    assert lines is not None and lines["plan"]["url"] == "https://example.org/plan.pdf"
    assert lines["plan"]["page_links"] is True
    # The same PDF under a new title (a draft adopted as it stood) is cited by the new
    # title, with its page links, in the report and in the residents' plan step.
    saved.write_text(
        json.dumps(
            dict(
                _items(GOOD, SIDEWALK),
                plan="Made-up Town Active Plan (draft)",
                url="https://example.org/landing",
                **edition,
            )
        )
    )
    lines = build.plan_lines(made, city, _facts())  # type: ignore[arg-type]
    assert lines is not None and lines["plan"]["plan"] == "Made-up Town Active Plan"
    assert lines["plan"]["page_links"] is True
    assert build.lined_plans(lines)[1] == {
        "name": "Made-up Town Active Plan",
        "url": "https://example.org/plan.pdf",
    }
    from bike_safety_ca.site import city_report

    cited = city_report._plan_ref(lines["plan"], 2)
    assert "Made-up Town Active Plan, page 2" in cited and "plan.pdf#page=2" in cited
    assert "draft" not in cited
    # A revision under the same title, at another path or replacing the same file, is
    # not the edition the items' pages come from: the saved url, with no page links.
    revised = sources.read_text()
    sources.write_text(revised.replace("data/plans/plan.pdf", "data/plans/revised.pdf"))
    (data / "data" / "plans" / "revised.pdf").write_bytes(b"%PDF made-up edition 2")
    lines = build.plan_lines(made, city, _facts())  # type: ignore[arg-type]
    assert lines is not None and lines["plan"]["page_links"] is False
    assert lines["plan"]["url"] == "https://example.org/landing"
    sources.write_text(revised)
    pdf.write_bytes(b"%PDF made-up edition 2")
    lines = build.plan_lines(made, city, _facts())  # type: ignore[arg-type]
    assert lines is not None and lines["plan"]["page_links"] is False
    # Saved items without a recorded PDF give no page links either.
    saved.write_text(json.dumps(_items(GOOD, SIDEWALK)))
    lines = build.plan_lines(made, city, _facts())  # type: ignore[arg-type]
    assert lines is not None and lines["plan"]["page_links"] is False
    # A source naming another edition leaves the saved url, with no page links.
    saved.write_text(
        json.dumps(dict(_items(GOOD), plan="Made-up Town Active Plan 2022", url="https://x/2022"))
    )
    lines = build.plan_lines(made, city, _facts())  # type: ignore[arg-type]
    assert lines is not None
    assert lines["plan"]["url"] == "https://x/2022" and lines["plan"]["page_links"] is False
    # Without saved items for the city the report says nothing of a plan.
    other = SimpleNamespace(id="other-town", folder=folder)
    assert build.plan_lines(made, other, _facts()) is None  # type: ignore[arg-type]


def test_a_corridors_items_are_gathered_from_all_its_corners() -> None:
    found = {
        "plan": {"plan": "P"},
        "findings": [
            {
                "id": "corridor.1",
                "name": "A / B",
                "items": [dict(GOOD, tag="in plan")],
                "needs_a_human_look": [],
            },
            {"id": "corridor.1", "name": "A / C", "items": [], "needs_a_human_look": []},
        ],
    }
    lines = PI.report_lines(found, [])
    assert [m["id"] for m in lines["entries"]["corridor.1"]] == ["B1"]


def test_a_place_the_plan_does_not_name_is_given_its_nearest_item() -> None:
    near = dict(GOOD, tag="near plan", metres=113)
    farther = dict(GOOD, id="B2", cross_b="Pine Street", tag="near plan", metres=140)
    found = {
        "plan": {"plan": "P"},
        "findings": [
            {
                "id": "corner.1",
                "name": "A / B",
                "point": [37.4, -122.1],
                "items": [farther, near],
                "needs_a_human_look": [],
            },
        ],
    }
    lines = PI.report_lines(found, [])
    assert lines["entries"]["corner.1"] == []
    assert lines["nearest"]["corner.1"]["id"] == "B1"
    # Once confirmed, the item is said and no nearest is given.
    sure = PI.report_lines(found, [_sure("A / B", (37.4, -122.1), GOOD)])
    assert "corner.1" not in sure["nearest"]


def test_an_ambiguous_confirmation_confirms_nothing() -> None:
    walk = dict(GOOD, id="B1", type="walk", tag="near plan", metres=80)
    twin = dict(walk, id="B2", quote="another project, same words for where it is")
    bike = dict(walk, id="B3", type="bike", priority="High")

    def finding(name: str, point: list[float], *items: dict[str, Any]) -> dict[str, Any]:
        return {
            "id": "corner.1",
            "name": name,
            "point": point,
            "items": list(items),
            "needs_a_human_look": [],
        }

    sure = _sure("A / B", (37.4, -122.1), walk)
    # A different project on the same page and stretch (another type) is not confirmed.
    found = {"plan": {"plan": "P"}, "findings": [finding("A / B", [37.4, -122.1], walk, bike)]}
    assert [m["id"] for m in PI.report_lines(found, [sure])["entries"]["corner.1"]] == ["B1"]
    # Two items the confirmation cannot tell apart: neither is said.
    found = {"plan": {"plan": "P"}, "findings": [finding("A / B", [37.4, -122.1], walk, twin)]}
    assert PI.report_lines(found, [sure])["entries"]["corner.1"] == []
    # PL-02: two items with the same printed id and page are told apart as wholes: the
    # confirmed walking item is said, not the cycling one listed first.
    same_id = dict(bike, id="B1")
    found = {"plan": {"plan": "P"}, "findings": [finding("A / B", [37.4, -122.1], same_id, walk)]}
    said = PI.report_lines(found, [sure])["entries"]["corner.1"]
    assert [(m["id"], m["type"]) for m in said] == [("B1", "walk")]
    # Two places of the same name a few metres apart: neither is confirmed.
    found = {
        "plan": {"plan": "P"},
        "findings": [
            finding("A / B", [37.4, -122.1], walk),
            dict(finding("A / B", [37.40006, -122.1], walk), id="corner.2"),
        ],
    }
    lines = PI.report_lines(found, [sure])
    assert lines["entries"]["corner.1"] == [] and lines["entries"]["corner.2"] == []


def test_the_models_corners_and_the_route_studies_streets_are_matched_too() -> None:
    facts = _facts()
    facts["modelled_risk"] = [
        {"id": "risk.1", "name": "Elm Road / Maple Avenue", "lat": 37.40, "lon": -122.100}
    ]
    on_maple = {"treatment": "bike lane", "mode": "bike", "lat": 37.40, "lon": -122.1075}
    facts["route_findings"]["barriers"] = [
        {**on_maple, "label": "Maple Avenue: Oak Street to Ash Way"},
        # At the same point, but a street crossing Maple: the Maple item is not its.
        {**on_maple, "label": "Ash Way: Maple Avenue to Birch Lane"},
    ]
    found = PI.match(facts, RANKING, _items(GOOD))
    rows = {f["id"]: f for f in found["findings"]}
    assert rows["risk.1"]["section"] == "modeled risk"
    assert [m["id"] for m in rows["risk.1"]["items"]] == ["B1"]
    along, across = (PI.route_id(b) for b in facts["route_findings"]["barriers"])
    assert along != across
    assert [m["id"] for m in rows[along]["items"]] == ["B1"]
    assert rows[across]["items"] == [] and rows[across]["tag"] == "not in plan"
    # A route finding keeps its id whatever its place in the list.
    facts["route_findings"]["barriers"].reverse()
    again = {f["id"]: f for f in PI.match(facts, RANKING, _items(GOOD))["findings"]}
    assert [m["id"] for m in again[along]["items"]] == ["B1"]


def test_a_route_crossing_and_a_route_street_at_one_point_are_told_apart() -> None:
    # PRF-01: same study, mode, words and point, but a place and a barrier.
    at = {"study": "S", "mode": "bike", "lat": 37.40, "lon": -122.105}
    place = {**at, "kind": "crossing", "where": "Ash Way and Maple Avenue"}
    barrier = {**at, "treatment": "bike lane", "label": "Ash Way and Maple Avenue"}
    assert PI.route_id(place) != PI.route_id(barrier)


def test_a_route_street_near_a_cross_street_is_that_street() -> None:
    # PRF-02: "A near B" names A; B only says where along it.
    assert PI._streets_in("Maple Avenue near Oak Street") == {PI.road_key("Maple Avenue")}
    facts = _facts()
    facts["route_findings"]["barriers"] = [
        {
            "treatment": "bike lane",
            "mode": "bike",
            "label": "Maple Avenue near Ash Way",
            "lat": 37.40,
            "lon": -122.1075,
        }
    ]
    rows = {f["id"]: f for f in PI.match(facts, RANKING, _items(GOOD))["findings"]}
    barrier = PI.route_id(facts["route_findings"]["barriers"][0])
    assert [m["id"] for m in rows[barrier]["items"]] == ["B1"]


def test_a_route_street_naming_no_street_is_given_no_plan_item() -> None:
    # PRF-04: no street named, so no evidence that a plan item is on it.
    facts = _facts()
    facts["route_findings"]["barriers"] = [
        {"treatment": "bike lane", "mode": "bike", "label": "", "lat": 37.40, "lon": -122.1075}
    ]
    rows = {f["id"]: f for f in PI.match(facts, RANKING, _items(GOOD))["findings"]}
    assert rows[PI.route_id(facts["route_findings"]["barriers"][0])]["items"] == []


def test_a_route_street_is_not_another_street_type_of_the_same_name() -> None:
    # PRF-05: "Oak Street" is not "Oak Court"; a name without a type is either.
    assert PI._same_street(["Oak Street"], "Oak St.")
    assert not PI._same_street(["Oak Street"], "Oak Ct")
    assert PI._same_street(["Oak"], "Oak Ct") and PI._same_street(["Oak Street"], "Oak")
    # PRF-06: a compass letter is a name of its own.
    assert PI.name_key("N Street") != PI.name_key("North Street")
    assert PI.name_key("Maple Ave.") == PI.name_key("maple avenue")


def test_a_street_type_before_a_direction_still_counts() -> None:
    # PRF-05 (loop 2): "Oak Ct N" is a court, so not "Oak Street".
    assert PI.street_type("Oak Ct N") == "court"
    assert not PI._same_street(["Oak Street"], "Oak Ct N")
    assert PI.street_type("N Street") == "street"  # a lone letter before the type is its name


def test_an_unplaced_item_on_another_street_type_is_not_a_route_streets_look() -> None:
    # PRF-05 (loop 2): an unplaced "Maple Court" item is not for a Maple Avenue barrier.
    court = dict(SIDEWALK, id="W9", street="Maple Court", cross_a="Oak Street")
    avenue = dict(SIDEWALK, id="W8", street="Maple Ave", cross_a="Oak Street")
    facts = _facts()
    barrier = {
        "treatment": "bike lane",
        "mode": "bike",
        "label": "Maple Avenue: Oak Street to Ash Way",
        "lat": 37.40,
        "lon": -122.1075,
    }
    facts["route_findings"]["barriers"] = [barrier]
    rows = {f["id"]: f for f in PI.match(facts, RANKING, _items(court, avenue))["findings"]}
    look = [m["id"] for m in rows[PI.route_id(barrier)]["needs_a_human_look"]]
    assert look == ["W8"]


def test_a_walking_crossing_near_a_cycling_project_is_not_said_to_be_on_its_street() -> None:
    # STF-01: a crossing's item can be within the match distance on another street, so a
    # cycling item at a walking crossing is "near", never "on this street".
    from bike_safety_ca.site import city_report

    facts = _facts()
    facts["route_findings"] = {
        "places": [
            {
                "study": "S",
                "mode": "walk",
                "tag": "C1",
                "kind": "crossing",
                "where": "Pine Street and Elm Lane",
                "why": "",
                "lat": 37.4003,
                "lon": -122.105,
            }
        ],
        "barriers": [],
    }
    facts["plan_lines"] = PI.report_lines(PI.match(facts, RANKING, _items(GOOD)), [])
    entries = [{"kind": "corner", **x} for x in facts["entries"]]
    shown = city_report._finding_lists(city_report.Facts({**facts, "entries": entries}), {})
    assert "Near a cycling project in the city" in shown
    assert "on this street" not in shown and "In the city" not in shown


@pytest.mark.parametrize(
    ("count", "fold"), [(2, ""), (3, "1 more finding"), (4, "2 more findings")]
)
def test_a_study_keeps_two_findings_in_view(count: int, fold: str):
    """The rest open below them, all in the page; a briefing folds none (RSS-05)."""
    from bike_safety_ca.site import city_report

    places = [
        {
            "study": "Town schools",
            "kind": "crossing",
            "where": f"Pine Street and Elm {n}",
            "why": "",
            "lat": 37.4 + n / 100,
            "lon": -122.1,
        }
        for n in range(count)
    ]
    facts = city_report.Facts({"entries": [], "route_findings": {"places": places, "barriers": []}})
    shown = city_report._finding_lists(facts, {})
    assert shown.count("<li>") == count
    assert shown.split("<details", 1)[0].count("<li>") == 2
    if fold:
        assert f"<summary>{fold} about Town schools</summary>" in shown
    else:
        assert "<details" not in shown
    brief = city_report._finding_lists(facts, {}, plans=False)
    assert brief.count("<li>") == count and "<details" not in brief


# --- a plan's own project tables (made-up rows in the shape of Oakland's spreadsheet) ---

SEGMENTS = (
    "ID,ROADWAY,BEGINNING,ENDING,Recommendation,Vision Status,Priority Status\n"
    "3007.0,Maple Avenue,Oak Street,Elm Road,Class IV Separated Bikeway,Short Term,Yes\n"
    "3008.0,Birch Lane,Pine St,Maple Av,None,Short Term,No\n"
    "3009.0,Birch Lane,Pine Street,Mpl Ave,Class III Bicycle Boulevard,Vision,No\n"
)
SPOTS = "ID,Cross Street A,Cross Street B,Priority Rating\n12.0,OAK ST,MAPLE AV,Highest\n"
TABLE = {
    "type": "bike",
    "names": {"Mpl Ave": "Maple Avenue"},
    "segments": {
        "title": "proposed projects",
        "file": "segments.csv",
        "id": "ID",
        "street": "ROADWAY",
        "cross_a": "BEGINNING",
        "cross_b": "ENDING",
        "use": "Recommendation",
        "status": "Vision Status",
        "priority": "Priority Status",
        "skip": ["None"],
    },
    "spots": {
        "title": "priority intersections",
        "file": "spots.csv",
        "id": "ID",
        "street": "Cross Street A",
        "cross_a": "Cross Street B",
        "priority": "Priority Rating",
    },
}


def _table(tmp_path: Path) -> Path:
    (tmp_path / "segments.csv").write_text(SEGMENTS)
    (tmp_path / "spots.csv").write_text(SPOTS)
    sources = tmp_path / "plan_sources.yaml"
    sources.write_text(
        yaml.safe_dump(
            [
                {
                    "city": "made-up-town",
                    "name": "Made-up Town Bike Plan (2019)",
                    "url": "https://example.org/projects.xls",
                    "table": TABLE,
                }
            ]
        )
    )
    return sources


def test_a_plans_project_tables_are_its_items_without_a_model(tmp_path: Path) -> None:
    out = PI.from_table(
        "made-up-town", root=tmp_path, sources=_table(tmp_path), today=dt.date(2026, 12, 15)
    )
    record = json.loads(out.read_text())
    assert record["cost_usd"] == 0 and record["plan"] == "Made-up Town Bike Plan (2019)"
    assert set(record["tables"]) == {"segments", "spots"}
    by_id = {m["id"]: m for m in record["items"]}
    # A row that proposes nothing ("None") is not an item.
    assert set(by_id) == {"3007", "3009", "12"}
    seg, spot = by_id["3007"], by_id["12"]
    assert seg["kind"] == "segment" and seg["page"] is None and seg["type"] == "bike"
    assert seg["row"] == "proposed projects, ID 3007" and seg["priority"] == "Yes"
    assert seg["project"] == "Class IV Separated Bikeway" and seg["status"] == "Short Term"
    # A street in capitals is written as a report writes it.
    assert (spot["kind"], spot["street"], spot["cross_a"]) == ("spot", "Oak St", "Maple Av")
    assert spot["row"] == "priority intersections, ID 12"
    # ``names`` gives the map's spelling to place the row; the quote keeps the table's.
    assert by_id["3009"]["cross_b"] == "Maple Avenue" and "Mpl Ave" in by_id["3009"]["quote"]
    found = PI.match(_facts(), RANKING, record)
    rows = {f["id"]: f for f in found["findings"]}
    assert found["placed"] == 3
    assert {m["id"] for m in rows["watch.1"]["items"]} == {"3007", "12"}
    assert rows["watch.1"]["items"][0]["row"]
    assert "[proposed projects, ID 3007](https://example.org/projects.xls)" in PI.summary(found)


def test_a_table_without_a_table_source_stops(tmp_path: Path) -> None:
    sources = tmp_path / "plan_sources.yaml"
    sources.write_text(yaml.safe_dump([{"city": "made-up-town", "name": "P", "url": "u"}]))
    with pytest.raises(SystemExit, match="gives no table"):
        PI.from_table("made-up-town", root=tmp_path, sources=sources)


def test_a_street_type_a_plan_gives_must_be_the_junctions() -> None:
    from bike_safety_ca.actions.plan_check import locate

    places = [
        ({"26TH STREET", "27TH STREET"}, (1.0, 1.0)),
        ({"26TH AVENUE", "E 27TH STREET"}, (2.0, 2.0)),
        ({"BROADWAY", "23RD STREET"}, (3.0, 3.0)),
        ({"BROADWAY", "BROADWAY TERRACE"}, (4.0, 4.0)),
    ]
    # A numbered avenue is not the numbered street of the same number.
    assert locate("E 27th St", "26th Ave", places) == (2.0, 2.0)
    assert locate("27th St", "26th St", places) == (1.0, 1.0)
    # Two names of one key are two streets of the junction, not one street twice.
    assert locate("Broadway Ter", "Broadway", places) == (4.0, 4.0)
    # A name or a key with no type still meets either (a map's "BROADWAY" has none,
    # so a plan's "Broadway Ter" at a corner of Broadway alone is still taken there).
    assert locate("Broadway Ter", "23rd St", places) == (3.0, 3.0)
    assert locate("Broadway", "23rd", places) == (3.0, 3.0)
    assert locate("Maple", "Oak", [({"MAPLE", "OAK"}, (5.0, 5.0))]) == (5.0, 5.0)


def test_a_column_the_table_lacks_stops_the_run(tmp_path: Path) -> None:
    sources = _table(tmp_path)
    (tmp_path / "segments.csv").write_text(SEGMENTS.replace("Recommendation", "Recommendation "))
    with pytest.raises(SystemExit, match="no column 'Recommendation'"):
        PI.from_table("made-up-town", root=tmp_path, sources=sources)


def test_first_page_gives_each_item_its_page_in_the_whole_plan(town: Path) -> None:
    sources = town / "sources.yaml"
    sources.write_text(sources.read_text() + "  first_page: 71\n")
    out = _extract(town, FakeClient([{"items": [GOOD, BAD]}]), yes=True)
    assert out is not None
    got = json.loads(out.read_text())
    # GOOD is on page 2 of the PDF read, so page 72 of the plan its url opens.
    assert [(i["id"], i["page"]) for i in got["items"]] == [("B1", 72)]
    assert got["dropped"][0]["page"] == 72 and got["first_page"] == 71
    # The reason gives the plan's pages too.
    assert got["dropped"][0]["reason"] == "quote not on page 72"


@pytest.mark.parametrize("yes", [False, True])
def test_a_bad_first_page_stops_before_anything_is_sent(town: Path, yes: bool) -> None:
    sources = town / "sources.yaml"
    sources.write_text(sources.read_text() + "  first_page: 0\n")
    client = FakeClient([{"items": [GOOD]}])
    with pytest.raises(SystemExit):
        _extract(town, client, yes=yes)
    assert client.calls == []
    assert not (town / "data" / "plans" / "made_up_town_plan_items.json").exists()


def test_a_quote_elsewhere_is_said_in_the_plans_pages() -> None:
    moved = dict(GOOD, page=3)
    kept, dropped = PI.verify([moved], PAGES, shift=70)
    assert not kept and dropped[0]["reason"] == "quote not on page 73 (it is on page 72)"


@pytest.mark.parametrize("raw", [0, -3, "73", True, 1.5])
def test_first_page_not_a_page_number_stops(raw: object) -> None:
    with pytest.raises(SystemExit):
        PI.first_page({"first_page": raw}, "made-up-town")


def test_first_page_defaults_to_the_first() -> None:
    assert PI.first_page({}, "made-up-town") == 1


INDEX = "Appendix L • North Star Index"


@pytest.mark.parametrize(
    ("correction", "item", "asks"),
    [
        # A network's index has the streets it leaves as they are beside those it changes.
        (
            {"table": INDEX, "what": "other", "rows": [[7, "Birch Lane", "Oak St", "Elm St"]]},
            {"page": "7", "street": "Birch Lane", "cross_a": "Oak St", "cross_b": "Elm St"},
            False,
        ),
        (
            {"table": INDEX, "what": "other", "rows": [[7, "Birch Lane", "Oak St", "Elm St"]]},
            {"page": "7", "street": "Birch Lane", "cross_a": "Elm St", "cross_b": "Fir St"},
            True,
        ),
        # An appendix another group wrote.
        ({"table": "Recommendations: Connectivity", "what": "other"}, {}, False),
        # A review of another agency's plan.
        ({"table": "Plan 14 County Plan – Projects", "what": "other"}, {}, False),
        # What a note says is built and off the list.
        ({"table": "Project List - Notes", "what": "finished"}, {}, False),
        # A list of the plan's own whose heading does not say so.
        ({"table": "Regional Connectors", "what": "project"}, {}, True),
        # What the item says of itself is kept.
        ({"table": "Tier 1 Project List", "what": "other"}, {"what": "project"}, True),
    ],
)
def test_a_correction_says_what_a_list_is(
    correction: dict[str, Any], item: dict[str, Any], asks: bool
) -> None:
    saved = {"table": correction["table"], "page": 3, "street": "Birch Lane", **item}
    (now,) = PI.corrected([saved], [correction])
    assert PI.proposed(now) is asks
    assert {k: v for k, v in now.items() if k != "what"} == {
        k: v for k, v in saved.items() if k != "what"
    }


def test_the_corrections_file_is_well_formed() -> None:
    held = yaml.safe_load((Path(__file__).parent.parent / PI.CORRECTIONS).read_text())
    for city, corrections in held.items():
        PI.corrected([], corrections)
        for c in corrections:
            assert c["table"] and c["why"], city
            for row in c.get("rows", []):
                assert len(row) == 4 and isinstance(row[0], int) and row[1], (city, row)
    with pytest.raises(ValueError, match="not one of"):
        PI.corrected([], [{"table": "T", "what": "projects"}])
