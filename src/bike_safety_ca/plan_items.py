"""A city plan's location-specific items, read once by a model, matched to corners for free.

Two stages:

``python -m bike_safety_ca.plan_items extract CITY_ID [--yes] [--force]``
    The model reads the city's plan PDF (``pdf`` and ``url`` in
    ``config/plans/plan_sources.yaml``) and lists every item tied to a place:
    projects, spot improvements, walkways, bikeways, Safe Routes to School items
    and problem spots residents named, from every table and list. Each item's
    quote is checked against the text of the page it cites; an item whose quote
    is not there is set aside in ``dropped`` with the reason, and so is one that does
    not say what it is (a project, a resident's words, finished work, a problem or
    something else): a report calls only a project the city's plan. The items go to
    ``data/plans/<city_id with underscores>_plan_items.json`` with the PDF's
    SHA-256, so the plan is read again only when the PDF changes (or with
    ``--force``). It costs money: the estimate is printed first, and nothing is
    sent without ``--yes``. Nothing in ``make site`` or a report build runs it.

``python -m bike_safety_ca.plan_items table CITY_ID``
    No model, no cost: for a plan that publishes its projects as data (Oakland's
    2019 bike plan lists every proposed segment and ranked intersection in a
    spreadsheet), the rows of the tables ``table`` names in the city's plan source
    are its items. An item has no page; its ``row`` (the table and the row's ID)
    is what a report cites instead.

``python -m bike_safety_ca.plan_items match FACTS --ranking CSV --items JSON``
    No model: each item is placed as the plan check places a hand-made row
    (:mod:`bike_safety_ca.actions.plan_check`): a spot where ``street`` meets
    ``cross_a``, a segment along ``street`` from ``cross_a`` to ``cross_b``.
    Every corner and place to watch in the report's facts, and every route-study
    finding, gets the items in or near it. An item whose ends cannot be placed
    (a city limit, "N of Covington Rd", an unnamed end) is never guessed: it is
    listed as needing a human look for each finding on its street. Writes
    ``plan_match.json`` and ``plan_match.md`` beside the facts.
"""

from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import re
import subprocess
import sys
from collections.abc import Callable, Iterable, Mapping, Sequence
from pathlib import Path
from typing import Any

import pandas as pd
import yaml

from bike_safety_ca.actions.facts import metres
from bike_safety_ca.actions.plan_check import (
    IN_M,
    NEAR_M,
    Point,
    Project,
    distance,
    intersections,
    project_of,
)
from bike_safety_ca.network.junctions import road_key
from bike_safety_ca.network.names import CALIFORNIA

MODEL = "claude-opus-5-5"
FALLBACK_BETA = "server-side-fallback-2026-07-01"
MAX_TOKENS = 100_000
SOURCES = Path("config/plans/plan_sources.yaml")
PLANS = Path("data/plans")
# US dollars per million tokens: fresh input, writing and reading the prompt cache, output.
PRICE_PER_MTOK = {"input": 4.0, "cache_write": 5.0, "cache_read": 0.2, "output": 20.0}
OUTPUT_GUESS = 25_000  # output tokens assumed for a plan, at least
OUTPUT_PER_CALL = 16_000  # and at least this many per call (adaptive thinking counts; the first runs averaged about 15K)
CHUNK_CHARS = 50_000  # page text asked about per call, so the answer stays short
MIN_QUOTE_WORDS = 4
FIELDS = (
    "id",
    "what",
    "type",
    "kind",
    "street",
    "cross_a",
    "cross_b",
    "priority",
    "cost",
    "status",
    "page",
    "table",
    "quote",
)

# What an item is in its plan. Only a project is something the city proposes, so only a
# project is ever called the city's plan for a place (``proposed``).
WHAT = ("project", "resident", "finished", "problem", "other")

PageReader = Callable[[Path], list[str]]

# --- stage 1: extract ----------------------------------------------------------------


def pdf_pages(pdf: Path) -> list[str]:
    """Each page's text (``pdftotext``), page 1 first; runs of spaces made one."""
    text = subprocess.run(
        ["pdftotext", str(pdf), "-"], capture_output=True, text=True, check=True
    ).stdout
    pages = text.split("\f")
    if pages and not pages[-1].strip():
        pages = pages[:-1]  # pdftotext ends the last page with a form feed too
    return [re.sub(r"[ \t]+", " ", p).strip() for p in pages]


def norm(text: str) -> str:
    """Text for comparing a quote with a page: curly quotes and dashes plain, words broken
    at a line end joined, whitespace single, lower case."""
    for a, b in (("’", "'"), ("‘", "'"), ("“", '"'), ("”", '"'), ("–", "-"), ("—", "-")):
        text = text.replace(a, b)
    text = re.sub(r"-\s*\n\s*", "", text)
    return re.sub(r"\s+", " ", text).strip().lower()


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def source(sources: Path, city: str) -> dict[str, Any]:
    for item in yaml.safe_load(sources.read_text()) or []:
        if item.get("city") == city:
            return dict(item)
    raise SystemExit(f"{city}: not in {sources}")


def items_path(root: Path, city: str) -> Path:
    return root / PLANS / f"{city.replace('-', '_')}_plan_items.json"


def chunks(pages: Sequence[str], size: int = CHUNK_CHARS) -> list[tuple[int, int]]:
    """Page ranges (first, last; counted from 1) of about ``size`` characters each."""
    out: list[tuple[int, int]] = []
    start, held = 1, 0
    for n, text in enumerate(pages, start=1):
        if held and held + len(text) > size:
            out.append((start, n - 1))
            start, held = n, 0
        held += len(text)
    if pages:
        out.append((start, len(pages)))
    return out


