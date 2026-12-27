"""Which street-change lists each city uses, and whether a map folder was made from them.

``config/streets/change_files.yaml`` names each city's lists. ``checks.rough_change``
reads them unless it is told others, and records in ``rough_change.json`` which files it
read and a digest of the city's entries in them. The site build compares that record with
the lists as they are now (``problem``), so a map drawn without a city's street changes,
which would rank changed corners as if nothing had been done there, cannot be published
(it was, on 2026-12-22, for five cities).
"""

from __future__ import annotations

import hashlib
import json
import re
from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Any

import yaml

STREETS = Path("config/streets")
MAPPING = "change_files.yaml"
RECORD = "change_lists"  # the key in rough_change.json
WALKING = "walking_answers.yaml"  # whether each change counts for people walking, and why
UNMARKED = "was drawn before timelines were made from"  # how ``map_problem`` tells of an old map


def slug(city: str) -> str:
    """A city's id in the change lists: ``Palo Alto`` is ``palo-alto``."""
    return city.lower().replace(" ", "-")


_LOADER = getattr(yaml, "CSafeLoader", yaml.SafeLoader)  # Oakland's list is long


def _read(path: Path) -> list[Mapping[str, Any]]:
    return yaml.load(path.read_bytes(), Loader=_LOADER) or []


def items(files: Sequence[Path]) -> list[Mapping[str, Any]]:
    """Every entry in ``files``, in order."""
    return [item for path in files for item in _read(path)]


def load(folder: Path = STREETS) -> dict[str, list[Path]]:
    """Each city's change lists. ``ValueError`` when a list named is missing, or when a
    ``*changes.yaml`` file here has entries for a city that does not name it: those
    entries would be left out without a word."""
    source = folder / MAPPING
    raw = yaml.safe_load(source.read_text()) or {}
    if not isinstance(raw, dict) or not all(
        isinstance(v, list) and v and all(isinstance(n, str) for n in v) for v in raw.values()
    ):
        raise ValueError(f"{source}: give each city a list of files")
    named = {str(city): [folder / name for name in names] for city, names in raw.items()}
    for city, paths in named.items():
        for path in paths:
            if not path.is_file():
                raise ValueError(f"{source}: {city}: no file {path}")
    every = {*folder.glob("*changes.yaml"), *(p for paths in named.values() for p in paths)}
    for path in sorted(every):
        for city in sorted({str(item.get("city")) for item in items([path])}):
            if path not in named.get(city, []):
                raise ValueError(f"{source}: {path.name} has entries for {city}; name it there")
    return named


def chosen(given: Sequence[Path] | None, city: str, folder: Path = STREETS) -> list[Path]:
    """The lists to read for ``city`` (its id): those ``given``, else the city's own; none
    for a city that has no list."""
    return list(given) if given else load(folder).get(city, [])


def of(city: str, folder: Path = STREETS) -> list[Path]:
    """The lists of the city named ``city``; none without this folder's mapping."""
    return load(folder).get(slug(city), []) if (folder / MAPPING).is_file() else []


def walking_answers(city: str, folder: Path = STREETS) -> list[dict[str, Any]]:
    """For ``city`` (its id), whether each change in its lists counts for people walking:
    ``month``, ``label``, ``counts`` and ``why``. ``ValueError`` for one that is
    incomplete or given twice; none without the file."""
    source = folder / WALKING
    if not source.is_file():
        return []
    found = (yaml.load(source.read_bytes(), Loader=_LOADER) or {}).get(city) or []
    seen = set()
    for answer in found:
        key = (answer.get("month"), answer.get("label"))
        if not (
            all(isinstance(k, str) and k for k in (*key, answer.get("why")))
            and isinstance(answer.get("counts"), bool)
        ):
            raise ValueError(f"{source}: {city}: needs month, label, counts and why: {answer}")
        if key in seen:
            raise ValueError(f"{source}: {city}: two answers for {key[1]!r} ({key[0]})")
        seen.add(key)
    return list(found)


def counted(answers: Sequence[Mapping[str, Any]]) -> dict[tuple[str, str], bool]:
    """Whether each change counts for people walking, by its month and label."""
    return {(str(a["month"]), str(a["label"])): bool(a["counts"]) for a in answers}


def digest(entries: Sequence[Mapping[str, Any]], city: str) -> str:
    """A digest of the entries for ``city`` (its id): what the check depends on, so a
    comment, or another city's entry, does not make a map out of date."""
    mine = [item for item in entries if item.get("city") == city]
    text = json.dumps(mine, sort_keys=True, ensure_ascii=False, default=str)
    return hashlib.sha256(text.encode()).hexdigest()


