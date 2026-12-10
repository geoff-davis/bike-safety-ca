"""Written passages for a city report, drafted by Claude from the city's facts.

``python -m bike_safety_ca.actions.narrative CITY`` (``make narrative CITY=...``)
reads ``output/reports/<city>/facts.json`` (and ``plan_check.json`` beside it),
asks the model for a summary, a sentence for each corner and place to watch, and
short routes, patterns and next-steps paragraphs, and writes ``narrative.json``
beside the facts. The rules the model is given are in ``narrative_prompt.md``.

Nothing written is trusted: :func:`check` takes every sentence apart and keeps it
only when each number, street and corner name in it matches a fact the sentence
cites, and no rule is broken. A part that fails is left out and the report keeps
its own template wording there; the reasons are kept in ``narrative.json``.

The model is asked again only when the facts, the rules or the model change (the
input's hash is kept), and never by ``make check`` or the site build, which only
read a ``narrative.json`` whose hash matches the facts they built.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import tempfile
from collections.abc import Iterable, Mapping, Sequence
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import yaml
from pydantic import BaseModel, Field, ValidationError

MODEL = "claude-opus-5-5"
PROMPT_VERSION = 1
PROMPT = Path(__file__).with_name("narrative_prompt.md")
FALLBACK_BETA = "server-side-fallback-2026-07-01"
MAX_TOKENS = 16000
PRICE_PER_MTOK = {"input": 4.0, "output": 20.0}  # US dollars, the model's list price
PLAN_SOURCES = "config/plans/plan_sources.yaml"
REPORTS = "output/reports"
NAME = "narrative.json"
KEY = "ANTHROPIC_API_KEY"
HEAVY_SCHOOL_TRIPS = 50  # school walking plus cycling trips a day through a corner
MOST_WORDS = 45
MOST_SUMMARY = 3
MOST_PARAGRAPH = 4

# --- what the model returns -------------------------------------------------------


class Sentence(BaseModel):
    text: str
    facts: list[str] = Field(description="ids of the facts the sentence uses")


class Line(BaseModel):
    id: str = Field(description="the corner's or place's id, such as corner.2 or watch.1")
    text: str
    facts: list[str]


class Draft(BaseModel):
    summary: list[Sentence] = []
    corners: list[Line] = []
    watch: list[Line] = []
    routes: list[Sentence] = []
    patterns: list[Sentence] = []
    next_steps: list[Sentence] = []


# --- the writer's input -------------------------------------------------------------


def plan_sources(path: Path, city: str) -> dict[str, Any] | None:
    """The city's plan source from ``plan_sources.yaml``, if listed."""
    if not path.exists():
        return None
    for item in yaml.safe_load(path.read_text()) or []:
        if item.get("city") == city:
            return dict(item)
    return None


def plan_page(source: Mapping[str, Any], plan_id: str) -> int | None:
    """The page of a plan project, or of the project it is part of (``PP12-B``: ``PP12``)."""
    pages = source.get("pages") or {}
    page = pages.get(plan_id, pages.get(plan_id.split("-")[0]))
    return int(page) if page else None


def plan_refs(
    check: Mapping[str, Any] | None,
    source: Mapping[str, Any] | None,
    facts: Mapping[str, Any] | None = None,
) -> dict:
    """``{entry id: {name, url, page}}`` for corners in the city's plan whose plan has
    an address and whose project a page. Near the plan is not in it. With ``facts``, a
    plan check made for another city, or whose corner at an id is not the corner the
    facts list there (the ranking changed since), gives nothing."""
    if not check or not source or not str(source.get("url") or "").strip():
        return {}
    names = {}
    if facts is not None:
        city = check.get("city")
        if (city.get("id") if isinstance(city, dict) else city) != facts["city"].get("id"):
            return {}
        names = {e["id"]: e["name"] for e in facts.get("entries", [])}
    refs = {}
    for corner in check.get("corners", []):
        nearest = corner.get("nearest") or {}
        page = plan_page(source, str(nearest.get("plan_id", "")))
        same = facts is None or names.get(corner.get("entry")) == corner.get("name")
        if corner.get("tag") == "in plan" and page and same:
            refs[corner["entry"]] = {"name": source["name"], "url": source["url"], "page": page}
    return refs


def school_trips(entry: Mapping[str, Any], numbers: Mapping[str, Any]) -> float:
    key = entry["id"]
    return sum(
        float(numbers.get(f"{key}.{n}", {}).get("value", 0))
        for n in ("school_walk_trips", "school_bike_trips")
    )


