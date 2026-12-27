"""The biking map's own collision diagrams, for a city's corner pages.

The map draws a corner's crashes with its own script, so the drawings are taken from the
map itself: one run of headless Chrome a city, over a copy of the page in a temporary
folder. Nothing is kept, as they are drawn from crash records and are quick to make again.
"""

import json
import logging
import re
import shutil
import subprocess
import tempfile
import urllib.parse
from pathlib import Path
from typing import Any

from bike_safety_ca.hospital import pdf

Spot = tuple[float, float]

# Every corner asked for, drawn at the map's closest zoom, and the answer alone left on the
# page. A corner the map does not have is left out; one that fails is named, not hidden.
_SCRIPT = """
<script>addEventListener("load",()=>{const out=[],failed=[];
for(const [lat,lon] of __SPOTS__){try{
const s=SITES.find(s=>Math.abs(s.lat-lat)<2e-5&&Math.abs(s.lon-lon)<2e-5);if(!s)continue;
map.setView([lat,lon],20,{animate:false});
const rows=DATA.filter(r=>r.si===s.i&&r.y>=__FROM__&&r.y<=__TO__);if(!rows.length)continue;
layout(rows);
out.push([lat,lon,{k:scale(),w:s.w,
g:rows.map(r=>[r.ox||0,r.oy||0,!!r.plan,!!r.nomeet,diagram(r).options.html])}]);
}catch(e){failed.push([lat,lon,String(e)])}}
const said=encodeURIComponent(JSON.stringify({out,failed}));
document.documentElement.innerHTML='<body><pre id="drawn">'+said+'</pre></body>';});</script>
"""
_ANSWER = re.compile(r'<pre id="drawn">([^<]*)</pre>')


def drawn(page: Path, spots: list[Spot], years: tuple[int, int]) -> dict[Spot, dict[str, Any]]:
    """What the map on ``page`` draws at each of ``spots``, for ``corner_parts.diagrams``:
    its crashes in ``years``. Empty, with a warning, when there is no browser or the page
    gives no answer: the corner pages then say the rest without the drawings."""
    text = page.read_text()
    end = text.rfind("</body>")
    if not spots or end < 0 or "function diagram(" not in text:
        return {}
    browser = next((b for name in pdf.BROWSERS if (b := shutil.which(name))), None)
    if browser is None:
        logging.warning("corner pages: no browser, so no crash drawings")
        return {}
    script = (
        _SCRIPT.replace("__SPOTS__", json.dumps([list(s) for s in spots]))
        .replace("__FROM__", str(int(years[0])))
        .replace("__TO__", str(int(years[1])))
    )
    with tempfile.TemporaryDirectory(prefix="chrome-", ignore_cleanup_errors=True) as home:
        copy = Path(home) / "map.html"
        copy.write_text(text[:end] + script + text[end:])
        try:
            said = subprocess.run(
                [
                    browser,
                    "--headless=new",
                    "--disable-gpu",
                    "--no-first-run",
                    f"--user-data-dir={home}/profile",
                    "--window-size=1000,800",
                    "--virtual-time-budget=8000",
                    "--dump-dom",
                    copy.as_uri(),
                ],
                check=True,
                capture_output=True,
                text=True,
                stdin=subprocess.DEVNULL,
                timeout=300,
                env=pdf.chrome_env(home),
            ).stdout
        except (subprocess.SubprocessError, OSError) as error:
            logging.warning("corner pages: %s not drawn: %s", page.name, error)
            return {}
    answer = _ANSWER.search(said)
    if answer is None:
        logging.warning("corner pages: %s gave no crash drawings", page.name)
        return {}
    held = json.loads(urllib.parse.unquote(answer[1]))
    for lat, lon, why in held["failed"]:
        logging.warning("corner pages: crashes at %s, %s not drawn: %s", lat, lon, why)
    return {(lat, lon): found for lat, lon, found in held["out"]}