def first_page(plan: Mapping[str, Any], city: str) -> int:
    """The page of the plan, as its url opens it, on which the PDF read begins
    (``first_page`` in plan_sources.yaml; 1 unless the PDF is cut from a longer plan),
    so that each item's page is the plan's own page and a "#page=N" link finds it."""
    raw = plan.get("first_page", 1)
    if isinstance(raw, bool) or not isinstance(raw, int) or raw < 1:
        raise SystemExit(f"{city}: first_page {raw!r} is not a page number")
    return raw


def plan_text(name: str, pages: Sequence[str]) -> str:
    body = "".join(f"=== PDF page {n} ===\n{t}\n\n" for n, t in enumerate(pages, start=1))
    return f"PLAN TEXT ({name})\n\n{body}"


def estimate(pages: Sequence[str], calls: int) -> dict[str, Any]:
    """Tokens and dollars for reading a plan in ``calls`` calls: the plan's text is
    written to the cache once and read from it after (about four characters a token)."""
    tokens = sum(len(p) for p in pages) // 4 + 2_000 * calls
    output = max(OUTPUT_GUESS, OUTPUT_PER_CALL * calls)
    usd = (
        tokens * PRICE_PER_MTOK["cache_write"]
        + tokens * (calls - 1) * PRICE_PER_MTOK["cache_read"]
        + output * PRICE_PER_MTOK["output"]
    ) / 1e6
    return {"input_tokens": tokens, "calls": calls, "output_tokens": output, "usd": round(usd, 2)}


PROMPT = """The text above is a city's adopted transportation plan, page by page.
"=== PDF page N ===" starts PDF page N, counted from the PDF's first page: use those
numbers, never the page numbers printed in the plan.

List every location-specific item that STARTS on PDF pages {first} to {last}: every
row of every project table (bikeways, walkways, sidewalk gaps, crossings, spot or
intersection improvements, Safe Routes to School items, corridor projects), every
project cutsheet, and every problem spot residents named (survey or workshop
comments) that names a street. Include tables of every kind: a walkway or sidewalk
table counts as much as a bikeway table. Skip items with no street or place.

For each item give:
- id: the plan's own id as printed (e.g. "B52", "PP7", "#34"), else "".
- what: what the plan says the item is, one of:
  "project" (something the city proposes, recommends or has scheduled, and has not
  finished), "resident" (what a resident or other person asked for or said, in a survey,
  workshop, open house, web map or letter, even where it asks for a project),
  "finished" (already built or completed), "problem" (a barrier, a high-crash street or
  another problem the plan lists without proposing a project there) or "other" (counts,
  studies, other plans, anything else). Where the plan does not say it is a project,
  it is not one.
- type: "bike", "walk" or "both" (who it serves; a sidewalk or walkway is "walk").
- kind: "spot" (one intersection or point), "segment" (a stretch of one street
  between two limits) or "area" (a district, a school area, a network).
- street: the street it is on, as written.
- cross_a, cross_b: the limits as written: for a spot the cross street in cross_a;
  for a segment its two ends (e.g. "Berry Ave", "Los Altos city limit (N of
  Covington Rd)"). "" where the plan names none. Never invent or tidy a limit.
- priority, cost, status: as printed (tier, rank, score, dollars, "proposed",
  "funded", "built"...), else "".
- page: the PDF page the item's text is on.
- table: the table's or list's name as printed (e.g. "Table 17: Walkway
  Recommendations"), else a short description of where it is ("project cutsheet").
- quote: 5 to 30 words copied exactly, character for character, from that page's
  text above, that identify the item (usually its row). No ellipses, no
  paraphrase, no words joined from different pages.

Answer with one JSON object only, no prose around it:
{{"items": [{{"id": "", "what": "", "type": "", "kind": "", "street": "",
"cross_a": "", "cross_b": "", "priority": "", "cost": "", "status": "", "page": 0, "table": "",
"quote": ""}}]}}
If no item starts on these pages, answer {{"items": []}}."""


def call(client: Any, plan: str, first: int, last: int) -> tuple[list[dict[str, Any]], dict]:
    """Ask for the items starting on pages ``first`` to ``last``; the plan's text is the
    same cached prefix on every call."""
    with client.beta.messages.stream(
        model=MODEL,
        max_tokens=MAX_TOKENS,
        thinking={"type": "adaptive"},
        output_config={"effort": "medium"},
        betas=[FALLBACK_BETA],
        extra_body={"fallbacks": "default"},
        messages=[
            {
                "role": "user",
                "content": [
                    {"type": "text", "text": plan, "cache_control": {"type": "ephemeral"}},
                    {"type": "text", "text": PROMPT.format(first=first, last=last)},
                ],
            }
        ],
    ) as stream:
        msg = stream.get_final_message()
    u = msg.usage
    usage = {
        "input_tokens": int(getattr(u, "input_tokens", 0) or 0),
        "cache_creation_input_tokens": int(getattr(u, "cache_creation_input_tokens", 0) or 0),
        "cache_read_input_tokens": int(getattr(u, "cache_read_input_tokens", 0) or 0),
        "output_tokens": int(getattr(u, "output_tokens", 0) or 0),
    }
    where = f"pages {first}-{last}"
    if msg.stop_reason == "max_tokens":
        raise RuntimeError(
            f"{where}: the answer reached max_tokens ({MAX_TOKENS}); use smaller page ranges"
        )
    if msg.stop_reason == "refusal":
        raise RuntimeError(f"{where}: the model refused ({getattr(msg, 'stop_details', None)})")
    text = "".join(b.text for b in msg.content if getattr(b, "type", "") == "text")
    try:
        got, _ = json.JSONDecoder().raw_decode(text[text.index("{") :])
    except ValueError as err:
        raise RuntimeError(f"{where}: no JSON object in the answer ({err})") from err
    items = got.get("items") if isinstance(got, dict) else None
    # PI-01: an answer without a list of items is a failed range, not an empty one.
    if not isinstance(items, list) or not all(isinstance(i, dict) for i in items):
        raise RuntimeError(f"{where}: the answer has no list of items")
    return items, usage