def children_first(facts: Mapping[str, Any]) -> list[str]:
    """Listed corners on heavy children's routes: on a route the city marked for
    children, or with at least ``HEAVY_SCHOOL_TRIPS`` modelled school trips a day."""
    numbers = facts.get("numbers", {})
    return [
        e["id"]
        for e in facts.get("entries", [])
        if e.get("routes", {}).get("kid_route") or school_trips(e, numbers) >= HEAVY_SCHOOL_TRIPS
    ]


def _strip(value: Any) -> Any:
    """The facts without map positions, which the writer has no use for."""
    if isinstance(value, dict):
        return {k: _strip(v) for k, v in value.items() if k not in ("lat", "lon", "intersection")}
    if isinstance(value, list):
        return [_strip(v) for v in value]
    return value


def writer_input(facts: Mapping[str, Any], plans: Mapping[str, Any]) -> dict[str, Any]:
    """What the model is given: the facts, each listed corner's plan reference, and the
    corners whose children's routes lead the summary."""
    held = _strip({k: v for k, v in facts.items() if k != "credits"})
    numbers = dict(held.get("numbers", {}))
    numbers["city.records_through"] = {"text": facts.get("records_through", "")}
    numbers["city.years"] = {"text": facts.get("years", "")}
    for entry in held.get("entries", []):
        ref = plans.get(entry["id"])
        if ref:
            entry["plan"] = f"{entry['id']}.plan"
            numbers[f"{entry['id']}.plan"] = {"text": ref["name"], "page": ref["page"]}
    held["numbers"] = numbers
    held["children_first"] = children_first(facts)
    return held


def input_hash(given: Mapping[str, Any]) -> str:
    text = json.dumps(given, sort_keys=True, ensure_ascii=False)
    blob = f"{MODEL}\n{PROMPT_VERSION}\n{PROMPT.read_text()}\n{text}"
    return hashlib.sha256(blob.encode()).hexdigest()


# --- the check ----------------------------------------------------------------------

FORBIDDEN = [
    (r"\bdeadl(y|iest)\b", "alarm word"),
    (r"\bmost dangerous\b", "alarm word"),
    (r"\bdeath ?traps?\b", "alarm word"),
    (r"\bfault\b|\bcaused by\b|\bblame", "fault or blame"),
    (r"\bfatal or serious\b", 'say "serious or fatal"'),
    (r"\b[A-Z]{1,3}\d{1,3}(-[A-Z0-9]+)?\b", "internal code"),
    (r"\bGeoff\b", "a person's name"),
    (r"\b(careless|reckless|distracted|drunk|speeding)\b", "describes the people involved"),
    (
        r"\b(worked|succeeded|failed|effective|ineffective|reduc\w*|improv\w*|prevent\w*"
        r"|helped|safer|because|due to|thanks to|as a result|led to|lead to|result\w*|cut|lower\w*"
        r"|dropp?\w*|fell|declin\w*|rose|increas\w*|halved|doubled)\b",
        "says what a change or a street did",
    ),
]
PRESCRIPTIONS = (
    r"\b(install\w*|build\w*|add\w*|protected|separated|buffer\w*|bike lanes?|lanes?|signals?"
    r"|signalized|roundabouts?|bulb-?outs?|curb extensions?|road diets?|beacons?|crosswalks?"
    r"|crossings?|speed (hump|bump|table)s?|bollards?|islands?|refuges?|medians?|narrow\w*"
    r"|daylight\w*|raised|lighting|sidewalks?|paths?|paint\w*|markings?|stop signs?"
    r"|diverters?|chicanes?|traffic calming|cycle ?tracks?|redesign\w*)\b"
)
PERCENT = re.compile(r"(?<![\w.])(\d+(?:\.\d+)?)\s*(?:%|per ?cent\b)", re.I)
PLAN_WORDS = r"\bplan\b|\bCSMP\b|\bATP\b"
# Counts are written in digits (rule 6); a spelled-out count cannot be checked.
WORD_COUNTS = re.compile(
    r"\b(zero|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|dozens?|hundreds?"
    r"|thousands?|none|(?:thir|four|fif|six|seven|eigh|nine)teen|twenty|thirty|forty|fifty"
    r"|sixty|seventy|eighty|ninety|several|many)\b|\bone\s+(?:\w+\s+){0,2}?(crash|crashes|corner|corners|place|trip"
    r"|trips|child|cyclist|people|person)\b",
    re.I,
)
# Words after a number that say what it counts, and the fact a matching value must be.
MEASURES = [
    (r"serious|fatal|severe", ("severe_crashes", "fatal_crashes")),
    (r"child", ("child_crashes",)),
    (r"injur", ("injury_crashes",)),
    (r"walk", ("walk_trips", "school_walk_trips")),
    (r"cycling trip|bike trip|riding", ("bike_trips", "school_bike_trips")),
]
STREET_TYPES = (
    "Road|Street|Avenue|Drive|Boulevard|Way|Lane|Expressway|Court|Place|Real|Parkway"
    "|Highway|Terrace|Circle|Plaza|Square|Alley|Loop|Trail|Path|Row|Crescent|Walk|Commons"
    "|Rd|St|Ave|Blvd|Dr|Ct|Ln|Pl|Pkwy|Hwy|Ter|Cir"
)
STREET = re.compile(rf"((?:[\w'.-]+\s+){{1,4}})({STREET_TYPES})\b", re.I)
# Lower-case words before a street type that make it an ordinary noun ("a hard street").
COMMON = set(
    "a an the this that these those its each every any some same hard busy side"
    " cross city school local quiet nearby other one two of on at to from along".split()
)
# Words a next step may use besides its cited step's own words and place names.
STEP_WORDS = set(
    "and or for with its their city city's staff also both these corners corner them"
    " here there".split()
)
NUMBER = re.compile(r"(?<![\w.])\d[\d,]*(?:\.\d+)?")


