"""The model's top-ranked intersections: a layer for the crash map and a one-page list.

Both read the ranking the model writes (``intersection_ranking.csv``, see
``bike_safety_ca.model``) and keep its highest-ranked intersections inside
the city limit, or in the whole area when the ranking has no city limit.
Each corner's line says, in plain words, what the model saw there: the
roads that meet, the crashes recorded and the model's estimate.

The model's estimate is of police-recorded bike crashes over the whole period
the ranking was built from.  Shown, it is scaled to ``PER`` years (the
estimate times ``PER`` over the number of calendar years, the last one counted
whole even when it is not over): bike crashes expected per 10 years at a
corner like this one, at that period's rate, beside the crashes recorded in
the period.  It is a rate for comparing corners, not a forecast: tested on
later years, the model's order held up but its level did not (recorded crashes
fell), so no forecast of the level is offered (``docs/forecasting_model.md``,
section 4.5).
"""

from __future__ import annotations

import html
import json
import math
import re
from collections import Counter
from collections.abc import Iterable, Mapping
from pathlib import Path
from typing import Any

import pandas as pd

from bike_safety_ca import links
from bike_safety_ca.model import few_crashes
from bike_safety_ca.model.ranking import WALKING_COLUMNS
from bike_safety_ca.report import movement
from crash_corners import crash_history

# Estimates are shown per this many years.
PER = 10

# Corners expected to have under this many bike crashes per ``PER`` years get no circle:
# most of a city's intersections, and too small to see.
FLOOR = 0.5

# How the model's order was tested, said wherever its estimates are explained.
TESTED = (
    "Tested on later years, the intersections at the top of this order went on to have "
    "more of the bike crashes than the intersections with the most crashes in the past."
)

# An unusual corner (``crash_history.unusual``) this sure to be above its background has
# "very likely" more crashes than chance would give; the others "likely".
VERY_LIKELY = crash_history.VERY_LIKELY
# The unusual corners' name wherever readers see it: the city page, the crash map's view,
# its lists and its prints (#132; one name since December 2026, in place of a second, short
# one for the map). "Expected" belongs to the risky intersections alone.
UNUSUAL = "More crashes than similar intersections"
# One-line definitions of the two rankings, the same on the city page, the regional page,
# the guide and the crash map (``RISKDEF`` and ``STANDDEF`` in movement_map.html) (#308).
RISKY_DEF = (
    "Risky intersections: where the crash model estimates the most bike crashes, from each"
    " intersection's streets and crash records, so busy intersections come first. An"
    " estimate for comparing intersections, not a per-trip risk or a forecast."
)
# In place of ``RISKY_DEF`` for a city whose model could not be fitted, whose list is the
# hand-built blend's order (``estimates`` with ``estimated`` false).
RISKY_BLEND_DEF = (
    "Risky intersections: here the crash model could not be fitted, so the intersections"
    " are put in order by a hand-built blend of their crash records. An order for comparing"
    " intersections, not an estimate, a per-trip risk or a forecast."
)
STANDOUT_DEF = (
    f"{UNUSUAL} (“Stand-out” for short): more bike crashes on record than a similar intersection would usually have,"
    " so a quiet intersection can be on this list."
)


def bases(years: tuple[int, int] | None) -> str:
    """Why a corner's recorded crashes and its estimate do not compare as they stand: the
    counts cover the ranking's years, the estimates ``PER`` years. Empty when the two are
    the same span or the years are not known. The crash map says the same (``BASES``)."""
    if not years or years[1] - years[0] + 1 == PER:
        return ""
    span = years[1] - years[0] + 1
    return (
        f"Don't compare the two columns directly. Recorded covers"
        f" {_count(span, 'year', 'years')}, and the estimate covers {PER}."
    )


UNUSUAL_HINT = (
    "Intersections with more bike crashes on record than a similar intersection would "
    "usually have, judged from their car crashes, the size of their roads and the bike "
    "crashes along their streets."
)
# The held-out test's figure for the list as it is picked now, with the spread power 1.4
# and road size in the background (docs/forecasting_model.md, section 5.6, "Run again with
# road size"): run it again if the rule or the model changes. Not called held back: eight
# of the cities helped choose 1.4 and the road-size columns.
UNUSUAL_RESULT = (
    "In a test on the later years of 37 California cities, intersections picked this way "
    "went on to have about 2.7 times the bike crashes the model judged usual for them"
)
UNUSUAL_RANGE = "between 2.2 and 3.2 times, allowing for chance"
UNUSUAL_TESTED = f"{UNUSUAL_RESULT} ({UNUSUAL_RANGE})."

CREDIT = (
    "*Data: crash records from the Transportation Injury Mapping System (TIMS), Safe "
    "Transportation Research and Education Center, University of California, Berkeley, and "
    "the California Crash Reporting System (CCRS), California Highway Patrol, via "
    "data.ca.gov. Streets © OpenStreetMap contributors (ODbL).*"
)


# The source line at the foot of each page of the printed list.
FOOTER = (
    "Source: crash records from TIMS (SafeTREC, UC Berkeley) and CCRS (California Highway "
    "Patrol); streets © OpenStreetMap contributors"
)


def top(path: Path, n: int = 20, states: Any = None) -> pd.DataFrame:
    """The ``n`` highest-ranked intersections: in the city or on its line when the ranking
    has a city limit (none, if no corner is), otherwise in the whole area. Their order
    is the risky list's in the city's corner states (``corner_states``: ``states``, or
    those written beside the ranking); without any, the ranking's own."""
    table = read(path)
    held = states if states is not None else _states(path)
    if held is None:
        return _in_city(table).head(n).reset_index(drop=True)
    from bike_safety_ca.report import corner_states  # it imports this module

    return corner_states.risky_rows(table, held).head(n).reset_index(drop=True)