def cost(usage: dict[str, int]) -> float:
    return round(
        (
            usage.get("input_tokens", 0) * PRICE_PER_MTOK["input"]
            + usage.get("cache_creation_input_tokens", 0) * PRICE_PER_MTOK["cache_write"]
            + usage.get("cache_read_input_tokens", 0) * PRICE_PER_MTOK["cache_read"]
            + usage.get("output_tokens", 0) * PRICE_PER_MTOK["output"]
        )
        / 1e6,
        4,
    )


def on_page(quote: str, text: str) -> bool:
    """Whether a normalized quote is in normalized page text as whole words (PI-02)."""
    return bool(quote) and re.search(rf"(?<!\w){re.escape(quote)}(?!\w)", text) is not None


def verify(
    found: Iterable[dict[str, Any]], pages: Sequence[str], shift: int = 0
) -> tuple[list[dict], list[dict]]:
    """The items whose quote is on the page they cite, and the rest with the reason.
    Items without the plan's own id get one from their page (``p12.3``). ``shift``
    (``first_page`` - 1) turns the PDF's pages into the plan's in a reason."""
    normed = [norm(p) for p in pages]
    kept: list[dict] = []
    dropped: list[dict] = []
    per_page: dict[int, int] = {}
    for raw in found:
        item = {f: raw.get(f, "") for f in FIELDS}
        for f in FIELDS:
            if f != "page":
                item[f] = "" if item[f] is None else str(item[f]).strip()
        try:
            page = int(raw.get("page") or 0)
        except TypeError, ValueError:
            page = 0
        item["page"] = page
        quote = norm(item["quote"])
        item["what"] = item["what"].lower()
        reason = ""
        if not 1 <= page <= len(pages):
            reason = f"page {raw.get('page')!r} is not in the PDF"
        elif len(quote.split()) < MIN_QUOTE_WORDS:
            reason = f"quote has fewer than {MIN_QUOTE_WORDS} words"
        elif not on_page(quote, normed[page - 1]):
            elsewhere = [n for n, t in enumerate(normed, start=1) if on_page(quote, t)]
            reason = f"quote not on page {page + shift}" + (
                f" (it is on page {', '.join(str(n + shift) for n in elsewhere)})"
                if elsewhere
                else ""
            )
        elif item["what"] not in WHAT:
            reason = f"what it is, {item['what']!r}, is not one of {', '.join(WHAT)}"
        if reason:
            dropped.append({**item, "reason": reason})
            continue
        if not item["id"]:
            per_page[page] = per_page.get(page, 0) + 1
            item["id"] = f"p{page}.{per_page[page]}"
        kept.append(item)
    return kept, dropped


def extract(
    city: str,
    *,
    root: Path,
    sources: Path,
    yes: bool = False,
    force: bool = False,
    client: Any = None,
    read_pages: PageReader = pdf_pages,
    today: dt.date | None = None,
    say: Callable[[str], None] = print,
) -> Path | None:
    """Read a city's plan into its items file; ``None`` when nothing was sent."""
    plan = source(sources, city)
    # Checked before anything is read or sent, so a bad value costs nothing.
    shift = first_page(plan, city) - 1
    if not plan.get("pdf"):
        raise SystemExit(f"{city}: no pdf in {sources}")
    pdf = root / str(plan["pdf"])
    out = items_path(root, city)
    digest = sha256(pdf)
    if out.exists() and not force:
        held = json.loads(out.read_text())
        if held.get("pdf_sha256") == digest:
            say(f"{city}: {out} is from this PDF already; --force reads it again")
            return out
    pages = read_pages(pdf)
    ranges = chunks(pages, CHUNK_CHARS)
    guess = estimate(pages, len(ranges))
    say(
        f"{city}: {len(pages)} pages in {guess['calls']} calls; about"
        f" {guess['input_tokens']:,} input tokens (cached after the first call) and"
        f" {guess['output_tokens']:,} output tokens: about ${guess['usd']:.2f}"
    )
    if not yes:
        say(f"{city}: nothing sent; add --yes to read the plan")
        return None
    if client is None:
        import anthropic

        client = anthropic.Anthropic()
    text = plan_text(pdf.name, pages)
    found: list[dict[str, Any]] = []
    usage = {
        "input_tokens": 0,
        "cache_creation_input_tokens": 0,
        "cache_read_input_tokens": 0,
        "output_tokens": 0,
    }
    for first, last in ranges:
        got, used = call(client, text, first, last)
        found += got
        for k, v in used.items():
            usage[k] += v
        say(f"{city}: pages {first}-{last}: {len(got)} items, {used['output_tokens']:,} out")
    kept, dropped = verify(found, pages, shift)
    for item in (*kept, *dropped):
        if isinstance(item.get("page"), int) and item["page"] > 0:
            item["page"] += shift
    record = {
        "city": city,
        "plan": plan.get("name", ""),
        "url": plan.get("url", ""),
        "pdf": str(plan["pdf"]),
        "pdf_sha256": digest,
        "first_page": shift + 1,
        "model": MODEL,
        "extracted": (today or dt.date.today()).isoformat(),
        "calls": len(ranges),
        "usage": usage,
        "cost_usd": cost(usage),
        "items": kept,
        "dropped": dropped,
    }
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(record, indent=1, ensure_ascii=False) + "\n")
    say(
        f"{city}: wrote {out}: {len(kept)} items, {len(dropped)} dropped, ${record['cost_usd']:.2f}"
    )
    return out


