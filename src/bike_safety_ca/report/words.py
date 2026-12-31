"""The crash map page in other languages than English.

The template is written in English.  This module reads it as code, finds every piece of text
in it (between tags, in the attributes a reader sees or hears, and in the script's strings)
and puts another language's in its place, from ``words/<code>.json``.  A piece the table does
not have stops the build: a page never shows English by accident.

In a table a piece of a template string is written with its values numbered, ``{1}``, ``{2}``,
in the order the English has them.  A translation may move them, or leave out the ones that
only make an English plural.  ``{1?onnettomuus|onnettomuutta}`` is the first word when value
1 is 1, else the second.
"""

from __future__ import annotations

import calendar
import html
import json
import re
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from importlib import resources
from typing import Any

ENGLISH = "en"
# Of an element's attributes, those a reader sees or hears.
SAID_ATTRIBUTES = ("aria-label", "placeholder", "title", "alt")
_ATTRIBUTE = re.compile(rf'(\s(?:{"|".join(SAID_ATTRIBUTES)})=")([^"]*)(")')
_MONTHS = tuple(calendar.month_name)[1:]
_TAG = re.compile(r"<[^>]*>")
_VALUE = re.compile(r"\{(\d+)(?:\?([^{}|]*)\|([^{}|]*))?\}")
# Text and not code: two words together, or one with a capital letter.
_WORDS = re.compile(r"[A-Za-z]{2,}[,.;:]? (?:\d+ )?[A-Za-z]{2,}|\b[A-Z][a-z]{2,}")

Say = Callable[[str], "str | None"]


@dataclass(frozen=True)
class Language:
    """One language of the page."""

    code: str  # for ``<html lang>`` and the browser's list
    name: str  # in the language itself, on the toggle
    locale: str  # how numbers and dates are written
    months: tuple[str, ...]
    hour: str  # with ``{h}``, 0 to 23
    until: str  # ", records to {month}"
    child: str  # "{age} or under"
    words: Mapping[str, str | None]  # the template's pieces
    records: Mapping[str, str]  # what any place's records may say: light, road users
    # What ``ranking`` says of a corner, a sentence each, its values numbered as in ``words``.
    sentences: Mapping[str, str]

    def records_to(self, month: str) -> str:
        """The end of the records ("November 2019") as the credit says it."""
        name, _, year = month.partition(" ")
        return self.until.replace("{month}", f"{self.months[_MONTHS.index(name)]} {year}")


def load(code: str) -> Language:
    """The language of ``words/<code>.json``."""
    found = json.loads(
        resources.files("bike_safety_ca.report").joinpath(f"words/{code}.json").read_text()
    )
    unset = [
        key for key in ("name", "locale", "months", "hour", "until", "child") if not found[key]
    ]
    if unset:
        raise ValueError(f"words/{code}.json has nothing yet for: {', '.join(unset)}")
    return Language(
        code,
        found["name"],
        found["locale"],
        tuple(found["months"]),
        found["hour"],
        found["until"],
        found["child"],
        {**found["page"], "en-US": found["locale"]},
        found["records"],
        found["sentences"],
    )


def kinds() -> tuple[frozenset[str], frozenset[str]]:
    """The script's strings that look like text and are not, and those that are and do not look it.

    By a string's own words the reader cannot tell "city", a word on the page, from "corner", a
    name in the address; ``tests/test_map_languages.py`` finds one that is on neither list.
    """
    folder = resources.files("bike_safety_ca.report").joinpath("words")
    code, short = (
        frozenset(json.loads(folder.joinpath(f"{name}.json").read_text()))
        for name in ("code", "short")
    )
    return code, short


def is_text(piece: str) -> bool:
    """Whether a script string reads as text: words outside its tags and values."""
    return bool(_WORDS.search(_VALUE.sub("|", _TAG.sub("|", piece)).replace("&nbsp;", " ")))


