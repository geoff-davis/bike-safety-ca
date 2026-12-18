"""Number and name slots for the written passages (``narrative.py``).

The writer never types a number, the label of what it counts, or a place name: it
writes a slot, ``{corner.3.injury_crashes}`` or ``{corner.3}``, and :func:`render`
fills it in from the facts with a fixed label ("4 crashes with injuries"). A wording
then cannot misstate a number, only place it; :func:`slot_problems` refuses digits,
number words, clock times and known place names written outside a slot, and slots
that are not in the facts.
"""

from __future__ import annotations

import re
from collections.abc import Callable, Mapping
from typing import Any

from bike_safety_ca.report.movement import conflict_clause

SLOT = re.compile(r"\{([a-z_]+(?:\.[a-z0-9_]+)*)\}")
DIGIT = re.compile(r"\d")
NUMBER_WORDS = re.compile(
    r"\b(?:zero|one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|dozen|"
    r"twenty|thirty|forty|fifty|hundred|thousand|half|once|twice|single|double|triple)\b",
    re.I,
)
MONTHS = "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split()
# Dates come from slots too: a month written out (not "May", which is also a verb), a
# season, or words that place a count before or after something in time.
DATE_WORDS = re.compile(
    r"\b(?:January|February|March|April|June|July|August|September|October|November|"
    r"December|spring|summer|autumn|fall|winter)\b"
)
WHEN_WORDS = re.compile(
    r"\b(?:before|after|since|until|till|prior|following|previously|earlier|later|"
    r"afterwards?|then|now|pre|post|once)\b",
    re.I,
)