# --- stage 1, from a table: a plan's own project list ----------------------------------


def _cell(row: Mapping[Any, Any], column: object) -> str:
    """A table cell as text: "" for a column not given or a blank cell; a whole number
    read as a decimal ("3007.0") written whole."""
    if not column:
        return ""
    text = str(row.get(str(column)) or "").strip()
    return text.removesuffix(".0") if re.fullmatch(r"\d+\.0", text) else text


def _spelled(name: str) -> str:
    """A street name a table gives in capitals ("10TH AV"), in the case a report uses
    ("10th Av"); a name already in mixed case is left as the plan wrote it."""
    if name != name.upper():
        return name
    return " ".join(w[:1] + w[1:].lower() for w in name.split())


COLUMNS = ("id", "street", "cross_a", "cross_b", "use", "status", "priority")


def table_items(table: Mapping[str, Any], root: Path) -> list[dict[str, Any]]:
    """The items of a plan's project tables (``table`` in its plan source), one for
    each row that proposes something: a ``segments`` row is a stretch of ``street``
    from ``cross_a`` to ``cross_b``, a ``spots`` row a spot where ``street`` meets
    ``cross_a``. An item has no page; ``row`` names the table and the row's ID, which
    a report cites in its place. Rows whose ``use`` is listed in ``skip`` (a table
    row that keeps what is there) propose nothing and are left out. ``names`` gives
    the map's spelling of a street the table spells otherwise ("MLK Jr Wy", a typo),
    so its rows can be placed; the quote keeps the table's own words."""
    names = {str(k): str(v) for k, v in (table.get("names") or {}).items()}

    def street(row: Mapping[Any, Any], column: object) -> str:
        said = _cell(row, column)
        return _spelled(names.get(said, said))

    out: list[dict[str, Any]] = []
    for kind, part in (("segment", "segments"), ("spot", "spots")):
        spec = table.get(part)
        if not spec:
            continue
        frame = pd.read_csv(root / spec["file"], dtype=str, keep_default_na=False)
        # OPT-02: a column the source names that the table lacks (a renamed or padded
        # header) stops the run, so no rule (``skip``) is passed over unseen.
        wanted = {str(spec[k]) for k in COLUMNS if spec.get(k)}
        if missing := sorted(wanted - set(frame.columns)):
            raise SystemExit(f"{spec['file']}: no column {', '.join(map(repr, missing))}")
        skip = {str(s) for s in spec.get("skip", [])}
        title = str(spec["title"])
        for row in frame.to_dict("records"):
            use = _cell(row, spec.get("use"))
            if use in skip:
                continue
            ident = _cell(row, spec["id"])
            on, a = street(row, spec["street"]), street(row, spec["cross_a"])
            b = street(row, spec.get("cross_b")) if kind == "segment" else ""
            priority = _cell(row, spec.get("priority"))
            status = _cell(row, spec.get("status"))
            given = [_cell(row, spec[k]) for k in ("street", "cross_a")]
            where = (
                f"{given[0]}, {given[1]} to {_cell(row, spec.get('cross_b'))}"
                if kind == "segment"
                else f"{given[0]} at {given[1]}"
            )
            said = [x for x in (use, status, priority and f"priority {priority}") if x]
            out.append(
                {
                    "id": ident,
                    "what": "project",
                    "type": str(spec.get("type") or table.get("type") or "both"),
                    "kind": kind,
                    "street": on,
                    "cross_a": a,
                    "cross_b": b,
                    "priority": priority,
                    "cost": "",
                    "status": status,
                    "page": None,
                    "row": f"{title}, ID {ident}",
                    "project": use,
                    "table": title,
                    "quote": f"{where}: {', '.join(said)}" if said else where,
                }
            )
    return out


def from_table(
    city: str,
    root: Path,
    sources: Path,
    today: dt.date | None = None,
    say: Callable[[str], None] = print,
) -> Path:
    """Write a city's items file from the project tables its plan publishes as data
    (``table`` in its plan source) rather than from the plan's PDF: no model, no cost.
    The record keeps each table's SHA-256, as ``extract`` keeps the PDF's."""
    src = source(sources, city)
    table = src.get("table")
    if not table:
        raise SystemExit(f"{city}: its plan source in {sources} gives no table")
    items = table_items(table, root)
    record = {
        "city": city,
        "plan": src["name"],
        "url": src["url"],
        "tables": {
            part: {"file": table[part]["file"], "sha256": sha256(root / table[part]["file"])}
            for part in ("segments", "spots")
            if table.get(part)
        },
        "extracted": (today or dt.date.today()).isoformat(),
        "cost_usd": 0.0,
        "items": items,
    }
    out = items_path(root, city)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(record, indent=1, ensure_ascii=False) + "\n")
    say(f"{city}: wrote {out}: {len(items)} items from the plan's tables")
    return out


# --- stage 2: match ------------------------------------------------------------------


