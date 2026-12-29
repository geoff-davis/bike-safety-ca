"""A report's street and the map's, written apart (``report.street_match``), on made-up names."""

import pytest

from bike_safety_ca.report import street_choice as choice
from bike_safety_ca.report.places import CALIFORNIA
from bike_safety_ca.report.street_match import same_street

NAMES = CALIFORNIA.names


def _match(raw: object, *mapped: str) -> str:
    """The mapped street, as the map names it, that ``raw`` is taken for."""
    keys = {choice.key_of(name, NAMES): name for name in mapped}
    names = {key: [name] for key, name in keys.items()}
    return keys.get(same_street(raw, choice.key_of(raw, NAMES), keys, NAMES, names), "")


def test_an_ending_the_keys_drop_still_has_to_agree():
    assert _match("THIRD ST", "3rd Avenue") == ""
    assert _match("LAKE SHORE DR", "Lakeshore Street") == ""
    assert _match("THIRD", "3rd Avenue") == _match("THIRD AV", "3rd Avenue") == "3rd Avenue"
    # An equal key wins, as it did before endings were compared.
    assert _match("OAK ST", "Oak Avenue") == "Oak Avenue"
    # Two streets under one key: one of them has the ending.
    names = {"3RD": ["3rd Avenue", "3rd Street"]}
    assert same_street("THIRD ST", "THIRD", ["3RD"], NAMES, names) == "3RD"
    assert same_street("THIRD RD", "THIRD", ["3RD"], NAMES, names) == ""


def test_two_streets_with_the_routes_number_are_no_match():
    assert _match("HWY 9", "RT 9", "State Route 9") == ""
    assert _match("HWY 9", "RT 9", "Elm Street") == "RT 9"


@pytest.mark.parametrize(
    ("raw", "mapped"),
    [
        ("OAK ST", "Oak Street"),
        ("RIVER PKWY", "River Parkway"),
        ("River Pky", "River Parkway"),
        ("RIVER WY S", "River Way South"),
        ("S RIVER WY", "River Way South"),
        ("MILL TRL", "Mill Trail"),
        ("THIRD ST", "3rd Street"),
        ("11 STREET", "11th Street"),
        ("OHARA ST", "O'Hara Street"),
        ("LAKE SHORE DR", "Lakeshore Drive"),
        ("THE WHARF", "Wharf"),
        ("ST. ANNE BL.", "Saint Anne Boulevard"),
        ("OAK", "Oak Lane"),
        ("HWY 9", "State Route 9"),
        ("CA-9 NB", "State Route 9"),
        ("SR9", "Highway 9"),
        ("CA-82", "El Camino Real"),
    ],
)
def test_one_street_written_two_ways_is_matched(raw: str, mapped: str):
    assert _match(raw, mapped, "Elm Street", "12th Street") == mapped


@pytest.mark.parametrize(
    ("raw", "mapped"),
    [
        ("OAK", ("Oak Lane", "Oak Court")),  # two streets of the name
        ("OAK AVE", ("Oak Lane",)),  # another ending is most often another street
        ("RIVER WY", ("River Way North", "River Way South")),
        ("I-580", ("Elm Street", "Oak Street")),  # the freeway is not at the intersection
        ("I-580 OFFRAMP", ("Interstate 580",)),  # a ramp is not the freeway
        ("80TH ST", ("Interstate 80",)),
        ("80", ("Interstate 80",)),
        ("PARKING LOT", ("Park Street",)),
        ("", ("Elm Street",)),
        (None, ("Elm Street",)),
        (float("nan"), ("Elm Street",)),
    ],
)
def test_no_match_where_it_is_not_one_street_for_certain(raw: object, mapped: tuple[str, ...]):
    assert _match(raw, *mapped) == ""


def test_the_nearest_spelling_wins_over_a_looser_one():
    assert _match("OAK LN", "Oak Lane", "Oak Court") == "Oak Lane"
    assert _match("OAK ST", "Oak Street", "Oak Court") == "Oak Street"
    assert _match("RIVER WY S", "River Way", "River Way South") == "River Way South"
    assert _match("RIVER WY E", "River Way", "River Parkway") == "River Way"


def test_an_unnamed_way_is_never_the_match():
    assert same_street("Oak Ln", "Oak Lane", [None, "Oak Lane"], NAMES, {}) == "Oak Lane"
    assert same_street("Oak Ln", "Oak Lane", [None], NAMES, {}) == ""
