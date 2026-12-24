"""Corners listed on too few crashes to be sure of, and how their severe crashes are said."""

from __future__ import annotations

# A stand-out corner whose standing rests on this many bike crashes or fewer is weak
# evidence: so few crashes can happen by chance. The city page, the crash map and the
# corner pages put it after the others and say it has too few crashes to be sure, and
# the city reports list it after the others too (Geoff, 2026-12-18 and 2026-12-20). A serious or
# fatal crash among them does not make it stronger: in a split-half check, listed
# corners on 2 crashes with one recorded 0.78 of their forecast later, those without
# 0.93 (Geoff, 2026-12-19; docs/calibration_check.md). It is said as its own fact
# (``severe_words``).
FEW = 2
SEVERE = ("1", "2")  # fatal, serious injury (``report.codes.SEVERITY``)


def weak(bike: int, severe: int | None) -> bool:
    """Whether a corner with ``bike`` bike crashes on record, ``severe`` of them serious
    or fatal (``None``: not known), rests on too few crashes to be sure of: ``FEW`` or
    fewer, however serious. ``severe`` is not used by the rule now; it is passed so the
    rule can change here alone."""
    del severe
    return bike <= FEW


def _severe_parts(severe: int, fatal: int, bike: int) -> list[tuple[str, str]]:
    """Each kind of severe crash at a corner and how many of its ``bike`` it was."""
    parts = []
    for n, word in ((fatal, "fatal"), (severe - fatal, "serious")):
        if n > 0:
            if n == bike:
                many = "both" if n == 2 else "it" if n == 1 else "all"
            else:
                many = _NUMBER.get(n, str(n))
            parts.append((many, word))
    return parts


def severe_phrase(severe: int, fatal: int, bike: int) -> str:
    """How many of a corner's ``bike`` crashes were serious or fatal (``severe``, of
    which ``fatal`` fatal), briefly: "none serious or fatal", "one serious", "both
    serious", "one fatal", "one fatal and one serious"."""
    parts = _severe_parts(severe, fatal, bike)
    if not parts:
        return "none serious or fatal"
    return " and ".join(word if many == "it" else f"{many} {word}" for many, word in parts)


def severe_words(severe: int, fatal: int, bike: int) -> str:
    """How many were serious or fatal, as a sentence said after a weak corner's "too few
    to be sure": "One was serious.", "Both were serious.", "One was fatal.", "One was
    fatal and one serious."; nothing when none was."""
    parts = _severe_parts(severe, fatal, bike)
    if not parts:
        return ""
    (many, word), *rest = parts
    verb = "was" if many in ("one", "it") else "were"
    more = "".join(f" and {m} {w}" for m, w in rest)
    return f"{many.capitalize()} {verb} {word}{more}."


_NUMBER = {1: "one", 2: "two", 3: "three", 4: "four"}
