"""The crash map's pop-ups for a city's route maps (plans/route-map-popups.md).

A walkbike-routes map draws three crash layers: stand-out corners, risky intersections
and recorded bike crashes. Its own copies of them came from the ranking and the crash
records as they were when the study ran, so they could disagree with the city's crash
map, and their pop-ups had no way to it. Here the site build reads the city's crash map
as published (its lists already numbered as the site numbers them, ``build.relist_map``)
and writes ``crash-map-popups.json`` beside it: every mark the crash map draws in those
three layers, where it is, what a route map needs to size and colour it, and its
pop-up in the crash map's own words, each ending in a link that opens that spot on the
crash map. The route map draws the marks and renders the words; it decides none of
them (Geoff, 2026-12-18: one source per city, so the site and the route maps never
disagree).

Each pop-up is the crash map's own, line for line, as ``report/movement_map.html``
builds it, without what only works on the crash map (its timeline drawing, its "See
this intersection's crashes" and zoom links, its tooltips). A crash away from an
intersection gives only its heading, date and worst-injury lines: the parties, fault
and cause rows stay on the crash map, which the link opens on that crash.

The words are plain text: the route map escapes them. A line is a string, or
``{"lead": ..., "text": ...}`` for one whose first words the crash map sets in bold.

A city's walking map gives a file of the same form, ``crash-map-popups-walking.json``,
in its own words and with links to itself. Both can be large, so a small third file,
``crash-map-lists.json`` (``lists``), holds only the corners on the two maps' lists, for
a route map to read as it opens. All three are described in plans/route-map-popups.md.
"""

from __future__ import annotations

import html
import json
import math
import re
from collections import Counter
from collections.abc import Iterable, Mapping
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path
from typing import Any
from urllib.parse import quote

FILE = "crash-map-popups.json"
WALKING_FILE = "crash-map-popups-walking.json"
LISTS_FILE = "crash-map-lists.json"
FORMAT = 1
CRASH_MAP = "crash-map.html"  # the crash map, beside the file: links are relative to it
WALKING_MAP = "crash-map-walking.html"  # and the walking one, for its own file
# Each way of getting about, as a route map's address names it: its pop-ups' file.
FILES = {"biking": FILE, "walking": WALKING_FILE}
MAPS = {"biking": CRASH_MAP, "walking": WALKING_MAP}
WALKS = 'const BWHERE="walking"'  # what only a walking map's page holds
LINK_WORDS = "See this on the crash map"
# The crash map's severity codes, worst first (``worst`` in movement_map.html).
WORST_FIRST = ("1", "2", "3", "4", "0")
# The zoom the crash map opens at for a place it holds no mark for (its own "close" zoom).
CLOSE = 18


def _held(text: str, name: str) -> Any:
    """The value a crash map's page gives ``const NAME=``, or ``None``."""
    found = re.search(rf"\bconst\s+{name}\s*=\s*", text)
    if found is None:
        return None
    try:
        return json.JSONDecoder().raw_decode(text, found.end())[0]
    except ValueError:
        return None


def _number(value: Any) -> bool:
    return isinstance(value, int | float) and not isinstance(value, bool) and math.isfinite(value)


def fixed(value: float, places: int) -> str:
    """``value.toFixed(places)`` as JavaScript writes it: the number's exact value,
    a tie sent away from zero (Python's own format sends it to the even digit)."""
    step = Decimal(1).scaleb(-places)
    return str(Decimal(value + 0.0).quantize(step, rounding=ROUND_HALF_UP))


def key(lat: float, lon: float) -> str:
    """A place as the crash map keys it (``at`` there, and ``corner=`` in its address)."""
    return f"{fixed(lat, 5)},{fixed(lon, 5)}"


def figure(value: Any) -> str:
    """An expected count as the crash map writes it (``figure``)."""
    if value is None:
        return "–"
    return "under 0.1" if value < 0.05 else fixed(value, 1)


def about(value: Any) -> str:
    """``abt`` in the crash map: "about 0.5", but "under 0.1" as it is."""
    shown = figure(value)
    return f"about {shown}" if shown[:1].isdigit() else shown


