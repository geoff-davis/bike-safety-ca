"""The one-sentence reporting caution, from made-up drops tables."""

import pandas as pd

from bike_safety_ca.checks.reporting import DROP_COLUMNS
from bike_safety_ca.checks.reporting import caution as _caution


def caution(drops: pd.DataFrame, city: str) -> str:
    """The sentence, which these tables always give."""
    text = _caution(drops, city)
    assert text is not None
    return text


def _drops(rows):
    """Rows of (agency, from_year, before, after, to_month, until_year)."""
    frame = pd.DataFrame(
        rows, columns=["reporting_agency", "from_year", "before", "after", "to_month", "until_year"]
    )
    frame["share"] = 0.8
    return frame.reindex(columns=DROP_COLUMNS)


def test_no_drops_no_sentence():
    assert _caution(_drops([]), "Testville") is None


def test_ended_fall_nearly_all():
    text = caution(_drops([("9999", 2023, 300.0, 16.0, "", 2025)]), "Testville")
    assert text == (
        "Some police reports appear to be missing. For 2023 to 2025, the state records may"
        " lack nearly all of one police agency's crash reports in Testville. The real number"
        " of crashes in those years is probably higher than shown, and a drop does not mean"
        " the streets got safer."
    )


def test_ongoing_fall_half_or_more():
    text = caution(_drops([("9999", 2025, 60.0, 15.0, "2026-10", None)]), "Testville")
    assert "Since 2025, the state records may lack half or more of one" in text


def test_a_fall_of_under_half_says_nearly_half():
    text = caution(_drops([("9999", 2025, 100.0, 55.0, "2026-10", None)]), "Testville")
    assert "may lack nearly half of one police agency's" in text


def test_stop_says_all_and_year_from_the_last_month():
    text = caution(_drops([("9999", None, 40.0, 0.0, "2025-03", None)]), "Testville")
    assert (
        "Since 2024, the state records may lack all of one police agency's" in text
    )  # judged from April 2024


def test_small_fall_and_two_falls_join():
    text = caution(
        _drops([("1", 2019, 100.0, 70.0, "", 2021), ("2", 2024, 50.0, 5.0, "", None)]),
        "Testville",
    )
    assert "For 2019 to 2021, the state records may lack some of one" in text
    assert "; since 2024, the state records may lack nearly all of one" in text
    assert "incomplete" not in text


def test_single_year_and_repeats():
    row = ("1", 2020, 100.0, 50.0, "", 2020)
    text = caution(_drops([row, row]), "Testville")
    assert text.count("For 2020,") == 1
