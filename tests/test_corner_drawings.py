import logging
import shutil
from pathlib import Path

import pytest

from bike_safety_ca.hospital import pdf
from bike_safety_ca.site import corner_drawings

# A made-up map: only what the drawings are taken from.
MAP = """<html><body><script>
const SITES=[{i:0,lat:37.1,lon:-122.1,w:[[0,6],[90,6]]},{i:1,lat:37.2,lon:-122.2,w:[]}];
const DATA=[{si:0,y:2020,n:"in"},{si:0,y:2012,n:"early"},{si:1,y:2021,n:"<b>other</b>"}];
const map={setView(){}};function scale(){return 4}
function layout(rows){rows.forEach((r,i)=>{r.ox=i;r.plan=true})}
function diagram(r){if(r.n==="bad")throw Error("no");return {options:{html:"<svg>"+r.n+"</svg>"}}}
</script></body></html>"""
# A made-up map that groups an intersection's crashes, as the map does now: two drawn as one,
# one drawn alone, and a count of three more (two left out for room, one that cannot be drawn).
# The second intersection is still a numbered circle.
GROUPED = """<html><body><script>
const SITES=[{i:0,lat:37.1,lon:-122.1,w:[[0,6]]},{i:1,lat:37.2,lon:-122.2,w:[]}];
const DATA=[{si:0,y:2020},{si:0,y:2021},{si:0,y:2012},{si:1,y:2021},{si:1,y:2022}];
const map={setView(){}};function scale(){return 4}
let GROUPS=new Map();
function layout(rows){GROUPS=new Map([[rows[0].si,rows[0].si?[{t:"c",n:rows.length}]:
  [{t:"d",n:rows.length,x:5,y:-7},{t:"d",n:1,x:-3,y:2},{t:"m",n:3,once:2},{t:"f",n:1}]]])}
function diagram(){throw Error("an intersection's crashes are not drawn one by one")}
const icon=(size,anchor,html)=>({options:{icon:{options:{iconSize:size,iconAnchor:anchor,html}}}});
function cornerMarks(si,gs){return [{t:"a",m:icon([0,0],[0,0],"<svg>arrows</svg>")},
  {t:"f",m:icon([20,20],[9,9],"<svg>faint</svg>")},{t:"m",m:icon([32,32],[16,16],"<svg>+3</svg>")},
  ...gs.filter(g=>g.t==="d").map(g=>({t:"d",m:icon([40,40],[20-g.x,20-g.y],"<svg>"+g.n+"</svg>")}))]}
</script></body></html>"""
BROWSER = any(shutil.which(b) for b in pdf.BROWSERS)
A, B = (37.1, -122.1), (37.2, -122.2)


@pytest.mark.skipif(not BROWSER, reason="needs Chrome")
def test_the_maps_own_drawings_are_taken_for_each_corner(tmp_path: Path) -> None:
    page = tmp_path / "map.html"
    page.write_text(MAP)
    found = corner_drawings.drawn(page, [A, B, (37.9, -122.9)], (2015, 2024))
    assert found == {  # the 2012 crash is outside the years; no corner is at the third
        A: {"k": 4, "w": [[0, 6], [90, 6]], "g": [[0, 0, True, False, "<svg>in</svg>"]]},
        B: {"k": 4, "w": [], "g": [[0, 0, True, False, "<svg><b>other</b></svg>"]]},
    }
    assert [p.name for p in tmp_path.iterdir()] == ["map.html"]


@pytest.mark.skipif(not BROWSER, reason="needs Chrome")
def test_grouped_drawings_are_taken_with_their_counts(tmp_path: Path) -> None:
    page = tmp_path / "map.html"
    page.write_text(GROUPED)
    found = corner_drawings.drawn(page, [A, B], (2015, 2024))
    # The arrows and the drawings' dots, each where the map puts it; neither the count of the
    # crashes not drawn nor a faint drawing.  Of the two crashes in the years, both are drawn
    # as one, and that one and the single drawing are counted (3).
    assert found[A] == {
        "k": 4,
        "w": [[0, 6]],
        "drawn": 3,
        "once": 2,
        "aside": 1,
        "many": True,
        "marks": [[0, 0, "<svg>arrows</svg>"], [5, -7, "<svg>2</svg>"], [-3, 2, "<svg>1</svg>"]],
    }
    # An intersection the map still shows as a circle has nothing drawn.
    assert found[B] == {
        "k": 4,
        "w": [],
        "drawn": 0,
        "once": 0,
        "aside": 2,
        "many": False,
        "marks": [],
    }