def line_tag(across: Any) -> str | None:
    """A corner on the city line, as the crash map tags it (``lineTag``): "On the boundary
    with Westfield and Eastfield", or "On the city boundary" when none is named."""
    if not isinstance(across, list):  # none: a corner inside the city
        return None
    if not across:
        return "On the city boundary"
    return "On the boundary with " + " and ".join(map(str, across))


def counted(values: Iterable[Any]) -> list[tuple[str, int]]:
    """``counted`` in the crash map: each value given (empty ones left out) with how
    many times, the most first, a tie by the value's own order."""
    tally = Counter(str(v) for v in values if v)
    return sorted(tally.items(), key=lambda item: (-item[1], item[0]))


def worst(rows: Iterable[Mapping[str, Any]]) -> str:
    """The worst injury among crashes, as its code (``worst``): "0" (no injury) only if
    recorded, "" when no crash has a severity."""
    codes = [str(r.get("sv") or "") for r in rows]
    hurt = [c for c in codes if c and c != "0"]
    return min(hurt) if hurt else ("0" if "0" in codes else "")


def hour(row: Mapping[str, Any]) -> str:
    h = row.get("h")
    if not isinstance(h, int) or isinstance(h, bool):
        return "hour not stated"
    return f"{h % 12 or 12}{' am' if h < 12 else ' pm'}"


def _js_number(value: float) -> str:
    """A number as JavaScript writes it in text: 150, not 150.0."""
    return str(int(value)) if float(value).is_integer() else repr(float(value))


def feet(metres: Any) -> str:
    """A distance as the crash map says it (``FEET``): "about 490 feet (150 m)"."""
    if not metres:
        return "0 feet (0 m)"
    f = metres * 3.28084
    step = 1 if f < 10 else 5 if f < 100 else 10 if f < 1000 else 100
    n = math.floor(f / step + 0.5) * step
    if not n:
        return f"less than 1 foot ({_js_number(metres)} m)"
    return f"about {n:,} {'foot' if n == 1 else 'feet'} ({_js_number(metres)} m)"


def _on_line(la: float, lo: float, a: float, b: float, c: float, d: float) -> bool:
    dy, dx = c - a, d - b
    n = dx * dx + dy * dy
    t = max(0.0, min(1.0, ((lo - b) * dx + (la - a) * dy) / n)) if n else 0.0
    ey, ex = a + t * dy - la, b + t * dx - lo
    return ey * ey + ex * ex <= ON * ON


ON = 1e-7  # within this of the city line is on it (``ON`` in the crash map)


def in_city(rings: list[list[tuple[float, float]]], la: float, lo: float) -> bool:
    """Whether a place is inside the city line, or on it (``inCity`` in the crash map)."""
    inside = False
    for ring in rings:
        j = len(ring) - 1
        for i in range(len(ring)):
            (a, b), (c, d) = ring[i], ring[j]
            if _on_line(la, lo, a, b, c, d):
                return True
            if (a > la) != (c > la) and lo < (d - b) * (la - a) / (c - a) + b:
                inside = not inside
            j = i
    return inside


def _after(text: str, pattern: str) -> Any:
    """The JSON value after ``pattern`` in the page, or ``None``."""
    found = re.search(pattern, text)
    if found is None:
        return None
    try:
        return json.JSONDecoder().raw_decode(text, found.end())[0]
    except ValueError:
        return None


def city_rings(text: str) -> list[list[float]]:
    """The city line a crash map draws: its rings, each ``[lat, lon, lat, lon, ...]``. Empty
    where the map has none, or where its line is some other area's."""
    line = (
        _after(text, r"\bCITYLINE\s*=\s*")
        if _after(text, r"\bLINE_IS_CITY\s*=\s*") is True
        else None
    )
    return [
        [float(v) for v in r]
        for r in line or []
        if isinstance(r, list) and all(_number(v) for v in r)
    ]