# What each kind of number counts, as (one, many), by the end of its fact id. A label
# with "{label}" takes the owning pattern's label.
LABELS: list[tuple[str, tuple[str, str]]] = [
    (
        r"^city\.listed_typical_crashes$",
        (
            "bike crash that similar intersections would usually have in total",
            "bike crashes that similar intersections would usually have in total",
        ),
    ),
    (r"\.period\.\d+\.crashes$", ("bike crash", "bike crashes")),
    (r"^pattern\.\d+\.crashes$", ("bike crash", "bike crashes")),
    (
        r"^pattern\.\d+\.corners$",
        (
            "of the listed intersections with bike crashes",
            "of the listed intersections with bike crashes",
        ),
    ),
    (
        r"^pattern\.\d+\.share$",
        ("of the listed intersections' bike crashes", "of the listed intersections' bike crashes"),
    ),
    (
        r"^patterns\.total_crashes$",
        ("bike crash at the listed intersections", "bike crashes at the listed intersections"),
    ),
    # Three different estimates share the id's ending (RPW-03), so each says which it
    # is: a group's is the sum over its intersections; the second list's is the model's
    # estimate for the intersection itself, its own crashes included; the rest are one
    # similar intersection's (a single place, a group's member, a place to watch). Any
    # other id with the ending has no label, so its slot is refused.
    (
        r"^corridor\.\d+\.typical_crashes$",
        (
            "bike crash that similar intersections would usually have in total",
            "bike crashes that similar intersections would usually have in total",
        ),
    ),
    (
        r"^risk\.\d+\.typical_crashes$",
        (
            "bike crash in the model's estimate for this intersection over the same years",
            "bike crashes in the model's estimate for this intersection over the same years",
        ),
    ),
    (
        r"^(?:corner\.\d+|corridor\.\d+\.corner\.\d+|watch\.\d+)\.typical_crashes$",
        (
            "bike crash that a similar intersection would usually have",
            "bike crashes that a similar intersection would usually have",
        ),
    ),
    (
        r"\.expected$",
        (
            "bike crash in the model's estimate for this intersection per 10 years",
            "bike crashes in the model's estimate for this intersection per 10 years",
        ),
    ),
    (
        r"extra_crashes$",
        (
            "bike crash above the figure for similar intersections",
            "bike crashes above the figure for similar intersections",
        ),
    ),
    (
        r"^city\.listed_bike_crashes$",
        (
            "bike crash recorded by police at the intersections in the report",
            "bike crashes recorded by police at the intersections in the report",
        ),
    ),
    (
        r"^city\.listed_severe_crashes$",
        (
            "serious or fatal bike crash at the intersections in the report",
            "serious or fatal bike crashes at the intersections in the report",
        ),
    ),
    (r"severe_crashes$", ("serious or fatal bike crash", "serious or fatal bike crashes")),
    (r"fatal_crashes$", ("fatal bike crash", "fatal bike crashes")),
    (r"injury_crashes$", ("bike crash with injuries", "bike crashes with injuries")),
    (r"child_crashes$", ("bike crash with a child cyclist", "bike crashes with a child cyclist")),
    # Followed by the conflict as a clause of its own (``movement.conflict_clause``).
    (r"shared_conflict_crashes$", ("bike crash in which", "bike crashes in which")),
    (r"bike_crashes$", ("bike crash recorded by police", "bike crashes recorded by police")),
    (
        r"school_walk_trips$",
        (
            "student on estimated walking routes to school a school day (modeled, not counted)",
            "students on estimated walking routes to school a school day (modeled, not counted)",
        ),
    ),
    (
        r"school_bike_trips$",
        (
            "student on estimated cycling routes to school a school day (modeled, not counted)",
            "students on estimated cycling routes to school a school day (modeled, not counted)",
        ),
    ),
    (
        r"heavy_school_trips$",
        (
            "student a school day on estimated routes to school by one way of travelling, for"
            " a busy school route (modeled, not counted)",
            "students a school day on estimated routes to school by one way of travelling, for"
            " a busy school route (modeled, not counted)",
        ),
    ),
    (
        r"heavy_use_trips$",
        (
            "person a day on estimated routes to one destination or one group of destinations,"
            " for heavy use (modeled, not counted)",
            "people a day on estimated routes to one destination or one group of destinations,"
            " for heavy use (modeled, not counted)",
        ),
    ),
    (
        r"\.trips$",
        (
            "person a day on estimated routes to one destination or one group of destinations"
            " (modeled, not counted)",
            "people a day on estimated routes to one destination or one group of destinations"
            " (modeled, not counted)",
        ),
    ),
    (
        r"\.people$",
        (
            "potential trip on the estimated routes that use it (modeled, not counted)",
            "potential trips on the estimated routes that use it (modeled, not counted)",
        ),
    ),
    (
        r"\.helped$",
        (
            "person whose estimated route it would make easier (modeled, not counted)",
            "people whose estimated routes it would make easier (modeled, not counted)",
        ),
    ),
    (
        r"\.stretches$",
        ("stretch the route study scores alike", "stretches the route study scores alike"),
    ),
    (
        r"^city\.standout_corners$",
        (
            "intersection in the city with bike crashes above the figure for similar intersections",
            "intersections in the city with bike crashes above the figure for similar"
            " intersections",
        ),
    ),
    (r"^city\.listed$", ("intersection in the report", "intersections in the report")),
    (
        r"^city\.children_first_corners$",
        (
            "of the intersections in the report, on an estimated busy school route,",
            "of the intersections in the report, on estimated busy school routes,",
        ),
    ),
    (r"^city\.watch_places$", ("place to watch", "places to watch")),
    (r"^city\.listed_places$", ("place in the report", "places in the report")),
    (
        r"^risk\.standout$",
        (
            "of the intersections where the model expects the most bike crashes that also had"
            " bike crashes above the figure for similar intersections",
            "of the intersections where the model expects the most bike crashes that also had"
            " bike crashes above the figure for similar intersections",
        ),
    ),
    (r"^patterns\.left$", ("more pattern", "more patterns")),
]
BARE = re.compile(r"(?:first|last)_year$")  # a year is given bare
# A corner's own years are those of its first and last crash, not the years its
# counts and typical count cover, so only the report's years are slots.
OWN_YEARS = re.compile(r"^(?:corner|watch|risk)\.\d+\.(?:first|last)_year$")
# A count of places is about the places it is said with, so takes no place check.
PLACE_COUNTS = re.compile(
    r"^city\.(?:listed|listed_places|standout_corners|children_first_corners|watch_places)$"
)
# A mark (a threshold) is not a count anything had: it reads "the mark of 50 …" and
# may only follow words that measure against it ("at least", "above", "the mark of").
MARK = re.compile(r"heavy_(?:school|use)_trips$")
MEASURED_AGAINST = re.compile(
    r"\b(?:at least|or more than|more than|fewer than|above|below|over|under|reach\w*|"
    r"meet\w*|pass\w*|cross\w*)\s*$",
    re.I,
)


def _month(ym: Any) -> str:
    year, _, month = str(ym).partition("-")
    return f"{MONTHS[int(month) - 1]} {year}" if month.isdigit() else str(ym)


def _period(key: str, owner: Mapping[str, Any]) -> str:
    """When a redesign period count was recorded, from the redesign's own dates."""
    for redesign in owner.get("recent_redesigns", []) or []:
        for period in redesign.get("periods", []) or [] if isinstance(redesign, dict) else []:
            if isinstance(period, dict) and period.get("crashes") == key:
                start, end = period.get("from"), period.get("before")
                if start is None:
                    return f"before {_month(end)}"
                if end is None:
                    return f"from {_month(start)}"
                return f"from {_month(start)} to before {_month(end)}"
    return ""