@pytest.mark.skipif(not BROWSER, reason="needs Chrome")
def test_a_corner_that_fails_is_named_and_the_rest_are_drawn(
    tmp_path: Path, caplog: pytest.LogCaptureFixture
) -> None:
    page = tmp_path / "map.html"
    page.write_text(MAP.replace('n:"in"', 'n:"bad"'))
    with caplog.at_level(logging.WARNING):
        assert set(corner_drawings.drawn(page, [A, B], (2015, 2024))) == {B}
    assert "37.1, -122.1 not drawn" in caplog.text


def test_no_browser_or_no_drawings_on_the_map_gives_none(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
) -> None:
    page = tmp_path / "map.html"
    page.write_text("<html><body>a map with no diagrams</body></html>")
    assert corner_drawings.drawn(page, [A], (2015, 2024)) == {}
    page.write_text(MAP)
    monkeypatch.setattr(pdf, "BROWSERS", ("no-such-browser",))
    with caplog.at_level(logging.WARNING):
        assert corner_drawings.drawn(page, [A], (2015, 2024)) == {}
    assert "no browser" in caplog.text


@pytest.mark.skipif(not BROWSER, reason="needs Chrome")
def test_the_crashes_drawn_at_a_corner_are_told_by_their_patterns(tmp_path: Path) -> None:
    page = tmp_path / "map.html"
    # The map as it is now: two drawings; the counted and the faint are not among them.
    page.write_text(
        """<html><body><script>const SITES=[{i:0,lat:37.1,lon:-122.1},{i:1,lat:37.2,lon:-122.2}];
const DATA=["a","a","b","c"].map((pk,i)=>({si:0,pk,sv:"1234"[i]})).concat({si:1,pk:"a"});let GROUPS,zoom;
const map={setView(at,z){zoom=z}};function diagram(){}function cornerGroups(){}
function layout(rows){GROUPS=new Map(zoom!==19?[]:rows[0].si?[[1,[{t:"c",rs:rows}]]]:
[[0,[{t:"d",rs:rows.slice(0,2)},{t:"d",rs:[rows[2]]},{t:"m",rs:[rows[3]]},{t:"f",rs:[rows[3]]}]]])}
</script></body></html>"""
    )
    assert corner_drawings.kinds(page, [A, B], 19) == {
        A: {
            "grouped": True,
            "box": True,
            "counted": False,
            "onward": False,
            "straight": False,
            "drawn": [["a", "a"], ["b"]],
            "all": [["a", "1"], ["a", "2"], ["b", "3"], ["c", "4"]],
        },
        B: {
            "grouped": True,
            "box": False,
            "counted": True,
            "onward": False,
            "straight": False,
            "drawn": [],
            "all": [["a", ""]],
        },
    }
    # A map from before the groups: each crash whose paths meet is drawn by itself.
    page.write_text(
        """<html><body><script>const SITES=[{i:0,lat:37.1,lon:-122.1}];
const DATA=["a","a","b"].map(pk=>({si:0,pk}));const map={setView(){}};function diagram(){}
function layout(rows){rows.forEach((r,i)=>{r.plan=i?{}:null;r.nomeet=i===2})}
</script></body></html>"""
    )
    said = corner_drawings.kinds(page, [A], 19)[A]
    assert (said["grouped"], said["drawn"]) == (False, [["a"]])


