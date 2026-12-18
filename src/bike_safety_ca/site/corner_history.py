"""What a corner page shows of the corner's crash record, all of it read from the city's
crash map, so the page and the map's pop-up agree:

- the pop-up's timeline of the corner's bike crashes, drawn here as a static picture,
  with the city-wide spans in which counts read low and the changes recorded at the
  corner (``timeline`` in ``report/movement_map.html``);
- for each change, the corner's bike crashes before it and since, a year at a time,
  with no range and no verdict: a few crashes either way say little;
- what the corner's crashes have in common, by the pop-up's rule (``movement.shared``)
  and the same rule for the other things a crash record says.

The map embeds each value as ``const NAME=<json>;``. A map without them gives the
page none of this, and the page says only what it said before.
"""

from __future__ import annotations

import json
import logging
import math
import re
from collections import Counter
from html import escape as e
from pathlib import Path
from typing import Any

from bike_safety_ca.report import codes, events, movement

NAMES = ("DATA", "TIMELINE", "EVENTS", "SITES")
MONTHS = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")
NEAR = 1e-4  # degrees: a crash or change this near the corner is the corner's (build.SAME_CORNER)

# The pop-up's drawing, in its own units (``timeline`` in ``movement_map.html``).
W, P, R, G, BAR, ROW = 260, 6, 4, 8.5, 4, 7
SEVERITY_FILL = {"1": "#1a1a1a", "2": "#a3171c", "3": "#e07b24", "4": "#e9c46a", "0": "#b9b9b9"}
SEVERITY_EDGE = {"4": "#a07d22", "0": "#7c7c7c"}  # the rest are edged in white
SEVERITY_WORDS = {
    "1": "killed",
    "2": "serious injury",
    "3": "visible injury",
    "4": "complaint of pain",
    "0": "no injury recorded",
}
ORDER = {"1": 0, "2": 1, "3": 2, "4": 3, "0": 4}
SPANS = {
    "covid": ("#8f969c", "COVID-19"),
    "low": ("#d9a400", "a low year"),
    "drop": ("#d4622a", "police reporting fell"),
    "stop": ("#7a1f1f", "an agency stopped filing"),
    "ccrs": ("#3d7cc9", "reports still coming in"),
}
UNSAID = (None, "", "not stated", "other")  # collision kinds that say nothing in common
CHANGE = "#2e7d4f"  # the map's colour for a change on the timeline (EVC)


def map_data(text: str) -> dict[str, Any]:
    """The values a crash map page embeds, by name; those it lacks are left out."""
    held: dict[str, Any] = {}
    for name in NAMES:
        start = re.search(rf"\bconst {name}=", text)
        if start is None:
            continue
        try:
            held[name] = json.JSONDecoder().raw_decode(text, start.end())[0]
        except ValueError:
            continue
    return held


def listed_changes(folder: Path, city: str) -> list[list[Any]]:
    """The city's dated changes on the street change lists in ``folder`` (``changes.yaml``
    and ``<city>_changes.yaml``), shaped as the map's ``EVENTS``: [lat, lon, start month,
    end month or None, label, source]. A list that does not read is logged and skipped,
    so one bad entry does not take every corner page's history with it."""
    found: list[list[Any]] = []
    for path in (
        folder / "changes.yaml",
        folder / f"{city.lower().replace(' ', '_')}_changes.yaml",
    ):
        if not path.exists():
            continue
        try:
            listed = events.load(path, city=city)
        except Exception as error:  # noqa: BLE001 - one bad list must not stop the build (CC-02)
            logging.warning("corner pages: %s not read: %s", path.name, error)
            continue
        for event in listed:
            until = event.until[:7] if event.until and event.until != event.start else None
            found.append([event.lat, event.lon, event.start[:7], until, event.label, event.source])
    return found


SNAP_M = events.MATCH_M  # the map moves a listed change up to this far, onto its corner


def _point(event: Any) -> tuple[float, float] | None:
    """An event's place, or None where it is not a six-field event with numbers there."""
    if not (isinstance(event, list) and len(event) >= 6):
        return None
    try:
        lat, lon = float(event[0]), float(event[1])
    except TypeError, ValueError:
        return None
    return (lat, lon) if math.isfinite(lat) and math.isfinite(lon) else None