class Index:
    """The facts a sentence may cite, by id."""

    def __init__(self, given: Mapping[str, Any]) -> None:
        self.numbers: dict[str, Any] = dict(given.get("numbers", {}))
        self.items: dict[str, Mapping[str, Any]] = {}
        for group in ("entries", "watch", "patterns", "next_steps"):
            for item in given.get(group, []):
                self.items[item["id"]] = item
        self.city = str(given.get("city", {}).get("name", ""))
        self.children = list(given.get("children_first", []))

    def known(self, key: str) -> bool:
        return key in self.numbers or key in self.items

    def owner(self, key: str) -> Mapping[str, Any] | None:
        """The corner, place or pattern a fact id belongs to (``corner.2.x``: ``corner.2``)."""
        parts = key.split(".")
        for n in range(len(parts), 0, -1):
            found = self.items.get(".".join(parts[:n]))
            if found:
                return found
        return None

    def names(self, keys: Iterable[str]) -> str:
        """Every name the cited facts cover, lower-cased, one per line."""
        out = [self.city]
        for key in keys:
            item = self.owner(key)
            if item:
                out.append(str(item.get("name", "")))
                for corner in item.get("corners", []):
                    out.append(str(corner.get("name", "")))
                    out.extend(str(r) for r in corner.get("roads", []))
                for d in item.get("destinations", []):
                    out.append(str(d.get("name", d)) if isinstance(d, dict) else str(d))
            n = self.numbers.get(key, {})
            out.append(str(n.get("text", "")))
        return "\n".join(out).lower()

    def values(self, keys: Iterable[str]) -> set[float]:
        """Every number the cited facts hold: values, numbers in their texts and names."""
        found: set[float] = set()
        for key in keys:
            n = self.numbers.get(key)
            if n:
                if isinstance(n.get("value"), int | float):
                    found.add(round(float(n["value"]), 2))
                if isinstance(n.get("page"), int):
                    found.add(float(n["page"]))
            found |= _numbers(self.names([key]))
            item = self.items.get(key)
            if item and isinstance(item.get("place"), int):
                found.add(float(item["place"]))
        return found


def _numbers(text: str) -> set[float]:
    return {float(m.replace(",", "")) for m in NUMBER.findall(text)}


def _streets_ok(text: str, names: str) -> list[str]:
    """Street names in the text that no cited fact covers."""
    bad = []
    for m in STREET.finditer(text):
        words = m.group(1).split()
        tail = m.group(2).lower()
        if m.group(2).islower() and words[-1].lower() in COMMON:
            continue  # an ordinary noun: "a hard street", "the road"
        if not any(f"{' '.join(words[i:]).lower()} {tail}" in names for i in range(len(words))):
            bad.append(m.group(0).strip())
    return bad