# Street-type words as plans abbreviate them, read in full. Compass letters are left as
# they are (PRF-06): "N Street" is a street of its own, not "North Street".
NAME_WORDS = {
    "av": "avenue",
    "ave": "avenue",
    "st": "street",
    "rd": "road",
    "dr": "drive",
    "blvd": "boulevard",
    "ct": "court",
    "ln": "lane",
    "wy": "way",
    "pl": "place",
    "expy": "expressway",
    "hwy": "highway",
    "pkwy": "parkway",
    "cir": "circle",
    "ter": "terrace",
    # PS-01: every type ``road_key`` strips, by the same spellings, so a type it leaves
    # out of the key is never read here as no type at all ("Birch Expwy", "Birch Bl").
    **{k.lower(): v.lower() for k, v in CALIFORNIA.every_type.items() if k != v},
}
STREET_TYPES = set(NAME_WORDS.values())
DIRECTION_WORDS = {"n", "s", "e", "w", "north", "south", "east", "west"}


def name_key(name: str) -> str:
    """A street's name with its type abbreviations read in full and case and stops left
    out, its street type kept: "Maple Ave." and "Maple Avenue" agree, "Maple Ct" does
    not."""
    words = re.sub(r"[^a-z0-9]+", " ", name.lower()).split()
    return " ".join(NAME_WORDS.get(w, w) for w in words)


def street_type(name: str) -> str | None:
    """The street type a name gives ("court" for "Oak Ct."), or None without one."""
    words = name_key(name).split()
    while len(words) > 1 and words[-1] in DIRECTION_WORDS:  # PRF-05: "Oak Ct N"
        words.pop()
    return words[-1] if words and words[-1] in STREET_TYPES else None


def _same_street(names: Iterable[str], street: str) -> bool:
    """Whether a plan item's street is one a finding names: the same name, and (PRF-05)
    not another street type where both give one ("Oak Street" is not "Oak Court")."""
    kind = street_type(street)
    return any(
        road_key(n) == road_key(street) and (kind is None or street_type(n) in (None, kind))
        for n in names
    )


def _direction(name: str) -> str | None:
    """The direction a street's name gives ("north" for "N Birch Ln" or "Birch Lane
    North"), or None without one; a name that is only a direction word gives none."""
    words = name_key(name).split()
    if len(words) < 2:
        return None
    full = {"n": "north", "s": "south", "e": "east", "w": "west"}
    for word in (words[0], words[-1]):
        if word in DIRECTION_WORDS:
            return full.get(word, word)
    return None


def _named_alike(names: Iterable[str], street: str) -> bool:
    """PS-01: whether a plan item's street is one of a place's streets by its full name:
    the same name, and neither another street type nor another direction where both give
    one ("Birch Lane" is "Birch Ln", not "Birch Court" or "North Birch Lane" for
    "South Birch Lane")."""
    kind, way = street_type(street), _direction(street)

    def agree(a: str | None, b: str | None) -> bool:
        return a is None or b is None or a == b

    return any(
        road_key(n) == road_key(street)
        and agree(kind, street_type(n))
        and agree(way, _direction(n))
        for n in names
    )


def _street_names(text: str) -> list[str]:
    """The street names in a route finding's words, as ``_streets_in`` reads them."""
    text = re.sub(r"\([^)]*\)", "", str(text)).split(":")[0]
    text = re.split(r"\s+(?:near|between|from)\s+", text)[0]
    return [p.strip() for p in re.split(r"\s+and\s+|\s*/\s*", text) if p.strip()]


def _streets_in(text: str) -> set[str]:
    """Street keys named in a route finding's words: "A: B to C" and "A near B" name A
    (PRF-02: B only says where on A); "A and B" or "A / B" names both; a bracketed note
    is left out."""
    text = re.sub(r"\([^)]*\)", "", str(text)).split(":")[0]
    text = re.split(r"\s+(?:near|between|from)\s+", text)[0]
    parts = re.split(r"\s+and\s+|\s*/\s*", text)
    return {k for k in (road_key(p.strip()) for p in parts) if k}


def findings(facts: dict[str, Any], table: pd.DataFrame) -> list[dict[str, Any]]:
    """The report's places: each corner of each entry, each place to watch, each
    route-study place and barrier; with their point and street keys."""
    keys_at = {
        int(i): {road_key(s) for s in str(k).split(";") if s.strip()}
        for i, k in zip(table.intersection, table.street_keys, strict=True)
        if pd.notna(k)
    }

    def keys(where: dict[str, Any]) -> set[str]:
        at = where.get("intersection")
        return set(keys_at.get(int(at), set())) if at is not None else set()

    out: list[dict[str, Any]] = []
    for entry in facts.get("entries", []):
        for corner in entry.get("corners", []):
            out.append(
                {
                    "id": entry["id"],
                    "section": "stand-out corner",
                    "name": corner["name"],
                    "point": (corner["lat"], corner["lon"]),
                    "streets": keys(corner) or _streets_in(corner["name"]),
                    "names": _street_names(corner["name"]),
                }
            )
    for place in facts.get("watch", []):
        out.append(
            {
                "id": place["id"],
                "section": "place to watch",
                "name": place["name"],
                "point": (place["lat"], place["lon"]),
                "streets": keys(place) or _streets_in(place["name"]),
                "names": _street_names(place["name"]),
            }
        )
    for r in facts.get("modelled_risk") or []:
        out.append(
            {
                "id": r["id"],
                "section": "modeled risk",
                "name": r["name"],
                "point": (r["lat"], r["lon"]),
                "streets": keys(r) or _streets_in(r["name"]),
                "names": _street_names(r["name"]),
            }
        )
    rf = facts.get("route_findings") or {}
    for p in rf.get("places", []):
        out.append(
            {
                "id": route_id(p),
                "section": f"route study ({p.get('mode')})",
                "name": f"{p.get('kind')}: {p.get('where')}",
                "point": (p["lat"], p["lon"]),
                "streets": _streets_in(p.get("where", "")),
                "names": _street_names(p.get("where", "")),
                "along": p.get("kind") == "street",
            }
        )
    for b in rf.get("barriers", []):
        out.append(
            {
                "id": route_id(b),
                "section": f"route study ({b.get('mode')})",
                "name": f"{b.get('treatment')}: {b.get('label')}",
                "point": (b["lat"], b["lon"]),
                "streets": _streets_in(b.get("label", "")),
                "names": _street_names(b.get("label", "")),
                # A street: only a plan item on that street speaks of it, not one on a
                # street that crosses it near the point the study gives.
                "along": True,
            }
        )
    return out


