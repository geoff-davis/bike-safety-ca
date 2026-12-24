"""Street names in languages other than English, and the keys they are matched by.

``LocalNames`` does for any language what ``names.StreetNames`` does for English.  It keeps
every letter of every script, so that "Hämeentie", "вулиця Хрещатик" and "세종대로" all have
keys, and takes a language's own habits as data:

- where the street type stands ("Rue de la Gare", "Berliner Straße") and how it is
  shortened;
- shortened endings of one-word names ("Hauptstr."), whose type stays in the name;
- the small words reports leave out ("de la");
- letters with a second spelling ("Müller", "Mueller").

The two keys treat accents differently.  ``street_key`` keeps them, since "Saarentie" and
"Säärentie" are two streets.  ``road_key`` drops them, since reports often do, and it only
picks among the corners near a crash.

``ANY`` has no habits: it matches names that are written alike, whatever the language.  It
is the one to start with for a language that has no rules here.

A map may write a street's name in two languages ("Rue Neuve - Nieuwstraat"), where a report
has one.  OpenStreetMap also keeps each on its own (``name:fr``): give the streets the names
in the reports' language.

The short forms are mostly from the dictionaries of libpostal
(https://github.com/openvenues/libpostal, MIT licence), without those that could be a name.
"""

from __future__ import annotations

import re
import unicodedata
from collections.abc import Mapping
from dataclasses import dataclass, field
from functools import cached_property

import pandas as pd

from crash_corners.names import StreetKeys, plain_letters

# Two spellings of one letter in any language that has it.
_ONE_SPELLING = str.maketrans({"Ё": "Е", "ẞ": "SS"})
_INITIALS = re.compile(r"(?<!\w)(?:[^\W\d_]\.){2,}")


def _split(text: str) -> list[str]:
    """The words of a text: its letters, their marks and its digits."""
    out = []
    for c in text:
        kind = unicodedata.category(c)
        if kind == "Nd":
            out.append(str(unicodedata.digit(c)))  # ٣ and 3 are one number
        elif kind[0] in "LMN":
            out.append(c)
        else:
            out.append(" ")
    return "".join(out).split()


@dataclass(frozen=True, eq=False)
class LocalNames(StreetKeys):
    """How street names are written in one language.  Every word is given in capitals."""

    # Each spelling of a street type that is a word of its own, and the type.
    street_types: Mapping[str, str] = field(default_factory=dict)
    # Whether the type usually comes first ("Rue de la Gare").  The other end is looked at
    # second ("Grande Rue"), but not for a single letter: a closing "C" is a name.
    type_first: bool = True
    # Shortened endings of a one-word name and what they stand for ("HAUPTSTR").  One given
    # with its full stop is read only where the stop is written: "KUNGSG." is not "TORG".
    endings: Mapping[str, str] = field(default_factory=dict)
    # Short forms with a sign inside, which would split them ("V.LE").
    signed: Mapping[str, str] = field(default_factory=dict)
    # Other words often shortened, and their full form ("ST", "SAINT").
    short_words: Mapping[str, str] = field(default_factory=dict)
    # Words dropped, except where they close the name: "Rua A", "Rue D".
    small_words: frozenset[str] = frozenset()
    # Letters or signs written another way, changed before the words are split.
    letters: Mapping[str, str] = field(default_factory=dict)

    @cached_property
    def _types(self) -> dict[str, str]:
        return {plain_letters(short): kind for short, kind in self.street_types.items()}

    @cached_property
    def _signed(self) -> list[tuple[re.Pattern[str], str]]:
        return [
            (re.compile(rf"(?<!\w){re.escape(short)}(?!\w)"), f"{full} ")
            for short, full in self.signed.items()
        ]

    @cached_property
    def _ending(self) -> re.Pattern[str]:
        # As few letters as can come first, so "PLN" is read before the "LN" inside it.
        shorts = "|".join(map(re.escape, self.endings))
        return re.compile(rf"(?<!\w)(\w+?)({shorts})(?!\w)")

    def _full_ending(self, found: re.Match[str]) -> str:
        if plain_letters(found[0].rstrip(".")) in self._types:  # "PLN" is a word of its own
            return found[0]
        return f"{found[1]}{self.endings[found[2]]} "

    def _type_before(self, text: str) -> str:
        """A name filed under its main word, "Église (Rue de l')", in the order it is said."""
        filed = re.fullmatch(r"\s*([^()]+)\(([^()]*)\)\s*", text)
        if filed:
            first, *rest = [plain_letters(w) for w in _split(filed[2])] or [""]
            if first in self._types and self.small_words.issuperset(rest):
                return f"{filed[2]} {filed[1]}"
        return text

    def _words(self, value: object) -> list[str]:
        if value is None or (not isinstance(value, str) and pd.isna(value)):
            return []
        # A soft hyphen or a joiner is inside a word, and no part of it.
        text = "".join(c for c in str(value) if unicodedata.category(c) != "Cf")
        # Again after the capitals, which can take a letter and its accent apart.
        text = unicodedata.normalize("NFKC", unicodedata.normalize("NFKC", text).upper())
        text = text.translate(_ONE_SPELLING)
        for letter, other in self.letters.items():
            text = text.replace(letter, other)
        text = _INITIALS.sub(lambda m: m[0].replace(".", "") + " ", text)  # "H.C." is "HC"
        for pattern, full in self._signed:
            text = pattern.sub(full, text)
        if self.endings:
            text = self._ending.sub(self._full_ending, text)
        text = self._type_before(text)
        # A note in brackets is no part of the name, unless it is all there is.
        words = _split(re.sub(r"\([^)]*\)", " ", text)) or _split(text)
        words = [self.short_words.get(plain_letters(w), w) for w in words]
        return [w for w in words[:-1] if plain_letters(w) not in self.small_words] + words[-1:]

    def _parts(self, value: object) -> tuple[list[str], str]:
        """The words of the name itself, and its street type if it has one."""
        words = self._words(value)
        if len(words) < 2:
            return words, ""
        first, last = plain_letters(words[0]), plain_letters(words[-1])
        usual, other = (first, last) if self.type_first else (last, first)
        kind, at_first = self._types.get(usual, ""), self.type_first
        if not kind and len(other) > 1:
            kind, at_first = self._types.get(other, ""), not self.type_first
        if not kind:
            return words, ""
        return (words[1:] if at_first else words[:-1]), kind

    def road_key(self, value: object) -> str:
        """Street name for matching, without type or accents; a missing name is no name."""
        return plain_letters(self.untyped(value))

    def street_key(self, value: object) -> str:
        """Street for grouping: its name with its accents, and its type where it usually stands."""
        words, kind = self._parts(value)
        if kind:
            words = [kind, *words] if self.type_first else [*words, kind]
        return " ".join(words)

    def untyped(self, key: object) -> str:
        """A name without its street type, accents kept."""
        return " ".join(self._parts(key)[0])