def _metres(a: tuple[float, float], b: tuple[float, float]) -> float:
    dy = (a[0] - b[0]) * 111_320
    dx = (a[1] - b[1]) * 111_320 * math.cos(math.radians(a[0]))
    return math.hypot(dx, dy)


def merged(shown: list[Any], listed: list[list[Any]]) -> list[Any]:
    """The listed changes, each once (by place to four decimals, month and label: CC-04),
    at their own places, and the map's that are not one of them, in date order.

    The map moves a listed change onto its nearest corner (``events.attach``), so a map
    change of the same month and label within ``SNAP_M`` of a listed one is that change's
    copy and is dropped (CC-01). Copies are matched one to one, nearest pairs first, so
    the result does not depend on the order of either list, and map changes are never
    matched against each other (CC-05). An event without a place is left out (CC-03)."""
    own: dict[tuple[str, str, str], list[Any]] = {}
    for event in listed:
        if (here := _point(event)) is not None:
            key = (f"{here[0]:.4f},{here[1]:.4f}", str(event[2])[:7], str(event[4]))
            own.setdefault(key, event)
    kept = list(own.values())
    placed = [(e, p) for e in shown if (p := _point(e)) is not None]

    def fields(event: Any, at: tuple[float, float]) -> tuple[Any, ...]:
        return (at, str(event[2]), str(event[3] or ""), str(event[4]), str(event[5]))

    pairs = sorted(
        # Nearest first; at an equal distance, the copy with the listed change's own source,
        # then its own end month, then each event's own place and fields, so neither list's
        # order decides (CC-05). Only copies alike in every field are left to the indices,
        # and either of them gives the same pages.
        (
            round(_metres(p, _point(other) or p), 6),
            str(event[5]) != str(other[5]),
            str(event[3] or "") != str(other[3] or ""),
            fields(event, p),
            fields(other, _point(other) or p),
            i,
            j,
        )
        for i, (event, p) in enumerate(placed)
        for j, other in enumerate(kept)
        if str(event[2])[:7] == str(other[2])[:7] and str(event[4]) == str(other[4])
    )
    copies: set[int] = set()
    used: set[int] = set()
    for metres, *_, i, j in pairs:
        if metres <= SNAP_M and i not in copies and j not in used:
            copies.add(i)
            used.add(j)
    out = kept + [event for i, (event, _) in enumerate(placed) if i not in copies]
    return sorted(
        out, key=lambda e: (str(e[2]), str(e[3] or ""), str(e[4]), str(e[0]), str(e[1]), str(e[5]))
    )


def _month(text: str) -> int | None:
    """A month, "YYYY-MM" or the map's "Mon YYYY", as a count of months; None if neither."""
    if m := re.fullmatch(r"(\d{4})-(\d{2})", text or ""):
        return int(m[1]) * 12 + int(m[2]) - 1
    if m := re.fullmatch(r"([A-Z][a-z]{2}) (\d{4})", text or ""):
        return int(m[2]) * 12 + MONTHS.index(m[1]) if m[1] in MONTHS else None
    return None


def _said_month(month: int) -> str:
    return f"{MONTHS[month % 12]} {month // 12}"


def _here(lat: Any, lon: Any, corner: dict[str, Any]) -> bool:
    try:
        return abs(float(lat) - corner["lat"]) <= NEAR and abs(float(lon) - corner["lon"]) <= NEAR
    except TypeError, ValueError:
        return False


CHANGE_M = 30.0  # metres: a change this near a corner applies to it (issue 414)


def _near(lat: Any, lon: Any, corner: dict[str, Any]) -> bool:
    """Whether a change at (lat, lon) is within ``CHANGE_M`` of the corner."""
    try:
        dy = (float(lat) - corner["lat"]) * 111_320
        dx = (float(lon) - corner["lon"]) * 111_320 * math.cos(math.radians(corner["lat"]))
    except TypeError, ValueError:
        return False
    return math.hypot(dx, dy) <= CHANGE_M


