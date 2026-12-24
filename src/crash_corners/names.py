"""Street names as police and OpenStreetMap write them, and the keys they are matched by.

``StreetNames`` holds a place's naming rules as data, with ``ENGLISH`` for places whose
street names are English and have no peculiarities.  A place with its own (a highway
better known by a name, say) makes its own instance.  One instance gives every key:

- ``road_key``: the name without directions or street type, to match crash reports, since
  police abbreviate and drop street types;
- ``street_key``: the same with the street type, to group mapped streets;
- ``corridor``: a readable name for police text, for tables of streets.  It drops only the
  generic street types (avenue, street, road, drive, boulevard, expressway), so there "1st
  Street" and "1st Avenue" are one row, while ``street_key`` keeps them apart.
"""

from __future__ import annotations

import re
import unicodedata
from collections.abc import Iterable, Mapping
from dataclasses import dataclass, field
from functools import cached_property

import pandas as pd

_COMPASS = r"NORTH|SOUTH|EAST|WEST|N|S|E|W"
_COMPASS_WORDS = frozenset(_COMPASS.split("|"))
# Street types, each under one spelling.
STREET_TYPES = {
    **dict.fromkeys(("AVENUE", "AVE", "AV"), "AVENUE"),
    **dict.fromkeys(("STREET", "ST"), "STREET"),
    **dict.fromkeys(("ROAD", "RD"), "ROAD"),
    **dict.fromkeys(("DRIVE", "DR"), "DRIVE"),
    **dict.fromkeys(("COURT", "CT"), "COURT"),
    **dict.fromkeys(("WAY", "WY"), "WAY"),
    **dict.fromkeys(("LANE", "LN"), "LANE"),
    **dict.fromkeys(("TERRACE", "TER"), "TERRACE"),
    **dict.fromkeys(("PLACE", "PL"), "PLACE"),
    **dict.fromkeys(("CIRCLE", "CIR"), "CIRCLE"),
    **dict.fromkeys(("PARKWAY", "PKWY"), "PARKWAY"),
    **dict.fromkeys(("BOULEVARD", "BLVD"), "BOULEVARD"),
    **dict.fromkeys(("EXPRESSWAY", "EXPWY", "EXPY"), "EXPRESSWAY"),
}
# Police abbreviations (MAPLE BL, MAPLE EXPR): without them such a report never matches
# the street's mapped name.
SHORT_TYPES = {
    "EXPR": "EXPRESSWAY",
    "EXP": "EXPRESSWAY",
    "EX": "EXPRESSWAY",
    "BL": "BOULEVARD",
}

# Generic street types dropped from a corridor name.  Circle, court, lane,
# place, terrace and way stay, so "Maple Drive" ("Maple") and "Maple
# Circle" have two names; "Maple Drive" and "Maple Road" have one.
_STREET_TYPE = re.compile(
    r"\s(AVENUE|AVE|AV|STREET|ST|ROAD|RD|DRIVE|DR|BOULEVARD|BLVD|BL|EXPRESSWAY|EXPY|EXPWY|EXPR)\s*$"
)
# Kept street types, written out so "Ln" and "Lane" group together.
_KEPT_TYPE = {
    "WY": "WAY",
    "LN": "LANE",
    "CT": "COURT",
    "PL": "PLACE",
    "CIR": "CIRCLE",
    "TER": "TERRACE",
}
# Generic types written out, for a street named by a compass word alone.
_GENERIC_TYPE = {
    **dict.fromkeys(("AVENUE", "AVE", "AV"), "AVENUE"),
    **dict.fromkeys(("STREET", "ST"), "STREET"),
    **dict.fromkeys(("ROAD", "RD"), "ROAD"),
    **dict.fromkeys(("DRIVE", "DR"), "DRIVE"),
    **dict.fromkeys(("BOULEVARD", "BLVD", "BL"), "BOULEVARD"),
    **dict.fromkeys(("EXPRESSWAY", "EXPY", "EXPWY", "EXPR"), "EXPRESSWAY"),
    **{kind: kind for kind in _KEPT_TYPE.values()},
    **_KEPT_TYPE,
}
_NUMBERED_ROUTE = re.compile(r"\b(RT|RTE|SR|ROUTE|HWY|HIGHWAY|STATE ROUTE)\s*(\d+)\b")


# Letters with an accent or a joined form that Unicode does not take apart.
_PLAIN = {"Ø": "O", "Ł": "L", "Đ": "D", "Ð": "D", "Æ": "AE", "Œ": "OE", "Þ": "TH"}
# A mark on a letter of these may be left out in writing.  Elsewhere it makes another
# letter: Й is not И, が is not か, and Thai and Indic vowels are marks.
_MARKS_OPTIONAL = ("LATIN", "GREEK", "HEBREW", "ARABIC")