def _types(**spellings: str) -> dict[str, str]:
    """Each type and its shortened forms, from ``RUE="R"``."""
    return {s: kind for kind, short in spellings.items() for s in (kind, *short.split())}


ANY = LocalNames()

FINNISH = LocalNames(
    street_types=_types(
        KATU="",
        TIE="",
        AUKIO="AUK",
        KUJA="",
        POLKU="",
        PUISTO="",
        PUISTIKKO="PKO",
        KAARI="",
        RAITTI="",
        RANTA="",
        TORI="",
        VÄYLÄ="",
    ),
    type_first=False,
    endings={"K.": "KATU", "T.": "TIE", "KJ.": "KUJA"},
)
SWEDISH = LocalNames(
    street_types=_types(
        GATA="",
        GATAN="",
        VÄG="",
        VÄGEN="",
        GRÄND="",
        GRÄNDEN="",
        TORG="",
        PLAN="",
        PLATS="PL",
        STIG="",
        ALLÉ="",
    ),
    type_first=False,
    endings={"G.": "GATAN", "V.": "VÄGEN"},
    short_words={"ST": "SANKT", "N": "NORRA", "S": "SÖDRA"},
    letters={":": ""},  # "S:t Eriksgatan", "Karl XII:s torg"
)
# Æ, Ø and Å are also written AE, OE and AA.
_DANISH_LETTERS = {"Æ": "AE", "Ø": "OE", "Å": "AA"}
DANISH = LocalNames(
    street_types=_types(GADE="", VEJ="", ALLE="", PLADS="PL", TORV="", STRAEDE=""),
    type_first=False,
    endings={"G.": "GADE", "V.": "VEJ"},
    short_words={"SKT": "SANKT", "SCT": "SANKT", "GL": "GAMMEL"},
    letters=_DANISH_LETTERS,
)
NORWEGIAN = LocalNames(
    street_types=_types(
        GATE="GT",
        GATA="",
        VEI="",
        VEG="",
        VEIEN="VN",
        VEGEN="",
        PLASS="PL",
        TORG="",
        ALLE="",
    ),
    type_first=False,
    endings={"GT": "GATA", "VN": "VEIEN"},  # one-word names mostly end in -gata
    short_words={"ST": "SANKT"},
    letters=_DANISH_LETTERS,
)
GERMAN = LocalNames(
    street_types=_types(
        STRASSE="STR",
        PLATZ="PL",
        ALLEE="",
        WEG="",
        DAMM="",
        UFER="",
        RING="",
        GASSE="",
        CHAUSSEE="",
    ),
    type_first=False,
    endings={"STR": "STRASSE", "PL.": "PLATZ"},
    short_words={"ST": "SANKT"},
    letters={"Ä": "AE", "Ö": "OE", "Ü": "UE"},
)
DUTCH = LocalNames(
    street_types=_types(
        STRAAT="STR",
        LAAN="LN",
        PLEIN="PLN",
        WEG="WG",
        KADE="KD",
        GRACHT="GR",
        SINGEL="SNGL",
        DIJK="DK",
    ),
    type_first=False,
    endings={"STR": "STRAAT", "LN": "LAAN", "PLN": "PLEIN", "WG.": "WEG", "GR.": "GRACHT"},
)
FRENCH = LocalNames(
    street_types=_types(
        RUE="R",
        RUELLE="RLE",
        AVENUE="AV AVE",
        BOULEVARD="BD BLD BLVD BVD BOUL",
        PLACE="PL",
        ROUTE="RT RTE",
        CHEMIN="CH CHE",
        IMPASSE="IMP",
        ALLEE="",
        ALLEES="",
        QUAI="",
        COURS="CRS",
        PASSAGE="PAS PSG",
        SQUARE="SQ",
        VILLA="",
        CITE="",
        PONT="",
    ),
    short_words={"ST": "SAINT", "STE": "SAINTE"},
    small_words=frozenset(("DE", "DU", "DES", "LA", "LE", "LES", "L", "D", "A", "AU", "AUX")),
)
SPANISH = LocalNames(
    street_types=_types(
        CALLE="C CL CLL",
        AVENIDA="AV AVD AVDA",
        PLAZA="PL PZ PZA PLZA",
        PASEO="PO PSO",
        CARRERA="CRA KRA KR",
        CARRETERA="CTRA",
        CAMINO="CNO CMNO",
        RONDA="RDA",
        GLORIETA="GTA",
        TRAVESIA="TRVA",
        CALLEJON="CLLON",
        CUESTA="",
        COSTANILLA="",
    ),
    short_words={"STA": "SANTA", "STO": "SANTO"},
    small_words=frozenset(("DE", "DEL", "LA", "EL", "LOS", "LAS")),
)
PORTUGUESE = LocalNames(
    street_types=_types(
        RUA="R",
        AVENIDA="AV AVE",
        PRACA="PC PCA",
        TRAVESSA="TV TRV TRAV",
        LARGO="LG",
        ESTRADA="ESTR",
        BECO="",
        CALCADA="CC",
        ALAMEDA="AL",
        RODOVIA="ROD",
        ESCADINHAS="",
    ),
    short_words={"STA": "SANTA", "STO": "SANTO"},
    small_words=frozenset(("DE", "DO", "DA", "DOS", "DAS", "A", "O")),
)
ITALIAN = LocalNames(
    street_types=_types(
        VIA="V",
        VIALE="VLE",
        PIAZZA="PZA PZZA",
        PIAZZALE="PLE",
        CORSO="CSO",
        LARGO="LGO",
        VICOLO="VLO",
        STRADA="STR",
        LUNGOTEVERE="",
        PONTE="PTE",
        SALITA="",
    ),
    signed={
        "V.LE": "VIALE",
        "P.ZA": "PIAZZA",
        "P.ZZA": "PIAZZA",
        "P.LE": "PIAZZALE",
        "C.SO": "CORSO",
        "L.GO": "LARGO",
        "V.LO": "VICOLO",
        "P.TE": "PONTE",
    },
    small_words=frozenset("DI DEL DELLO DELLA DELL DEI DEGLI DELLE D DE LA IL L".split()),
)
# OpenStreetMap leaves out "ulica", so there an untyped name is the street.
POLISH = LocalNames(
    street_types=_types(
        ULICA="UL",
        ALEJA="AL",
        ALEJE="",
        PLAC="PL",
        OSIEDLE="OS",
        BULWAR="BULW",
        RONDO="",
    ),
)
UKRAINIAN = LocalNames(
    street_types=_types(
        ВУЛИЦЯ="ВУЛ",
        ПРОСПЕКТ="ПРОСП ПР",
        БУЛЬВАР="БУЛЬВ БУЛ",
        ПЛОЩА="ПЛ",
        ПРОВУЛОК="ПРОВ",
        НАБЕРЕЖНА="НАБ",
        ШОСЕ="Ш",
        ДОРОГА="ДОР",
        АЛЕЯ="АЛ",
        ТУПИК="ТУП",
        УЗВІЗ="",
        ПРОЇЗД="",
    ),
    signed={"ПР-Т": "ПРОСПЕКТ", "ПР-КТ": "ПРОСПЕКТ", "Б-Р": "БУЛЬВАР"},
)
RUSSIAN = LocalNames(
    street_types=_types(
        УЛИЦА="УЛ",
        ПРОСПЕКТ="ПРОСП ПР",
        ПЕРЕУЛОК="ПЕР",
        ПЛОЩАДЬ="ПЛ",
        БУЛЬВАР="БУЛ",
        НАБЕРЕЖНАЯ="НАБ",
        ШОССЕ="Ш",
        ПРОЕЗД="",
        ДОРОГА="ДОР",
        АЛЛЕЯ="АЛ",
        ТУПИК="ТУП",
    ),
    signed={
        "ПР-Т": "ПРОСПЕКТ",
        "ПР-КТ": "ПРОСПЕКТ",
        "ПР-Д": "ПРОЕЗД",
        "Б-Р": "БУЛЬВАР",
    },
)
