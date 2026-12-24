"""Dated changes at corners, from local knowledge, for the crash timeline (#252).

A city config's ``timeline_events`` names a YAML list of events; see
``plans/timeline-events-252.md`` and "Changes at a corner" in ``docs/guide.md``.  Each
event is checked here, then placed at the nearest corner the page lists, and drawn on
that corner's timeline with its source.  Nothing here judges what a change did.
"""

from __future__ import annotations

import ipaddress
import logging
import math
import re
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import date, datetime
from pathlib import Path
from typing import Any
from urllib.parse import urlsplit

import yaml

KINDS = (
    "bike_lane",
    "protected_bike_lane",
    "signal",
    "crossing",
    "traffic_calming",
    "road_diet",
    "construction",
    "other",
)
# Street change lists name more kinds than the timeline draws: these are drawn as the
# kind given, and any other unknown kind as "other", with a warning, so one new kind does
# not keep a whole list off the map and the corner pages.
ALIASES = {"buffered_bike_lane": "bike_lane", "bike_boulevard": "traffic_calming"}
REQUIRED = ("corner", "at", "date", "label", "kind", "source")
KEYS = frozenset((*REQUIRED, "until"))
LABEL_MAX = 80
MONTH = re.compile(r"\d{4}-(0[1-9]|1[0-2])")  # a month as YYYY-MM
# How far an event's point may be from the corner it is drawn at: within an intersection's
# own width, so an event is not drawn at the next corner along.
MATCH_M = 40.0
# The same for a change on a city's street change lists, as its intersection's page has it
# (``site.corner_history``, issue 414).
LIST_M = 30.0


class _Loader(yaml.SafeLoader):
    """YAML as text for dates: an unquoted date or time reaches ``_when`` as written, so every
    form is checked alike and a bad one is reported with its file and entry (TE-01)."""


_Loader.yaml_implicit_resolvers = {
    first: [(tag, rule) for tag, rule in rules if tag != "tag:yaml.org,2002:timestamp"]
    for first, rules in yaml.SafeLoader.yaml_implicit_resolvers.items()
}


def _as_text(loader: yaml.SafeLoader, node: yaml.Node) -> str:
    return str(loader.construct_scalar(node))  # type: ignore[arg-type]


# One tagged as a timestamp (``!!timestamp 2021-02-29``) is kept as text too (TE-01, round 2).
_Loader.add_constructor("tag:yaml.org,2002:timestamp", _as_text)


@dataclass(frozen=True)
class Event:
    corner: str
    lat: float
    lon: float
    start: str  # YYYY-MM or YYYY-MM-DD
    until: str | None
    label: str
    kind: str
    source: str


def _when(value: object, where: str, key: str) -> str:
    """``value`` as YYYY-MM or YYYY-MM-DD.

    ``load`` reads every date as text; a date object (from ``load_entries`` called with YAML
    read another way) is taken as its day, and a date with a time of day is refused (TE-01).
    """
    if isinstance(value, date) and not isinstance(value, datetime):
        return value.isoformat()
    text = str(value) if isinstance(value, str) else ""
    wanted = f"{where}: {key}: must be YYYY-MM or YYYY-MM-DD, not {value!r}"
    if not re.fullmatch(r"\d{4}-\d\d(-\d\d)?", text):
        raise ValueError(wanted)
    try:
        date.fromisoformat(text if len(text) == 10 else f"{text}-01")
    except ValueError:
        raise ValueError(f"{wanted}: no such date") from None
    return text


# A host name's parts: letters (any script), digits and hyphens, not at either end (TE-02,
# loop 2); the address is then one a browser opens, not one it refuses (``exam|ple.org``).
_LABEL = re.compile(r"(?!-)[^\W_]+(?:-+[^\W_]+)*")


