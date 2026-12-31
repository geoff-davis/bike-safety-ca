"""The crash map's pop-ups for the route maps (``site/route_popups.py``), from made-up maps."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest

from bike_safety_ca.site import route_popups as rp

SEV = {
    "1": "fatal",
    "2": "serious injury",
    "3": "other visible injury",
    "4": "complaint of pain",
    "0": "no injury recorded",
}
LIGHT = {"A": "daylight", "C": "dark, street lights"}

# A stand-out corner on the city line, also on the risky list, with a noted change.
ELM = {
    "c": 1,
    "si": 7,
    "n": "Elm Street / Main Street",
    "lat": 37.0,
    "lon": -122.0,
    "x": 2.5,
    "v": True,
    "o": 6,
    "t": 1.2,
    "w": "6 bike crashes recorded in 2015–2024, where a similar intersection would usually"
    " have about 1.2 over those years. Hard to explain by chance.",
    "l": ["Westfield"],
    "p": [3, 6, "car turning left"],
}
# One resting on too few crashes, one of them serious, on school routes.
OAK = {
    "c": 2,
    "si": 8,
    "n": "Oak Avenue / First Street",
    "lat": 37.01,
    "lon": -122.01,
    "x": 0.4,
    "v": False,
    "o": 2,
    "t": 0.3,
    "f": True,
    "sx": "One was serious.",
    "sd": 120,
    "w": "2 bike crashes recorded in 2015–2024, where a similar intersection would usually"
    " have about 0.3 over those years. Only 2 crashes: too few to be sure. One was serious."
    " On school routes used by about 120 students a day (modeled, not counted).",
}
RANKED: list[dict[str, Any]] = [
    {
        "r": 1,
        "c": 1,
        "n": "Pine Road / Main Street",
        "lat": 37.02,
        "lon": -122.02,
        "o": 9,
        "e": 4.2,
        "w": "Busy.",
        "wl": ["A major road meets a connecting street.", "Recorded in 2015–2024: 9."],
    },
    # Ranked 5th in the wider area: the list has a gap, so each head says both.
    {
        "r": 5,
        "c": 2,
        "n": "Elm Street / Main Street",
        "lat": 37.0,
        "lon": -122.0,
        "o": 6,
        "e": 3.0,
        "w": "Also busy.",
        "l": [],
    },
]


def _page(**over: Any) -> str:
    """A crash map's page as ``report/movement_map.html`` writes its data, made up."""
    held: dict[str, Any] = {
        "DATA": [
            # Two at Elm Street, one after dark; a third in the wider area, not the city's.
            {"si": 7, "lat": 37.0, "lon": -122.0, "la": True, "y": 2016, "sv": "2", "lt": "A"},
            {"si": 7, "lat": 37.0, "lon": -122.0, "la": True, "y": 2021, "sv": "4", "lt": "C"},
            {"si": 7, "lat": 37.0, "lon": -122.0, "la": False, "y": 2023, "sv": "1"},
            # One away from any intersection, with a party the route map is not given.
            {
                "si": None,
                "lat": 37.005,
                "lon": -122.005,
                "la": True,
                "y": 2019,
                "ym": "Mar 2019",
                "h": 15,
                "com": True,
                "sv": "3",
                "lt": "A",
                "k": "case 1/2",
                "st": "Main Street",
                "p": [{"k": "bicycle", "a": "Made-up rider"}],
            },
        ],
        "RANKED": RANKED,
        "SAID": {"broadside": "a car hit the cyclist's side"},
        "KINDS": [
            {
                "c": 1,
                "lat": 37.0,
                "lon": -122.0,
                "k": "broadside",
                "x": 4,
                "of": 6,
                "y": "2015–2024",
                "pc": 20,
            }
        ],
        "CIRCLES": {
            "y": "2015–2024",
            "u": "per 10 years",
            "c": [[37.02, -122.02, 4.2, "Pine Road / Main Street"], [37.03, -122.03, 0.25, "Ash"]],
            "l": [[37.03, -122.03, ["Eastfield", "Westfield"]]],
        },
        "UNUSUAL": {"y": "2015–2024", "c": [ELM, OAK]},
        "CHANGED": [
            {
                "lat": 37.0,
                "lon": -122.0,
                "n": ELM["n"],
                "s": "noted",
                "m": "2022-05",
                "t": "Paint.",
            },
            {
                "lat": 37.02,
                "lon": -122.02,
                "n": "Pine",
                "s": "risky",
                "m": "2025-01",
                "t": "Bollards.",
            },
            {
                "lat": 37.04,
                "lon": -122.04,
                "n": "Birch",
                "s": "watching",
                "m": "2025-08",
                "t": "Curbs.",
            },
            {"lat": 37.0, "lon": -122.0, "n": ELM["n"], "s": "watching", "m": "2025-08", "t": "x"},
        ],
        "SITES": [{"i": 7, "lat": 37.0, "lon": -122.0, "n": "Elm Street / Main Street", "w": []}],
        "SEV": SEV,
        "LIGHT": LIGHT,
        "DARK": ["C", "D", "E"],
        "MARGIN": None,
    } | over
    data = "".join(f"const {name}={json.dumps(value)};" for name, value in held.items())
    return (
        f"<html><body><script>{data}"
        "const LINE_IS_CITY=true,CITYLINE=[[36.9,-122.1,36.9,-121.9,37.1,-121.9,37.1,-122.1]];"
        'const rkLayer=L_.layerGroup(),CITY="Exampleton &amp; Co";</script></body></html>'
    )