def plain_letters(text: str) -> str:
    """Upper-case text as it is written without accents: "PEÑA" is "PENA"."""
    if text.isascii():
        return text
    out, optional = [], False
    for c in unicodedata.normalize("NFD", text):
        if unicodedata.category(c)[0] != "M":
            optional = unicodedata.name(c, "").startswith(_MARKS_OPTIONAL)
            out.append(_PLAIN.get(c, c))
        elif not optional:
            out.append(c)
    return unicodedata.normalize("NFC", "".join(out))


def _words(value: object) -> list[str]:
    """The words of a road name, without brackets, punctuation or a trailing direction."""
    text = re.sub(r"\([^)]*\)", " ", str(value).upper())
    # "S/B" and "southbound" are directions of travel; "West B Street" is B Street.
    text = re.sub(r"\b(NORTH|SOUTH|EAST|WEST|N|S|E|W)(/B|[ /-]*BOUND)\b", " ", text)
    words = re.sub(r"[^A-Z0-9]+", " ", text).split()
    while len(words) > 2 and words[-1] in _COMPASS_WORDS:  # "Main St N"
        words.pop()
    return words


class StreetKeys:
    """What placing and ranking need of a place's naming rules: two keys for each name.

    ``road_key(street_key(name))`` is ``road_key(name)`` for every name.
    """

    def road_key(self, value: object) -> str:
        """The name to match a crash report by, without its street type."""
        raise NotImplementedError

    def street_key(self, value: object) -> str:
        """The name to group mapped streets by, with its street type."""
        raise NotImplementedError

    def untyped(self, key: str) -> str:
        """A street key without its street type."""
        return self.road_key(key)

    def joined(self, keys: Iterable[str]) -> dict[str, str]:
        """Each street key's street among ``keys``, a way mapped without its type joined to its street.

        "MAIN" is "MAIN STREET" when that is the only typed street of the name
        among the keys.  With two (Park Avenue, Park Place) it cannot be told
        which it belongs to and stays on its own; typed streets never join.
        """
        keys = set(keys)
        out = {key: key for key in keys}
        for key in keys:
            typed = [k for k in keys if k != key and self.untyped(k) == key]
            if len(typed) == 1:
                out[key] = typed[0]
        return out

    def one_name_each(self, name: object) -> object:
        """A corner's name with each street in it once.

        OpenStreetMap can name one street two ways at a corner, as where "East
        Maple Road" becomes "Maple Road"; both have one street key (see
        ``joined``), so one name stays: a name of the street's own type first, then
        the one with fewest words, which drops the compass word.  The rest keep their
        order.  Anything but a string comes back as it is.
        """
        if not isinstance(name, str):
            return name
        parts = list(dict.fromkeys(p.strip() for p in name.split(" / ") if p.strip()))
        keys = {p: self.street_key(p) for p in parts}
        joined = self.joined(set(keys.values()) - {""})
        best: dict[str, str] = {}
        for p in parts:
            street = joined.get(keys[p], "") or p
            rank = (keys[p] != street, len(p.split()), p)
            held = best.get(street)
            if held is None or rank < (keys[held] != street, len(held.split()), held):
                best[street] = p
        kept = set(best.values())
        return " / ".join(p for p in parts if p in kept)