def _host(host: str) -> bool:
    """Whether ``host`` is a host name of such parts, or an IP address."""
    try:
        ipaddress.ip_address(host)
        return True
    except ValueError:
        pass
    parts = host.removesuffix(".").split(".")
    # A name whose last part is a number (or 0x hex) is read by a browser as an IPv4 address, so
    # one that is not a whole valid address is refused, not passed as a name (``192.168.0.999``).
    if re.fullmatch(r"\d+|0[xX][0-9a-fA-F]*", parts[-1]):
        return False
    return (
        bool(host) and len(host) <= 253 and all(_LABEL.fullmatch(p) and len(p) <= 63 for p in parts)
    )


def _web(source: object) -> bool:
    """Whether ``source`` is a whole http(s) address with a host, and no spaces (TE-02)."""
    if not isinstance(source, str) or not re.fullmatch(r"\S+", source.strip()):
        return False
    try:
        parts = urlsplit(source.strip())
        parts.port  # noqa: B018 - raises for a port that is not a number from 0 to 65535
        return parts.scheme in ("http", "https") and _host(parts.hostname or "")
    except ValueError:  # a malformed address: an unclosed [, a bad port (TE-02, round 2)
        return False


def _number(value: object) -> bool:
    return isinstance(value, int | float) and not isinstance(value, bool) and math.isfinite(value)


def load(
    path: str | Path,
    latitude: tuple[float, float] = (-90.0, 90.0),
    longitude: tuple[float, float] = (-180.0, 180.0),
    city: str | None = None,
) -> tuple[Event, ...]:
    """Read and check an events file; any mistake is an error naming the file and entry.

    ``latitude`` and ``longitude`` are the city config's box, which every event lies in.
    The file may instead be the known street redesigns the city reports count crashes
    around (``config/streets/changes.yaml``), so a change is written down once: its entries
    name a ``city``, and those of ``city`` (the config's ``city``) are read (``from_changes``).
    """
    try:
        raw = yaml.load(Path(path).read_text(), Loader=_Loader)  # noqa: S506 - a SafeLoader
    except yaml.YAMLError as error:
        raise ValueError(f"{path}: not readable as YAML: {error}") from None
    shared = (
        [isinstance(e, dict) and "city" in e and ("changes" in e or "notes" in e) for e in raw]
        if isinstance(raw, list)
        else []
    )
    if any(shared) and not all(shared):
        n = shared.index(False) + 1
        raise ValueError(
            f"{path}: entry {n}: a street changes file's entries each name a city and give"
            " changes or notes; this file mixes them with timeline events"
        )
    if not any(shared) and any(isinstance(e, dict) and "city" in e for e in shared_items(raw)):
        raise ValueError(f"{path}: an event names a city; `city` belongs to street changes files")
    if any(shared):
        if city is None:
            raise ValueError(f"{path}: a street changes file is read for a named city")
        raw = from_changes(raw, path, city)
    return load_entries(raw, path, latitude, longitude)


def on_lists(
    raw: list[Any],
    files: Sequence[Path],
    city: str,
    latitude: tuple[float, float] = (-90.0, 90.0),
    longitude: tuple[float, float] = (-180.0, 180.0),
) -> tuple[Event, ...]:
    """The dated changes of ``city`` in the entries of its street change lists, as read from
    ``files`` (``change_files.items``), each once: a change two lists both give (the same
    place, months and label) is one change."""
    named = ", ".join(path.name for path in files)
    once: dict[tuple[Any, ...], Event] = {}
    for event in load_entries(from_changes(raw, named, city), named, latitude, longitude):
        place = (f"{event.lat:.4f}", f"{event.lon:.4f}")
        once.setdefault((*place, event.start, event.until, event.label), event)
    return tuple(once.values())


def shared_items(raw: object) -> list[Any]:
    """The entries of a file read as YAML, if it is a list; anything else is left for
    ``load_entries`` to explain."""
    return raw if isinstance(raw, list) else []


def city_id(name: str) -> str:
    """A city's id in ``config/streets/changes.yaml`` from its name: ``Los Altos`` is
    ``los-altos``, as ``site/cities.yaml`` names it."""
    return "-".join(name.lower().split())