def _scope(owner: Mapping[str, Any]) -> str:
    """A pattern's own scope, as the words that follow its counts ("from 3 to 7 pm")."""
    tag, kind = str(owner.get("label", "")), owner.get("kind")
    if kind == "hour":
        return f"from {tag}"
    if kind in ("party", "severity"):
        return f"with a {tag}"
    if kind == "conflict":
        return f"in which {conflict_clause(tag)}"
    return f"in the pattern \u201c{tag}\u201d"


def label(key: str, fact: Mapping[str, Any], owner: Mapping[str, Any] | None) -> str | None:
    """The number ``key`` as the page shows it, with what it counts; None when the fact
    is not a number with a known label."""
    value = fact.get("value")
    if not isinstance(value, int | float):
        return None
    text = str(fact.get("text") or f"{value:g}")
    if BARE.search(key):
        return text
    if MARK.search(key):
        mark = next(words for pattern, words in LABELS if re.search(pattern, key))
        return f"the mark of {text} {mark[0] if value == 1 else mark[1]}"
    found = next((words for pattern, words in LABELS if re.search(pattern, key)), None)
    if found is None:
        return None
    owner = owner or {}
    scope = f" {_scope(owner)}" if key.startswith("pattern.") else ""
    if key.endswith(".share"):
        return f"{text} {found[1]} ({_scope(owner).replace('with a', 'those with a')})"
    words = (
        found[0]
        if value == 1
        and not key.endswith(("typical_crashes", ".expected", "children_first_corners"))
        else found[1]
    )
    out = f"{text} {words}{scope}"
    if key.endswith("shared_conflict_crashes"):
        shared = str((owner.get("shared_conflict") or {}).get("conflict") or "")
        out += f" {conflict_clause(shared)}" if shared else " they share a kind"
    if ".period." in key:
        when = _period(key, owner)
        out += f" {when}" if when else ""
    return out


def render(
    text: str,
    numbers: Mapping[str, Any],
    owner: Callable[[str], Mapping[str, Any] | None],
    names: Mapping[str, str],
) -> tuple[str, list[str], list[str]]:
    """The text with every slot filled in, the slots it could not fill, and what each
    slot was filled with. ``names``
    maps an item id (``corner.3``) to its name; a text fact (a plan, an estimated
    busy school route) shows its text."""
    missing: list[str] = []
    fills: list[str] = []

    def fill(m: re.Match[str]) -> str:
        key = m.group(1)
        shown: str | None = names.get(key)
        fact = numbers.get(key)
        if shown is None and isinstance(fact, Mapping):
            shown = label(key, fact, owner(key))
            if shown is None and not isinstance(fact.get("value"), int | float):
                shown = str(fact.get("text") or "") or None
        if shown is None:
            missing.append(key)
            return m.group(0)
        fills.append(shown)
        return shown

    return SLOT.sub(fill, text), missing, fills


def slot_problems(text: str, place_names: list[str], clock: re.Pattern[str]) -> list[str]:
    """Why a slotted text cannot be used: a number, a time of day or a known place name
    written outside a slot."""
    bare = SLOT.sub(" ", text)
    problems = []
    if "{" in bare or "}" in bare:
        problems.append("a brace that is not a slot: a slot is a fact id in lower case")
    if DIGIT.search(bare):
        problems.append("a digit outside a slot: every number is a slot")
    found = NUMBER_WORDS.search(bare)
    if found:
        problems.append(f"a number word outside a slot ({found.group(0)})")
    if clock.search(text if not SLOT.search(text) else bare):
        problems.append("a time of day outside a slot")
    found = DATE_WORDS.search(bare) or re.search(
        r"(?:^|(?<=\S)\s+)(May)\b(?!\s+(?:be|have|not|also|need|help|want|ask)\b)", bare.strip()
    )
    if found:
        problems.append(f"a date outside a slot ({found.group(found.lastindex or 0).strip()})")
    for m in SLOT.finditer(text):
        if OWN_YEARS.search(m.group(1)):
            problems.append(
                f"slot {{{m.group(1)}}} is the year of a crash there, not of its counts: use"
                " {city.first_year} and {city.last_year}"
            )
        if MARK.search(m.group(1)) and not MEASURED_AGAINST.search(text[: m.start()]):
            problems.append(f"slot {{{m.group(1)}}} is a mark: say what is at or above it")
    found = WHEN_WORDS.search(bare)
    if found and any(".period." in k for k in SLOT.findall(text)):
        problems.append(
            f"a time word ({found.group(0)}) beside a redesign count: its slot gives its period"
        )
    for name in sorted({n for n in place_names if len(n) > 3}, key=len, reverse=True):
        if re.search(rf"(?<![\w']){re.escape(name)}(?![\w'])", bare, flags=re.I):
            problems.append(f"a place name outside a slot ({name})")
            break
    return problems