def route_id(item: Mapping[str, Any]) -> str:
    """A route-study place or barrier's id in a match, from its study, mode, words and
    point, so the report finds it again whatever order the findings are listed in."""
    # PRF-01: a place and a barrier can share study, mode, words and point; their kinds
    # keep them apart, since a street is matched by its own rule.
    kind = "barrier" if "label" in item else "place"
    words = item.get("where") or item.get("label") or ""
    at = ",".join(
        f"{float(item[k]):.5f}" if item.get(k) is not None else "" for k in ("lat", "lon")
    )
    return f"route:{kind}:{item.get('study')}:{item.get('mode')}:{words}:{at}"


def place(
    items: Iterable[dict[str, Any]], places: list[tuple[set[str], Point]]
) -> tuple[list[tuple[dict, Project]], list[dict]]:
    """Items placed on the map, and the ones that could not be, each with why."""
    placed: list[tuple[dict, Project]] = []
    unplaced: list[dict] = []
    for item in items:
        project = project_of(item, places)
        if project.missing:
            unplaced.append({**item, "why": project.missing})
        else:
            placed.append((item, project))
    return placed, unplaced


def _ref(item: dict[str, Any]) -> dict[str, Any]:
    return {
        "id": item.get("id", ""),
        "what": item.get("what", ""),
        "type": item.get("type", ""),
        "walking_only": item.get("type") == "walk",
        "kind": item.get("kind", ""),
        "street": item.get("street", ""),
        "cross_a": item.get("cross_a", ""),
        "cross_b": item.get("cross_b", ""),
        "priority": item.get("priority", ""),
        "page": item.get("page"),
        # An item from a plan's project table has a row where a page would be.
        "row": item.get("row", ""),
        "status": item.get("status", "") if item.get("row") else "",
        "project": item.get("project", ""),
        "table": item.get("table", ""),
        "quote": item.get("quote", ""),
    }


def match(facts: dict[str, Any], table: pd.DataFrame, plan: dict[str, Any]) -> dict[str, Any]:
    places = intersections(table)
    placed, unplaced = place(plan.get("items", []), places)
    rows = []
    for f in findings(facts, table):
        found = []
        for item, project in placed:
            # PRF-04: a street finding naming no street has no evidence of one shared.
            if f.get("along") and not _same_street(f["names"], project.street):
                continue
            gap = distance(f["point"], project)
            if gap <= NEAR_M:
                found.append(
                    {
                        **_ref(item),
                        "tag": "in plan" if gap <= IN_M else "near plan",
                        "metres": round(gap),
                    }
                )
        found.sort(key=lambda m: (m["metres"], str(m["id"])))
        look = [
            {
                **_ref(item),
                "why": item["why"],
                # PS-01: by its full name too, for a report to say the plan names the
                # street; a key alone joins Birch Lane and Birch Court.
                "same_street": _named_alike(f.get("names", []), item["street"]),
            }
            for item in unplaced
            if item.get("street")
            and road_key(item["street"]) in f["streets"]
            and (not f.get("along") or _same_street(f["names"], item["street"]))
        ]
        tags = {m["tag"] for m in found}
        rows.append(
            {
                "id": f["id"],
                "section": f["section"],
                "name": f["name"],
                "point": list(f["point"]),
                "tag": "in plan"
                if "in plan" in tags
                else "near plan"
                if tags
                else "needs a human look"
                if look
                else "not in plan",
                "walking_only": bool(found) and all(m["walking_only"] for m in found),
                "items": found,
                "needs_a_human_look": look,
            }
        )
    return {
        "city": facts["city"],
        "plan": {k: plan.get(k) for k in ("plan", "url", "pdf", "pdf_sha256", "extracted")},
        "rule": (
            f"in plan: within {IN_M:g} m of a placed plan item; near plan: within {NEAR_M:g} m;"
            " needs a human look: an item on one of its streets whose limits could not be placed"
        ),
        "placed": len(placed),
        "not_placed": len(unplaced),
        "findings": rows,
    }


def _say(m: dict[str, Any], url: str) -> str:
    where = m["street"] + (f" at {m['cross_a']}" if m["kind"] == "spot" else "")
    if m["kind"] == "segment":
        where += f", {m['cross_a'] or '?'} to {m['cross_b'] or '?'}"
    walk = " **walking only**" if m["walking_only"] else ""
    if m.get("row"):
        # A project table's row is cited by its ID; its table is in the row.
        cited = f"[{m['row']}]({url})" if url else m["row"]
        return f'{m["id"]} ({m["type"]}{walk}) {where}, {cited}: "{m["quote"]}"'
    page = f"p.{m['page']}"
    if url:
        page = f"[{page}]({url}#page={m['page']})"
    table = f", {m['table']}" if m["table"] else ""
    return f'{m["id"]} ({m["type"]}{walk}) {where}{table}, {page}: "{m["quote"]}"'