@pytest.mark.skipif(not BROWSER, reason="needs Chrome")
@pytest.mark.parametrize(
    ("move", "path", "after", "said"),
    [
        ("R", "[[0,0],[9,0]]", "[[9,0],[9,9]]", (True, False)),  # cut off, and carried on
        ("R", "[[0,0],[9,0]]", "null", (False, True)),  # cut off, with nothing to say so
        ("R", "[[0,0],[9,0]]", "undefined", (False, True)),  # a map from before the line
        ("L", "[[0,0],[40,0],[40,-40]]", "null", (False, False)),  # its arrow shows the turn
        ("L", "[[0,0],[40,0],[40,-6]]", "null", (False, True)),  # bent only under its head
        ("S", "[[0,0],[9,0]]", "null", (False, False)),  # no turn
    ],
)
def test_a_turn_cut_off_at_the_crash_is_told_from_one_that_shows(
    tmp_path: Path, move: str, path: str, after: str, said: tuple[bool, bool]
) -> None:
    page = tmp_path / "map.html"
    page.write_text(
        f"""<html><body><script>const SITES=[{{i:0,lat:37.1,lon:-122.1}}],p={{m:"{move}"}},rest={after};
const TURN={{R:"R",L:"L"}},plan={{x:0,y:0,paths:new Map([[p,{path}]])}};
if(rest!==undefined)plan.after=new Map([[p,rest]]);
const DATA=[{{si:0,pk:"a",plan}}],map={{setView(){{}}}};let GROUPS;
function diagram(){{}}function cornerGroups(){{}}function heavy(){{return 1}}
function short(a,n){{const [x,y]=a.at(-1),b=a.slice(0,-1),[u,v]=b.at(-1),d=Math.hypot(x-u,y-v);
return d>n?[...b,[x+(u-x)*n/d,y+(v-y)*n/d]]:b}}
function trail(a){{return a}}
function arrowLen(){{return 50}}function badge(){{return 9}}function onward(all){{return all||[]}}
function layout(rows){{GROUPS=new Map([[0,[{{t:"d",n:1,rs:rows}}]]])}}
</script></body></html>"""
    )
    found = corner_drawings.kinds(page, [A], 19)[A]
    assert (found["onward"], found["straight"]) == said


@pytest.mark.skipif(not BROWSER, reason="needs Chrome")
@pytest.mark.parametrize(("other", "seen"), [("[[-60,2],[0,2]]", False), ("[[60,0],[0,0]]", True)])
def test_a_dashed_line_under_another_arrow_does_not_show_the_turn(
    tmp_path: Path, other: str, seen: bool
) -> None:
    page = tmp_path / "map.html"
    page.write_text(
        f"""<html><body><script>const SITES=[{{i:0,lat:37.1,lon:-122.1}}],TURN={{D:"R"}};
const car={{m:"D"}},bike={{m:"B"}},plan={{x:0,y:0,paths:new Map([[bike,{other}],[car,[[0,-50],[0,0]]]]),
after:new Map([[car,[[0,0],[-30,0]]]])}};
const DATA=[{{si:0,pk:"a",plan}}],map={{setView(){{}}}};let GROUPS;
function diagram(){{}}function cornerGroups(){{}}function onward(all){{return all}}
function layout(rows){{GROUPS=new Map([[0,[{{t:"d",n:1,rs:rows}}]]])}}
</script></body></html>"""
    )
    found = corner_drawings.kinds(page, [A], 19)[A]
    assert (found["onward"], found["straight"]) == (seen, not seen)


@pytest.mark.skipif(not BROWSER, reason="needs Chrome")
@pytest.mark.parametrize(
    ("nomeet", "path", "said"),
    [
        ("false", "[[0,0],[46,0]]", True),
        ("true", "[[0,0],[46,0]]", False),  # not drawn
        ("false", "[[0,0],[40,0],[40,-40]]", False),
    ],
)
def test_a_straight_turn_is_told_on_a_map_that_draws_each_crash(
    tmp_path: Path, nomeet: str, path: str, said: bool
) -> None:
    page = tmp_path / "map.html"
    page.write_text(
        f"""<html><body><script>const SITES=[{{i:0,lat:37.1,lon:-122.1}}],TURN={{D:"R"}};
const r=()=>({{si:0,pk:"a",nomeet:{nomeet},plan:{{x:46,y:0,paths:new Map([[{{m:"D"}},{path}]])}}}});
const DATA=[r(),r(),r(),{{si:0,pk:"a",plan:null}}],map={{setView(){{}}}};
function diagram(){{}}function layout(){{}}
</script></body></html>"""
    )
    found = corner_drawings.kinds(page, [A], 19)[A]
    assert (found["onward"], found["straight"]) == (False, said)
    assert len(found["drawn"]) == (0 if nomeet == "true" else 3)
