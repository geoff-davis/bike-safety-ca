"""The change lists' corners: each listed street change matched to its intersection.

``corners`` gathers the confirmed changes in a changes file (the format of
``config/streets/changes.yaml``) by the intersection they are at, for the tools that
look at changed corners (``checks.rough_change``); ``start_month`` gives the month the
placed crashes start. Nothing here counts crashes or writes a file.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from typing import Any

# A confirmed change that gives its corner a dated note only, and never takes it off the
# ranked list (Geoff, 2026-12-17): paint alone, or a project that only ends at the corner.
NOTE_ONLY = {"paint_only": "paint only", "ends_here": "the project ends here"}


def _confirmed(item: Mapping[str, Any]) -> list[Mapping[str, Any]]:
    return [c for c in item.get("changes", []) if c.get("cutoff") == "confirmed"]


def corners(
    items: Sequence[Mapping[str, Any]], city: str, site_at: Any
) -> tuple[list[dict[str, Any]], int]:
    """The changes file's items for ``city`` (slug) with a confirmed change and ``at``,
    gathered by the intersection ``site_at(lat, lon)`` finds (None: none near), and how
    many such items found none. Each corner: ``site``, ``name``, its confirmed
    ``changes`` (month, label, source, and ``note_only`` where the list gives one of
    ``NOTE_ONLY``) in order, and its ``planned`` months."""
    found: dict[Any, dict[str, Any]] = {}
    missed = 0
    for item in items:
        if item.get("city") != city or "at" not in item or not _confirmed(item):
            continue
        lat, lon = (float(x) for x in item["at"])
        site = site_at(lat, lon)
        if site is None:
            missed += 1
            continue
        corner = found.setdefault(
            site,
            {"site": site, "name": " at ".join(item["streets"]), "changes": [], "planned": []},
        )
        for change in item.get("changes", []):
            if change.get("cutoff") == "confirmed":
                note = change.get("note_only")
                if note is not None and note not in NOTE_ONLY:
                    raise ValueError(
                        f"{item['streets']}: note_only must be one of {sorted(NOTE_ONLY)},"
                        f" not {note!r}"
                    )
                entry = {
                    "month": str(change["month"]),
                    "label": str(change.get("map_label") or change.get("label", "")).strip(),
                    "source": str(change.get("source", "")),
                    **({"note_only": note} if note else {}),
                }
                # The same change in two lists of one city (San Francisco's) is one change.
                if entry not in corner["changes"]:
                    corner["changes"].append(entry)
            else:
                corner["planned"].append(str(change["month"]))
    for corner in found.values():
        corner["changes"].sort(key=lambda c: c["month"])
        corner["planned"].sort()
    return list(found.values()), missed


def start_month(first: Any, first_year: int) -> int:
    """The records' first month (months since January 2000): the crash table's first
    date, but no earlier than the config's first year, where the placed crashes start
    (``holdout.placed``)."""
    return max((first.year - 2000) * 12 + first.month - 1, (first_year - 2000) * 12)