def summary(found: dict[str, Any]) -> str:
    plan = found["plan"]
    url = str(plan.get("url") or "")
    lines = [
        f"# Plan match: {found['city']['name']} (internal, not for publishing)",
        "",
        f"Plan: {plan.get('plan') or plan.get('pdf')}, items read {plan.get('extracted')}.",
        f"Rule: {found['rule']}.",
        f"{found['placed']} items placed on the map; {found['not_placed']} could not be.",
        "",
    ]
    for f in found["findings"]:
        tag = f["tag"] + (" (walking only)" if f["walking_only"] else "")
        lines.append(f"## {f['id']} {f['name']}: {tag}")
        lines.append("")
        lines.append(f"_{f['section']}_")
        lines.append("")
        for m in f["items"]:
            lines.append(f"- {m['tag']}, {m['metres']} m: {_say(m, url)}")
        for m in f["needs_a_human_look"]:
            lines.append(f"- needs a human look ({m['why']}): {_say(m, url)}")
        if not f["items"] and not f["needs_a_human_look"]:
            lines.append("- nothing in the plan's items here")
        lines.append("")
    return "\n".join(lines)


# How far a confirmed place may be from where a person checked it: the same junction
# moves a few metres between OpenStreetMap snapshots, and the next junction is farther.
SAME_PLACE_M = 25.0
# What identifies a plan item across extractions: its page and the plan's own words for
# where it is (an item's id can change when the plan is read again).
ITEM_KEYS = ("page", "street", "cross_a", "cross_b", "type", "kind", "priority")


def _identity(item: Mapping[str, Any]) -> tuple:
    """An item as a whole: two items can share a printed id and page (PL-02)."""
    return tuple(str(item.get(k) or "") for k in ("id", *ITEM_KEYS, "quote"))


def _fits(f: Mapping[str, Any], item: Mapping[str, Any], c: Mapping[str, Any]) -> bool:
    """Whether a confirmation fits this item at this place: the place by its name and
    where it is (two junctions can share a name), the item by its page, ends, type, kind
    and priority (its id can change when the plan is read again)."""
    at: list = list(c.get("at") or [])
    return bool(
        c.get("place") == f.get("name")
        and len(at) == 2
        and f.get("point")
        and metres(tuple(f["point"]), (float(at[0]), float(at[1]))) <= SAME_PLACE_M
        and all(
            str(item.get(k) or "") == str((c.get("item") or {}).get(k) or "") for k in ITEM_KEYS
        )
    )


def _confirmed(found: Mapping[str, Any], confirm: Sequence[Mapping]) -> set[tuple[int, tuple]]:
    """PL-02: the (finding, item) pairs people confirmed. A confirmation that fits more
    than one place or more than one item is ambiguous and confirms nothing, so it is
    never applied to a place or a project the person did not check."""
    sure = set()
    for c in confirm:
        fits = {
            (i, _identity(m))
            for i, f in enumerate(found["findings"])
            for m in [*f["items"], *f["needs_a_human_look"]]
            if _fits(f, m, c)
        }
        if len(fits) == 1:
            sure |= fits
    return sure


# What saved items are where their heading does not tell, checked on the plans' pages.
CORRECTIONS = Path("config/plans/plan_corrections.yaml")

# A plan's own lists of what it proposes, by the heading an item was read under: for the
# items saved before each said what it is (``WHAT``).
ASKS = re.compile(
    r"recommend|projec\w* list|projects list|priorit|project ranking|tier [12]\b|north star"
    r"|proposed bikeway|improvement plan|near-term|longer-term|corridor stud|cutsheet"
    r"|\bplan \d+\b.*projects|bicycle boulevard|parallel routes|improvements? project\b"
    r"|los altos loop",
    re.IGNORECASE,
)
# What a plan prints beside them: what residents said, what is finished, counts, barriers.
OTHERWISE = re.compile(
    r"heard|open house|complet|\bbuilt\b|volumes|comment|survey|webmap|community|public"
    r"|challeng|barrier|scoring|support|bpac",
    re.IGNORECASE,
)


def _where(item: Mapping[str, Any]) -> tuple[str, ...]:
    return tuple(str(item.get(k) or "") for k in ("page", "street", "cross_a", "cross_b"))


def corrected(
    items: Iterable[Mapping[str, Any]], corrections: Sequence[Mapping[str, Any]]
) -> list[dict[str, Any]]:
    """The saved items, each that a city's corrections cover (``CORRECTIONS``) saying what
    it is: every item under a correction's heading, or only its ``rows`` (page, street and
    limits). An item that says so itself keeps that. A correction with a ``what`` that is
    not one of ``WHAT`` is an error."""
    said: dict[tuple[str, tuple[str, ...] | None], str] = {}
    for c in corrections:
        if c["what"] not in WHAT:
            raise ValueError(f"{CORRECTIONS}: {c['what']!r} is not one of {', '.join(WHAT)}")
        for row in c.get("rows") or [None]:
            key = None if row is None else tuple(str(v) for v in row)
            said[c["table"], key] = c["what"]
    out = []
    for item in items:
        table = str(item.get("table") or "")
        what = item.get("what") or said.get((table, _where(item))) or said.get((table, None))
        out.append({**item, "what": what} if what else dict(item))
    return out


def proposed(item: Mapping[str, Any]) -> bool:
    """Whether a plan item is from one of the plan's lists of what it proposes. A plan's
    saved items are every place it names, and it also names those of residents' comments,
    finished projects and barriers: a page must not call one of these the city's plan for
    the place. An item says what it is (``WHAT``); one saved before items did is judged by
    the heading it was read under, where "Complete Streets" is a kind of project and not a
    finished one."""
    if what := item.get("what"):
        return bool(what == "project")
    table = re.sub(r"complete streets?", "", str(item.get("table") or ""), flags=re.IGNORECASE)
    return bool(ASKS.search(table)) and not OTHERWISE.search(table)