class _Map:
    """What one crash map holds, read once, and its pop-ups' words."""

    def __init__(self, text: str) -> None:
        walks = WALKS in text
        self.crash_map = WALKING_MAP if walks else CRASH_MAP
        self.crash_word = "pedestrian crash" if walks else "bike crash"
        self.ranked = [k for k in _held(text, "RANKED") or [] if isinstance(k, dict)]
        circles = _held(text, "CIRCLES") or {}
        self.circles = [c for c in circles.get("c", []) if isinstance(c, list) and len(c) >= 4]
        self.per = str(circles.get("u") or "over the years used")
        self.years = str(circles.get("y") or "")
        self.line_at = {
            key(c[0], c[1]): c[2]
            for c in circles.get("l", [])
            if isinstance(c, list) and len(c) >= 3 and _number(c[0]) and _number(c[1])
        }
        unusual = _held(text, "UNUSUAL") or {}
        self.unusual = [k for k in unusual.get("c", []) if isinstance(k, dict)]
        self.changed = [k for k in _held(text, "CHANGED") or [] if isinstance(k, dict)]
        self.kinds = [k for k in _held(text, "KINDS") or [] if isinstance(k, dict)]
        self.sites = {
            s.get("i"): s for s in _held(text, "SITES") or [] if isinstance(s, dict) and "i" in s
        }
        self.data = [r for r in _held(text, "DATA") or [] if isinstance(r, dict)]
        self.sev = _held(text, "SEV") or {}
        self.light = _held(text, "LIGHT") or {}
        self.dark = set(_held(text, "DARK") or [])
        # The city line, and how far beyond it the map holds crashes (``outside``).
        self.margin = _held(text, "MARGIN")
        # What the page says for each kind of crash (``SAID``); a kind it does not hold is
        # said as it is recorded (``inWords``).
        said = _held(text, "SAID")
        self.said: dict[str, str] = said if isinstance(said, dict) else {}
        self.city = html.unescape(str(_after(text, r"\bCITY\s*=\s*") or ""))
        self.rings = [list(zip(r[::2], r[1::2], strict=False)) for r in city_rings(text)]
        self.gaps = any(k.get("r") != i + 1 for i, k in enumerate(self.ranked))
        self.rank_at = {key(k["lat"], k["lon"]): k for k in self.ranked if self._placed(k)}
        self.un_at = {key(k["lat"], k["lon"]): k for k in self.unusual if self._placed(k)}
        self.kind_at = {key(k["lat"], k["lon"]): k for k in self.kinds if self._placed(k)}
        self.noted = {
            key(k["lat"], k["lon"]): k
            for k in self.changed
            if k.get("s") == "noted" and self._placed(k)
        }
        self.risky_note = {
            key(k["lat"], k["lon"]): k
            for k in self.changed
            if k.get("s") == "risky" and self._placed(k)
        }

    @staticmethod
    def _placed(k: Mapping[str, Any]) -> bool:
        return _number(k.get("lat")) and _number(k.get("lon"))

    # --- the links ------------------------------------------------------------------

    def corner_link(self, view: str, place: str) -> str:
        """The crash map opened in ``view`` with the corner at ``place`` and its pop-up."""
        return f"{self.crash_map}?view={view}&corner={place}"

    def risk_places(self) -> set[str]:
        return {key(c[0], c[1]) for c in self.circles if _number(c[0]) and _number(c[1])} | set(
            self.rank_at
        )

    # --- the pop-ups ----------------------------------------------------------------

    def kind_line(self, k: Mapping[str, Any]) -> str:
        years = f" in {k['y']}" if k.get("y") else ""
        return (
            f"One kind of crash is unusually common here: {self.in_words(k.get('k'))}. That is"
            f" {k.get('x')} of its {k.get('of')} {self.crash_word}es{years} whose movements are recorded. At the city's"
            f" other intersections {k.get('pc')}% are of this kind."
        )

    def standout(self, k: Mapping[str, Any]) -> dict[str, Any]:
        """A stand-out corner, in the sentences the crash map used before its card."""
        place = key(k["lat"], k["lon"])
        lines: list[Any] = [str(k.get("w", ""))]
        if place in self.noted:
            lines.append(f"✓ {self.noted[place].get('t', '')}")
        common = k.get("p")
        if isinstance(common, list) and len(common) == 3:
            lines.append(
                f"{common[0]} of its {common[1]} {self.crash_word}es on this map:"
                f" {self.in_words(common[2])}."
            )
        top = self.rank_at.get(place)
        if top is not None:
            lines.append(f"Also rank {top.get('c')} among the risky intersections.")
        kind = self.kind_at.get(place)
        if kind is not None:
            lines.append(self.kind_line(kind))
        tier = "few" if k.get("f") else "very" if k.get("v") else "likely"
        return {
            "at": [k["lat"], k["lon"]],
            "kind": "standout",
            "tier": tier,
            "x": k.get("x"),
            "head": f"More crashes than similar intersections, {k.get('c')} of {len(self.unusual)}",
            "title": str(k.get("n", "")),
            "tag": line_tag(k.get("l")),
            "lines": lines,
            "link": self.corner_link("unusual", place),
        }

    def watched(self, k: Mapping[str, Any], places: set[str]) -> dict[str, Any]:
        """A changed corner still being watched, off the stand-out list (``chPop``)."""
        place = key(k["lat"], k["lon"])
        return {
            "at": [k["lat"], k["lon"]],
            "kind": "changed",
            "head": "Changed corner, still watching",
            "title": str(k.get("n", "")),
            "tag": None,
            "lines": [str(k.get("t", ""))],
            # The crash map's address opens the pop-up of a corner it holds a mark or
            # crashes for, among the recorded crashes (``open=1``).
            "link": f"{self.crash_map}?corner={place}&open=1"
            if place in places
            else f"{self.crash_map}#{place},{CLOSE}",
        }

    def risky(self, name: str, expected: Any, lat: float, lon: float) -> dict[str, Any]:
        """A risky intersection's circle, in the crash map's words from before its card:
        one on the city's risky list with its rank and the model's words, any other with
        its expected crashes."""
        place = key(lat, lon)
        k = self.rank_at.get(place)
        if k is not None:
            head = f"Rank {k.get('c')} of the model's top {len(self.ranked)}"
            if self.gaps:
                head += f" · {k.get('r')} in the wider area"
            lines: list[Any] = [str(s) for s in (k.get("wl") or [k.get("w", "")])]
            if place in self.risky_note:
                lines.append(str(self.risky_note[place].get("t", "")))
            # As the crash map's ``k.l||lineAt``: an empty list (no neighbour named) is kept.
            across = k["l"] if k.get("l") is not None else self.line_at.get(place)
        else:
            head = None
            shown = fixed(expected, 1) if _number(expected) else "–"
            lines = [
                f"Our estimate for this intersection: about {shown} {self.crash_word}es {self.per}."
            ]
            across = self.line_at.get(place)
        return {
            "at": [lat, lon],
            "kind": "risky",
            "rank": k.get("c") if k is not None else None,
            "e": expected if _number(expected) else 0,
            "head": head,
            "title": name,
            "tag": line_tag(across),
            "lines": lines,
            "link": self.corner_link("risk", place),
        }

    def in_words(self, kind: Any) -> str:
        """A kind of crash as the crash map says it (``inWords``)."""
        return self.said.get(str(kind), str(kind))

    def model_says(self, place: str) -> list[Any]:
        """What the model's lists say of a corner, in its crashes' pop-up (``modelSays``)."""
        said: list[Any] = []
        u = self.un_at.get(place)
        if u is not None:
            said.append(
                {
                    "lead": f"More crashes than similar intersections, number {u.get('c')}:",
                    "text": str(u.get("w", "")),
                }
            )
        k = self.rank_at.get(place)
        if k is not None:
            rank, e = f"Risky intersection, rank {k.get('c')}.", k.get("e")
            text = f"Our estimate for this intersection: {about(e)} {self.crash_word}es {self.per}."
            # A rank from the blend has no estimate to give.
            said.append({"lead": rank, "text": text} if _number(e) else rank)
            if place in self.risky_note:
                said.append(str(self.risky_note[place].get("t", "")))
        return said

    def site(self, s: Mapping[str, Any], rows: list[Mapping[str, Any]]) -> dict[str, Any]:
        """An intersection's crashes, as ``sitePopup`` says them."""
        years = [r["y"] for r in rows if isinstance(r.get("y"), int)]
        span = ""
        if years:
            low, high = min(years), max(years)
            span = f", {low}" + (f"–{high}" if high > low else "")
        after_dark = sum(r.get("lt") in self.dark for r in rows)
        n = len(rows)
        lines: list[Any] = [
            f"{n} {self.crash_word}{'' if n == 1 else 'es'}{span}"
            + (f"; {after_dark} after dark" if after_dark else "")
        ]
        hurt = counted(self.sev.get(str(r.get("sv"))) for r in rows if r.get("sv"))
        if hurt:
            lines.append("; ".join(f"{name}: {count}" for name, count in hurt))
        place = key(s["lat"], s["lon"])
        return {
            "at": [s["lat"], s["lon"]],
            "kind": "crashes",
            "n": n,
            "worst": self.sev.get(worst(rows)) if worst(rows) else None,
            "title": str(s.get("n") or "Intersection"),
            "lines": lines,
            "table": [
                [count, self.in_words(name)]
                for name, count in counted(r.get("pk") for r in rows)[:3]
            ],
            "more": self.model_says(place),
            # Among the recorded crashes, with the intersection's pop-up open (``open=1``).
            "link": f"{self.crash_map}?corner={place}&open=1",
        }

    def crash(self, r: Mapping[str, Any]) -> dict[str, Any]:
        """A crash away from an intersection: the first lines of its pop-up (``popup``),
        when, and the worst injury; the rest of its record stays on the crash map."""
        when = f"{r.get('ym', '')}, {hour(r)}" + (" (school commute hours)" if r.get("com") else "")
        sv, lt = str(r.get("sv") or ""), r.get("lt")
        hurt = f"Worst injury: {self.sev.get(sv, '')}" if sv else "Worst injury not stated"
        if lt and lt in self.light:
            hurt += f"; {self.light[lt]}"
        lines = [when, hurt]
        # Drawn beyond the city line, in the margin the map holds (``outside``).
        if self.margin and self.rings and not in_city(self.rings, r["lat"], r["lon"]):
            lines.insert(
                0, f"Outside the {self.city} city boundary, within {feet(self.margin)} of it."
            )
        crash_key = r.get("k")
        link = (
            f"{self.crash_map}?crash={quote(str(crash_key), safe='')}"
            if crash_key
            else f"{self.crash_map}#{key(r['lat'], r['lon'])},{CLOSE}"
        )
        return {
            "at": [r["lat"], r["lon"]],
            "kind": "crashes",
            "n": 1,
            "worst": self.sev.get(sv) if sv else None,
            "title": str(r.get("st") or "Location not named"),
            "lines": lines,
            "link": link,
        }

    # --- the file -------------------------------------------------------------------

    def file(self) -> dict[str, Any]:
        standout = [self.standout(k) for k in self.unusual if self._placed(k)]
        risky = [
            self.risky(str(c[3]), c[2], c[0], c[1])
            for c in self.circles
            if _number(c[0]) and _number(c[1])
        ]
        drawn = {key(c[0], c[1]) for c in self.circles if _number(c[0]) and _number(c[1])}
        # A listed corner below the circles' floor still has its mark (an outline there).
        risky += [
            self.risky(str(k.get("n", "")), 0, k["lat"], k["lon"])
            for k in self.ranked
            if self._placed(k) and key(k["lat"], k["lon"]) not in drawn
        ]
        # Without a risky list the crash map's address cannot open its risky view (with
        # no other list it offers no such view at all), so no link could do what it
        # says: the route map draws no risky marks (RMP-01).
        if not self.ranked:
            risky = []
        # The city's own crashes, as the crash map opens (its Area: the city).
        own = [r for r in self.data if r.get("la") and self._placed(r)]
        at_site: dict[Any, list[Mapping[str, Any]]] = {}
        alone: list[Mapping[str, Any]] = []
        for r in own:
            si = r.get("si")
            if si is not None and si in self.sites and self._placed(self.sites[si]):
                at_site.setdefault(si, []).append(r)
            else:
                alone.append(r)
        crashes = [self.site(self.sites[si], rows) for si, rows in at_site.items()]
        crashes += [self.crash(r) for r in alone]
        places = (
            self.risk_places()
            | set(self.un_at)
            | {key(s["lat"], s["lon"]) for s in self.sites.values() if self._placed(s)}
        )
        standout += [
            self.watched(k, places)
            for k in self.changed
            if k.get("s") == "watching" and self._placed(k)
        ]
        return {
            "format": FORMAT,
            "crash_map": self.crash_map,
            "link_words": LINK_WORDS,
            "years": self.years,
            "per": self.per,
            "severities": [self.sev[c] for c in WORST_FIRST if c in self.sev],
            "standout": standout,
            "risky": risky,
            "crashes": crashes,
        }