def _states(path: Path) -> Any:
    """The corner states written beside the ranking at ``path``, if any."""
    from bike_safety_ca.report import corner_states  # it imports this module

    return corner_states.load(path)


def walks(path: Path) -> bool:
    """Whether the ranking at ``path`` is of pedestrian crashes, by its own column names
    (``read`` gives both kinds the biking one's)."""
    try:
        columns = pd.read_csv(path, nrows=0).columns
    except FileNotFoundError, pd.errors.EmptyDataError:
        return False
    return not set(WALKING_COLUMNS.values()).isdisjoint(columns)


def read(path: Path) -> pd.DataFrame:
    """The ranking, each corner with the name readers see (``place_name``, see ``namer``),
    named from the whole table, so a corner near the city line takes its cross street
    from the other side too."""
    table = pd.read_csv(path).rename(columns={new: old for old, new in WALKING_COLUMNS.items()})
    if table.empty or not {"streets", "latitude", "longitude", "intersection"} <= set(table):
        return table
    name = namer(table)
    table["place_name"] = [name(row) for _, row in table.iterrows()]
    return table


def label(row: pd.Series) -> str:
    """A ranked corner's name for readers: ``place_name`` when the table was read with
    ``read``, otherwise its streets."""
    held = row.get("place_name")
    return held if isinstance(held, str) and held else named(row.get("streets"))


def _streets_if_renamed(row: pd.Series) -> dict[str, str]:
    """The corner's streets as the map's other layers name it (``s``), where its reader
    name differs: the map joins a corner's layers by these, and searches both."""
    own = named(row.get("streets"))
    return {"s": own} if label(row) != own else {}


def _in_city(table: pd.DataFrame) -> pd.DataFrame:
    # The model writes ``in_city`` empty when there is no city limit.
    # A corner on the city line counts for the city whichever side it falls.
    if "in_city" in table and table.in_city.notna().any():
        keep = table.in_city.astype(str).str.lower().eq("true")
        if "on_city_line" in table:
            keep |= table.on_city_line.astype(str).str.lower().eq("true")
        table = table[keep]
    return table.sort_values("rank")


def named(streets: Any) -> str:
    """A corner's streets as readers see them.

    A corner of streets with no name on the map has none in the ranking, which a table
    read back from the file holds as a missing value: "unnamed", as the crash map calls
    an intersection without a name, and never "nan".
    """
    return str(streets) if pd.notna(streets) and str(streets).strip() else "unnamed"


# How far to look for a cross street to name a corner of one street by.
NAME_NEAR_M = 150.0


def _squared_m(lat: float, lon: float, lats: Any, lons: Any) -> Any:
    """Squared metres from one point to many, flat-earth, close enough at this range."""
    across = (lons - lon) * 111_320.0 * math.cos(math.radians(lat))
    return ((lats - lat) * 110_540.0) ** 2 + across**2


def namer(table: pd.DataFrame) -> Any:
    """A function naming a ranked corner as readers can find it.

    A corner the ranking knows by one street only (where a street meets an unnamed one,
    or the ramps of an interchange) is named by the nearest other named street in the
    ranking within ``NAME_NEAR_M``: "Foothill Expressway near Granger Avenue". Where that
    range also holds a corner of unnamed streets and one of another street alone, the
    marks of ramps, it is the exit, placed by the cross street's next corner:
    "Foothill Expressway at the Fremont Avenue exit, near Miramonte Avenue".
    Corners of two named streets keep their names.
    """
    lats = pd.to_numeric(table.latitude, errors="coerce").to_numpy()
    lons = pd.to_numeric(table.longitude, errors="coerce").to_numpy()
    ids = table.intersection.to_numpy()
    streets = table.streets.to_numpy()

    def name(row: pd.Series) -> str:
        own = named(row.streets)
        if own == "unnamed" or " / " in own:
            return own
        lat, lon = float(row.latitude), float(row.longitude)
        squared = _squared_m(lat, lon, lats, lons)
        within = (squared <= NAME_NEAR_M**2).nonzero()[0]
        near = [i for i in within[squared[within].argsort()] if ids[i] != row.intersection]
        names = [named(streets[i]) for i in near]
        cross = [
            s.strip() for n in names if n != "unnamed" for s in n.split(" / ") if s.strip() != own
        ]
        if not cross:
            return own
        # The exit is the street of a corner alone in range, the nearest such: only it is
        # tied to the ramps, where the nearest name may belong to another street.
        alone = [n for n in names if " / " not in n and n not in ("unnamed", own)]
        if "unnamed" not in names or not alone:
            return f"{own} near {cross[0]}"
        exit_ = alone[0]
        # The ramps' own corner, where the exit's street meets a third street, places it.
        beside = [
            s.strip()
            for n in names
            if " / " in n and exit_ in (t.strip() for t in n.split(" / "))
            for s in n.split(" / ")
            if s.strip() not in (own, exit_)
        ]
        where = f", near {beside[0]}" if beside else ""
        return f"{own} at the {exit_} exit{where}"

    return name


def unusual(path: Path, states: Any = None) -> pd.DataFrame | None:
    """The city's corners with unusually many bike crashes, the most extra crashes first,
    as the city's corner states list them (``corner_states``: ``states``, or those
    written beside the ranking); without any, decided here by ``_unusual_table``.
    ``None`` when the ranking cannot say; an empty table means no corner stands out."""
    held = states if states is not None else _states(path)
    if held is None:
        return _unusual_table(read(path))
    from bike_safety_ca.report import corner_states  # it imports this module

    return corner_states.standout_rows(read(path), held)


