"""The built-project lists the per-corner test and the past-changes section read."""

from __future__ import annotations

import re
from pathlib import Path

import pytest
import yaml

STREETS = Path(__file__).parents[1] / "config" / "streets"


@pytest.mark.parametrize("city", ["oakland", "berkeley", "cupertino", "palo_alto"])
def test_each_corner_is_listed_once_with_its_changes_in_month_order(city: str) -> None:
    """The per-corner test ends a change's "since" at the next change in the same item,
    so a corner split over several items, or two changes in one month, would let two
    changes count the same months."""
    items = yaml.safe_load((STREETS / f"{city}_changes.yaml").read_text())
    corners = [tuple(item["at"]) for item in items]
    assert len(corners) == len(set(corners))
    # past_changes reads only the items whose city is the config's slug.
    assert {item["city"] for item in items} == {city.replace("_", "-")}
    for item in items:
        months = [c["month"] for c in item["changes"]]
        assert all(re.fullmatch(r"\d{4}-\d{2}", m) for m in months)
        assert months == sorted(set(months))
        assert all(c["cutoff"] == "confirmed" for c in item["changes"])
