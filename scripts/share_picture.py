"""Make the picture a shared link shows, ``site/images/share.png``: biking and walking.

    uv run --locked python scripts/share_picture.py [--city berkeley] [--view 37.868,-122.271,13.5]

Needs Chrome or Chromium. The picture (1200 x 630) is a headline beside two crops of one
city's crash maps as they are now, in the folder ``site/cities.yaml`` names: the stand-out
intersections for biking and those for walking, at the same place and zoom. Only what the
published maps draw is in it, and it carries the credits for that. Run it after the maps
are redrawn, look at the picture, check that ``share: alt:`` in ``site/cities.yaml`` still
says what it shows, and commit it. ``--root`` is the folder ``output/`` is in, when it is
not this one.
"""

from __future__ import annotations

import argparse
import base64
import shutil
import tempfile
from html import escape
from pathlib import Path

from PIL import Image

from bike_safety_ca.site import build as site
from bike_safety_ca.site.redraw import MAP, WALKING_MAP

ROOT = Path(__file__).resolve().parents[1]
ASSETS = Path(site.__file__).parent
SIZE = (1200, 630)
MAP_SIZE = (340, 630)  # each of the two
# The page the picture is a photograph of.
CARD = """<!doctype html><html lang="en"><head><meta charset="utf-8"><style>
@font-face{font-family:"Public Sans";font-weight:400 700;src:url("data:font/woff2;base64,%(font)s")}
*{box-sizing:border-box}
body{margin:0;width:1200px;height:630px;display:flex;overflow:hidden;background:#fff;color:#14202b;
 font:24px/1.35 "Public Sans",sans-serif}
.say{width:516px;padding:52px 34px 40px 48px;display:flex;flex-direction:column}
.name{display:flex;align-items:center;gap:18px;font-weight:700;font-size:28px}.name svg{width:52px;height:56px}
h1{font-size:49px;line-height:1.1;margin:44px 0 22px;letter-spacing:-.01em}p{margin:0}
.src{margin-top:auto;font-size:14px;line-height:1.4;color:#55636e}
figure{position:relative;margin:0 0 0 2px;width:340px;height:630px}figure img{display:block;width:340px;height:630px}
figcaption{position:absolute;left:14px;top:14px;padding:5px 16px;border-radius:6px;background:#14202b;color:#fff;
 font-weight:700;font-size:26px}
</style></head><body><div class="say"><div class="name">%(logo)s<span>Bike Safety CA</span></div>
<h1>Where should Bay Area cities make streets safer first?</h1>
<p>Crash maps, risk rankings and corner-by-corner reports for %(cities)d cities.</p>
<p class="src">Crash records: TIMS (UC Berkeley SafeTREC) and CCRS (CHP). Maps: %(city)s intersections
with more crashes than similar ones. Streets, shops and bus stops © OpenStreetMap contributors.</p></div>
<figure><img src="biking.webp" alt=""><figcaption>Biking</figcaption></figure>
<figure><img src="walking.webp" alt=""><figcaption>Walking</figcaption></figure></body></html>"""


def main() -> None:
    parser = argparse.ArgumentParser(description=(__doc__ or "").split("\n")[0])
    parser.add_argument("--config", type=Path, default=ROOT / "site" / "cities.yaml")
    parser.add_argument("--root", type=Path, default=ROOT, help="the folder output/ is in")
    parser.add_argument("--city", default="berkeley")
    parser.add_argument("--view", default="37.868,-122.271,13.5", help="lat,lon,zoom of both maps")
    parser.add_argument("--out", type=Path, default=ROOT / "site" / "images" / "share.png")
    args = parser.parse_args()

    held = site.load(args.config, args.root)
    city = next((c for c in held.cities if c.id == args.city), None)
    if city is None:
        raise SystemExit(f"no city {args.city} in {args.config}")
    maps = {"biking": city.folder / MAP, "walking": city.folder / WALKING_MAP}
    if missing := [str(p) for p in maps.values() if not p.is_file()]:
        raise SystemExit(f"no map at {', '.join(missing)}: redraw the city's maps first")
    with tempfile.TemporaryDirectory() as folder:
        there = Path(folder)
        for name, page in maps.items():
            # A copy, so that nothing is written into the city's folder.
            copy = Path(shutil.copy(page, there / f"{name}.html"))
            # The stand-out corners alone, without the other marks the view opens with.
            view = f"?view=unusual&all=1&marks=none#{args.view}"
            window = ",".join(map(str, MAP_SIZE))
            if not site.small_map(copy, there / f"{name}.webp", view, window, MAP_SIZE):
                raise SystemExit("no Chrome or Chromium found")
        card = there / "card.html"
        font = (ASSETS / "fonts" / "public-sans-latin.woff2").read_bytes()
        logo = (ASSETS / "logo.svg").read_text()
        card.write_text(
            CARD
            % {
                "font": base64.b64encode(font).decode(),
                "logo": logo[logo.index("<svg") :],
                "cities": len(held.cities),
                "city": escape(f"{city.name}'s"),
            }
        )
        shot = there / "card.png"
        if not site.thumbnail(card, shot, size=",".join(map(str, SIZE))):
            raise SystemExit("no Chrome or Chromium found")
        with Image.open(shot) as picture:
            if picture.size != SIZE:
                raise SystemExit(f"the picture came out {picture.size}, not {SIZE}")
            picture.convert("RGB").quantize(256).save(args.out, optimize=True)
    print(f"wrote {args.out} ({args.out.stat().st_size // 1024} KB)")


if __name__ == "__main__":
    main()