def _unusual_table(table: pd.DataFrame) -> pd.DataFrame | None:
    """The corners of a ranking (``read``'s table) with unusually many bike crashes, the
    most extra crashes first: the rule ``corner_states.decide`` applies once for a city.

    Which corners is ``crash_history.unusual``'s rule: enough bike crashes on record and
    a high enough chance of being above the background.  They are in
    order of the crashes the model expects there beyond the background: how much is at
    stake, where the chance says only how sure the excess is.  ``place`` is each
    corner's place in the city's ranking.  ``None`` when the ranking has no background:
    the blend has none, and a ranking written before the column was added records none.
    An empty table means no corner in the city stands out.
    """
    table = _in_city(table).reset_index(drop=True)
    table["place"] = range(1, len(table) + 1)
    if not {"background_bike_crashes", "chance_above_background"} <= set(table.columns):
        return None
    chance = pd.to_numeric(table.chance_above_background, errors="coerce")
    if chance.isna().all():
        return None
    seen = pd.to_numeric(table.observed_bike_crashes, errors="coerce")
    table["extra"] = pd.to_numeric(table.expected_bike_crashes, errors="coerce") - pd.to_numeric(
        table.background_bike_crashes, errors="coerce"
    )
    return (
        table[crash_history.unusual(seen, chance)]
        .sort_values("extra", ascending=False, kind="stable")
        .reset_index(drop=True)
    )


# What is said of chance at an unusual corner with enough crashes. Only a "very likely" one
# has anything said: if no corner differed from its background, about 95 corners would still
# pass as merely "likely" over the 22 cities, where 164 do (December 2026), so the site makes
# no claim about chance for those (Geoff, 2026-12-21).
UNLIKELY_CHANCE = {
    "very likely": "Hard to explain by chance",
    "likely": "",
}
# What the lists' evidence column says of the "likely" ones, in place of a dash: not
# "probably not chance", which the figures above do not support for the group.
MAYBE_CHANCE = "Could still be chance"


def has_estimates(table: pd.DataFrame) -> bool:
    """Whether the ranking gives expected counts: the hand-built blend gives none."""
    if "expected_bike_crashes" not in table:
        return False
    return bool(pd.to_numeric(table.expected_bike_crashes, errors="coerce").notna().any())


def estimates(years: tuple[int, int] | None, estimated: bool = True) -> str:
    """How the model scores corners, with the years its estimate is from.

    Said on the city page and in the printed list, so the two read alike.  Without
    ``estimated`` the ranking is the hand-built blend, which orders corners and gives no
    expected count, and the sentence says so.
    """
    over = f", all recorded in {_period(years)}" if years else ""
    if not estimated:
        return (
            "The crash model could not be fitted here (too few bike crashes, or the fit "
            "failed), so intersections are put in order by a hand-built blend of the same inputs: "
            "their car crashes, the bike "
            f"crashes along their streets and their own bike crashes{over}. The blend gives an "
            "order, not an expected count."
        )
    return (
        f"The crash model estimates how many bike crashes each intersection would have"
        f" {f'in {PER} years' if years else 'over the years used'}. It uses the car crashes"
        " there, the size of the roads, the bike crashes along its streets and its own bike"
        f" crashes{over}. It is a rate for comparing intersections, not a forecast of how many"
        " crashes will happen."
    )


def typical(row: pd.Series) -> str:
    """An unusual corner's background, the bike crashes a similar intersection would
    usually have."""
    return _typical(float(row.background_bike_crashes))


def _typical(background: float) -> str:
    return "under 0.1" if background < 0.05 else f"about {background:.1f}"


def few_words(observed: Any) -> str:
    """What is said of a stand-out corner resting on too few crashes
    (``few_crashes.weak``), in place of anything about chance."""
    return f"Only {_count(observed, 'crash', 'crashes')}: too few to be sure"


def _weak(row: pd.Series) -> bool:
    """Whether a row of ``corner_states.listing_rows``' table rests on too few crashes; a
    table with no ``weak`` column (one not read through the corner states) is judged by
    its count, all the rule needs (``few_crashes.weak``, SL-02)."""
    if "weak" in row.index:
        return row.get("weak") in (True,)  # numpy's True too; a NaN one is not
    return few_crashes.weak(int(row.observed_bike_crashes), None)


def _count_of(row: pd.Series, column: str) -> int:
    value = row.get(column)
    return int(value) if value is not None and pd.notna(value) else 0


def severe_said(row: pd.Series) -> str:
    """How many of a weak corner's crashes were serious or fatal, as its own sentence
    after "too few to be sure" (``few_crashes.severe_words``), from the ``severe`` and
    ``fatal`` of ``corner_states.listing_rows``' table; nothing for none."""
    return few_crashes.severe_words(
        _count_of(row, "severe"), _count_of(row, "fatal"), int(row.observed_bike_crashes)
    )


def chance(row: pd.Series) -> str:
    """Whether an unusual corner's record is hard to explain by chance, briefly
    (``MAYBE_CHANCE`` where that is not claimed, ``UNLIKELY_CHANCE``); for one
    resting on too few crashes (``corner_states``), that it has too few to be sure, and
    how many were serious or fatal when any was (``severe_said``)."""
    if _weak(row):
        said = severe_said(row)
        return few_words(row.observed_bike_crashes) + (f". {said}" if said else "")
    sure = float(row.chance_above_background) >= VERY_LIKELY
    return UNLIKELY_CHANCE["very likely"] if sure else MAYBE_CHANCE