class _Reader:
    """Reads the script once, writing it out again with each string as ``say`` gives it."""

    def __init__(self, text: str, say: Callable[[str, str], str | None]) -> None:
        self.text, self.say = text, say

    def code(self, i: int, inner: bool = False) -> tuple[str, int]:
        """The code from ``i`` to the end, or to the brace that closes a template's value."""
        s, out, depth, last = self.text, [], 0, ""
        while i < len(s):
            c = s[i]
            if s.startswith("//", i):
                j = s.find("\n", i)
                j = len(s) if j < 0 else j
            elif s.startswith("/*", i):
                j = s.index("*/", i) + 2
                if s[i + 2 : j - 2].isupper():
                    last = "x"  # a value filled in later
            elif c in "\"'":
                j = i + 1
                while s[j] != c:
                    j += 2 if s[j] == "\\" else 1
                j += 1
                said = self.say(s[i + 1 : j - 1], c)
                out.append(s[i:j] if said is None else c + said + c)
                i, last = j, "x"
                continue
            elif c == "`":
                piece, i = self.template(i + 1)
                out.append(piece)
                last = "x"
                continue
            elif c == "/" and (last in "(,=:[!&|?{};>" or not last):
                j, group = i + 1, False
                while s[j] != "/" or group:
                    group = s[j] == "[" or (group and s[j] != "]")
                    j += 2 if s[j] == "\\" else 1
                j, last = j + 1, "x"
            else:
                j = i + 1
                if c == "{":
                    depth += 1
                elif c == "}":
                    if inner and not depth:
                        return "".join(out), j
                    depth -= 1
                if not c.isspace():
                    last = c
            out.append(s[i:j])
            i = j
        return "".join(out), i

    def template(self, i: int) -> tuple[str, int]:
        """A template string from after its opening backtick to after its closing one."""
        s, key, values = self.text, [], []
        while s[i] != "`":
            if s.startswith("${", i):
                value, i = self.code(i + 2, inner=True)
                values.append(value)
                key.append(f"{{{len(values)}}}")
            else:
                j = i + 2 if s[i] == "\\" else i + 1
                key.append(s[i:j])
                i = j
        piece = "".join(key)
        said = self.say(piece, "`")

        def value_of(m: re.Match[str]) -> str:
            value = values[int(m[1]) - 1]
            if m[2] is None:
                return f"${{{value}}}"
            return f'${{String({value})==="1"?"{m[2]}":"{m[3]}"}}'

        return "`" + _VALUE.sub(value_of, piece if said is None else said) + "`", i + 1


def _checked(piece: str, said: str, quote: str) -> str:
    """The translation, if it can stand where the English did."""
    had, has = _VALUE.findall(piece), _VALUE.findall(said)
    top = len(had)
    if any(not 1 <= int(n) <= top for n, _, _ in has) or (has and quote != "`"):
        raise ValueError(f"a translation has a value its English does not: {said!r}")
    # The tags as they were, but for the attributes a reader sees or hears.
    was, now = (sorted(_TAG.findall(_ATTRIBUTE.sub(r"\1\3", text))) for text in (piece, said))
    if was != now:
        raise ValueError(f"a translation's tags are not its English's: {said!r}")
    bare = _TAG.sub("", said)
    if re.search(r"[`\\<>]|\$\{", bare.replace("\\n", "")) or (quote != "`" and quote in bare):
        raise ValueError(f"a translation would end its own string: {said!r}")
    return said


def rewrite(template: str, say: Say) -> str:
    """The template with each piece of text as ``say`` gives it; ``None`` leaves it."""
    code_words, short = kinds()

    def text(piece: str) -> str:
        bare = piece.strip()
        if not re.search("[A-Za-z]{2}", re.sub(r"/\*[A-Z_]+\*/|&\w+;", "", bare)):
            return piece
        said = None if bare in code_words else say(bare)
        return piece if said is None else piece.replace(bare, _checked(bare, said, "`"))

    def markup(part: str) -> str:
        out, at = [], 0
        for m in _TAG.finditer(part):
            out.append(text(part[at : m.start()]))
            out.append(_ATTRIBUTE.sub(lambda a: a[1] + text(a[2]) + a[3], m[0]))
            at = m.end()
        return "".join([*out, text(part[at:])])

    def script(piece: str, quote: str) -> str | None:
        if piece in code_words:
            return None
        if piece == "en-US":  # how numbers and dates are written
            said = say("?" + piece)
        else:
            said = say(piece) if piece in short or is_text(piece) else None
        return None if said is None else _checked(piece, said, quote)

    title = template.index("<title>")
    styles = template.index("<link", title)
    body = template.index("<body")
    start = template.rindex("<script>") + len("<script>")
    end = template.rindex("</script>")
    return "".join(
        [
            template[:title],
            markup(template[title:styles]),
            template[styles:body],
            markup(template[body:start]),
            _Reader(template[start:end], script).code(0)[0],
            template[end:],
        ]
    )