def report_lines(found: dict[str, Any], confirm: Sequence[Mapping[str, Any]]) -> dict[str, Any]:
    """What a report says of each place from a match: items within 50 m by themselves,
    and a nearer look ("near plan", "needs a human look") only once a person lists it
    under its city in ``config/plans/plan_confirm.yaml``. Unconfirmed, an item on one of
    a place's streets that gives no limits at all is given under ``street``, for a place
    the plan does not otherwise name: the plan names its street, not where along it.
    Only what the plan proposes counts (``proposed``). ``mentioned`` has the places the
    plan names in some other way alone, such as in a resident's comment: a report cannot
    say the plan does not name them."""
    entries: dict[str, list[dict]] = {}
    seen: dict[str, set] = {}
    other: set[str] = set()
    # PL-01: a corridor has one finding for each of its corners, all under its id, so
    # the items of every corner are gathered under the one entry.
    sure = _confirmed(found, confirm)
    for i, f in enumerate(found["findings"]):
        shown = entries.setdefault(f["id"], [])
        had = seen.setdefault(f["id"], set())
        for m in [*f["items"], *f["needs_a_human_look"]]:
            key = _identity(m)
            if key in had or not (m.get("tag") == "in plan" or (i, key) in sure):
                continue
            had.add(key)
            if proposed(m):
                shown.append(m)
            else:
                other.add(f["id"])
    # A place the plan does not name is given the nearest item within the near distance,
    # with how far off it is, so a reader can look at it.
    nearest: dict[str, dict] = {}
    for f in found["findings"]:
        if entries[f["id"]]:
            continue
        for m in filter(proposed, f["items"]):
            if "metres" in m and m["metres"] < nearest.get(f["id"], {}).get("metres", NEAR_M + 1):
                nearest[f["id"]] = m
    # A place the plan does not name, on a street the plan names with no limits: the
    # plan names its street, though not where along it (Geoff, 2026-12-14:
    # Oakland's plans name whole streets, and "Not named in" read as if they did not).
    street: dict[str, list[dict]] = {}
    for f in found["findings"]:
        if entries[f["id"]]:
            continue
        held = street.setdefault(f["id"], [])
        known = {_identity(m) for m in held}
        for m in filter(proposed, f["needs_a_human_look"]):
            # Only an item with no limits at all: one whose limits could not be placed
            # still needs a person to look (they may put it elsewhere on the street).
            if m.get("cross_a") or m.get("cross_b") or not m.get("same_street"):
                continue
            if _identity(m) not in known:
                known.add(_identity(m))
                held.append(m)
    return {
        "plan": found["plan"],
        "entries": entries,
        "nearest": {k: v for k, v in nearest.items() if not entries[k]},
        "street": {k: v for k, v in street.items() if v},
        "mentioned": sorted(k for k in other if not entries[k]),
    }


def run_match(facts_path: Path, ranking_csv: Path, items: Path) -> Path:
    facts = json.loads(facts_path.read_text())
    plan = json.loads(items.read_text())
    # PI-03: another city's items would be placed at this city's corners of the same name.
    want = facts["city"]["id"] if isinstance(facts.get("city"), dict) else facts.get("city")
    if plan.get("city") != want:
        raise SystemExit(f"{items} holds items for {plan.get('city')!r}, not {want!r}")
    found = match(facts, pd.read_csv(ranking_csv), plan)
    (facts_path.parent / "plan_match.json").write_text(json.dumps(found, indent=1) + "\n")
    out = facts_path.parent / "plan_match.md"
    out.write_text(summary(found))
    return out


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(
        prog="python -m bike_safety_ca.plan_items",
        description=__doc__,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    sub = parser.add_subparsers(dest="command", required=True)
    ex = sub.add_parser("extract", help="read a city's plan PDF into its items file (costs money)")
    ex.add_argument("city", help="the city's id, as in plan_sources.yaml")
    ex.add_argument("--root", type=Path, default=Path(), help="where data/ is (default: here)")
    ex.add_argument("--sources", type=Path, default=SOURCES, help="plan_sources.yaml")
    ex.add_argument("--yes", action="store_true", help="send it, after the printed estimate")
    ex.add_argument("--force", action="store_true", help="read the plan even if it is unchanged")
    tb = sub.add_parser("table", help="read a city's plan project tables into its items (free)")
    tb.add_argument("city", help="the city's id, as in plan_sources.yaml")
    tb.add_argument("--root", type=Path, default=Path(), help="where data/ is (default: here)")
    tb.add_argument("--sources", type=Path, default=SOURCES, help="plan_sources.yaml")
    mt = sub.add_parser("match", help="match a report's places to the plan's items (free)")
    mt.add_argument("facts", type=Path, help="the city's facts.json")
    mt.add_argument("--ranking", type=Path, required=True, help="intersection_ranking.csv")
    mt.add_argument("--items", type=Path, required=True, help="the plan's items file")
    args = parser.parse_args(argv)
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(line_buffering=True)  # progress shows as each call ends
    if args.command == "extract":
        try:
            extract(args.city, root=args.root, sources=args.sources, yes=args.yes, force=args.force)
        except RuntimeError as err:
            sys.exit(f"{args.city}: {err}")
    elif args.command == "table":
        from_table(args.city, root=args.root, sources=args.sources)
    else:
        print(f"wrote {run_match(args.facts, args.ranking, args.items)}")


if __name__ == "__main__":
    main()
