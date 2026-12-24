"""What the crash map says about a place that its crash tables do not.

The map is drawn from the standard crash table (``crash_corners.standard``), which has the
same words for every place.  A ``Place`` holds the rest: whose records they are, which
recorded cause means riding on the wrong side, and the months its counts read low.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Place:
    """One source of crash records, as the map describes it."""

    # The map credit for real records; they carry no banner.
    credit: str
    # The printed sheet's short credit; the full credit starts the printout's page 2.
    short_credit: str
    # Causes (the standard table's ``cause``) that say someone was on the wrong side.
    wrong_side_causes: frozenset[str] = frozenset()
    # Months shaded on every corner's timeline: the first, the last, and the page's name
    # for the reason.
    low_months: tuple[str, str, str] | None = None
    # Where the records come from two sources and one trails the other: the slower one, as
    # ``source`` names it, and the page's name for the months only the other has.
    slower_source: tuple[str, str] | None = None


CALIFORNIA = Place(
    credit=(
        "crash records: Transportation Injury Mapping System (TIMS), Safe Transportation Research"
        " and Education Center, University of California, Berkeley; and California Crash"
        " Reporting System (CCRS), California Highway Patrol, via data.ca.gov"
    ),
    short_credit="Crash records: TIMS and CCRS.",
    wrong_side_causes=frozenset({"Wrong side of road"}),
    # The months COVID-19 cut travel in California: from the state's stay-at-home order
    # (19 March 2020) to the end of 2021, when bike crashes in every site city were still
    # about a third below 2019's (plans/crash-timeline-242.md, Findings).
    low_months=("2020-03", "2021-12", "covid"),
    slower_source=("tims", "ccrs"),
)