def from_changes(raw: list[Any], path: str | Path, city: str) -> list[dict[str, Any]]:
    """The dated changes of ``city`` in a street changes file, as timeline events.

    An item is drawn when it gives ``at`` (the corner's latitude and longitude); each of
    its changes then needs a ``kind`` and a ``map_label`` (the report's own ``label`` is
    too long for the pop-up). A change starts at its ``from`` month if it gives one (the
    start of the work, which ``month`` may follow), otherwise at its ``month``; a
    planned change with ``likely_done_by`` runs until then, and any other that starts
    before its ``month`` runs until its ``month``, so a start is never read as the end. A planned change says so in its
    ``map_label``.  An item with only ``notes`` has no date and is not drawn; one with
    ``changes`` but no ``at`` is logged and left out.
    """
    found: list[dict[str, Any]] = []
    for n, item in enumerate(raw, 1):
        if not isinstance(item, dict) or item.get("city") != city_id(city):
            continue
        if not item.get("changes"):
            continue
        streets = " / ".join(str(s) for s in item.get("streets") or ())
        if item.get("at") is None:
            logging.warning(
                "%s: entry %d (%s) has no `at`: its changes are not on the timeline",
                path,
                n,
                streets,
            )
            continue
        # The same rules as the city reports' (``facts.street_changes``), checked here so
        # the map draws nothing the reports would refuse: each change has a month, as
        # YYYY-MM, each later than the last.
        months = [
            str(change.get("month")) if isinstance(change, dict) else ""
            for change in item["changes"]
        ]
        if not all(MONTH.fullmatch(m) for m in months) or any(
            a >= b for a, b in zip(months, months[1:], strict=False)
        ):
            raise ValueError(
                f"{path}: entry {n} ({streets}): months must be YYYY-MM, each later than the last"
            )
        for change in item["changes"]:
            where = f"{path}: entry {n} ({streets}), change {change.get('month')}"
            if change.get("cutoff") not in ("confirmed", "planned"):
                raise ValueError(
                    f"{where}: cutoff: confirmed or planned, not {change.get('cutoff')!r}"
                )
            for key in ("kind", "map_label"):
                if change.get(key) in (None, ""):
                    raise ValueError(f"{where}: {key}: needed to draw it on the timeline")
            # And a change's work begun no later than its month, and a likely finish only on
            # a planned change, no earlier than its month.
            month = str(change["month"])
            for key in ("from", "likely_done_by"):
                value = change.get(key)
                if value is not None and not MONTH.fullmatch(str(value)):
                    raise ValueError(f"{where}: {key}: must be YYYY-MM, not {value!r}")
            start = str(change.get("from", month))
            if start > month:
                raise ValueError(f"{where}: from: {start} is after its month")
            done = change.get("likely_done_by")
            if done is not None and (change.get("cutoff") != "planned" or str(done) < month):
                raise ValueError(
                    f"{where}: likely_done_by: on a planned change, not before its month"
                )
            event = {
                "corner": streets,
                "at": item["at"],
                "date": start,
                "label": change["map_label"],
                "kind": drawn_kind(change["kind"], where),
                "source": change.get("source"),
            }
            if change.get("likely_done_by") is not None:
                event["until"] = change["likely_done_by"]
            elif start < month:  # the work, from its start to its month
                event["until"] = month
            found.append(event)
    return found


def drawn_kind(kind: object, where: str) -> str:
    """A street change list's ``kind`` as the timeline draws it: one of ``KINDS``, its
    ``ALIASES`` entry, or else "other", with a warning naming the change."""
    if kind in KINDS:
        return str(kind)
    if kind in ALIASES:
        return ALIASES[str(kind)]
    logging.warning("%s: kind %r is not one the timeline draws; drawn as other", where, kind)
    return "other"


