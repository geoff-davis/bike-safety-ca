"""Rank street corners for crash risk from a standard crash table, for any place.

- ``standard``: the crash table every place's records are translated to;
- ``names``: how a place writes its street names, and ``languages`` for other than English;
- ``junctions``: street corners from OpenStreetMap streets, and the crashes at each;
- ``crash_history``: the model that ranks them;
- ``holdout``: how well a ranking made from early crashes finds later ones.
"""

CHILD = "Cyclist 18 or under"
ADULT = "Cyclist over 18"
UNKNOWN_AGE = "Cyclist, age not recorded"
CAR = "Motor vehicles only"
CYCLISTS = [CHILD, ADULT, UNKNOWN_AGE]  # every bike crash, whatever the age


def age_label(text: str, child_max_age: int) -> str:
    """A group or outcome name with a place's child age in place of 18.

    The names above are fixed keys; this is for what people read.
    """
    return text.replace(" 18", f" {child_max_age}") if child_max_age != 18 else text
