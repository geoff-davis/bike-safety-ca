"""The plan items: extraction with a fake model client, and matching on made-up streets."""

from __future__ import annotations

import datetime as dt
import json
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pandas as pd
import pytest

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
    "type": "bike",
    "kind": "segment",
    "street": "Maple Avenue",
    "cross_a": "Oak Street",
    "cross_b": "Elm Road",
    "priority": "High",
    "cost": "$1.2M",
    "status": "proposed",
    "page": 2,
    "table": "Table 9: Bikeway Projects",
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
    for fid in ("corner.1", "corner.2", "route.place.1"):  # all on Birch Lane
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