def load_entries(
    raw: object,
    path: str | Path,
    latitude: tuple[float, float] = (-90.0, 90.0),
    longitude: tuple[float, float] = (-180.0, 180.0),
) -> tuple[Event, ...]:
    """Check events as read from a file (``load``); ``path`` names the file in errors."""
    if raw is None:
        return ()
    if not isinstance(raw, list):
        raise ValueError(f"{path}: an events file is a list of events, one `- corner: ...` each")
    found = []
    for n, entry in enumerate(raw, 1):
        where = f"{path}: event {n}"
        if not isinstance(entry, dict):
            raise ValueError(f"{where}: each event is a mapping of keys, not {entry!r}")
        unknown = sorted(str(k) for k in set(entry) - KEYS)
        if unknown:
            raise ValueError(
                f"{where}: unknown key {', '.join(unknown)}; the keys are {', '.join(sorted(KEYS))}"
            )
        missing = [k for k in REQUIRED if entry.get(k) in (None, "")]
        if missing:
            raise ValueError(f"{where}: missing {', '.join(missing)}")
        for key in ("corner", "label"):
            if not isinstance(entry[key], str) or not entry[key].strip():
                raise ValueError(f"{where}: {key}: must be text, not {entry[key]!r}")
        label = " ".join(entry["label"].split())
        if len(label) > LABEL_MAX:
            raise ValueError(f"{where}: label: at most {LABEL_MAX} characters, not {len(label)}")
        at = entry["at"]
        if not (isinstance(at, list) and len(at) == 2 and all(_number(v) for v in at)):
            raise ValueError(f"{where}: at: must be [latitude, longitude], not {at!r}")
        lat, lon = float(at[0]), float(at[1])
        if not (latitude[0] <= lat <= latitude[1] and longitude[0] <= lon <= longitude[1]):
            raise ValueError(
                f"{where}: at: {at!r} is outside the city config's box (latitude {list(latitude)}, "
                f"longitude {list(longitude)}); it is [latitude, longitude], latitude first"
            )
        start = _when(entry["date"], where, "date")
        until = None if entry.get("until") is None else _when(entry["until"], where, "until")
        if until is not None and until < start:
            raise ValueError(f"{where}: until: {until} is before date {start}")
        if entry["kind"] not in KINDS:
            raise ValueError(
                f"{where}: kind: must be one of {', '.join(KINDS)}, not {entry['kind']!r}"
            )
        source = entry["source"]
        if not _web(source):
            raise ValueError(
                f"{where}: source: must be a web address (http or https), not {source!r}"
            )
        found.append(
            Event(
                entry["corner"].strip(),
                lat,
                lon,
                start,
                until,
                label,
                entry["kind"],
                source.strip(),
            )
        )
    return tuple(found)


def _metres(a: tuple[float, float], b: tuple[float, float]) -> float:
    """Distance between two (lat, lon) points, flat-earth: fine within a city."""
    north = (a[0] - b[0]) * 111_320.0
    east = (a[1] - b[1]) * 111_320.0 * math.cos(math.radians((a[0] + b[0]) / 2))
    return math.hypot(north, east)


def attach(
    events: tuple[Event, ...],
    corners: list[tuple[float, float]],
    *,
    within: float = MATCH_M,
    tell: bool = True,
) -> list[list[Any]]:
    """Each event at the nearest of ``corners`` (lat, lon) ``within`` metres, in date order.

    Each is ``[corner lat, corner lon, start month, end month or null, label, source]``,
    months as YYYY-MM, with the corner's own coordinates as the page has them, so the page
    finds its corner by the key it makes from them.  An event with no corner that near is
    logged and left out: its corner may not be listed by this ranking. With ``tell`` false
    they are only counted, for a city's whole change list, where most are at such corners.
    """
    placed: list[list[Any]] = []
    left = 0
    for event in sorted(events, key=lambda e: (e.start, e.until or "")):
        here = (event.lat, event.lon)
        near = min(corners, key=lambda c: _metres(c, here), default=None)
        if near is None or _metres(near, here) > within:
            left += 1
            if not tell:
                continue
            logging.warning(
                "timeline event %r at %s is not within %g m of a listed corner: not drawn",
                event.label,
                event.corner,
                within,
            )
            continue
        # A range stays a range even within one month (TE-04); only no ``until``, or one the
        # same as ``date``, is a single day or month.
        until = event.until[:7] if event.until and event.until != event.start else None
        placed.append([near[0], near[1], event.start[:7], until, event.label, event.source])
    if left and not tell:
        logging.info("%d of %d listed changes are at no listed corner", left, len(events))
    return placed
