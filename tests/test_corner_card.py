"""The card of a listed corner (``cornerCard``): its words, in each case they differ."""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

import pytest
from test_movement_page import NODE, RIGHT_TURN, TEMPLATE, _crash, _node, _page_script

from bike_safety_ca.report import ranking, walking
from bike_safety_ca.report.movement import conflict_clause

pytestmark = pytest.mark.skipif(NODE is None, reason="needs node")

HERE = {"lat": 34.05, "lon": -118.05}
CORNER: dict[str, Any] = {"c": 1, "si": 7, "n": "A / B", **HERE, "x": 1.2, "v": True, "t": 0.4}
SITE = {"i": 7, "n": "A / B", **HERE}
SAID = {"w": "3 bike crashes recorded, where a similar corner has 0.4. Very likely."}


def _card(crashes: list[str], corner: dict[str, Any] | None = None, **page: Any) -> str:
    """The stand-out card of a corner with crashes of these severities."""
    rows = [_crash(34.05, -118.05, sv=sv, si=7) for sv in crashes]
    unusual = {"y": "2019–2024", "c": [CORNER | SAID | (corner or {})]}
    return str(
        _node(
            _page_script(rows or [_crash(34.2, -118.2)], sites=[SITE], unusual=unusual, **page),
            "console.log(JSON.stringify(unPop(UNUSUAL.c[0])));",
        )
    )


def _text(card: str) -> str:
    return " ".join(re.sub(r"<svg.*?</svg>|<[^>]*>", " ", card, flags=re.S).split())


@pytest.mark.parametrize(
    ("crashes", "says"),
    [
        ([], "No bike crash at this intersection is on this map."),
        (["3"], "1 bike crash since 2019. It was not serious or fatal."),
        (["2"], "1 bike crash since 2019. It was serious."),
        (["1"], "1 bike crash since 2019. It was fatal."),
        (["3", "4"], "2 bike crashes since 2019. None serious or fatal."),
        (["2", "3"], "2 bike crashes since 2019. 1 was serious, none fatal."),
        (["1", "1", "3"], "3 bike crashes since 2019. 2 were fatal, no others serious."),
        (["1", "2", "2"], "3 bike crashes since 2019. 2 were serious and 1 was fatal."),
    ],
)
def test_the_card_counts_the_crashes_and_how_bad_they_were(crashes: list[str], says: str) -> None:
    assert _text(_card(crashes)).startswith(f"A / B Stand-out, #1 of 1 Rank 1 of 1 {says}")


def test_the_card_compares_whole_numbers_and_offers_the_crashes() -> None:
    card = _text(_card(["3", "3", "3"]))
    assert "This corner 3 Similar corners less than 1 " in card and "See the 3 crashes" in card
    assert "Similar corners about 3 " in _text(_card(["3"] * 4, {"t": 2.6}))
    assert "See the crash " in _text(_card(["3"]))
    # With no crash there is nothing to go to, and no button.
    assert "See the" not in _text(_card([]))
    # How sure it is waits in the fold, closed.
    assert card.index("About these numbers") < card.index("Very likely.")
    assert '<details class="abt"><summary>' in _card(["3"])


def test_a_corner_with_too_few_crashes_says_so_in_place_of_the_comparison() -> None:
    card = _text(_card(["2", "3"], {"f": True}))
    assert "1 was serious, none fatal. Too few to be sure." in card
    assert "Similar corners about" not in card and "This corner" not in card


def test_a_corner_kept_for_its_school_routes_says_how_many_students_pass_it() -> None:
    # CP-01: the card left out why such a corner stays on the list.
    said = ranking.school_words(375)
    w = f"2 bike crashes recorded. Only 2 crashes: too few to be sure. {said}."
    card = _text(_card(["3", "3"], {"f": True, "sd": 375, "w": w}))
    assert card.count("375") == 1 and card.index("375") < card.index("See the 2 crashes")


def test_a_corner_with_no_crash_still_has_a_place_for_route_buttons() -> None:
    assert re.search(r'<div class="go" data-go="[^"]+"></div>', _card([]))  # CP-02
    assert ".card .go:empty{display:none}" in TEMPLATE


def test_an_injury_not_known_is_not_called_minor() -> None:
    # CP-03: neither no code at all nor "injured, degree not known" (5) is a slight injury.
    one = _text(_card(["0"]))
    assert "One crash has no injury level recorded (1 of 1)." in one and "not serious" not in one
    some = _text(_card(["2", "0", "0"]))
    assert "1 was serious. Some crashes have no injury level recorded (2 of 3)." in some
    assert "none fatal" not in some
    raw = (Path(walking.__file__).parent / "movement_map.html").read_text()
    assert '/*?injured*/||r.sv==="5"/*/injured*/' in raw


def test_the_shared_sheet_drops_the_last_cards_escape() -> None:
    # CP-04: a card opened by a tap after one opened by keyboard was closed by the first's.
    unseat = TEMPLATE[TEMPLATE.index("unseat=p=>") : TEMPLATE.index("function seatCard(")]
    assert "b.onkeydown=null;" in unseat


def test_the_most_common_kind_is_a_sentence_and_not_the_reports_phrase() -> None:
    kind = RIGHT_TURN
    card = _text(_card(["3", "3"], {"p": [2, 2, kind], "m": conflict_clause(kind)}))
    assert f"Most common: {conflict_clause(kind)} (2 of 2)." in card
    assert "; " not in card


@pytest.mark.parametrize(
    ("kind", "says"),
    [
        (
            f"{walking.DRIVER['left turn']}; {walking.ACTION['B']}",
            "a driver was turning left and a person was crossing in the crosswalk",
        ),
    ],
)
def test_a_walking_kind_is_a_sentence_too(kind: str, says: str) -> None:
    said = walking.clause(kind)
    assert ";" not in said and "hit" not in said.split()
    assert said == says


def test_a_risky_card_has_one_estimate_and_its_wider_rank_in_the_fold() -> None:
    circles = {"y": "2019–2024", "u": "per 10 years", "c": [], "l": []}
    ranked = [{"r": 4, "c": 1, "n": "A / B", **HERE, "w": "why", "e": 7.6}]
    card = _text(
        _node(
            _page_script(
                [_crash(34.05, -118.05, sv="3", si=7)], sites=[SITE], ranked=ranked, circles=circles
            ),
            "console.log(JSON.stringify(riskPop('A / B',7.6,RANKED[0],34.05,-118.05)));",
        )
    )
    assert "Risky, #1 of 1 Rank 1 of 1 1 bike crash" in card
    assert "Our estimate: about 8 bike crashes per 10 years." in card
    assert card.index("About these numbers") < card.index("Number 4 in the wider area.")
    assert "This corner" not in card


def test_a_name_from_the_street_data_is_escaped() -> None:
    card = _card(["3"], {"n": "O'Farrell <b> & Co / Å"})
    assert (
        "O'Farrell &lt;b&gt; &amp; Co / Å" in card or "O&#39;Farrell &lt;b&gt; &amp; Co / Å" in card
    )


def test_the_card_is_placed_by_the_page_and_put_back_when_it_closes() -> None:
    """Leaflet's own panning stays off (it measured the card before the map had settled and
    cut the first one picked), and paper never has the sheet."""
    assert "const CARDED={card:true,autoPan:false};" in TEMPLATE
    assert TEMPLATE.count(",CARDED).addTo(") == 2
    assert json.dumps("carded")[1:-1] in TEMPLATE
    assert "body.carded:not(.printing) #card{display:block" in TEMPLATE
    assert "body.carded #card" not in TEMPLATE