def stands_out(row: pd.Series, years: tuple[int, int] | None = None) -> str:
    """How an unusual corner's record compares with its background, in plain words.

    Both figures are for the ranking's years, so they compare directly; the years are
    named when known, so the count is not read as the risky list's figure per ``PER``
    years. A corner resting on too few crashes (``corner_states``) is said to have too few
    to be sure, with nothing about chance, then how many were serious or fatal.
    """
    weak = _weak(row)
    return _record(
        row.observed_bike_crashes,
        float(row.background_bike_crashes),
        float(row.chance_above_background),
        years,
        weak,
        severe_said(row) if weak else "",
    )


def _record(
    observed: Any,
    background: float,
    chance: float,
    years: tuple[int, int] | None,
    few: bool,
    severe: str = "",
) -> str:
    when, over = (f" in {_period(years)}", " over those years") if years else ("", "")
    sure = "very likely" if chance >= VERY_LIKELY else "likely"
    said = few_words(observed) if few else UNLIKELY_CHANCE[sure]
    return (
        f"{_count(observed, 'bike crash', 'bike crashes')} recorded{when}, "
        f"where a similar intersection would usually have {_typical(background)}{over}."
        + (f" {said}." if said else "")
        + (f" {severe}" if severe else "")
    )


# Where a crash map's page holds its bike crashes (``DATA`` in ``movement_map.html``).
MAP_CRASHES = re.compile(r"\bconst\s+DATA\s*=\s*")


def held_crashes(text: str) -> list[dict[str, Any]] | None:
    """The bike crashes a crash map's page holds; ``None`` for a page that holds none
    that can be read, so a corner's serious crashes are not known."""
    at = MAP_CRASHES.search(text)
    if at is None:
        return None
    try:
        held, _ = json.JSONDecoder().raw_decode(text, at.end())
    except ValueError:
        return None
    return [c for c in held if isinstance(c, dict)] if isinstance(held, list) else None


def severe_at(
    crashes: Iterable[Mapping[str, Any]],
    years: tuple[int, int] | None,
    codes: tuple[str, ...] = few_crashes.SEVERE,
) -> Counter[int]:
    """The serious and fatal bike crashes among a crash map's (``held_crashes``, or the
    rows it is made from), by the intersection each is placed at (``si``, the ranking's
    ``intersection``), in the ranking's ``years`` when known; with ``codes`` ("1",) the
    fatal ones only."""
    found: Counter[int] = Counter()
    for crash in crashes:
        site, year = crash.get("si"), crash.get("y")
        if not isinstance(site, int) or isinstance(site, bool):
            continue
        if years is not None and not (isinstance(year, int) and years[0] <= year <= years[1]):
            continue
        if crash.get("sv") in codes:
            found[site] += 1
    return found


def school_words(students: Any) -> str:
    """The second line of a corner resting on too few crashes that is kept among the
    first listed for its school routes (``corner_states``' ``school``). The students are
    on modeled routes, so it says so as the reports do: "(modeled, not counted)"."""
    return f"On school routes used by about {int(students)} students a day (modeled, not counted)"


def school_trips(row: pd.Series) -> int:
    """The students a day on modeled school routes that keep a weak corner among the
    first listed (``corner_states.listing_rows``); 0 for any other corner."""
    value = pd.to_numeric(row.get("school_trips", 0), errors="coerce")
    return int(value) if pd.notna(value) else 0


def weak_record(
    observed: Any, background: float, years: tuple[int, int] | None, severe: str = ""
) -> str:
    """A weak stand-out corner's record in words (``stands_out``'s, saying it has too few
    crashes to be sure in place of anything about chance), then ``severe``, how
    many were serious or fatal (``few_crashes.severe_words``)."""
    # The chance is not needed: a weak corner's words do not give it.
    return _record(observed, background, 0.0, years, True, severe)


def standouts(path: Path, years: tuple[int, int] | None, states: Any = None) -> dict[str, Any]:
    """The city's corners with unusually many bike crashes, as the crash map draws them.

    In the list's order (``unusual``), each with its number in the list (``c``), its
    intersection (``si``, as the map's crashes name theirs; ``None`` if the ranking
    does not record it), its streets and place, the
    extra crashes the list is ordered by (``x``: the circle's size), whether it is very
    likely or likely above its background (``v``: the circle's colour), its bike crashes
    recorded (``o``) and typical (``t``), and its record in the words of the city's page
    (``w``).  ``y`` is the ranking's years.  No corners
    when the ranking has no background, or none stands out. Every stand-out corner is
    here, in that order: ``corner_states.map_lists`` makes the map's list of it.
    """
    listed = unusual(path, states)
    rows = [] if listed is None else list(listed.iterrows())
    return {
        "y": _period(years),
        "c": [
            {
                "c": place + 1,
                "si": int(row.intersection) if pd.notna(row.get("intersection")) else None,
                "n": label(row),
                **_streets_if_renamed(row),
                "lat": round(float(row.latitude), 6),
                "lon": round(float(row.longitude), 6),
                "x": round(float(row.extra), 2),
                "v": bool(float(row.chance_above_background) >= VERY_LIKELY),
                "o": int(row.observed_bike_crashes),
                "t": float(row.background_bike_crashes),  # unrounded: "under 0.1" is judged on it
                "w": stands_out(row, years),
                **_across(row),
            }
            for place, (_, row) in enumerate(rows)
        ],
    }


