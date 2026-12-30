"""The dated changes on record on a street a report names (``attach``).

A report lists whole streets (Streets to study) and places on streets (the route
studies' findings), while the street change lists (``config/streets``) hold one entry for
each changed intersection. This finds, for a street's name, the confirmed changes made
on that street, each once, in the lists' own words, which say what part of the street
was changed. The reports show them as they show a changed intersection's
(``site.city_report._changed_what``). A planned change is left out: it is not there yet.
"""

from __future__ import annotations

import math
import re
from collections.abc import Iterable, Mapping, Sequence
from typing import Any

from bike_safety_ca.network.junctions import street_key
from bike_safety_ca.report.movement import COMPASS_PREFIX

# How near a place a route study names a changed intersection must be for the change to
# be told there: a block or two, so a change elsewhere on a long street is not.
NEAR_M = 300

# Two changes at one intersection are one label, joined: "Bancroft Way (...): ... +
# Fulton St (...): ...".
_JOINED = re.compile(r" \+ (?=[A-Z0-9][^+():]*\()")
# Words after which a label names where a change starts or ends, or a cross street, and
# not the street changed: "California Street pilot, Showers Drive to Shoreline Boulevard".
_ROADS = r"(?:Street|St|Avenue|Ave|Road|Rd|Drive|Dr|Boulevard|Blvd|Way|Lane|Ln|Expressway|Expwy|Parkway|Pkwy|Place|Pl|Court|Ct|Real|Embarcadero|Broadway|Terrace|Circle)"
_ROAD = re.compile(rf"\b{_ROADS}\b")
_ELSEWHERE = re.compile(rf"\b(?:from|to|near)\b|\b{_ROADS}\b(?! at $)")
_EXTENT = re.compile(r"\s*\([^)]*\)")
# A few lists' labels give the street and its extent alone: what the change was, in words,
# by the list's ``kind``.
KINDS = {"protected_bike_lane": "protected bike lanes"}


def _words(name: str) -> str:
    """A street's name to match on: its key ("Mary Avenue" and "Mary Ave" are one), with
    the compass point it starts with, which the key leaves out."""
    point = re.match(COMPASS_PREFIX, name)
    return (f"{point.group(1)[0]} " if point else "") + str(street_key(_plain(name))).strip()


def _plain(name: str) -> str:
    """``name`` without its compass prefix: "South Springer Road" is "Springer Road"."""
    return re.sub(COMPASS_PREFIX, "", name)


def _spellings(street: str) -> list[str]:
    """``street`` as a label may write it: with its middle initial or without ("Terry A
    Francois Boulevard", "Terry Francois Boulevard")."""
    short = re.sub(r"^(\w{2,}) [A-Z]\.? (?=\w{2,} \w)", r"\1 ", street)
    return [street] if short == street else [street, short]


def _subject(label: str, street: str) -> bool:
    """Whether ``label`` says the change was made on ``street``: it names it before any
    other street, as the street met "at" one ("Miramonte Avenue at Berry Avenue") or as
    one of several it lists between slashes. A street named only as one end of the change
    is not the street changed."""
    # The parts of the streets go first, so a slash in one splits nothing. Nor does one
    # after what was done, or in where the change runs ("from Oak Road/Bay Road").
    text = _EXTENT.sub("", label)
    listed = re.split(r"[:,]|\b(?:from|to|near)\b", text)[0].count("/")
    return any(
        _names(piece.strip(), one)
        for piece in text.split("/", listed)
        for one in _spellings(street)
    )


def _names(text: str, street: str) -> bool:
    """Whether ``text``, one street's piece of a label, is about ``street``."""
    # Each run of words that could be the name, longest first; the first that is.
    spans = [(m.start(), m.end()) for m in re.finditer(r"[\w'’.-]+", text)]
    size = len(street.split())
    want = _words(street)
    for i, (start, _) in enumerate(spans):
        if _ELSEWHERE.search(text[:start]):
            continue
        # Nor is "Park Avenue" named by "Grand Park Avenue": a capital or a number just
        # before is of the same name, unless it is the street's compass point.
        before = re.search(r"([A-Z0-9][\w'’.-]*) $", text[:start])
        if before and not re.match(COMPASS_PREFIX, text[before.start() :]):
            continue
        for n in range(size + 1, 0, -1):
            if i + n > len(spans):
                continue
            end = spans[i + n - 1][1]
            # "Broadway" is not named by "Broadway Terrace".
            if _words(text[start:end]) == want and not _ROAD.match(text[end:].lstrip()):
                return True
    return False


def _said(label: str, kind: object) -> str:
    """The label without its full stop; with what was done, where it gives only the
    street and the part of it: "Market Street (Octavia to Steuart)."."""
    label = label.rstrip(". ")
    if re.fullmatch(r"[^():]+\([^)]*\)", label):
        return f"{label}: {KINDS.get(str(kind), 'a street change')}"
    return label


