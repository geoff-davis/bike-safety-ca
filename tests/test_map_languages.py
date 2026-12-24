"""The crash map page in more than one language, in one file with a toggle.

The stand-in language writes every letter of the English as a Cyrillic one, so that any Latin
word left on the page is a piece of English that no table was asked for.
"""

from __future__ import annotations

import json
import re
from dataclasses import replace
from importlib import resources
from pathlib import Path
from typing import Any

import pytest
from test_movement_page import NODE, _node
from test_other_place import PLACE, WANTED, _built

from bike_safety_ca.report import movement, words
from bike_safety_ca.report.places import CALIFORNIA, Place

KEEP = re.compile(r"(<[^>]*>|/\*[A-Z_]+\*/|&\w+;|\{\d+\})")
TEMPLATE = resources.files("bike_safety_ca.report").joinpath("movement_map.html").read_text()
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
        "console.log(JSON.stringify(out.map(String)));",
    )
    body = both["fi"][both["fi"].index("<body") : both["fi"].rindex("<script>")]
    names = {"Suomi", "English", "Långa", "gatan", "Kirkkokatu", "OpenStreetMap", "ODbL"}
    names |= {"github", "com", "geoff", "davis", "bike", "safety", "ca", "bikesafetyca", "org"}
    names |= {"es", "is", "are"}  # plurals, in the values that a translation leaves out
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
    assert set(fi["page"]) == set(words.pieces(movement.for_place(TEMPLATE, place, own=True)))