def period(path: Path, otherwise: tuple[int, int] | None) -> tuple[int, int] | None:
    """The years of crashes the ranking was built from, as the ranking records them.

    ``otherwise`` is used for a ranking written before it recorded its years.
    """
    table = pd.read_csv(path, nrows=1)
    if {"first_year", "last_year"} <= set(table.columns) and len(table):
        first, last = table.first_year.iloc[0], table.last_year.iloc[0]
        if pd.notna(first) and pd.notna(last):
            return int(first), int(last)
    return otherwise


def ranked_years(path: Path | None, crash_years: tuple[int, int] | None) -> tuple[int, int] | None:
    """The years for a map's ranked counts and estimates.

    With a ranking, only the years it records: a ranking written before it recorded
    them has unknown years, never the crash table's, which it need not share, and
    which would turn its estimates into a made-up rate per ``PER`` years. Without a
    ranking, the crash table's years.
    """
    return period(path, None) if path is not None else crash_years


def scale(years: tuple[int, int] | None) -> float:
    """What turns an estimate over ``years`` into one per ``PER`` years; 1 when the years
    are not known, and the estimate is then shown over the years used."""
    return PER / (years[1] - years[0] + 1) if years else 1.0


def unit(years: tuple[int, int] | None) -> str:
    """The period an estimate is shown over."""
    return f"per {PER} years" if years else "over the years used"


def circles(path: Path, years: tuple[int, int] | None, floor: float = FLOOR) -> dict[str, Any]:
    """The city's intersections expected to have at least ``floor`` bike crashes per
    ``PER`` years, as [lat, lon, expected, streets] for the risk circles (``c``), and
    those on the city line with the cities across it (``l``); none when the blend was
    used."""
    table = _in_city(read(path))
    expected = pd.to_numeric(table.expected_bike_crashes, errors="coerce") * scale(years)
    keep = expected >= floor
    rows = zip(
        table.latitude[keep].astype(float).tolist(),
        table.longitude[keep].astype(float).tolist(),
        expected[keep].astype(float).tolist(),
        [(label(row), named(row.get("streets"))) for _, row in table[keep].iterrows()],
        strict=True,
    )
    return {
        "y": _period(years),
        "u": unit(years),
        # A renamed corner carries its streets fifth, which the map joins its layers by.
        "c": [
            [round(la, 6), round(lo, 6), round(e, 2), n] + ([raw] if raw != n else [])
            for la, lo, e, (n, raw) in rows
        ],
        # The circles on the city line, as [lat, lon, cities across] (see ``_across``),
        # so a corner's pop-up is tagged whether it is in the ranked list or not.
        "l": [
            [round(float(row.latitude), 6), round(float(row.longitude), 6), across["l"]]
            for _, row in table[keep].iterrows()
            if (across := _across(row))
        ],
    }


def _period(years: tuple[int, int] | None) -> str:
    return f"{years[0]}–{years[1]}" if years else "the years used"


def _gaps(table: pd.DataFrame) -> bool:
    """Whether the area ranks skip numbers: the area reaches beyond the city."""
    ranks = table["rank"].astype(int).tolist()
    return ranks != list(range(1, len(ranks) + 1))


def _count(value: Any, one: str, many: str) -> str:
    number = int(value)
    return f"{number} {one if number == 1 else many}"


def _a(word: str) -> str:
    return f"{'an' if word[:1] in 'aeiou' else 'a'} {word}"


# The road classes in plain words: "arterial" and "collector" are planners' terms.
ROAD_WORDS = {
    "major arterial": "major road",
    "arterial": "main road",
    "collector": "connecting street",
    "local": "local street",
}


# What those words mean, said under the list that uses them (#227). The classes come
# from OpenStreetMap's road types (``network.junctions.HIGHWAY_RANK``).
ROADS_GLOSS = (
    "Road types are from OpenStreetMap. A major road is one of the city's biggest through "
    "routes. A main road carries traffic between parts of the city. A connecting street "
    "links neighborhoods to the main roads. A local street serves the homes and shops "
    "along it."
)


def _road(value: Any) -> str:
    """A road class as the city page says it."""
    word = str(value).lower()
    return ROAD_WORDS.get(word, word)


def why(row: pd.Series, years: tuple[int, int] | None = None) -> str:
    """What the model saw at a corner, in plain words.

    The recorded counts are for ``years``; the model's estimate is per ``PER`` years.
    A corner ranked by the blend has no estimate, and none is given. A corner on the
    city line is not said to be: the lists tag it instead (``line_tag``, ``_across``).
    """
    return " ".join(why_lines(row, years))


def why_lines(
    row: pd.Series, years: tuple[int, int] | None = None, same: bool = False
) -> list[str]:
    """``why`` as its sentences, for the crash map's pop-up, which gives each a line (#308):
    the roads, the crashes recorded, the estimate, and why the estimate is above the count.

    With ``same`` the estimate also says what it comes to over the count's own years, when
    those differ from ``PER``: a count over 12 years and an estimate per 10 do not compare
    as they stand.
    """
    major, minor = (_road(value) for value in (row.major, row.minor))
    if isinstance(row.minor, str) and minor != major:
        roads = f"{_a(major)} meets {_a(minor)}"
    else:
        roads = f"{major}s meet"
    lines = [
        f"{roads[0].upper()}{roads[1:]}.",
        f"Recorded in {_period(years)}: "
        f"{_count(row.observed_bike_crashes, 'bike crash', 'bike crashes')} and "
        f"{_count(row.car_crashes, 'car-only crash', 'car-only crashes')}.",
    ]
    expected = row.expected_bike_crashes
    if isinstance(expected, int | float) and not math.isnan(expected):
        line = (
            f"Our estimate for this intersection: {shown(expected * scale(years))}"
            f" bike crashes {unit(years)}."
        )
        if same and years and years[1] - years[0] + 1 != PER:
            line += f" That is {shown(expected)} over {_period(years)}, the years of the count."
        lines.append(line)
        if row.observed_bike_crashes < expected:
            lines.append(ABOVE_COUNT)
    return lines


