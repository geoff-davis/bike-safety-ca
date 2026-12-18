"""A person's own edits to a city report's written passages.

``config/report_edits/<city id>.yaml`` replaces any written part of the report: the
summary, the routes, patterns or next-steps paragraph, or a single corner or watch
line. An edit is written with the same slots as the writer's passages
(``{corner.2}``, ``{corner.2.bike_crashes}``), so its numbers come from the facts at
each build, and it goes through the same checker (``narrative.accept``). An edit the
checker refuses is left out, with its reasons, unless it says ``keep_anyway: true``.

Running the writer again never touches the edits file. Each edit is compared with the
facts it was last checked against (``edits_checked.json`` beside the facts, written by
``stamp``), and a change in any of them is reported, so the wording can be looked at
again::

    python -m bike_safety_ca.actions.report_edits stamp output/reports/los-altos
"""

from __future__ import annotations

import argparse
import copy
import json
import sys
from collections.abc import Mapping
from pathlib import Path
from typing import Any

import yaml

from bike_safety_ca.actions import narrative as nv
from bike_safety_ca.actions import narrative_slots as slots

EDITS = "config/report_edits"
CHECKED = "edits_checked.json"
PARAGRAPHS = ("summary", "routes", "patterns", "next_steps")
LINES = {"corner": "corners", "watch": "watch"}
KEYS = {"text", "sentences", "facts", "keep_anyway"}
# The AI writer's passages are left off the pages for now: the template's words and the
# edits file are used. `make narrative` still drafts them, for a later look.
WRITER = False


def edits_path(root: Path, city: str) -> Path:
    return root / EDITS / f"{city}.yaml"


def read_edits(path: Path) -> tuple[dict[str, dict[str, Any]], list[str]]:
    """The edits in ``path`` by part, and what is wrong with the file's own shape."""
    if not path.is_file():
        return {}, []
    try:
        raw = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    except (OSError, UnicodeDecodeError, yaml.YAMLError) as err:
        return {}, [f"{path.name}: not readable, so no edit is used ({err})"]
    if not isinstance(raw, Mapping):
        return {}, [f"{path.name}: expected a part name, such as summary or corner.2, per edit"]
    out: dict[str, dict[str, Any]] = {}
    errors: list[str] = []
    for part, entry in raw.items():
        part = str(part)
        where = f"{path.name}, {part}"
        if isinstance(entry, str):
            entry = {"text": entry}
        if not isinstance(entry, Mapping):
            errors.append(f"{where}: expected text or a mapping with text")
            continue
        unknown = sorted(set(map(str, entry)) - KEYS)
        if unknown:
            errors.append(f"{where}: unknown keys {', '.join(unknown)}")
            continue
        kind = part.split(".")[0]
        if part not in PARAGRAPHS and not (kind in LINES and part.count(".") == 1):
            errors.append(
                f"{where}: not a part of the report (summary, routes, patterns, next_steps,"
                " corner.N or watch.N)"
            )
            continue
        sentences = entry.get("sentences")
        if sentences is None and entry.get("text") is not None:
            sentences = [entry["text"]]
        # A sentence is text, or text with facts of its own.
        own: list[list[Any]] = []
        if isinstance(sentences, list):
            plain = []
            for x in sentences:
                if isinstance(x, Mapping) and set(map(str, x)) <= {"text", "facts"}:
                    plain.append(x.get("text"))
                    found = x.get("facts")
                    # Only a list of ids; anything else fails the shape check below.
                    own.append(
                        [] if found is None else found if isinstance(found, list) else [None]
                    )
                else:
                    plain.append(x)
                    own.append([])
            sentences = plain
        if (
            not isinstance(sentences, list)
            or not sentences
            or not all(isinstance(s, str) and s.strip() for s in sentences)
            or not all(isinstance(f, str) for fs in own for f in fs)
        ):
            errors.append(
                f"{where}: needs text, or sentences as a list of text (or of text and facts)"
            )
            continue
        if part not in PARAGRAPHS and len(sentences) != 1:
            errors.append(f"{where}: a corner or watch line is one sentence")
            continue
        facts = entry.get("facts")
        facts = [] if facts is None else facts
        if not isinstance(facts, list) or not all(isinstance(f, str) for f in facts):
            errors.append(f"{where}: facts must be a list of fact ids")
            continue
        out[part] = {
            "sentences": [" ".join(s.split()) for s in sentences],
            "facts": facts,
            "own": own,
            "keep_anyway": entry.get("keep_anyway") is True,
        }
    return out, errors