def answers_digest(answers: Sequence[Mapping[str, Any]]) -> str:
    """A digest of ``walking_answers``: which changes count, not why."""
    text = json.dumps(sorted([*key, says] for key, says in counted(answers).items()))
    return hashlib.sha256(text.encode()).hexdigest()


def record(
    files: Sequence[Path],
    entries: Sequence[Mapping[str, Any]],
    city: str,
    answers: Sequence[Mapping[str, Any]] | None = None,
) -> dict[str, Any]:
    """What ``rough_change.json`` keeps on the lists it was made from: ``entries`` are the
    ones the corners were found in, not read again, so a list edited meanwhile shows.
    ``answers`` (``walking_answers``) for what the walking map is made from."""
    return {
        "files": [path.name for path in files],
        "sha256": digest(entries, city),
        **({} if answers is None else {"walking": answers_digest(answers)}),
    }


# How ``problem`` and ``map_problem`` tell of a walking map made before an answer changed.
ANSWERS = f"was made from other answers than {WALKING}'s as they are now"


DECIDED = "decided"  # the key in a map's ``EVENTS_FROM``


def decided(files: Sequence[Path]) -> dict[str, str | None]:
    """A digest of each changed-corner file (``None``: not there), which a city's biking and
    walking maps keep: each shows both lists, and both leave out the corners those say."""
    return {
        path.name: hashlib.sha256(path.read_bytes()).hexdigest() if path.is_file() else None
        for path in files
    }


def decided_problem(page: str, files: Sequence[Path]) -> str | None:
    """Why the lists on the map ``page`` are not from the changed corners in ``files`` as
    they are now, or ``None`` when they are."""
    start = re.search(r"\bconst EVENTS_FROM=", page)
    held = (json.JSONDecoder().raw_decode(page, start.end())[0] or {}) if start else {}
    now, was = decided(files), held.get(DECIDED) or {}
    stale = [name for name in now if name not in was or was[name] != now[name]]
    return f"was drawn before {' and '.join(stale)} as it is now" if stale else None


def map_problem(
    page: str,
    city: str,
    files: Sequence[Path],
    answers: Sequence[Mapping[str, Any]] | None = None,
) -> str | None:
    """Why the crash map ``page`` marks other changes on its timelines than the city's
    change lists give now, or ``None`` when it marks those. A map made before it kept the
    record (``EVENTS_FROM``) marked none of them, unless its config named a file. ``answers``: the city's
    ``walking_answers``, for its walking map."""
    names = ", ".join(path.name for path in files)
    start = re.search(r"\bconst EVENTS_FROM=", page)
    if start is None:
        return f"{UNMARKED} {names}" if files else None
    was = json.JSONDecoder().raw_decode(page, start.end())[0] or {}
    if was.get("sha256") == digest(items(files), city):
        fresh = answers is None or was.get("walking") == answers_digest(answers)
        return None if fresh else ANSWERS
    before = ", ".join(was.get("files") or []) or "no list"
    return f"has timelines made from {before}, not from {names or 'no list'} as it is now"


def problem(
    made: Path,
    city: str,
    files: Sequence[Path],
    answers: Sequence[Mapping[str, Any]] | None = None,
) -> str | None:
    """Why the changed corners at ``made`` (a ``rough_change.json``) are not those of the
    city's change lists as they are now, or ``None`` when they are. ``files`` is empty for
    a city with no lists: then there must be no changed corners. ``answers``: the city's
    ``walking_answers``, for the walking map's file."""
    held = json.loads(made.read_text()) if made.is_file() else {}
    names = ", ".join(path.name for path in files)
    if not files:
        return (
            "has changed corners, but the city names no change list"
            if held.get("corners")
            else None
        )
    entries = items(files)
    dated = any(
        item.get("city") == city
        and "at" in item
        and any(c.get("cutoff") == "confirmed" for c in item.get("changes", []))
        for item in entries
    )
    if dated and not held.get("corners"):
        return f"has no changed corners, but {names} lists some"
    was = held.get(RECORD) or {}
    if was.get("sha256") != digest(entries, city):
        before = ", ".join(was.get("files") or []) or "lists it does not name"
        return f"was made from {before}, not from {names} as it is now"
    if answers is not None and was.get("walking") != answers_digest(answers):
        return ANSWERS
    return None