def crashes(held: dict[str, Any], corner: dict[str, Any]) -> list[dict[str, Any]]:
    """The bike crashes the map draws at the corner: at its intersection's place where
    the crash has one (``where`` in the map), else at its own."""
    sites = {s.get("i"): s for s in held.get("SITES") or [] if isinstance(s, dict)}
    found = []
    for row in held.get("DATA") or []:
        if not isinstance(row, dict):
            continue
        site = sites.get(row.get("si")) if row.get("si") is not None else None
        place = site if site is not None else row
        if _here(place.get("lat"), place.get("lon"), corner):
            found.append(row)
    return found


def changes(held: dict[str, Any], corner: dict[str, Any]) -> list[dict[str, Any]]:
    """The changes recorded within ``CHANGE_M`` of the corner, in date order: ``label``, ``source``, and
    ``start`` and ``end`` as counts of months (``end`` the same as ``start`` for one
    month or a day)."""
    found = []
    for event in held.get("EVENTS") or []:
        if not (isinstance(event, list) and len(event) >= 6 and _near(event[0], event[1], corner)):
            continue
        start = _month(str(event[2]))
        if start is None:
            continue
        end = _month(str(event[3])) if event[3] else None
        found.append(
            {
                "start": start,
                "end": start if end is None else max(start, end),
                "label": str(event[4]),
                "source": str(event[5]),
                "range": end is not None,
            }
        )
    return found


def _f(v: float) -> str:
    return f"{v:.1f}"


LABEL_CHAR = 4.6  # at most this wide a character of a label, in the drawing's units


def _numbers(numbers: list[int]) -> str:
    """Change numbers as one label: runs of three or more as "4–9", the rest "1,3"."""
    runs: list[list[int]] = []
    for n in numbers:
        if runs and n == runs[-1][-1] + 1:
            runs[-1].append(n)
        else:
            runs.append([n])
    return ",".join(f"{r[0]}–{r[-1]}" if len(r) > 2 else ",".join(map(str, r)) for r in runs)


def _mid(group: tuple[float, float, list[int]]) -> float:
    half = len(_numbers(group[2])) * LABEL_CHAR / 2
    return min(W - P - half, max(P + half, (group[0] + group[1]) / 2))


def _touch(g: tuple[float, float, list[int]], h: tuple[float, float, list[int]]) -> bool:
    width = len(_numbers(g[2])) * LABEL_CHAR / 2 + len(_numbers(h[2])) * LABEL_CHAR / 2
    return _mid(h) - _mid(g) < width + 2