def _used(edit: Mapping[str, Any]) -> list[str]:
    """The fact ids an edit rests on: its slots and the facts it names."""
    found = [k for s in edit["sentences"] for k in slots.SLOT.findall(s)]
    return list(dict.fromkeys([*found, *edit["facts"], *(f for fs in edit["own"] for f in fs)]))


def _shown(key: str, given: Mapping[str, Any]) -> str | None:
    """A fact or a name slot as the page shows it now: a place's name is recorded too,
    so an edit that a new ranking moves to another place is noticed."""
    fact = given["numbers"].get(key)
    if isinstance(fact, Mapping) and key.endswith(".plan"):
        # The page and link the report prints beside the plan's name, too.
        return f"{fact.get('text')}, page {fact.get('page')}, {fact.get('url', '')}"
    index = nv.Index(given)
    if isinstance(fact, Mapping):
        # As its slot shows it, so a change in its period or pattern is seen too.
        shown, missing, _ = slots.render(f"{{{key}}}", index.numbers, index.owner, {})
        if not missing:
            return shown
        return str(fact.get("text") if fact.get("text") is not None else fact.get("value"))
    return nv.slot_names(index).get(key)


def _facts_for(
    sentence: str, edit: Mapping[str, Any], i: int, index: nv.Index, line: str = ""
) -> list[str]:
    """The facts a sentence cites: its own, and those of the part that belong to no
    place or to a place the sentence names by its slot."""
    named = set(slots.SLOT.findall(sentence)) | ({line} if line else set())
    shared = [
        f
        for f in edit["facts"]
        if (index.owner(f) or {}).get("id") in named | {None}
        or str((index.owner(f) or {}).get("id", "")).startswith(("pattern.", "step."))
    ]
    return list(dict.fromkeys([*edit["own"][i], *shared]))


def check_edit(
    part: str, edit: Mapping[str, Any], given: Mapping[str, Any]
) -> tuple[Any, list[str]]:
    """The part as the page shows it (sentences, or one line), or None, and why the
    checker refuses it (empty when it passes)."""
    kind = part.split(".")[0]
    index = nv.Index(given)
    own = "" if part in PARAGRAPHS else part
    cites = [_facts_for(s, edit, i, index, own) for i, s in enumerate(edit["sentences"])]
    if part in PARAGRAPHS:
        draft = {
            part: [{"text": s, "facts": f} for s, f in zip(edit["sentences"], cites, strict=True)]
        }
        field, line = part, ""
    else:
        field, line = LINES[kind], part
        draft = {field: [{"id": part, "text": edit["sentences"][0], "facts": cites[0]}]}
    kept, left = nv.accept(draft, given)
    problems = [r for x in left for r in x["reasons"]]
    if not problems:
        return (kept[field] if part in PARAGRAPHS else kept[field][part]), []
    if not edit["keep_anyway"]:
        return None, problems
    # Kept anyway: shown as written, but every slot must still be filled.
    shown = []
    for s, cited in zip(edit["sentences"], cites, strict=True):
        text, _, used, _ = nv._slotted(s, index, line)
        if "{" in text or "}" in text:
            return None, [*problems, "a slot that is not in the facts cannot be kept anyway"]
        shown.append({"text": text, "facts": list(dict.fromkeys([*cited, *used]))})
        shown[-1]["slots"] = used
    return (shown if part in PARAGRAPHS else shown[0]), problems