def _made(**over: Any) -> dict[str, Any]:
    made = rp.popups(_page(**over))
    assert made is not None
    return made


def test_a_stand_out_corner_says_what_its_crash_map_pop_up_says() -> None:
    made = _made()
    assert made["format"] == rp.FORMAT and made["link_words"] == "See this on the crash map"
    assert made["crash_map"] == "crash-map.html" and made["per"] == "per 10 years"
    elm, oak = made["standout"][:2]
    assert elm == {
        "at": [37.0, -122.0],
        "kind": "standout",
        "tier": "very",
        "x": 2.5,
        "head": "More crashes than similar intersections, 1 of 2",
        "title": "Elm Street / Main Street",
        "tag": "On the boundary with Westfield",
        "lines": [
            ELM["w"],
            "✓ Paint.",
            "3 of its 6 bike crashes on this map: car turning left.",
            "Also rank 2 among the risky intersections.",
            "One kind of crash is unusually common here: a car hit the cyclist's side. That is"
            " 4 of its 6 bike crashes in"
            " 2015–2024 whose movements are recorded. At the city's other intersections 20% are"
            " of this kind.",
        ],
        "link": "crash-map.html?view=unusual&corner=37.00000,-122.00000",
    }
    # Too few to be sure, one serious, on school routes: the crash map's own sentence.
    assert oak["tier"] == "few" and oak["tag"] is None
    assert oak["lines"] == [OAK["w"]]
    assert "Only 2 crashes: too few to be sure. One was serious." in oak["lines"][0]


def test_a_changed_corner_still_watched_says_so_and_opens_where_the_map_can() -> None:
    watched = [e for e in _made()["standout"] if e["kind"] == "changed"]
    birch, elm = watched
    assert birch["head"] == "Changed corner, still watching" and birch["lines"] == ["Curbs."]
    # The crash map has no mark or crash at Birch: it opens close on the place.
    assert birch["link"] == "crash-map.html#37.04000,-122.04000,18"
    assert elm["link"] == "crash-map.html?corner=37.00000,-122.00000&open=1"


def test_risky_corners_say_their_rank_or_their_expected_crashes() -> None:
    pine, ash, elm = _made()["risky"]
    assert pine["head"] == "Rank 1 of the model's top 2 · 1 in the wider area"
    assert pine["rank"] == 1 and pine["e"] == 4.2
    assert pine["lines"] == [*RANKED[0]["wl"], "Bollards."]
    assert pine["link"] == "crash-map.html?view=risk&corner=37.02000,-122.02000"
    # Off the list: its expected crashes, rounded as JavaScript rounds (0.25 to 0.3).
    assert ash["head"] is None and ash["rank"] is None
    assert ash["lines"] == [
        "Our estimate for this intersection: about 0.3 bike crashes per 10 years."
    ]
    assert ash["tag"] == "On the boundary with Eastfield and Westfield"
    # A listed corner below the circles' floor still has its mark; an empty list of
    # neighbours is still a corner on the line.
    assert elm["head"] == "Rank 2 of the model's top 2 · 5 in the wider area"
    assert elm["lines"] == ["Also busy."] and elm["tag"] == "On the city boundary"


def test_a_map_with_no_risky_list_has_no_risky_marks() -> None:
    # Without a risky list (``RANKED``) the crash map's ``view=risk`` does not open its
    # risky view, so no risky mark's link could (RMP-01).
    made = _made(RANKED=[])
    assert made["risky"] == []
    assert len(made["crashes"][0]["more"]) == 1  # the stand-out line, no risky rank


