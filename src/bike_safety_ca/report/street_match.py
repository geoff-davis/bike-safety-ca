"""Which of an intersection's streets a report's street is, where the two are written apart.

A report's street and a map's are first compared by their keys (``street_choice.key_of``),
which know the common endings and a leading compass word.  A report writes more than those
keys read: "RIVER PKWY" for River Parkway, "RIVER WY S" for River Way South, "THIRD ST" for
3rd Street, "HWY 9" for State Route 9.  ``same_street`` compares what is left, and takes a
street only where it is the one street there that fits.

The keys themselves are not changed: intersections, rankings and the crash merge use them.
Nor are a street's usual words (``street_choice.Habits``), which are learned by key: learning
them under one spelling put fewer people on the officer's street, not more, when tried.
"""

from __future__ import annotations

import re
import unicodedata
from collections.abc import Iterable, Mapping
from functools import cache
from typing import NamedTuple

from crash_corners.names import STREET_TYPES, StreetKeys, StreetNames

# Endings the names' own list lacks, or spells in fewer ways.
_ENDINGS = {
    **STREET_TYPES,
    **dict.fromkeys(("PKWY", "PKY", "PKWAY", "PARKWY"), "PARKWAY"),
    **dict.fromkeys(("HIGHWAY", "HWY", "HWAY"), "HIGHWAY"),
    **dict.fromkeys(("FREEWAY", "FWY"), "FREEWAY"),
    **dict.fromkeys(("TRAIL", "TRL"), "TRAIL"),
    **dict.fromkeys(("PLAZA", "PLZ"), "PLAZA"),
    **dict.fromkeys(("SQUARE", "SQ"), "SQUARE"),
    **dict.fromkeys(("ALLEY", "ALY"), "ALLEY"),
    **dict.fromkeys(("LOOP", "LP"), "LOOP"),
    **dict.fromkeys(("COMMON", "COMMONS", "CMN"), "COMMON"),
    **dict.fromkeys(("CRESCENT", "CRES"), "CRESCENT"),
    **dict.fromkeys(("TERRACE", "TERR"), "TERRACE"),
    **dict.fromkeys(("CIRCLE", "CIRC"), "CIRCLE"),
    **dict.fromkeys(("BLV", "BL"), "BOULEVARD"),
    **dict.fromkeys(("EXPR", "EXP", "EXWY"), "EXPRESSWAY"),
}
# The keys drop these, so a street's key does not say which of them it has.
_DROPPED = {"AVENUE", "STREET", "ROAD", "DRIVE", "BOULEVARD", "EXPRESSWAY"}
_COMPASS = {"NORTH": "N", "SOUTH": "S", "EAST": "E", "WEST": "W", **{c: c for c in "NSEW"}}
_ORDINALS = {
    word: str(n)
    for n, word in enumerate(
        "FIRST SECOND THIRD FOURTH FIFTH SIXTH SEVENTH EIGHTH NINTH TENTH ELEVENTH TWELFTH".split(),
        1,
    )
}
_BOUND = r"(?:N|S|E|W|NORTH|SOUTH|EAST|WEST)(?: ?B|BOUND)?"
_NUMBERED = re.compile(
    r"(?:STATE ROUTE|STATE HIGHWAY|US HIGHWAY|US ROUTE|INTERSTATE|HIGHWAY|HWY|ROUTE|RTE|RT|SR|US|CA|I)"
    rf" ?(\d{{1,3}})(?: {_BOUND})?"
)


class Written(NamedTuple):
    """A street name taken apart: its name, ending and closing or leading compass word."""

    base: str
    ending: str = ""
    compass: str = ""
    typed: str = ""  # the ending as written, also one the keys drop


@cache
def written(name: str) -> Written:
    """``name`` (as written, or a key) taken apart, each part under one spelling."""
    plain = unicodedata.normalize("NFKD", name).encode("ascii", "ignore").decode().upper()
    text = " ".join(re.sub(r"[^A-Z0-9]+", " ", re.sub(r"['’`]", "", plain)).split())
    numbered = _NUMBERED.fullmatch(text)
    if numbered:
        return Written(f"ROUTE {int(numbered.group(1))}")
    words, compass, ending = text.split(), "", ""
    if len(words) > 2 and words[-1] in _COMPASS and words[-2] in _ENDINGS:
        compass = _COMPASS[words.pop()]
    if len(words) > 1 and words[-1] in _ENDINGS:
        ending = _ENDINGS[words.pop()]
    if len(words) > 1 and words[0] in _COMPASS:
        compass = compass or _COMPASS[words[0]]
        words = words[1:]
    if len(words) > 1 and words[0] == "THE":
        words = words[1:]
    if len(words) > 1 and words[0] == "ST":  # a leading ST is a saint
        words[0] = "SAINT"
    words = [_ORDINALS.get(w, re.sub(r"^(\d+)(?:ST|ND|RD|TH)$", r"\1", w)) for w in words]
    return Written("".join(words), "" if ending in _DROPPED else ending, compass, ending)


def same_street(
    raw: object,
    key: str,
    there: Iterable[str | None],
    names: StreetKeys,
    mapped: Mapping[str, Iterable[str]],
) -> str:
    """The key among ``there`` of the street a report calls ``raw`` ("" for none).

    ``key`` is ``raw``'s own key, and ``mapped`` the names the map writes for each street's key
    (``Bearings.names_at``): the keys drop the common endings.  An equal key always wins.  Else the one street with the
    same name, ending and compass word; else the one with the same name and ending; else,
    for a report that writes no ending, the one with the same name.  At the first of these
    that any street meets, two that meet it are no match.  A report that writes another
    ending ("Oak St" where only Oak Lane is, "Third St" where only 3rd Avenue is) most often means another street: no match.
    """
    streets = list(dict.fromkeys(name for name in there if name))
    if not key or key in streets:
        return key if key in streets else ""
    says = written(str(raw))
    if says.base.startswith("ROUTE ") and isinstance(names, StreetNames):
        common = names.corridor(f"RT {says.base[6:]}")  # a route with a name of its own
        if common in streets and not written(common).base.startswith("ROUTE "):
            return common
    if not says.base:
        return ""
    has = {
        street: [
            w
            for name in mapped.get(street) or (street,)
            if not ((w := written(name)).typed and says.typed) or w.typed == says.typed
        ]
        for street in streets
    }
    for parts in (3, 2) if says.typed else (3, 2, 1):
        fits = [
            street for street, ways in has.items() if any(w[:parts] == says[:parts] for w in ways)
        ]
        if fits:
            return fits[0] if len(fits) == 1 else ""
    return ""