def mentions(text: str, item: Mapping[str, Any]) -> bool:
    """The text names the corner or place, or one of its streets."""
    low = text.lower()
    whole = [str(item.get("name", ""))] + [str(c.get("name", "")) for c in item.get("corners", [])]
    if any(n and n.lower() in low for n in whole):
        return True
    # Or every street of the place: a shared street alone names another corner too.
    parts = [[n.strip() for n in str(item.get("name", "")).split("/") if n.strip()]]
    parts += [[str(r) for r in c.get("roads", [])] for c in item.get("corners", [])]
    return any(len(ps) > 1 and all(r.lower() in low for r in ps) for ps in parts)


def _measured(sentence: str, cited: Sequence[str], index: Index) -> list[str]:
    """Numbers followed by words naming what they count must match a cited fact of
    that kind ("1 serious or fatal crash" needs a cited count of severe crashes of 1)."""
    problems = []
    said = {round(n, 2) for n in _numbers(sentence)}
    for words, kinds in MEASURES:
        if (
            re.search(words, sentence.lower())
            and said
            and not any(
                k.endswith(kinds)
                and isinstance(index.numbers[k].get("value"), int | float)
                and round(float(index.numbers[k]["value"]), 2) in said
                for k in cited
                if k in index.numbers
            )
        ):
            problems.append(f"names {kinds[0]} but gives none of the cited counts of it")
    for m in NUMBER.finditer(sentence):
        n = round(float(m.group(0).replace(",", "")), 2)
        after = " ".join(sentence[m.end() :].split()[:3]).lower()
        for words, kinds in MEASURES:
            if re.search(words, after) and not any(
                k.endswith(kinds)
                and isinstance(index.numbers[k].get("value"), int | float)
                and round(float(index.numbers[k]["value"]), 2) == n
                for k in cited
                if k in index.numbers
            ):
                problems.append(f"number {n:g} is not a cited count of {kinds[0]}")
    return problems


def _percent_ok(p: float, cited: Sequence[str], index: Index) -> bool:
    """A percentage matches a cited share whose own crash count is at least 5."""
    for k in cited:
        share = index.numbers.get(k, {})
        if not k.endswith(".share"):
            continue
        base = index.numbers.get(k.removesuffix(".share") + ".crashes", {}).get("value", 0)
        value = share.get("value")
        matches = p in _numbers(str(share.get("text", ""))) or (
            isinstance(value, int | float) and abs(value * 100 - p) < 0.5
        )
        if matches and float(base) >= 5:
            return True
    return False


def check(
    sentence: str, cited: Sequence[str], index: Index, field: str, most_words: int = MOST_WORDS
) -> list[str]:
    """Why a sentence cannot be used; empty when it can."""
    problems = [f"unknown fact {k}" for k in cited if not index.known(k)]
    if not cited:
        problems.append("cites no fact")
    if len(sentence.split()) > most_words:
        problems.append("too long")
    if len(re.findall(r"[.!?](?:\s+|$)", sentence.strip())) > 1:
        problems.append("more than one sentence")
    values = index.values(cited)
    for n in sorted(_numbers(sentence)):
        if round(n, 2) not in values:
            problems.append(f"number {n:g} not in the cited facts")
    for m in WORD_COUNTS.finditer(sentence):
        problems.append(f"count in words ({m.group(0)}): write it in digits")
    problems += _measured(sentence, cited, index)
    for street in _streets_ok(sentence, index.names(cited)):
        problems.append(f"street {street} not in the cited facts")
    for pattern, why in FORBIDDEN:
        if re.search(pattern, sentence, flags=re.I if "A-Z" not in pattern else 0):
            problems.append(why)
    for m in PERCENT.finditer(sentence):
        if not _percent_ok(float(m.group(1)), cited, index):
            problems.append(f"{m.group(0)} is not a cited share of at least 5 crashes")
    if re.search(PLAN_WORDS, sentence, flags=re.I) and not any(k.endswith(".plan") for k in cited):
        problems.append("names the city's plan without a plan reference")
    for k in cited:
        owner = index.owner(k)
        if (
            owner
            and str(owner.get("id", "")).startswith(("corner.", "watch."))
            and not mentions(sentence, owner)
        ):
            problems.append(f"cites {k} for a place the sentence does not name")
    if field == "next_steps":
        if re.search(PRESCRIPTIONS, sentence, flags=re.I):
            problems.append("prescribes a design")
        steps = [index.items[k] for k in cited if k.startswith("step.") and k in index.items]
        if not steps:
            problems.append("a next step that cites none of the facts' next steps")
        allowed = set(re.findall(r"[a-z']+", index.names(cited))) | COMMON | STEP_WORDS
        for step in steps:
            allowed |= set(re.findall(r"[a-z']+", str(step.get("text", "")).lower()))
        extra = sorted(
            {w for w in re.findall(r"[a-z']+", sentence.lower()) if len(w) > 2} - allowed
        )
        if extra:
            problems.append(f"words not in the cited next step: {', '.join(extra)}")
    if field == "watch" and "weak evidence" not in sentence.lower():
        problems.append('a place to watch not called "weak evidence"')
    return problems


