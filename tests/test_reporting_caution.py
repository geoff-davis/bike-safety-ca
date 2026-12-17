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
        "Police crash reporting in Testville was flagged as unusual for 2023–2025 (nearly all"
        " of one police agency's crash reports there appear to be missing from the state"
        " records), so crash counts for those years are at least the numbers shown."
    )


def test_ongoing_fall_half_or_more():
    text = caution(_drops([("9999", 2025, 60.0, 15.0, "2026-10", None)]), "Testville")
    assert "flagged as unusual since 2025 (perhaps half or more of one" in text


def test_stop_says_all_and_year_from_the_last_month():
    text = caution(_drops([("9999", None, 40.0, 0.0, "2025-03", None)]), "Testville")
    assert "since 2024 (all of one police agency's" in text  # judged from April 2024


def test_small_fall_and_two_falls_join():
    text = caution(
        _drops([("1", 2019, 100.0, 70.0, "", 2021), ("2", 2024, 50.0, 5.0, "", None)]),
        "Testville",
    )
    assert "for 2019–2021 (some of one" in text
    assert ") and since 2024 (nearly all of one" in text
    assert "incomplete" not in text


def test_single_year_and_repeats():
    row = ("1", 2020, 100.0, 50.0, "", 2020)
    text = caution(_drops([row, row]), "Testville")
    assert text.count("for 2020 (") == 1