# Said of a corner with fewer bike crashes recorded than the model estimates over the same
# years, so one with few bike crashes of its own near the top is not read as a mistake.
# "Over the same years", since the estimate shown is per ``PER`` years and can be the smaller
# figure; and it does not say which of the inputs made up the difference.
ABOVE_COUNT = (
    "Over the same years, the estimate is higher than the recorded count because it also uses"
    " the car crashes here, the size of the roads and the bike crashes along these streets."
)


def basis(row: pd.Series, years: tuple[int, int] | None = None) -> str:
    """``why`` as the intersection page says it, in one piece: the roads and the crashes
    recorded, then the estimate over the count's own years with the figure per ``PER``
    years beside it, so the two compare. A corner ranked by the blend has no estimate."""
    roads, _, *_ = why_lines(row, years)
    said = (
        f"What the {'estimate' if _estimate(row.expected_bike_crashes) is not None else 'rank'}"
        f" is based on: {roads[0].lower()}{roads[1:-1]}, with"
        f" {_count(row.observed_bike_crashes, 'bike crash', 'bike crashes')} and"
        f" {_count(row.car_crashes, 'crash', 'crashes')} involving only cars in {_period(years)}."
    )
    expected = _estimate(row.expected_bike_crashes)
    if expected is None:
        return said
    if years and years[1] - years[0] + 1 != PER:
        per = shown(expected * scale(years)).removeprefix("about ")
        said += (
            " Our estimate for this intersection over the same years is"
            f" {shown(expected)} bike crashes ({per} {unit(years)})."
        )
    else:
        said += (
            f" Our estimate for this intersection is {shown(expected * scale(years))} bike"
            f" crashes {unit(years)}."
        )
    if row.observed_bike_crashes < expected:
        return f"{said} {ABOVE_COUNT}"
    return f"{said} It also uses the size of the roads and the bike crashes along these streets."


def _line(row: pd.Series) -> str:
    """A note for a corner on the city line, naming the city across it if known, for
    the city reports' facts (``actions.facts``)."""
    if str(row.get("on_city_line", "")).lower() != "true":
        return ""
    shared = row.get("shared_with")
    if isinstance(shared, str) and shared:
        return f" On the boundary with {shared.replace('; ', ' and ')}."
    return " On the city boundary."


def _across(row: pd.Series) -> dict[str, list[str]]:
    """For a corner on the city line, the cities across it (``l``, empty when not known),
    for the crash map's "On the boundary with" tag (``boundary_words`` on the other
    pages); nothing for a corner inside the city."""
    if str(row.get("on_city_line", "")).lower() != "true":
        return {}
    shared = row.get("shared_with")
    return {"l": [name for name in shared.split("; ") if name] if isinstance(shared, str) else []}


def boundary_words(named: list[str]) -> str:
    """A place on the city boundary, as a short tag in the city reports' words: "On the
    boundary with Westfield and Eastfield", or "On the city boundary" where no neighbour
    is named. The names are used as given, so a page escapes them first."""
    return f"On the boundary with {' and '.join(named)}" if named else "On the city boundary"


def line_tag(row: pd.Series) -> str:
    """After a corner on the city line, the short tag the city pages give it: "On the
    boundary with Westfield"; nothing for a corner inside the city."""
    across = _across(row)
    if not across:
        return ""
    text = html.escape(boundary_words(across["l"]))
    return f' <span class="tag">{text}</span>'


def _estimate(value: Any) -> float | None:
    """An expected count as the ranking gives it, unrounded, so the map's "under 0.1" is
    judged on the estimate itself, as the pop-ups' words are; ``None`` where there is none."""
    return float(value) if isinstance(value, int | float) and not math.isnan(value) else None


def shown(value: float) -> str:
    """An expected figure as every page writes it: "under 0.1" below 0.05, else "about"
    and one decimal place, the map's rule (``figure`` in the crash map) too."""
    return "under 0.1" if value < 0.05 else f"about {value:.1f}"


def _per(value: float | None, years: tuple[int, int] | None) -> float | None:
    """An estimate over ``years`` as one per ``PER`` years, rounded here to the one decimal
    place the pages show, so the map's table rounds it as the pop-up's words do (a tie such
    as 4.25 is not rounded one way in Python and the other in the browser). Below 0.05 it
    is left as it is, for the map's "under 0.1"; ``None`` stays ``None``."""
    if value is None:
        return None
    scaled = value * scale(years)
    return scaled if scaled < 0.05 else float(f"{scaled:.1f}")


