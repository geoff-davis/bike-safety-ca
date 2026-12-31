"""The crash map page in more than one language, in one file with a toggle.

The stand-in language writes every letter of the English as a Cyrillic one, so that any Latin
word left on the page is a piece of English that no table was asked for.
"""

from __future__ import annotations

import itertools
import json
import re
from dataclasses import replace
from importlib import resources
from pathlib import Path
from typing import Any

import pandas as pd
import pytest
from test_movement_page import NODE, _crash, _node
from test_other_place import CONFIG, WANTED, _built
from test_other_place import PLACE as ELSEWHERE

from bike_safety_ca.report import movement, ranking, walking, words
from bike_safety_ca.report.places import CALIFORNIA, Place

KEEP = re.compile(r"(<[^>]*>|/\*[A-Z_]+\*/|&\w+;|\{\d+\})")
TEMPLATE = resources.files("bike_safety_ca.report").joinpath("movement_map.html").read_text()
# The translated table is Finnish, so for driving on the right.
PLACE = replace(ELSEWHERE, drives_on_left=False)
DATA_WORDS = [
    *("bicycle", "car or truck", "motorcycle", "pedestrian", "bus or other", "fatal"),
    *("daylight", "dusk or dawn", "dark, street lights", "dark, no street lights"),
    *("dark, street lights not working", "not stated", "Other / unknown", WANTED, "head-on"),
    *("traffic lights", "cycle path", "Madeup", "whole area"),
    *(PLACE.credit, PLACE.short_credit),
]


def _said(english: str) -> str:
    parts = KEEP.split(english)
    return "".join(p if i % 2 else re.sub("[A-Za-z]", "ж", p) for i, p in enumerate(parts))


def _language(place: Place) -> words.Language:
    fi = json.loads(resources.files("bike_safety_ca.report").joinpath("words/fi.json").read_text())
    own = movement.for_place(TEMPLATE, place, own=True)
    asked = [*words.pieces(own), *fi["page"]]
    return words.Language(
        "fi",
        "Suomi",
        "fi-FI",
        tuple(f"жж{i}" for i in range(12)),
        "ж {h}",
        ", ж {month}",
        "{age} ж",
        {**{piece: _said(piece) for piece in asked}, "en-US": "fi-FI"},
        {},
        {sentence: _said(sentence) for sentence in fi["sentences"]},
    )