def pieces(items: Iterable[Mapping[str, Any]]) -> list[dict[str, Any]]:
    """The confirmed changes in the lists' entries ``items``, each once with every
    changed intersection it is recorded at (``at``) and the streets there. A label naming
    no street is of its intersection, which is put before it."""
    found: dict[tuple[str, str], dict[str, Any]] = {}
    for item in items:
        names = [str(s) for s in item["streets"]]
        for change in item.get("changes") or []:
            if change.get("cutoff") != "confirmed":
                continue
            for label in _JOINED.split(" ".join(str(change["label"]).split())):
                spot = not _ROAD.search(_EXTENT.sub("", label)) and not any(
                    _subject(label, s) for s in names
                )
                if spot:
                    label = f"At {', '.join(names[:-1])} and {names[-1]}: {label}"
                month = str(change["month"])
                one = found.setdefault(
                    (label, month),
                    {
                        "label": _said(label, change.get("kind")),
                        "month": month,
                        "streets": set(),
                        "at": [],
                        "spot": spot,
                    },
                )
                one["streets"].update(names)
                if item.get("at"):
                    one["at"].append((float(item["at"][0]), float(item["at"][1])))
                if change.get("source"):
                    one.setdefault("source", str(change["source"]))
                # "Ends here" is of one intersection, not of the street.
                if change.get("note_only") == "paint_only":
                    one["note_only"] = "paint_only"
    return list(found.values())


def on(
    street: str, changes: Sequence[Mapping[str, Any]], beside: bool = False
) -> list[Mapping[str, Any]]:
    """The ``changes`` made on ``street``, newest first. A list may name a street without
    the compass point it has elsewhere ("Springer Road" for South Springer Road) or with
    one. West Grand Avenue and Grand Avenue can be two streets, though, so the two names
    are taken as one only where a changed intersection has the street under this name or
    where the changes are all ``beside`` the place asked about."""
    key, plain = _words(street), _words(_plain(street))
    out: dict[tuple[str, str], Mapping[str, Any]] = {}
    for change in changes:
        there = {_words(s) for s in change["streets"]}
        bare = {_words(_plain(s)) for s in change["streets"]}
        named = _subject(change["label"], street)
        if beside:
            here = plain in bare
            named = named or _subject(change["label"], _plain(street))
        else:
            here = key in there or key in bare
            if plain not in there:
                named = named or _subject(change["label"], _plain(street))
        if here and (named or change["spot"]):
            # Two labels of one month for the same stretch are one change: the one
            # recorded at more intersections speaks for it.
            stretch = re.match(r"[^():]+\([^)]*\)", change["label"])
            same = (stretch.group(0) if stretch else change["label"], change["month"])
            if same not in out or len(change["at"]) > len(out[same]["at"]):
                out[same] = change
    return sorted(out.values(), key=lambda c: c["month"], reverse=True)


def streets_of(where: str) -> list[str]:
    """The streets a route study's place is on: the street of a stretch ("Burke Road:
    Main Street to Chapin Road", "Grant Road near Preston Drive"), or both of a crossing
    ("Cuesta Drive and Fordham Way")."""
    text = re.sub(r"^Crossing (?:of|near) ", "", where)
    return [
        s.strip() for s in re.split(r": | \(| near ", text)[0].replace(" and ", ", ").split(", ")
    ]


def _near(a: tuple[float, float], b: tuple[float, float]) -> bool:
    north = (a[0] - b[0]) * 111_195
    east = (a[1] - b[1]) * 111_195 * math.cos(math.radians(a[0]))
    return math.hypot(north, east) <= NEAR_M


def _shown(changes: Iterable[Mapping[str, Any]]) -> list[dict[str, Any]]:
    """The changes as a report's facts hold a corner's (``facts._change_line``)."""
    return [
        {k: c[k] for k in ("month", "label", "source", "note_only") if c.get(k)} for c in changes
    ]


def attach(held: dict[str, Any], items: Iterable[Mapping[str, Any]]) -> None:
    """Give each street to study in the report's facts ``held`` the changes on record on it
    (``changes``), and each of the route studies' findings those recorded within ``NEAR_M``
    of it, from the city's entries ``items`` in the street change lists."""
    changes = pieces(items)
    for street in held.get("streets_to_study") or []:
        if found := on(street["name"], changes):
            street["changes"] = _shown(found)
    findings = held.get("route_findings") or {}
    for item in [*findings.get("places", []), *findings.get("barriers", [])]:
        here = (float(item["lat"]), float(item["lon"]))
        near = [c for c in changes if any(_near(here, at) for at in c["at"])]
        beside = {
            id(c): c
            for name in streets_of(str(item.get("where") or item.get("label") or ""))
            for c in on(name, near, beside=True)
        }
        if beside:
            item["changes"] = _shown(
                sorted(beside.values(), key=lambda c: c["month"], reverse=True)
            )
