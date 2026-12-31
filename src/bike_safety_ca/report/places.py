"""What the crash map says about a place that its crash tables do not.

The map is drawn from the standard crash table (``crash_corners.standard``), which has the
same words for every place.  A ``Place`` holds the rest: whose records they are, what they
record at all, the severities' wording, which recorded cause means riding on the wrong side,
how its streets are named, and the months its counts read low.

What a place does not record is left out of its page, not shown as missing on every crash:
the page's template marks the parts each of ``RECORDS`` needs (``movement.for_place``).
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, field

from bike_safety_ca.network.names import CALIFORNIA as CALIFORNIA_NAMES
from bike_safety_ca.report import codes, keys
from crash_corners.names import StreetKeys

# What a place's records may say of a crash, beyond when, where, how bad and who was in it:
# - ``directions``: which way each party was going and what it was doing.  The arrows, the
#   patterns, the other-party filter and everything on wrong-side riding rest on them; without
#   them a crash is a dot, and a corner's crashes are grouped by the kind of crash.
# - ``fault``: the party judged at fault.   - ``ages``: the cyclist's age.
# - ``cause``: the recorded cause.          - ``commute``: the map's school-commute flag.
# - ``light``: daylight or dark.
# - ``spot`` and ``control``: the standard table's optional columns of those names.
RECORDS = frozenset({"directions", "fault", "ages", "cause", "commute", "light", "spot", "control"})


@dataclass(frozen=True)
class Place:
    """One source of crash records, as the map describes it."""

    # The map credit for real records; they carry no banner.
    credit: str
    # The printed sheet's short credit; the full credit starts the printout's page 2.
    short_credit: str
    # Which of ``RECORDS`` this place's records have.
    records: frozenset[str]
    # The words for each severity key (``keys.SEVERITY``, ``keys.INJURED``) and what each means,
    # in the order the map's key lists them; a severity left out reads "not stated".
    # With ``"1"`` (fatal) alone the page marks the crashes where someone died and says nothing
    # of other injuries; with none it says nothing of either.
    severity: Mapping[str, str] = field(default_factory=lambda: dict(codes.SEVERITY))
    severity_tips: Mapping[str, str] = field(default_factory=dict)
    # How the place names its streets.
    names: StreetKeys = CALIFORNIA_NAMES
    # Distances in feet with metres beside, or in metres alone.
    feet: bool = True
    # The collision diagrams put each road user on this side, and a kerb-side turn is a left one.
    drives_on_left: bool = False
    # The compass points the records give directions in: 4, or 8 with the ones between.
    compass_points: int = 4
    # On a phone, zoomed out, draw only the intersections with two or more crashes, frame the
    # first view on all but the outermost crashes and leave the stand-out rings off at first.
    calm: bool = False
    # The page's languages (``words/<code>.json``; English is the template's own), all in one
    # file with a toggle.  ``words`` has, for each but English, the words that come from the
    # records and from this description: kinds of crash and of road user, light, credits.
    languages: tuple[str, ...] = ("en",)
    words: Mapping[str, Mapping[str, str]] = field(default_factory=dict)
    # Name a crash with no street recorded by the corner it was placed at.
    named_by_corner: bool = False
    # Causes (the standard table's ``cause``) that say someone was on the wrong side.
    wrong_side_causes: frozenset[str] = frozenset()
    # A place still being tried out: a large banner says so over its map, and its titles do.
    # ``experimental_page`` is the address of a page on what is unsettled, if there is one.
    experimental: bool = False
    experimental_page: str = ""
    # Months shaded on every corner's timeline: the first, the last, and the page's name
    # for the reason.
    low_months: tuple[str, str, str] | None = None
    # Where the records come from two sources and one trails the other: the slower one, as
    # ``source`` names it, and the page's name for the months only the other has.
    slower_source: tuple[str, str] | None = None

    def __post_init__(self) -> None:
        unknown = self.records - RECORDS
        if unknown:
            raise ValueError(f"not something a crash record says: {', '.join(sorted(unknown))}")
        if self.compass_points not in (4, 8):
            raise ValueError("directions are given in 4 or 8 compass points")
        if not self.languages or (len(self.languages) == 1 and self.languages != ("en",)):
            raise ValueError("a page is in English, or in several languages")
        strange = set(self.severity) - {*keys.SEVERITY.values(), keys.INJURED}
        if strange:
            raise ValueError(f"not a severity key: {', '.join(sorted(strange))}")


CALIFORNIA = Place(
    credit=(
        "crash records: Transportation Injury Mapping System (TIMS), Safe Transportation Research"
        " and Education Center, University of California, Berkeley; and California Crash"
        " Reporting System (CCRS), California Highway Patrol, via data.ca.gov"
    ),
    short_credit="Crash records: TIMS and CCRS.",
    records=RECORDS - {"spot", "control"},
    wrong_side_causes=frozenset({"Wrong side of road"}),
    # The months COVID-19 cut travel in California: from the state's stay-at-home order
    # (19 March 2020) to the end of 2021, when bike crashes in every site city were still
    # about a third below 2019's (plans/crash-timeline-242.md, Findings).
    low_months=("2020-03", "2021-12", "covid"),
    slower_source=("tims", "ccrs"),
    severity_tips={
        "1": "Someone in the crash died of their injuries within 30 days.",
        "2": "A suspected serious injury, such as broken bones, severe cuts or burns, or loss of consciousness.",
        "3": "A visible injury that is not serious, such as bruises or minor cuts.",
        "4": "No visible injury, but someone reported pain.",
        "0": "The report records no injury.",
    },
)