@pytest.fixture
def both(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> dict[str, str]:
    place = replace(
        PLACE,
        severity={"1": "fatal"},
        calm=True,
        languages=("fi", "en"),
        words={"fi": {word: _said(word) for word in DATA_WORDS}},
    )
    monkeypatch.setattr(words, "load", lambda code: _language(place))
    page = _built(tmp_path / "map.html", place)
    held = re.search(r"const pages=(\{.*\}),first=\"en\";", page)
    assert held and page.count("</script>") == 1
    return json.loads(held[1])


def _script(page: str) -> str:
    return page[page.rindex("<script>") + len("<script>") : page.rindex("</script>")]


def _inner(page: str) -> str:
    return _script(page).removeprefix("(()=>{").removesuffix("\n})();")


@pytest.mark.skipif(NODE is None, reason="needs node")
def test_no_english_is_left_on_the_page(both: dict[str, str]) -> None:
    found = _node(
        _inner(both["fi"]),
        "const out=[];for(const z of [14,15,18]){T_.view(z);T_.count();out.push(T_.panel(),T_.key(),"
        "document.title||'',byId('count').textContent||'');}"
        "const here=DATA.filter(r=>r.si!==null);out.push(...DATA.map(popup),sitePopup(SITE[here[0].si],here),"
        "timeline(here,TIMELINE,sevc,edge),calmNote(),...Object.values(TIPS));"
        # A corner's card on each list: its count since a year, its estimate and its shared kind.
        "const s=SITE[here[0].si],k={c:1,r:1,n:s.n,lat:s.lat,lon:s.lon,o:3,t:2.4,x:1,e:2.3,w:'',wl:[],p:[2,3,here[0].pk]};"
        "const cards=[riskPop(k.n,2.3,k,k.lat,k.lon),unPop(k)];if(!cards.every(c=>/class=.big.>.*\\d{4}/.test(c)))throw Error(cards);out.push(...cards);"
        "console.log(JSON.stringify(out.map(String)));",
    )
    body = both["fi"][both["fi"].index("<body") : both["fi"].rindex("<script>")]
    names = {"Suomi", "English", "Långa", "gatan", "Kirkkokatu", "OpenStreetMap", "ODbL"}
    names |= {"github", "com", "geoff", "davis", "bike", "safety", "ca", "safercorners", "org"}
    names |= {
        "es",
        "is",
        "are",
        "was",
        "were",
    }  # plurals, in the values that a translation leaves out
    left = set()
    for text in [body, *found]:
        said = " ".join(re.findall(r'(?:aria-label|title|placeholder)="([^"]*)"', text))
        bare = re.sub(r"&\w+;", " ", re.sub(r"<[^>]*>", " ", text)) + " " + said
        left |= (
            set(re.findall(r"[^\W\d_]*[A-Za-zÅåÄäÖö]{2,}[^\W\d_]*", re.sub("(?<=ж)es", "", bare)))
            - names
        )
    assert left == set(), [
        t[max(0, t.find(w) - 80) : t.find(w) + 30] for w in left for t in found if w in t
    ]


def test_a_risky_corner_s_kind_of_crash_is_translated() -> None:
    data = words.Data({WANTED: "жж"}, _language(PLACE))
    corner = {"n": "Ash", "wl": [], "p": [2, 3, WANTED]}
    assert data.ranked([corner])[0]["p"] == [2, 3, "жж"]
    assert "p" not in data.ranked([{"n": "Ash", "wl": []}])[0]


@pytest.mark.skipif(NODE is None, reason="needs node")
def test_a_place_that_records_deaths_alone_says_nothing_of_other_injuries(
    both: dict[str, str],
) -> None:
    said = _node(
        _inner(both["en"]),
        "console.log(JSON.stringify([['5','2'],['1','5']].map(v=>howBad(v.map(sv=>({sv}))))));",
    )
    assert said == ["None fatal.", "1 was fatal."]


def test_the_english_page_is_the_english_place_s(both: dict[str, str]) -> None:
    assert '<html lang="en">' in both["en"] and '<html lang="fi">' in both["fi"]
    assert 'lang="fi" aria-pressed="true">Suomi<' in both["fi"]
    assert 'lang="fi" aria-pressed="false">Suomi<' in both["en"]
    assert WANTED in both["en"] and "Recorded crashes" in both["en"]


def test_a_missing_word_stops_the_build(monkeypatch: pytest.MonkeyPatch) -> None:
    language = _language(PLACE)
    less = replace(language, words={k: v for k, v in language.words.items() if k != "Copy link"})
    with pytest.raises(ValueError, match="1 pieces .* no translation: 'Copy link'"):
        words.translated(movement.for_place(TEMPLATE, PLACE, own=True), less)
    data = words.Data({}, language)
    assert data(WANTED) == WANTED
    with pytest.raises(ValueError, match=WANTED):
        data.done()


@pytest.mark.parametrize("place", [PLACE, CALIFORNIA])
def test_reading_the_page_changes_nothing(place: Place) -> None:
    page = movement.for_place(TEMPLATE, place)
    assert words.rewrite(page, lambda piece: None) == page


def test_a_translation_moves_its_values_and_may_choose_by_number() -> None:
    page = (
        '<title>A b</title><link><body><script>x=`${num(n)} bike crash${n===1?"":"es"}`;</script>'
    )
    table: dict[str, Any] = {"A b": "Å", "{1} bike crash{2}": "{1} {1?kolari|kolaria}"}
    language = replace(_language(PLACE), words=table)
    said = 'x=`${num(n)} ${String(num(n))==="1"?"kolari":"kolaria"}`;'
    assert said in words.translated(page, language)
    for wrong in ("{3} kolaria", "kolari`", "${x}", "<b>kolari</b>"):
        with pytest.raises(ValueError, match="translation"):
            words.translated(page, replace(language, words=table | {"{1} bike crash{2}": wrong}))


@pytest.mark.skipif(NODE is None, reason="needs node")
def test_the_file_opens_in_the_reader_s_language() -> None:
    page = words.together(dict.fromkeys(("fi", "en"), "<script>1</script>"), "Madeup")
    page = page.replace("(()=\\u003e", "(()=>")
    run = """
const at=(kept,langs)=>{let wrote=0,last="";const window={},addEventListener=(name,f)=>f(),document={open(){},write(t){wrote++;last=t;},close(){}},
 navigator={languages:langs},localStorage={getItem(){if(kept===null)throw Error("refused");return kept;},setItem(k,v){if(kept===null)throw Error("refused");kept=v;}};
 new Function("window","document","navigator","localStorage","addEventListener",SRC)(window,document,navigator,localStorage,addEventListener);
 const first=window.MAPLANG.code;window.MAPLANG.go(first==="fi"?"en":"fi",{hash:"#1,2,3"});
 return [first,window.MAPLANG.code,window.MAPLANG.at.hash,wrote,kept];};
console.log(JSON.stringify([at("",["fi-FI","en"]),at("",["sv","en-GB","fi"]),at("",["sv"]),at("fi",["en"]),at(null,["fi"]),at("de",["fi"])]));
"""
    import subprocess

    assert NODE
    out = subprocess.run(
        [NODE, "-"],
        input=f"const SRC={json.dumps(_script(page))};" + run,
        capture_output=True,
        text=True,
        check=True,
    )
    found = json.loads(out.stdout)
    assert [f[0] for f in found] == ["fi", "en", "en", "fi", "fi", "fi"]
    assert [f[1] for f in found] == ["en", "fi", "fi", "en", "en", "en"]
    assert all(f[2:4] == ["#1,2,3", 2] for f in found)
    assert [f[4] for f in found] == ["en", "fi", "fi", "en", None, "en"]


def test_the_finnish_table_has_every_piece_and_no_other() -> None:
    fi = json.loads(resources.files("bike_safety_ca.report").joinpath("words/fi.json").read_text())
    place = replace(PLACE, severity={"1": "fatal"}, calm=True, languages=("fi", "en"))
    tried = replace(place, experimental=True, experimental_page="https://example.org/")
    # A city's one map; and the two of a city with a walking map, which is worded as it is drawn.
    alone = movement.for_place(TEMPLATE, place, own=True)
    biking = movement.for_place(TEMPLATE, tried, own=True, switch=True)
    walks = movement.for_place(TEMPLATE, tried, own=True, switch=True, walking=True)
    pages = (alone, biking, walking.reword(walks))
    assert set(fi["page"]) == {piece for page in pages for piece in words.pieces(page)}


def _finnish(sentence: str) -> str:
    data = words.Data({}, words.load("fi"))
    said = data.sentence(sentence)
    data.done()
    return said


def test_every_sentence_of_the_ranking_is_said_in_finnish() -> None:
    roads = ["Major arterial", "Arterial", "Collector", "Local"]
    asked: set[str] = {ranking.unit(None), ranking.unit((2015, 2024)), "2015–2024"}
    for years in ((2015, 2024), (2013, 2024)):
        for major, minor in itertools.product(roads, [*roads, None]):
            for bikes, cars, expected in ((0, 1, 0.02), (1, 0, 2.31), (12, 40, 3.0)):
                row = pd.Series(
                    {
                        "major": major,
                        "minor": minor,
                        "observed_bike_crashes": bikes,
                        "car_crashes": cars,
                        "expected_bike_crashes": expected,
                    }
                )
                asked |= set(ranking.why_lines(row, years, same=True))
        for bikes, chance, usual in itertools.product((2, 7), (0.85, 0.999), (0.01, 1.24)):
            row = pd.Series(
                {
                    "observed_bike_crashes": bikes,
                    "background_bike_crashes": usual,
                    "chance_above_background": chance,
                }
            )
            asked.add(ranking.stands_out(row, years))
    english = re.compile(r"\b(?:the|and|bike|crash|crashes|about|under|over|years|roads?)\b")
    for sentence in asked:
        said = _finnish(sentence)
        assert not english.search(said) and "{" not in said, (sentence, said)
        # Every figure is still there, with the decimal comma.
        figures = re.findall(r"\d+(?:\.\d+)?", sentence)
        found = re.findall(r"\d+(?:,\d+)?", said)
        assert sorted(f.replace(".", ",") for f in figures) == sorted(found) or (
            len(set(figures)) == len(set(found)) and "Only" in sentence
        ), (sentence, said)


def test_a_sentence_the_table_lacks_stops_the_build() -> None:
    with pytest.raises(ValueError, match="A sentence nobody wrote"):
        _finnish("A sentence nobody wrote.")


def test_the_finnish_page_builds_with_its_own_table(tmp_path: Path) -> None:
    place = replace(
        PLACE,
        severity={"1": "fatal"},
        calm=True,
        languages=("fi", "en"),
        words={"fi": {word: _said(word) for word in DATA_WORDS}},
    )
    page = _built(tmp_path / "map.html", place)
    held = re.search(r"const pages=(\{.*\}),first=\"en\";", page)
    assert held
    fi = json.loads(held[1])["fi"]
    assert ">Kirjatut onnettomuudet<" in fi and ">Recorded crashes<" not in fi
    # Decimals and the numbers' separators are the language's.
    assert 'toLocaleString("en-US"' not in fi and 'toLocaleString("fi-FI"' in fi
    if NODE:
        shown = _node(_inner(fi), "console.log(JSON.stringify([figure(1.24),figure(.01),one(3)]));")
        assert shown == ["1,2", "alle 0,1", "3,0"]


def _pages(said: dict[str, str], **more: Any) -> dict[str, str]:
    """A small map in Finnish and English, with two kinds of crash and ``more`` for the page."""
    where = {"lat": 34.05, "lon": -118.05}
    sites = [{"i": 0, "n": "Corner", **where}]
    rows = [
        _crash(si=0, sv=sv, k=f"a{i}", pk=pk, **where)
        for i, (sv, pk) in enumerate([("1", "Turn"), ("", "Fall"), ("", "Turn")])
    ]
    table = {word: _said(word) for word in [*DATA_WORDS, "la", "sideswipe", "Improper turning"]}
    table |= {CONFIG.city: "Kaupunki", "Turn": "Käännös", "Fall": "Kaatuminen", **said}
    place = replace(
        PLACE, severity={"1": "fatal"}, calm=True, languages=("fi", "en"), words={"fi": table}
    )
    page = movement.page(
        rows, {k: [] for k in "MTLSP"}, [], CONFIG, (34.05, -118.05), sites, location=place, **more
    )
    held = re.search(r"const pages=(\{.*\}),first=\"en\";", page)
    assert held
    return json.loads(held[1])


def test_what_else_the_page_is_given_is_translated_or_stops_the_build() -> None:
    # ML-01: warnings, street changes, changed corners and street notes stayed English.
    at = {"lat": 34.05, "lon": -118.05, "n": "Corner"}
    more: dict[str, Any] = {
        "warnings": ["Report gap."],
        "events": [[34.05, -118.05, "2021-05", None, "New crossing", None]],
        "changed": [{**at, "s": "watching", "t": "Changed: New crossing."}],
        "kinds": [{**at, "k": "Turn"}],
    }
    said = {
        "Report gap.": "Puute kirjauksissa.",
        "New crossing": "Uusi suojatie",
        "Changed: New crossing.": "Muutettu: uusi suojatie.",
    }
    fi = _pages(said, **more)["fi"]
    assert not [english for english in said if english in fi]
    assert all(own in fi for own in said.values())
    for english in said:
        with pytest.raises(ValueError, match=re.escape(english)):
            _pages({k: v for k, v in said.items() if k != english}, **more)
    if NODE:
        run = "timeline(DATA,TIMELINE,sevc,edge,[['','','2021-05',null,'Uusi suojatie','https://a.example']])"
        text = _node(_inner(fi), f"console.log(JSON.stringify([{run}]));")[0]
        assert "toukokuu 2021: Uusi suojatie" in text
        assert "Tietolähteet: julkiset asiakirjat ja paikallistuntemus" in text
        assert ">lähde</a>" in text and "source" not in text
    note = {"y": "2015–2024", "c": [{"w": "10 vuodessa", "sn": ["Long Street", "A note.", ""]}]}
    data = words.Data({"A note.": "Huomautus.", "10 vuodessa": "x"}, words.load("fi"))
    assert data.kinds(note)["c"][0]["sn"] == ["Long Street", "Huomautus.", ""]
    data.done()


@pytest.mark.skipif(NODE is None, reason="needs node")
def test_a_picked_kind_has_the_same_address_in_every_language() -> None:
    # ML-04: the address held the translated kind, which the other language did not know.
    for code, own in (("fi", "Käännös"), ("en", "Turn")):
        script = _inner(_pages({})[code])
        come = "globalThis.MAPLANG=window.MAPLANG={code:'',at:{search:'?pattern=Turn',hash:''},go(){}};"
        out = "console.log(JSON.stringify([hi,state().find(([k])=>k==='pattern')]));"
        assert _node(come, script, out) == [own, ["pattern", "Turn"]]


def test_two_kinds_of_crash_may_not_share_a_word() -> None:
    # ML-04, round 2: "Turn" and "Fall" under one word were one kind in Finnish and two in
    # English, so a shared link picked other crashes in each.
    with pytest.raises(ValueError, match="'Fall' and 'Turn' are both 'Käännös'"):
        _pages({"Fall": "Käännös"})