def pieces(template: str) -> list[str]:
    """Every piece of text a language must have for this template."""
    found: dict[str, None] = {}

    def note(piece: str) -> None:
        if not piece.startswith("?"):
            found[piece] = None

    rewrite(template, note)
    return list(found)


def translated(template: str, language: Language) -> str:
    """The template in ``language``.  Raises ``ValueError`` naming what it lacks."""
    missing: list[str] = []

    def say(piece: str) -> str | None:
        if piece.startswith("?"):
            return language.words.get(piece[1:])
        said = language.words.get(piece)
        if said is None:
            missing.append(piece)
        return said

    out = rewrite(template, say)
    if missing:
        raise ValueError(
            f"{language.name}: {len(missing)} pieces of the map page have no translation: "
            + "; ".join(repr(piece) for piece in missing[:5])
        )
    return out.replace('<html lang="en">', f'<html lang="{html.escape(language.code)}">', 1)


class Data:
    """A place's own words in one language, for what the records say."""

    def __init__(self, table: Mapping[str, str], language: Language | None) -> None:
        shared = {} if language is None else language.records
        said = {**shared, **table}
        self.table = {word: own for word, own in said.items() if own}
        self.language = language
        self.missing: dict[str, None] = {}

    def __call__(self, word: str) -> str:
        if self.language is None or not word:
            return word
        if word not in self.table:
            self.missing[word] = None
        return self.table.get(word, word)

    def each(self, kinds: Sequence[str]) -> list[str]:
        """The kinds of crash in this language.  The page groups and picks crashes by these
        words, so two kinds with one word are refused: they would become one kind here alone."""
        said: dict[str, str] = {}
        for kind in kinds:
            own = self(kind)
            if own in said:
                raise ValueError(f"{said[own]!r} and {kind!r} are both {own!r}: give each its own")
            said[own] = kind
        return list(said)

    def row(self, row: Mapping[str, Any]) -> dict[str, Any]:
        """A crash as the page holds it, with its words in this language."""
        out = dict(row)
        for key in ("pk", "coll", "cause", "sp", "ct"):
            if isinstance(out.get(key), str):
                out[key] = self(out[key])
        return out

    def kinds(self, unusual: Mapping[str, Any]) -> dict[str, Any]:
        """The stand-out corners, each with the kind of crash its crashes share."""

        def one(corner: Mapping[str, Any]) -> dict[str, Any]:
            shared = corner.get("p")
            if "w" in corner:
                corner = {**corner, "w": self.sentence(corner["w"])}
            if corner.get("sn"):  # the street's name, then what is said of it
                street, *said = corner["sn"]
                corner = {**corner, "sn": [street, *map(self.sentence, said)]}
            if corner.get("m"):
                corner = {**corner, "m": self(corner["m"])}
            if not shared:
                return dict(corner)
            return {**corner, "p": [self(v) if isinstance(v, str) else v for v in shared]}

        return {
            **unusual,
            "y": self.sentence(unusual["y"]),
            "c": [one(corner) for corner in unusual["c"]],
        }

    def sentence(self, text: str) -> str:
        """A sentence of ``ranking``'s in this language, its values said the same way; one the
        place itself has words for is said as it has them."""
        if self.language is None or re.fullmatch(r"[\d–]*", text):
            return text
        if text in self.table:
            return self.table[text]
        for english, said in self.language.sentences.items():
            pattern = _VALUE.sub(
                r"(.+?)", re.escape(english).replace(r"\{", "{").replace(r"\}", "}")
            )
            if m := re.fullmatch(pattern, text):

                def value(n: re.Match[str], found: re.Match[str] = m) -> str:
                    own = found[int(n[1])]
                    if n[2] is not None:
                        return n[2] if own == "1" else n[3]
                    return self.sentence(own)

                return _VALUE.sub(value, said)
        self.missing[text] = None
        return text

    def event(self, event: Sequence[Any]) -> list[Any]:
        """A street change on a timeline (``events.attach``), with its label in this language."""
        return [*event[:4], self(event[4]), *event[5:]]

    def changed(self, corner: Mapping[str, Any]) -> dict[str, Any]:
        """A changed corner, with what is said of its change."""
        return {**corner, "t": self.sentence(corner["t"])} if corner.get("t") else dict(corner)

    def ranked(self, corners: Sequence[Mapping[str, Any]]) -> list[dict[str, Any]]:
        """The risky corners, each with why it is one."""
        out = []
        for corner in corners:
            lines = [self.sentence(line) for line in corner["wl"]]
            row = {**corner, "w": " ".join(lines), "wl": lines}
            if corner.get("p"):  # the kind of crash its crashes share, as in ``kinds``
                row["p"] = [self(v) if isinstance(v, str) else v for v in corner["p"]]
            if corner.get("m"):
                row["m"] = self(corner["m"])
            out.append(row)
        return out

    def circles(self, found: Mapping[str, Any]) -> dict[str, Any]:
        """The risk circles, with the years and the unit of their estimates."""
        return {**found, **{key: self.sentence(found[key]) for key in ("y", "u") if key in found}}

    def done(self) -> None:
        """Raises ``ValueError`` naming the words this language lacks."""
        if self.missing and self.language is not None:
            raise ValueError(
                f"{self.language.name}: the place gives no word for: "
                + "; ".join(map(repr, self.missing))
            )