def markers(table: pd.DataFrame, years: tuple[int, int] | None = None) -> list[dict[str, Any]]:
    """The corners as the crash map draws them: rank, name, place and why, with the bike
    crashes recorded over the ranking's years (``o``) and expected per ``PER`` years
    (``e``, ``None`` for a corner ranked by the blend), the same figure as the pop-ups,
    the circles and the city page give, so a corner has one expected figure everywhere.
    ``wl`` is ``w`` as lines for the pop-up, the estimate also over the count's years."""
    return [
        {
            "r": int(row["rank"]),
            "c": place + 1,
            "si": int(row.intersection) if pd.notna(row.get("intersection")) else None,
            "n": label(row),
            **_streets_if_renamed(row),
            "lat": round(float(row.latitude), 6),
            "lon": round(float(row.longitude), 6),
            "o": int(row.observed_bike_crashes),
            "e": _per(_estimate(row.expected_bike_crashes), years),
            "w": why(row, years),
            "wl": why_lines(row, years, same=True),
            **_across(row),
        }
        for place, (_, row) in enumerate(table.iterrows())
    ]


def _warned(caution: str) -> str:
    """The sentences on the city's police reporting, the first in bold."""
    first, _, rest = caution.partition(". ")
    return f"**{first}.** {rest}" if rest else f"**{first}**"


def markdown(
    table: pd.DataFrame,
    city: str,
    years: tuple[int, int] | None,
    notes: Mapping[int, str] | None = None,
    caution: str | None = None,
) -> str:
    """The one-page list of the top corners, with ``caution``, the sentence on the city's
    police reporting where some reports appear to be missing. ``notes``, by rank, are the dated change
    notes of corners still watched or cleared after a change
    (``corner_states.States.risky_notes``), said under the corner's name."""
    notes = notes or {}
    lines = [
        f"# Risky intersections: {city}",
        "",
        f"The {len(table)} intersections in {city} that the crash model ranks highest, from "
        f"police-recorded injury crashes in {_period(years)}. "
        f"{estimates(years, has_estimates(table))} {TESTED} "
        "A rank marks a place worth a closer look, not a finding. Deciding what is wrong at "
        "an intersection, and what to change, is for an engineer who has looked at it.",
        "",
        *([_warned(caution), ""] if caution else []),
    ]
    # Ranks are the city's own, 1 to n; the area's rank is shown too when it differs.
    # The words are aligned left, as text is; the ranks right, as numbers are.
    gaps = _gaps(table)
    lines += (
        ["| Rank | Rank in area | Intersection | What the model saw |", "|---:|---:|:---|:---|"]
        if gaps
        else ["| Rank | Intersection | What the model saw |", "|---:|:---|:---|"]
    )
    for place, (_, row) in enumerate(table.iterrows(), start=1):
        area = f" {int(row['rank'])} |" if gaps else ""
        name = f"{html.escape(label(row))}{line_tag(row)}"
        note = notes.get(int(row["rank"]))
        if note:
            name += f"<br><em>{html.escape(note)}</em>"
        lines.append(f"| {place} |{area} {name} | {why(row, years)} |")
    note = (
        "*The rank in area is among all intersections in the area the model was fitted on, "
        "which reaches beyond the city. "
        if gaps
        else "*"
    )
    lines += [
        "",
        f"{note}A small crash count can reflect chance as well as the road. The model "
        "weighs each intersection's bike crashes against its car crashes and the roads "
        "that meet, so an intersection with few bike crashes can rank high when its streets "
        "are busy. Its estimate is a number of recorded crashes at the intersection, not one "
        f"cyclist's risk on a trip through it.* {CREDIT}",
        "",
        "*How the model works, and how well it ranked intersections in 28 California cities: "
        f"[{links.MODEL_DOC.removeprefix('https://')}]({links.MODEL_DOC}).*",
        "",
        links.MADE_WITH,
    ]
    return "\n".join(lines)


def write(
    table: pd.DataFrame,
    city: str,
    years: tuple[int, int] | None,
    out: Path,
    pdf: bool,
    notes: Mapping[int, str] | None = None,
    caution: str | None = None,
) -> list[Path]:
    """Write ``top_corners.md``, and ``top_corners.pdf`` when ``pdf`` is set, with the
    corners' change ``notes`` and the reporting ``caution`` (``markdown``)."""
    text = markdown(table, city, years, notes, caution)
    out.mkdir(parents=True, exist_ok=True)
    written = [out / "top_corners.md"]
    written[0].write_text(text + "\n")
    if pdf:
        from bike_safety_ca.hospital import pdf as printer

        written.append(printer.write("top_corners", text, {}, out, credit=FOOTER))
    return written


# Where a crash map's page holds its corners with unusually many crashes.
MAP_CORNERS = re.compile(r"\bconst\s+UNUSUAL\s*=\s*")


def held_unusual(text: str) -> list[dict[str, Any]]:
    """The corners with unusually many crashes a crash map's page holds; none for a page
    made before it held them or one that cannot be read."""
    at = MAP_CORNERS.search(text)
    if at is None:
        return []
    try:
        held, _ = json.JSONDecoder().raw_decode(text, at.end())
    except ValueError:
        return []
    corners = held.get("c") if isinstance(held, dict) else None
    return [c for c in corners if isinstance(c, dict)] if isinstance(corners, list) else []


def shared_patterns(corners: list[dict[str, Any]]) -> dict[tuple[int, str], tuple[int, int, str]]:
    """What the crashes at each of a map's ``held_unusual`` corners share: by the corner's
    number in the list and its streets, how many of its bike crashes on the map share a
    conflict, how many it has there, and the conflict.  Nothing for a corner whose crashes
    share nothing, or whose entry is not in that form."""
    out: dict[tuple[int, str], tuple[int, int, str]] = {}
    for corner in corners:
        common = corner.get("p")
        if not (isinstance(common, list) and len(common) == 3):
            continue
        count, of, pattern = common
        number, streets = corner.get("c"), corner.get("n")
        if (
            all(isinstance(value, int) and not isinstance(value, bool) for value in (count, of))
            and isinstance(pattern, str)
            and isinstance(number, int)
            and not isinstance(number, bool)
            and isinstance(streets, str)
        ):
            out[(number, streets)] = (count, of, pattern)
    return out


