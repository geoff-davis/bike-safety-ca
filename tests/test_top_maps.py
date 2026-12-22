"""The pins on a city page's two maps."""

import itertools
import math

import pytest

from bike_safety_ca.site import top_maps
from bike_safety_ca.site.top_maps import Place

NEAR = [Place(i, f"Street {i}", 37.38 + i * 1e-5, -122.11, "crash-map.html") for i in range(1, 6)]
FAR = [Place(1, "A", 37.70, -122.50), Place(2, "B", 37.80, -122.39), Place(3, "C", 37.75, -122.4)]


@pytest.mark.parametrize("places", [NEAR, FAR, NEAR[:1], NEAR[:2]])
def test_every_place_is_framed_and_no_two_pins_overlap(places: list[Place]) -> None:
    held = top_maps.frame(places)
    assert held is not None and held.zoom * 4 == int(held.zoom * 4)
    true = top_maps.spots(places, held)
    for x, y in true:
        assert 40 <= x <= top_maps.SIZE[0] - 40 and 40 <= y <= top_maps.SIZE[1] - 40
    shown = top_maps.spread(true)
    for a, b in itertools.combinations(shown, 2):
        assert math.dist(a, b) >= top_maps.APART - 2


def test_a_pin_falls_where_the_map_draws_the_place() -> None:
    # Leaflet's own arithmetic: at zoom z the world is 256 * 2**z pixels round, so a place
    # 0.01 degrees east of the middle at zoom 12 is 29.13 pixels right of it.
    held = top_maps.Frame(37.0, -122.0, 12)
    ((x, y),) = top_maps.spots([Place(1, "A", 37.0, -121.99)], held)
    assert (x - 450, y - 300) == pytest.approx((29.127, 0), abs=0.01)
    ((_, north),) = top_maps.spots([Place(1, "A", 37.01, -122.0)], held)
    assert north < 300


def test_a_moved_pin_keeps_a_line_to_its_place_and_the_list_keeps_the_links() -> None:
    crowded = top_maps.html(NEAR, "top.webp", "Map")
    assert crowded.count("<line ") >= 4 and crowded.count('tabindex="-1"') == 5
    assert '<div class="pins" aria-hidden="true">' in crowded
    assert "<line " not in top_maps.html(FAR, "top.webp", "Map")
    assert top_maps.html([], "top.webp", "Map") == ""