def picture(rows: list[dict[str, Any]], span: Any, events: list[dict[str, Any]]) -> str:
    """The pop-up's timeline as an SVG: a dot a crash at its month, worst on top and
    coloured by severity, a dashed line at each change, and bars for changes that took
    time and the city-wide spans in which counts read low. "" with nothing to draw."""
    if not isinstance(span, dict):
        return ""
    a, last = _month(str(span.get("a"))), _month(str(span.get("b")))
    if a is None or last is None:
        return ""
    dated = [(row, m) for row in rows if (m := _month(str(row.get("ym")))) is not None and m >= a]
    if not dated:
        return ""
    b = max(last, *(m for _, m in dated)) + 1

    def px(m: float) -> float:
        return P + (m - a) / (b - a) * (W - 2 * P)

    def rank(row: dict[str, Any]) -> int:
        return ORDER.get(str(row.get("sv")), 5)

    placed: list[tuple[dict[str, Any], float, int]] = []
    for row, m in sorted(dated, key=lambda d: (rank(d[0]), d[1])):
        x = px(m + 0.5)
        near = [p for p in placed if abs(x - p[1]) < 2 * R + 0.5]
        level = max((p[2] + 1 for p in near if rank(p[0]) < rank(row)), default=0)
        while any(p[2] == level for p in near):
            level += 1
        placed.append((row, x, level))
    on = [(i, c) for i, c in enumerate(events) if c["end"] >= a and c["start"] < b]
    top = 12 if on else 0
    y0 = top + (max(p[2] for p in placed) + 1) * G + 4
    spans = [
        s for s in span.get("s") or [] if isinstance(s, list) and len(s) == 3 and s[2] in SPANS
    ]
    ranges = [(i, c) for i, c in on if c["range"]]
    height = y0 + 15 + (len(ranges) + len(spans)) * ROW

    def bar(s: int, t: int, i: int, colour: str, title: str) -> str:
        width = max(2.0, px(t + 1) - px(s))
        return (
            f'<rect x="{_f(px(s))}" y="{_f(y0 + 15 + i * ROW)}" width="{_f(width)}" '
            f'height="{BAR}" fill="{colour}"><title>{e(title)}</title></rect>'
        )

    parts = []
    for _, c in on:
        if c["start"] >= a:
            at = _f(px(c["start"] + 0.5))
            parts.append(
                f'<line x1="{at}" x2="{at}" y1="{_f(top - 1)}" y2="{_f(y0)}" stroke="{CHANGE}" '
                f'stroke-width="1.5" stroke-dasharray="3 2"><title>{e(c["label"])}</title></line>'
            )
    # Numbers whose labels would touch share one, "1,2", as on the map (CH-03).
    groups: list[tuple[float, float, list[int]]] = []
    for i, c in sorted(on, key=lambda o: (max(a, o[1]["start"]), o[0])):
        x = px(max(a, c["start"]) + 0.5)
        group = (x, x, [i + 1])
        while groups and _touch(groups[-1], group):
            prior = groups.pop()
            group = (prior[0], group[1], prior[2] + group[2])
        groups.append(group)
    for group in groups:
        parts.append(
            f'<text x="{_f(_mid(group))}" y="{_f(top - 3)}" text-anchor="middle" '
            f'font-size="7">{_numbers(group[2])}</text>'
        )
    for n, (i, c) in enumerate(ranges):
        parts.append(
            bar(max(a, c["start"]), min(b - 1, c["end"]), n, CHANGE, f"{i + 1}. {c['label']}")
        )
    for n, (s, t, kind) in enumerate(spans):
        start, end = _month(s), _month(t)
        if start is not None and end is not None:
            parts.append(bar(start, end, len(ranges) + n, *SPANS[kind]))
    first, final = a // 12, (b - 1) // 12
    for year in range(first + 1, final + 1):
        tick = _f(px(year * 12))
        parts.append(
            f'<line x1="{tick}" x2="{tick}" y1="{_f(y0)}" y2="{_f(y0 + 3)}" stroke="#8a9096"/>'
        )
    labels = [(first, "start", P), (final, "end", W - P)] + [
        (y, "middle", px(y * 12))
        for y in range(first + 1, final)
        if y % 5 == 0 and y - first >= 2 and final - y >= 2
    ]
    parts += [
        f'<text x="{_f(x)}" y="{_f(y0 + 12)}" text-anchor="{anchor}" font-size="7">{y}</text>'
        for y, anchor, x in labels
    ]
    parts.append(f'<line x1="{P}" x2="{W - P}" y1="{_f(y0)}" y2="{_f(y0)}" stroke="#8a9096"/>')
    for row, x, level in placed:
        sv = str(row.get("sv")) if str(row.get("sv")) in SEVERITY_FILL else "0"
        parts.append(
            f'<circle cx="{_f(x)}" cy="{_f(y0 - R - 1 - level * G)}" r="{R}" '
            f'fill="{SEVERITY_FILL[sv]}" stroke="{SEVERITY_EDGE.get(sv, "#fff")}" stroke-width="1"/>'
        )
    by_year = Counter(m // 12 for _, m in dated)
    said = "Bike crashes at this intersection by year: " + "; ".join(
        f"{y}: {n}" for y, n in sorted(by_year.items())
    )
    return (
        f'<svg class="corner-timeline" viewBox="0 0 {W} {_f(height)}" role="img" '
        f'aria-label="{e(said)}." font-family="inherit" fill="#14202b">' + "".join(parts) + "</svg>"
    )


def key(rows: list[dict[str, Any]], span: Any) -> str:
    """The picture's key: the severities drawn, then the spans drawn."""
    drawn = {str(r.get("sv")) if str(r.get("sv")) in SEVERITY_FILL else "0" for r in rows}
    items = [
        f'<span><i style="background:{SEVERITY_FILL[sv]}"></i>{SEVERITY_WORDS[sv]}</span>'
        for sv in sorted(drawn, key=lambda v: ORDER[v])
    ]
    kinds = dict.fromkeys(
        s[2] for s in (span.get("s") or [] if isinstance(span, dict) else []) if s[2] in SPANS
    )
    items += [
        f'<span><i class="span" style="background:{SPANS[k][0]}"></i>{SPANS[k][1]}</span>'
        for k in kinds
    ]
    return f'<p class="tl-key">{" ".join(items)}</p>'


def _years(months: int) -> str:
    years = months / 12
    return f"{years:.1f}".removesuffix(".0") + (" year" if years == 1 else " years")


def _per_year(count: int, months: int) -> str:
    rate = count / (months / 12)
    return f"about {rate:.1f} a year".replace(" 0.0 ", " 0 ")


def before_since(
    rows: list[dict[str, Any]], span: Any, change: dict[str, Any], through: int | None = None
) -> str:
    """The corner's bike crashes in the records before a change and since it, a year at
    a time; the months of the change are in neither. "" where the records hold no month
    on one side of it. Nothing is said of what the change did. ``through``, where given,
    ends the records earlier: the last month the city's records are complete in, before
    the months police reports are still coming in for (``rough_change``'s
    ``records_through``)."""
    if not isinstance(span, dict):
        return ""
    a, b = _month(str(span.get("a"))), _month(str(span.get("b")))
    if a is None or b is None:
        return ""
    if through is not None:
        b = min(b, through)
    before_months, since_months = change["start"] - a, b - change["end"]
    if before_months < 1 or since_months < 1:
        return ""
    months = [m for r in rows if (m := _month(str(r.get("ym")))) is not None]
    before = sum(a <= m < change["start"] for m in months)
    since = sum(change["end"] < m <= b for m in months)
    return (
        f"Before ({_years(before_months)} of records): {_count(before)}, "
        f"{_per_year(before, before_months)}. Since ({_years(since_months)}): "
        f"{_count(since)}, {_per_year(since, since_months)}."
    )


def _count(n: int) -> str:
    return f"{n} bike crash" + ("" if n == 1 else "es")


def _low_since(span: Any, change: dict[str, Any], through: int | None = None) -> list[str]:
    """The city-wide spans after the change in which counts read low, in words; with
    ``through``, only those that begin by then, since the counts stop there."""
    if not isinstance(span, dict):
        return []
    said = []
    for s, t, kind in (x for x in span.get("s") or [] if isinstance(x, list) and len(x) == 3):
        end, start = _month(t), _month(s)
        if through is not None and start is not None and start > through:
            continue
        if kind in SPANS and kind != "covid" and end is not None and end > change["end"]:
            said.append(SPANS[kind][1])
    return list(dict.fromkeys(said))


def common(
    rows: list[dict[str, Any]], change: dict[str, Any] | None, through: int | None = None
) -> list[str]:
    """What two or more of the corner's crashes have in common, in plain lines: the
    conflict most of them share (``movement.shared``'s rule), the kind of collision most
    share, and those with a serious or fatal injury, with a child, or in the dark. With a
    change, each line says how many came before it and since, where both sides have
    crashes. ``through``, as in ``before_since``, ends the count since (CC-06)."""
    total = len(rows)
    lines: list[tuple[str, list[dict[str, Any]]]] = []
    conflicts = Counter(c for r in rows if (c := movement.conflict(r.get("pk") or "")))
    if conflicts:
        top, n = min(conflicts.items(), key=lambda kv: (-kv[1], kv[0]))
        if n > 1:
            these = [r for r in rows if movement.conflict(r.get("pk") or "") == top]
            lines.append((f"{n} of the {total}: {movement.conflict_clause(top)}", these))
    kinds = Counter(str(r.get("coll")) for r in rows if r.get("coll") not in UNSAID)
    if kinds:
        top, n = min(kinds.items(), key=lambda kv: (-kv[1], kv[0]))
        if n > 1:
            these = [r for r in rows if str(r.get("coll")) == top]
            lines.append((f"{n} of the {total} were {top} collisions", these))
    for words, test in (
        ("killed someone or seriously injured them", lambda r: str(r.get("sv")) in ("1", "2")),
        ("involved a child", lambda r: bool(r.get("child"))),
        ("happened in the dark", lambda r: r.get("lt") in codes.DARK),
    ):
        these = [r for r in rows if test(r)]
        if len(these) > 1:
            lines.append((f"{len(these)} of the {total} {words}", these))
    said = []
    for line, these in lines:
        if change is not None:
            months = [m for r in these if (m := _month(str(r.get("ym")))) is not None]
            before = sum(m < change["start"] for m in months)
            since = sum(m > change["end"] and (through is None or m <= through) for m in months)
            if before and since:
                line += f" ({before} before the change, {since} since)"
        said.append(line + ".")
    return said


def section(
    held: dict[str, Any], corner: dict[str, Any], crash_map: str, through: str | None = None
) -> str:
    """The corner page's crash history: the timeline, the changes with their counts
    before and since, and what the crashes have in common. "" when the map gives the
    corner no crash and no change. ``crash_map`` is the map's address from the page,
    ``through`` ("YYYY-MM") the last month the counts since a change run to (``before_since``)."""
    # Without the map's crashes, their timeline and their places, the page would say
    # there are none: it says nothing instead (CH-02).
    if not (
        isinstance(held.get("DATA"), list)
        and isinstance(held.get("TIMELINE"), dict)
        and isinstance(held.get("SITES"), list)
    ):
        return ""
    rows, events = crashes(held, corner), changes(held, corner)
    if not rows and not events:
        return ""
    span = held.get("TIMELINE")
    html = ["<h2>Crash history</h2>"]
    drawn = picture(rows, span, events)
    if drawn:
        html.append(f'<figure class="corner-history">{drawn}{key(rows, span)}</figure>')
    if rows:
        by_year = Counter(m // 12 for r in rows if (m := _month(str(r.get("ym")))) is not None)
        html.append(
            "<p>Bike crashes at this intersection by year: "
            + "; ".join(f"{y}: {n}" for y, n in sorted(by_year.items()))
            + ".</p>"
        )
    else:
        html.append("<p>No bike crash at this intersection is on the crash map.</p>")
    if events:
        html.append('<h2>Changes here</h2><ol class="corner-changes">')
        for c in events:
            when = _said_month(c["start"])
            if c["range"] and c["end"] != c["start"]:
                when += f"–{_said_month(c['end'])}"
            last = _month(through) if through else None
            counts = before_since(rows, span, c, last)
            low = _low_since(span, c, last)
            said = ", ".join(low[:-1]) + " and " + low[-1] if len(low) > 1 else "".join(low)
            note = (
                f" Counts since may be low: the city's records show {said} since then."
                if counts and low
                else ""
            )
            b = _month(str(span.get("b"))) if isinstance(span, dict) else None
            if counts and last is not None and b is not None and last < b:
                note += (
                    f" Counts since run to {_said_month(last)}: police reports for the months"
                    " after it are still coming in."
                )
            html.append(
                f"<li><strong>{e(when)}:</strong> {e(c['label'])} "
                f'(<a href="{e(c["source"])}" rel="noopener">source</a>)'
                + (f"<br>{e(counts)}{e(note)}" if counts else "")
                + "</li>"
            )
        html.append(
            '</ol><p class="sub">Changes come from local knowledge. A few crashes either'
            " way say little about what a change did, so the page gives the counts and no"
            " verdict.</p>"
        )
    lines = common(rows, events[-1] if events else None, _month(through) if through else None)
    if lines:
        html.append("<h2>What the crashes have in common</h2><ul>")
        html += [f"<li>{e(line)}</li>" for line in lines]
        html.append("</ul>")
    html.append(
        f'<p><a href="{e(crash_map)}">See each crash on the crash map</a>, with its collision'
        " diagram.</p>"
    )
    return "".join(html)