def unusual_markdown(
    table: pd.DataFrame,
    city: str,
    years: tuple[int, int] | None,
    patterns: dict[tuple[int, str], tuple[int, int, str]] | None = None,
    held: set[tuple[int, str]] | None = None,
    caution: str | None = None,
) -> str:
    """The printed list of the stand-out corners, as the city page's table gives them:
    each with its bike crashes recorded and typical, whether chance could explain it, and,
    where the crash map found any (``shared_patterns``), what its crashes share.  A
    corner the map does not hold (``held``, by number and name, when given) is "Not
    available" there, as on the city page, not "None repeated".  ``caution`` is the
    sentence on the city's police reporting, as ``markdown``'s."""
    over = _period(years)
    patterns = patterns or {}
    lines = [
        f"# {UNUSUAL}: {city}",
        "",
        f"{UNUSUAL_HINT} The first {len(table)} in {city}, from police-recorded injury"
        f" crashes in {over}, {_order(table)}. {UNUSUAL_TESTED}"
        " An intersection here is "
        "a place worth a closer look, not a finding. Deciding what is wrong there, and what "
        "to change, is for an engineer who has looked at it.",
        "",
        *([_warned(caution), ""] if caution else []),
        "| # | Intersection | Recorded | Similar intersection | Evidence |"
        + (" Pattern on the crash map |" if patterns else ""),
        "|---:|:---|---:|---:|:---|" + (":---|" if patterns else ""),
    ]
    for number, (_, row) in enumerate(table.iterrows(), start=1):
        name = label(row)
        line = (
            f"| {number} | {html.escape(name)} | {int(row.observed_bike_crashes)} | "
            f"{typical(row)} | {chance(row)} |"
        )
        if patterns:
            common = patterns.get((number, name))
            if common:
                line += f" {common[0]} of {common[1]}: {html.escape(movement.plain_at_corner(common[2]))} |"
            elif held is not None and (number, name) not in held:
                line += " Not available |"
            else:
                line += " None repeated |"
        lines.append(line)
    lines += [
        "",
        f"*Recorded, and the figure for a similar intersection, are both bike crashes in {over}."
        " Where so many crashes would be very unusual at a similar intersection, the list says"
        " they are hard to explain by chance. "
        f"A small crash count can reflect chance as well as the road.* {CREDIT}",
        "",
        "*How the model works, and how well it ranked intersections in 28 California cities: "
        f"[{links.MODEL_DOC.removeprefix('https://')}]({links.MODEL_DOC}).*",
        "",
        links.MADE_WITH,
    ]
    return "\n".join(lines)


def _order(table: pd.DataFrame) -> str:
    """The order of a list of stand-out corners, said in words. One judged for too few
    crashes (``corner_states``) is not in order of extra crashes overall: the others come
    first in that order, then those resting on too few crashes (FW-03)."""
    if "weak" not in table:
        return "the most extra bike crashes first"
    said = (
        "those with more crashes first, by their extra bike crashes, then any with only"
        f" {few_crashes.FEW} bike crashes last: too few to be sure"
    )
    # Their order (``corner_states.ORDER["few"]``), said where it moves one of them:
    # those on busy routes to school first, then the others; in each, any with a
    # serious or fatal crash first, then the most students, then extra bike crashes.
    weak = table.weak.astype(bool)
    schooled = "school_trips" in table and bool((weak & (table.school_trips > 0)).any())
    serious = "severe" in table and bool((weak & (table.severe.fillna(0) > 0)).any())
    if schooled:
        from bike_safety_ca.actions.facts import HEAVY_SCHOOL_TRIPS  # it imports this module

        said += (
            f" (those on routes to school used by {HEAVY_SCHOOL_TRIPS} or more students a day"
            " first, then the others; in each, "
            + ("any with a serious or fatal crash first, then " if serious else "")
            + "the most students, then by extra bike crashes)"
        )
    elif serious:
        said += " (any with a serious or fatal crash first, then by extra bike crashes)"
    return said


UNUSUAL_LIST = ("unusual_list.md", "unusual_list.pdf")


def write_unusual(
    table: pd.DataFrame | None,
    city: str,
    years: tuple[int, int] | None,
    out: Path,
    pdf: bool,
    patterns: dict[tuple[int, str], tuple[int, int, str]] | None = None,
    held: set[tuple[int, str]] | None = None,
    caution: str | None = None,
) -> list[Path]:
    """Write ``unusual_list.md``, and ``unusual_list.pdf`` when ``pdf`` is set (site
    review 3: the risky intersections had a printed list, the stand-out corners only a
    map).  A list an earlier run left that this one does not rewrite is removed, so the
    site does not publish an outdated one: both files with no corner to list (``table``
    None or empty), and the PDF when ``pdf`` is not set."""
    if table is None or table.empty:
        for name in UNUSUAL_LIST:
            (out / name).unlink(missing_ok=True)
        return []
    if not pdf:
        (out / UNUSUAL_LIST[1]).unlink(missing_ok=True)
    text = unusual_markdown(table, city, years, patterns, held, caution)
    out.mkdir(parents=True, exist_ok=True)
    written = [out / "unusual_list.md"]
    written[0].write_text(text + "\n")
    if pdf:
        from bike_safety_ca.hospital import pdf as printer

        written.append(printer.write("unusual_list", text, {}, out, credit=FOOTER))
    return written