def accept(draft: Mapping[str, Any], given: Mapping[str, Any]) -> tuple[dict, list[dict]]:
    """The parts of a draft that pass :func:`check`, and why the rest were left out.
    A paragraph is kept whole or not at all; corner and watch lines one by one."""
    index = Index(given)
    kept: dict[str, Any] = {}
    left: list[dict[str, Any]] = []

    def failed(field: str, part: str, problems: list[str]) -> None:
        left.append({"field": field, "part": part, "reasons": problems})

    for field, most in (
        ("summary", MOST_SUMMARY),
        ("routes", MOST_PARAGRAPH),
        ("patterns", MOST_PARAGRAPH),
        ("next_steps", MOST_PARAGRAPH),
    ):
        sentences = draft.get(field) or []
        if not sentences:
            continue
        problems = [f"more than {most} sentences"] if len(sentences) > most else []
        for s in sentences:
            problems += [f"{s['text']!r}: {p}" for p in check(s["text"], s["facts"], index, field)]
        if field == "summary" and index.children:
            first = sentences[0]
            if not any(
                (index.owner(k) or {}).get("id") == child
                and mentions(first["text"], index.items[child])
                for child in index.children
                for k in first["facts"]
            ):
                problems.append("the first sentence is not about the children's-route corners")
        if problems:
            failed(field, "", problems)
        else:
            kept[field] = [{"text": s["text"], "facts": list(s["facts"])} for s in sentences]
    for field, group in (("corners", "entries"), ("watch", "watch")):
        ids = {x["id"] for x in given.get(group, [])}
        lines: dict[str, Any] = {}
        for line in draft.get(field) or []:
            problems = [] if line["id"] in ids else [f"unknown {field} id {line['id']}"]
            if line["id"] in lines:
                problems.append("a second line for the same place")
            if not any((index.owner(k) or {}).get("id") == line["id"] for k in line["facts"]):
                problems.append("does not cite its own place")
            problems += check(line["text"], line["facts"], index, field)
            if problems:
                failed(field, line["id"], problems)
            else:
                lines[line["id"]] = {"text": line["text"], "facts": list(line["facts"])}
        if lines:
            kept[field] = lines
    return kept, left


# --- reading and writing ------------------------------------------------------------


def _read(path: Path) -> Any:
    """A JSON file's contents; None when it is missing or unreadable (cut short, say)."""
    try:
        return json.loads(path.read_text())
    except OSError, ValueError:
        return None


def given_for(facts: Mapping[str, Any], folder: Path, root: Path) -> dict[str, Any]:
    """The writer's input for a city's facts, with plan references from the plan check
    beside them and the plan sources under ``root``."""
    plan_check = _read(folder / "plan_check.json")
    source = plan_sources(root / PLAN_SOURCES, str(facts["city"]["id"]))
    return writer_input(facts, plan_refs(plan_check, source, facts))


def load(facts: Mapping[str, Any], folder: Path, root: Path) -> dict[str, Any] | None:
    """The passages a report may use: from ``narrative.json`` in ``folder`` when it was
    written from these very facts, checked again; None when there is none or it is stale.
    Plan references are added for the page to show."""
    held = _read(folder / NAME)
    if not isinstance(held, dict) or not held.get("draft"):
        return None
    given = given_for(facts, folder, root)
    if held.get("input_hash") != input_hash(given):
        return None
    try:
        draft = Draft.model_validate(held["draft"]).model_dump()
    except ValidationError:
        return None
    kept, _ = accept(draft, given)
    source = plan_sources(root / PLAN_SOURCES, str(facts["city"]["id"])) or {}
    kept["plans"] = {
        k: {"name": v["text"], "url": source.get("url", ""), "page": v["page"]}
        for k, v in given["numbers"].items()
        if k.endswith(".plan")
    }
    return kept


def cost(usage: Mapping[str, Any]) -> float:
    inp = sum(
        int(usage.get(k) or 0)
        for k in ("input_tokens", "cache_creation_input_tokens", "cache_read_input_tokens")
    )
    out = int(usage.get("output_tokens") or 0)
    return round(inp * PRICE_PER_MTOK["input"] / 1e6 + out * PRICE_PER_MTOK["output"] / 1e6, 4)