def buttons(codes: Sequence[str], now: str) -> str:
    """The toggle: each language by its own name."""
    names = {code: "English" if code == ENGLISH else load(code).name for code in codes}
    return "".join(
        f'<button type="button" lang="{code}" aria-pressed="{str(code == now).lower()}">'
        f"{html.escape(name)}</button>"
        for code, name in names.items()
    )


def together(pages: Mapping[str, str], title: str) -> str:
    """One file with the page in each language, which opens the one the reader wants.

    That is the one chosen here before, else the first in the browser's list that there is,
    else English.  The toggle writes the other page in this one's place, so it needs no other
    file and no address: it works in a frame that keeps both from the page.
    """
    held = {}
    for code, page in pages.items():
        # A page's names go in a function, so that the next page can have the same ones.
        at = page.rindex("<script>") + len("<script>")
        end = page.rindex("</script>")
        held[code] = f"{page[:at]}(()=>{{{page[at:end]}\n}})();{page[end:]}"
    text = json.dumps(held).replace("<", "\\u003c")
    first = ENGLISH if ENGLISH in pages else next(iter(pages))
    return (
        '<!doctype html>\n<html><head><meta charset="utf-8">'
        '<meta name="viewport" content="width=device-width,initial-scale=1">'
        f"<title>{html.escape(title)}</title></head><body><script>(()=>{{\n"
        f"const pages={text},first={json.dumps(first)};\n"
        + _LOADER
        + "})();</script></body></html>"
    )


_LOADER = """const has=c=>Object.prototype.hasOwnProperty.call(pages,c),KEY="map-language";
const kept=()=>{try{const c=localStorage.getItem(KEY);return c&&has(c)?c:"";}catch(e){return "";}}; // storage may be refused
const asked=()=>(navigator.languages||[navigator.language||""]).map(l=>String(l).toLowerCase().split("-")[0]).find(has);
const show=(code,at)=>{window.MAPLANG={code,at,go:(c,where)=>{try{localStorage.setItem(KEY,c);}catch(e){}show(c,where);}};
  document.open();document.write(pages[code]);document.close();};
// After this file is read: until then a page written is put inside it, not in its place.
addEventListener("DOMContentLoaded",()=>show(kept()||asked()||first,null));
"""
