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