def ask(given: Mapping[str, Any]) -> tuple[dict[str, Any] | None, dict[str, Any]]:
    """Ask the model for a draft. Returns the draft (None on a refusal or a cut-off
    answer) and what to record about the call."""
    import anthropic

    client = anthropic.Anthropic()
    raw = client.beta.messages.with_raw_response.parse(
        model=MODEL,
        max_tokens=MAX_TOKENS,
        system=PROMPT.read_text(),
        messages=[{"role": "user", "content": json.dumps(given, ensure_ascii=False)}],
        output_config={"effort": "high"},
        output_format=Draft,
        betas=[FALLBACK_BETA],
        fallbacks="default",
    )
    return answer(raw.http_response.json(), raw.parse)


def answer(body: Mapping[str, Any], parse: Any) -> tuple[dict[str, Any] | None, dict[str, Any]]:
    """The draft from the API's answer, and the record of the call. A refusal, a cut-off
    answer or one that does not fit the schema gives no draft; the record keeps its
    stop reason and cost either way. ``parse`` validates the answer against
    :class:`Draft` (the SDK's parsed message)."""
    usage = body.get("usage") or {}
    record = {
        "served_by": body.get("model"),
        "stop_reason": body.get("stop_reason"),
        "usage": {k: usage.get(k) for k in ("input_tokens", "output_tokens")},
        "cost_usd": cost(usage),
    }
    if body.get("stop_reason") != "end_turn":
        return None, record
    try:
        parsed = parse().parsed_output
    except ValidationError as err:
        record["stop_reason"] = f"end_turn, but not in the schema ({err.error_count()} errors)"
        return None, record
    return (parsed.model_dump() if parsed is not None else None), record


def run(folder: Path, root: Path, force: bool = False) -> dict[str, Any]:
    """Write ``narrative.json`` for the facts in ``folder``; skip the call when it is
    already up to date."""
    facts = json.loads((folder / "facts.json").read_text())
    given = given_for(facts, folder, root)
    digest = input_hash(given)
    path = folder / NAME
    if not force:
        held = _read(path)
        if isinstance(held, dict) and held.get("input_hash") == digest:
            return dict(held, skipped=True)
    draft, record = ask(given)
    kept, left = accept(draft, given) if draft else ({}, [])
    held = {
        "format": 1,
        "model": MODEL,
        "prompt_version": PROMPT_VERSION,
        "input_hash": digest,
        "written": datetime.now(UTC).isoformat(timespec="seconds"),
        **record,
        "draft": draft,
        "kept": sorted(kept),
        "left_out": left
        if draft
        else [
            {
                "field": "all",
                "part": "",
                "reasons": [f"no usable answer (stop reason {record['stop_reason']})"],
            }
        ],
    }
    # Written whole to a file of its own, then moved into place.
    with tempfile.NamedTemporaryFile(
        "w", dir=folder, prefix=".narrative-", suffix=".part", delete=False
    ) as part:
        part.write(json.dumps(held, indent=2, ensure_ascii=False) + "\n")
    Path(part.name).replace(path)
    return held


def key_from(env_file: Path) -> None:
    """Take ``ANTHROPIC_API_KEY`` from a ``.env`` file when the environment lacks it.
    Only that line is read, and its value is never shown."""
    if os.environ.get(KEY) or not env_file.is_file():
        return
    for line in env_file.read_text().splitlines():
        name, sep, value = line.removeprefix("export ").partition("=")
        if sep and name.strip() == KEY:
            os.environ[KEY] = value.strip().strip("'\"")
            return


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("city", help="the city's id, such as los-altos")
    parser.add_argument("--root", type=Path, default=Path("."))
    parser.add_argument("--reports", type=Path, default=None, help=f"default ROOT/{REPORTS}")
    parser.add_argument("--force", action="store_true", help="ask again even if up to date")
    args = parser.parse_args(argv)
    folder = (args.reports or args.root / REPORTS) / args.city
    key_from(args.root / ".env")
    held = run(folder, args.root, args.force)
    print(
        f"{args.city}: {'up to date, not asked' if held.get('skipped') else 'written'};"
        f" kept {', '.join(held.get('kept', [])) or 'nothing'};"
        f" left out {len(held.get('left_out', []))};"
        f" cost ${held.get('cost_usd', 0):.4f}"
    )


if __name__ == "__main__":
    main()