def apply(
    kept: Mapping[str, Any] | None,
    facts: Mapping[str, Any],
    folder: Path,
    root: Path,
) -> tuple[dict[str, Any] | None, list[str]]:
    """The written passages with the city's edits in place of the writer's, and what
    to tell the person building the page: refused edits, edits kept anyway, and edits
    whose facts changed since they were checked."""
    city = str(facts["city"]["id"])
    path = edits_path(root, city)
    edits, notes = read_edits(path)
    if not edits:
        return (dict(kept) if kept is not None else None), notes
    given = nv.given_for(facts, folder, root)
    checked = nv._read(folder / CHECKED) or {}
    out: dict[str, Any] = copy.deepcopy(dict(kept)) if kept is not None else {}
    for part, edit in edits.items():
        where = f"{path.name}, {part}"
        shown, problems = check_edit(part, edit, given)
        if shown is None:
            notes.append(f"{where}: left out, the writer's text or the template is used:")
            notes += [f"    {p}" for p in problems]
            continue
        if problems:
            notes.append(f"{where}: kept anyway, though the checker refuses it:")
            notes += [f"    {p}" for p in problems]
        if part in PARAGRAPHS:
            out[part] = shown
        else:
            out.setdefault(LINES[part.split(".")[0]], {})[part] = shown
        before = checked.get(part) if isinstance(checked, Mapping) else None
        if not isinstance(before, Mapping):
            notes.append(f"{where}: not yet checked against the facts (run stamp)")
            continue
        changed = [
            f"{k}: {before.get(k, 'not used')} then, {_shown(k, given)} now"
            for k in _used(edit)
            if before.get(k) != _shown(k, given)
        ]
        if changed:
            notes.append(f"{where}: facts changed since it was checked; read it again:")
            notes += [f"    {c}" for c in changed]
    if "plans" not in out:
        source = nv.plan_sources(root / nv.PLAN_SOURCES, city) or {}
        out["plans"] = {
            k: {"name": v["text"], "url": source.get("url", ""), "page": v["page"]}
            for k, v in given["numbers"].items()
            if k.endswith(".plan")
        }
    return out, notes


def load(
    facts: Mapping[str, Any], folder: Path, root: Path, writer: bool = WRITER
) -> dict[str, Any] | None:
    """The passages a report uses with the city's edits applied: the edits alone, or
    on top of the AI writer's checked passages (``narrative.load``) when ``writer``.
    Notes about the edits go to standard error."""
    drafted = nv.load(facts, folder, root) if writer else None
    kept, notes = apply(drafted, facts, folder, root)
    for note in notes:
        print(note, file=sys.stderr)
    return kept


def stamp(folder: Path, root: Path) -> dict[str, dict[str, str | None]]:
    """Record the facts each edit rests on as they are now, after the edits were read
    against them; written to ``edits_checked.json`` beside the facts."""
    facts = json.loads((folder / "facts.json").read_text(encoding="utf-8"))
    edits, errors = read_edits(edits_path(root, str(facts["city"]["id"])))
    if errors:
        raise SystemExit("\n".join(errors))
    given = nv.given_for(facts, folder, root)
    out = {part: {k: _shown(k, given) for k in _used(edit)} for part, edit in edits.items()}
    (folder / CHECKED).write_text(json.dumps(out, indent=2) + "\n", encoding="utf-8")
    return out


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    sub = parser.add_subparsers(dest="command", required=True)
    for name, text in (
        ("check", "check a city's edits against its facts"),
        ("stamp", "record the facts the edits were read against"),
    ):
        p = sub.add_parser(name, help=text)
        p.add_argument("folder", type=Path, help="the city's reports folder (facts.json)")
        p.add_argument("--root", type=Path, default=Path("."), help="the repository")
    args = parser.parse_args(argv)
    if args.command == "stamp":
        done = stamp(args.folder, args.root)
        print(f"checked {len(done)} edits against the facts")
        return
    facts = json.loads((args.folder / "facts.json").read_text(encoding="utf-8"))
    _, notes = apply({}, facts, args.folder, args.root)
    print("\n".join(notes) if notes else "every edit passes")


if __name__ == "__main__":
    main()