@dataclass(frozen=True, eq=False)
class StreetNames(StreetKeys):
    """How one place writes its street names, where they are English.

    Only the letters A to Z are read: ``crash_corners.languages`` has the other languages.
    """

    street_types: Mapping[str, str] = field(default_factory=lambda: STREET_TYPES)
    # Written out before the name is read, not dropped, so that "SOUTH BL" keeps a name.
    short_types: Mapping[str, str] = field(default_factory=lambda: SHORT_TYPES)
    # Patterns (on upper-case text) rewritten before anything else, in order: two names of
    # one road, or the spellings of a numbered route.
    aliases: tuple[tuple[str, str], ...] = ()
    # Whether "Peña Road" is read as "PENA ROAD".  If not, a letter outside A to Z splits
    # the name.
    read_accents: bool = True
    # For ``corridor`` alone: the common name of a numbered route, and whole names (as
    # patterns) with their label.
    route_labels: Mapping[str, str] = field(default_factory=dict)
    labels: tuple[tuple[str, str], ...] = ()

    def _upper(self, value: object) -> str:
        text = str(value).upper()
        return plain_letters(text) if self.read_accents else text

    @cached_property
    def every_type(self) -> dict[str, str]:
        """Each spelling of a street type, abbreviations included, and the type."""
        return {**self.street_types, **self.short_types}

    @cached_property
    def _type(self) -> str:
        return "|".join(self.street_types)

    @cached_property
    def _saint(self) -> re.Pattern[str]:
        # A leading ST before a name is Saint ("ST FRANCIS DR"), not Street; before a
        # street type, a direction or a route it is not ("ST RT 9", "N ST W").
        return re.compile(
            rf"^\s*((?:{_COMPASS})\.?\s+)?ST\.?\s+"
            rf"(?!(?:{self._type}|{_COMPASS}|RT|RTE|ROUTE|HWY|HIGHWAY)\b)(?=[A-Z])"
        )

    def normalized(self, value: object) -> str:
        """Road name for matching: upper case, without directions or street types.

        A name made only of direction and type words before its type ("South
        Street", "N St", "West Lane", "Court Street") keeps the word that is its
        name ("SOUTH", "N", "WEST", "COURT"), so that such a street still has one.
        Neither ``aliases`` nor ``short_types`` are applied: see ``road_key``.
        """
        text = self._upper(value or "").replace("&", " AND ")
        text = re.sub(r"\([^)]*\)", " ", text)
        text = self._saint.sub(r"\1SAINT ", text)
        plain = re.sub(rf"\b({_COMPASS})[ /-]*B(?:OUND)?\b", " ", text)
        plain = re.sub(rf"\b({_COMPASS})\b", " ", plain)
        plain = re.sub(rf"\b({self._type})\b", " ", plain)
        name = " ".join(re.sub(r"[^A-Z0-9]+", " ", plain).split())
        if name:
            return name
        # "S/B", "southbound" and a closing "S B" are directions of travel; the B
        # of "West B Street" is the street.
        text = re.sub(rf"\b({_COMPASS})(/B|[ /-]*BOUND|[ -]*B\s*$)\b", " ", text)
        words = re.sub(r"[^A-Z0-9]+", " ", text).split()
        if len(words) < 2 or words[-1] not in self.street_types:
            return ""
        words.pop()
        while len(words) > 1 and words[0] in _COMPASS_WORDS:  # "N Court St" is Court Street
            words.pop(0)
        return " ".join(words)

    def road_key(self, value: object) -> str:
        """Street name for matching, without directions or street type; a missing name is no name.

        Police abbreviate, and often leave out the type, so "N Main St", "Main
        Street" and "MAIN" are one name.  A street named by a direction or type word
        keeps that word: "South Street" is "SOUTH", "Court Street" is "COURT".
        """
        if value is None or (not isinstance(value, str) and pd.isna(value)):
            return ""
        text = self._upper(value)
        for pattern, plain in self.aliases:
            text = re.sub(pattern, plain, text)
        for short, kind in self.short_types.items():
            text = re.sub(rf"\b{short}\b\.?", f" {kind} ", text)
        return self.normalized(text)

    def street_key(self, value: object) -> str:
        """Street for grouping: its ``road_key`` and its street type, written out.

        "Park Avenue", "Park Place" and "Park Way" are three streets here, and
        "1st Street" is not "1st Avenue"; "N Park Av" and "Park Avenue" are still
        one.  A name without a type is its own street ("Park").  The model's
        street averages group mapped streets by this key.  ``road_key`` of a street
        key is the street's ``road_key``, which is how crash reports are matched to it.
        """
        name = self.road_key(value)
        words = _words(self._upper(value)) if name else []
        kind = None
        if len(words) > 1:  # the type comes last, or first as in "Avenue 12"
            kind = self.every_type.get(words[-1])
            if kind is None and words[0] != "ST":  # a leading ST is Saint
                kind = self.every_type.get(words[0])
        return f"{name} {kind}" if kind else name

    def corridor(self, raw: str) -> str:
        """The street a reported road name belongs to, for grouping crashes by corridor.

        Police write the same street many ways: "MAPLE EXPY", "Maple
        Expressway", "N MAPLE RD".  This drops punctuation, a
        leading compass prefix and a trailing generic street type, reads a leading
        "ST" as Saint, and names numbered routes that have a common name.  A street
        named by a compass word alone keeps the word and its type, written out:
        "SOUTH ST" is "South Street" and "N Street" is "N Street", not "Street".
        Empty when nothing is left.
        """
        s = re.sub(r"[^A-Z0-9 ]", " ", self._upper(raw))
        if s.strip() in ("", "NONE", "NAN", "NA"):
            return ""
        route = _NUMBERED_ROUTE.search(s)
        if route and route.group(2) in self.route_labels:
            return self.route_labels[route.group(2)]
        s = re.sub(r"\s+", " ", s).strip()
        compass_named = re.fullmatch(r"(N|S|E|W|NORTH|SOUTH|EAST|WEST) (\w+)", s)
        if compass_named and compass_named.group(2) in _GENERIC_TYPE:
            return f"{compass_named.group(1)} {_GENERIC_TYPE[compass_named.group(2)]}".title()
        s = re.sub(r"^(N|S|E|W|NORTH|SOUTH|EAST|WEST) (?=\S)", "", s)
        for pattern, label in self.labels:
            if re.fullmatch(pattern, s):
                return label
        s = re.sub(r"^ST (?=\S)", "SAINT ", s)  # a leading ST is a saint, not a street
        s = re.sub(r"\s(\w+)$", lambda m: " " + _KEPT_TYPE.get(m.group(1), m.group(1)), s)
        s = _STREET_TYPE.sub("", s).strip().title()
        return re.sub(r"\b(\d+)(St|Nd|Rd|Th)\b", lambda m: m.group(1) + m.group(2).lower(), s)


ENGLISH = StreetNames()