def test_a_rank_with_no_estimate_gives_the_rank_alone() -> None:
    made = _made(RANKED=[{**k, "e": None} for k in RANKED])
    assert made["crashes"][0]["more"][1] == "Risky intersection, rank 2."


def test_an_intersection_s_crashes_are_the_city_s_as_the_crash_map_opens() -> None:
    site, alone = _made()["crashes"]
    assert site["title"] == "Elm Street / Main Street" and site["n"] == 2
    # The crash in the wider area is left out, as the crash map's Area starts on the city.
    assert site["lines"] == [
        "2 bike crashes, 2016–2021; 1 after dark",
        "complaint of pain: 1; serious injury: 1",
    ]
    assert site["worst"] == "serious injury" and site["table"] == []
    assert site["more"][0]["lead"] == "More crashes than similar intersections, number 1:"
    assert site["more"][1] == {
        "lead": "Risky intersection, rank 2.",
        "text": "Our estimate for this intersection: about 3.0 bike crashes per 10 years.",
    }
    assert site["link"] == "crash-map.html?corner=37.00000,-122.00000&open=1"
    # A crash away from an intersection: its heading, when and the worst injury, no more.
    assert alone["title"] == "Main Street" and alone["n"] == 1
    assert alone["lines"] == [
        "Mar 2019, 3 pm (school commute hours)",
        "Worst injury: other visible injury; daylight",
    ]
    assert alone["link"] == "crash-map.html?crash=case%201%2F2"
    assert "Made-up rider" not in json.dumps(_made())


def test_a_crash_beyond_the_city_line_in_the_margin_says_so() -> None:
    row = {
        "si": None,
        "lat": 37.2,
        "lon": -122.0,
        "la": True,
        "y": 2020,
        "ym": "Jan 2020",
        "h": None,
    }
    made = _made(DATA=[row], MARGIN=150)
    assert made["crashes"][0]["lines"] == [
        "Outside the Exampleton & Co city boundary, within about 490 feet (150 m) of it.",
        "Jan 2020, hour not stated",
        "Worst injury not stated",
    ]
    assert made["crashes"][0]["link"] == "crash-map.html#37.20000,-122.00000,18"
    # Inside the line, or with no margin, nothing is said.
    assert (
        _made(DATA=[row | {"lat": 37.0}], MARGIN=150)["crashes"][0]["lines"][0]
        == "Jan 2020, hour not stated"
    )
    assert _made(DATA=[row])["crashes"][0]["lines"][0] == "Jan 2020, hour not stated"


def test_an_intersection_s_patterns_are_its_three_most_common() -> None:
    rows = [
        {"si": 7, "lat": 37.0, "lon": -122.0, "la": True, "y": 2020, "pk": pk}
        for pk in ["b", "a", "c", "b", "d", "a", ""]
    ]
    site = _made(DATA=rows)["crashes"][0]
    # The most first, a tie by name; a crash with no pattern is not counted.
    assert site["table"] == [[2, "a"], [2, "b"], [1, "c"]]
    assert site["lines"] == ["7 bike crashes, 2020"] and site["worst"] is None


def test_figures_are_written_as_the_crash_map_writes_them() -> None:
    assert rp.key(34.015625, -118.4) == "34.01563,-118.40000"
    assert rp.figure(0.04) == "under 0.1" and rp.about(0.04) == "under 0.1"
    assert rp.about(2.25) == "about 2.3" and rp.figure(None) == "–"
    assert rp.feet(0) == "0 feet (0 m)" and rp.feet(1000) == "about 3,300 feet (1000 m)"
    assert rp.hour({"h": 0}) == "12 am" and rp.hour({"h": 12}) == "12 pm"


def test_a_page_that_is_not_a_crash_map_gives_none_and_leaves_no_file(tmp_path: Path) -> None:
    page = tmp_path / "crash-map.html"
    page.write_text(_page())
    written = rp.write(page)
    assert written == tmp_path / rp.FILE and json.loads(written.read_text())["standout"]
    page.write_text("<html><body><script>const DATA=[];</script></body></html>")
    assert rp.write(page) is None and not (tmp_path / rp.FILE).exists()


def _walking(**over: Any) -> str:
    """The same made-up map as a walking map writes it."""
    return (
        _page(**over)
        .replace("bike crash", "pedestrian crash")
        .replace("<script>", '<script>const BWHERE="walking";', 1)
    )