def popups(text: str) -> dict[str, Any] | None:
    """The route maps' pop-ups from a crash map's page (see the module's note); ``None``
    for a page that is not a crash map, one without its lists of corners and crashes."""
    if any(_held(text, name) is None for name in ("CIRCLES", "UNUSUAL", "SITES", "DATA")):
        return None
    return _Map(text).file()


def write(crash_map: Path, mode: str = "biking") -> Path | None:
    """Write the pop-ups' file beside the crash map at ``crash_map`` (``popups``), if it is
    one: ``FILE``, or ``WALKING_FILE`` for the walking map; returns the file written.
    Nothing in the file can close a script block that holds it."""
    made = popups(crash_map.read_text())
    target = crash_map.with_name(FILES[mode])
    if made is None:
        target.unlink(missing_ok=True)
        return None
    if made["crash_map"] != MAPS[mode]:
        raise ValueError(f"{crash_map} is not a {mode} map")
    target.write_text(_json(made))
    return target


def _json(held: Any) -> str:
    return json.dumps(held, ensure_ascii=False, separators=(",", ":"))


def lists(text: str | None, pages: Mapping[str, str]) -> dict[str, Any]:
    """The corners on a crash map's two lists, in order, from its page: where each is, its
    name, its crashes on record (``n``, the number in the corner's own words there and on the
    city's page), and its own page, if it has one. ``pages`` are ``corner_links.table``'s.
    A changed corner still being watched is on no list. No map (``None``), or one that is
    not a crash map, gives empty lists."""
    if text is None or popups(text) is None:
        return {"years": "", "standout": [], "risky": []}
    held = _Map(text)

    def entry(k: Mapping[str, Any], **more: Any) -> dict[str, Any]:
        return {
            "at": [k["lat"], k["lon"]],
            "title": str(k.get("n", "")),
            **more,
            "page": pages.get(f"{k['lat']:.6f},{k['lon']:.6f}"),
        }

    def listed(corners: list[dict[str, Any]]) -> list[dict[str, Any]]:
        return sorted((k for k in corners if held._placed(k)), key=lambda k: k["c"])

    return {
        "years": held.years,
        "standout": [entry(k, n=k.get("o"), few=bool(k.get("f"))) for k in listed(held.unusual)],
        "risky": [entry(k, rank=k["c"], n=k.get("o")) for k in listed(held.ranked)],
    }


def write_lists(folder: Path, pages: Mapping[str, str]) -> Path | None:
    """Write ``LISTS_FILE`` (``lists``) for the crash maps in ``folder``, a city's on the
    site; a way of getting about with no map has empty lists. Returns the file, or
    ``None`` where neither map gave its pop-ups' file (``write``)."""
    target = folder / LISTS_FILE
    if not any((folder / name).is_file() for name in FILES.values()):
        target.unlink(missing_ok=True)
        return None
    made: dict[str, Any] = {"format": FORMAT}
    for mode, name in MAPS.items():
        page = folder / name
        made[mode] = lists(page.read_text() if page.is_file() else None, pages)
    target.write_text(_json(made))
    return target