def test_a_walking_map_s_file_has_the_biking_one_s_form_in_its_own_words() -> None:
    bike, walk = _made(), rp.popups(_walking())
    assert walk is not None
    said = json.dumps(walk)
    assert "bike crash" not in said and "pedestrian crash" in said
    assert "crash-map.html" not in said and walk["crash_map"] == "crash-map-walking.html"

    def as_biking(text: str) -> Any:
        return json.loads(
            text.replace("pedestrian crash", "bike crash").replace(
                "crash-map-walking.html", "crash-map.html"
            )
        )

    # Nothing else differs: every key, number, kind and tier, the watched corner included.
    assert as_biking(said) == bike
    assert [m["kind"] for m in walk["standout"]].count("changed") == 2  # both watched ones


def test_each_map_writes_its_own_file_and_no_other_one_s(tmp_path: Path) -> None:
    (tmp_path / rp.CRASH_MAP).write_text(_page())
    (tmp_path / rp.WALKING_MAP).write_text(_walking())
    first = rp.write(tmp_path / rp.CRASH_MAP)
    assert first == tmp_path / "crash-map-popups.json"
    before = first.read_bytes()
    second = rp.write(tmp_path / rp.WALKING_MAP, "walking")
    assert second == tmp_path / "crash-map-popups-walking.json"
    assert first.read_bytes() == before
    with pytest.raises(ValueError, match="not a biking map"):
        rp.write(tmp_path / rp.WALKING_MAP)
    with pytest.raises(ValueError, match="not a walking map"):
        rp.write(tmp_path / rp.CRASH_MAP, "walking")


def test_the_short_lists_are_the_map_s_listed_corners_in_order(tmp_path: Path) -> None:
    # Given out of order; Elm is on the city line, with six crashes on record but only two
    # inside the city, which is all that the pop-up of its recorded crashes counts.
    text = _page(UNUSUAL={"y": "2015–2024", "c": [OAK, ELM]})
    (tmp_path / rp.CRASH_MAP).write_text(text)
    pages = {"37.000000,-122.000000": "corner/elm/index.html"}
    # No list before the maps' own files, as for a page that is not a crash map.
    assert rp.write_lists(tmp_path, pages) is None
    rp.write(tmp_path / rp.CRASH_MAP)
    written = rp.write_lists(tmp_path, pages)
    assert written == tmp_path / "crash-map-lists.json"
    made = json.loads(written.read_text())
    assert list(made) == ["format", "biking", "walking"] and made["format"] == 1
    assert made["biking"]["years"] == "2015–2024"
    assert made["biking"]["standout"] == [
        {
            "at": [37.0, -122.0],
            "title": "Elm Street / Main Street",
            "n": 6,
            "few": False,
            "page": "corner/elm/index.html",
        },
        {
            "at": [37.01, -122.01],
            "title": "Oak Avenue / First Street",
            "n": 2,
            "few": True,
            "page": None,
        },
    ]
    full = rp.popups(text)
    assert full is not None
    assert [m["n"] for m in full["crashes"] if m["at"] == [37.0, -122.0]] == [2]
    # The watched corner is on no list, and only ranked circles are on the risky one.
    ranked = [m for m in full["risky"] if m["rank"] is not None]
    assert [(k["at"], k["title"], k["rank"]) for k in made["biking"]["risky"]] == [
        (m["at"], m["title"], m["rank"]) for m in sorted(ranked, key=lambda m: m["rank"])
    ]
    # There is no walking map here: its lists are empty, never missing.
    assert made["walking"] == {"years": "", "standout": [], "risky": []}


def test_a_map_with_one_list_missing_gives_an_empty_one(tmp_path: Path) -> None:
    (tmp_path / rp.CRASH_MAP).write_text(_page(UNUSUAL={"y": "", "c": []}))
    (tmp_path / rp.WALKING_MAP).write_text(_walking(RANKED=[]))
    rp.write(tmp_path / rp.CRASH_MAP)
    written = rp.write_lists(tmp_path, {})
    assert written is not None
    made = json.loads(written.read_text())
    assert made["biking"]["standout"] == [] != made["biking"]["risky"]
    assert made["walking"]["risky"] == [] != made["walking"]["standout"]


def test_both_files_name_the_severities_in_one_order_worst_first() -> None:
    # A route map colours a crash by where its severity stands in this list. A page's own
    # order is another one, and does not matter.
    turned = dict(reversed(SEV.items()))
    for page in (_page(), _page(SEV=turned), _walking(), _walking(SEV=turned)):
        made = rp.popups(page)
        assert made is not None
        assert made["severities"] == [
            "fatal",
            "serious injury",
            "other visible injury",
            "complaint of pain",
            "no injury recorded",
        ]
