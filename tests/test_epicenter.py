import pytest

from bike_safety_ca.hospital import epicenter


def _files():
    return [
        f"{outcome}_{name}.csv"
        for outcome in epicenter.OUTCOMES
        for _county, _years, queries in epicenter.scopes("Alder")
        for name, _ages, _groups, outcomes in queries
        if outcome in (outcomes or ("ed", "hosp"))
    ]


def test_query_output_files_are_unique():
    files = _files()
    assert len(files) == len(set(files))


def test_every_hospitalization_outcome_pins_a_case_definition():
    for ids in epicenter.OUTCOMES.values():
        if ids["tab"] == "Hospitalizations":
            assert ids["case_definition"] in epicenter.CASE_DEFINITION_TEXT


def test_surveillance_queries_have_comprehensive_counterparts():
    files = set(_files())
    for f in files:
        if f.startswith("hosp_surveillance_"):
            assert f.replace("hosp_surveillance_", "hosp_") in files


def test_csv_drops_select_column_and_blanks_suppressed_counts():
    result = {"columns": ["Select", "Year", "Count"], "rows": [["", 2016, 12], ["", 2017, None]]}
    assert epicenter._csv(result) == "Year,Count\n2016,12\n2017,\n"


def test_statewide_queries_are_named_apart_from_county_ones():
    assert all(name.startswith("state_") for name, *_ in epicenter.STATEWIDE_QUERIES)
    assert not any(name.startswith("state_") for name, *_ in epicenter.QUERIES)


SUMMARY = (
    "Currently displaying 4,321 non-fatal injury ED visits from 2016 to 2024 among "
    "Californians aged 0 to 17 years, filtered by:\n"
)
BIKE_FILTERS = "Injury Intent: Unintentional\nInjury Mechanism: " + ", ".join(epicenter.BIKE)


def _read(filter_text, groups=("Year",), busy=False):
    return {"busy": busy, "columns": ["Select", *groups, "Count"], "filter": filter_text}


def _accepts(result, county="Alder"):
    return epicenter.accepts(result, ["Year"], (0, 17), (2016, 2024), county)


def test_a_table_with_exactly_the_requested_filters_is_accepted():
    assert _accepts(_read(SUMMARY + "County of Residence: Alder\n" + BIKE_FILTERS))
    assert _accepts(_read(SUMMARY + BIKE_FILTERS), county=None)


def test_an_extra_county_or_any_extra_filter_is_refused():
    assert not _accepts(_read(SUMMARY + "County of Residence: Alder, Birch\n" + BIKE_FILTERS))
    assert not _accepts(_read(SUMMARY + "County of Residence: Alder\nSex: Male\n" + BIKE_FILTERS))
    extra = BIKE_FILTERS + ", Fall"
    assert not _accepts(_read(SUMMARY + "County of Residence: Alder\n" + extra))


def test_a_county_table_is_refused_for_a_statewide_query_and_the_reverse():
    county = _read(SUMMARY + "County of Residence: Alder\n" + BIKE_FILTERS)
    assert not _accepts(county, county=None)
    assert not _accepts(_read(SUMMARY + BIKE_FILTERS))


def test_wrong_ages_years_grouping_or_a_busy_page_are_refused():
    good = SUMMARY + "County of Residence: Alder\n" + BIKE_FILTERS
    assert not _accepts(_read(good.replace("aged 0 to 17 ", "aged 0 to 170 ")))
    assert not _accepts(_read(good.replace("2016 to 2024", "2016 to 2023")))
    assert not _accepts(_read(good, groups=("Sex",)))
    assert not _accepts(_read(good, busy=True))


def test_the_case_definition_must_be_the_one_asked_for():
    text = SUMMARY.replace("4,321", "115 surveillance case definition")
    text += "County of Residence: Alder\n" + BIKE_FILTERS
    args = (["Year"], (0, 17), (2016, 2024), "Alder")
    assert epicenter.accepts(_read(text), *args, "surveillance case definition")
    assert not epicenter.accepts(_read(text), *args, "comprehensive case definition")


def test_a_filter_named_twice_or_an_unreadable_line_is_refused():
    twice = "County of Residence: Birch\nCounty of Residence: Alder\n" + BIKE_FILTERS
    assert not _accepts(_read(SUMMARY + twice))
    assert not _accepts(_read(SUMMARY + "County of Residence: Alder\nand others\n" + BIKE_FILTERS))


def test_reading_filters_refuses_text_it_cannot_read_cleanly():
    assert (
        epicenter.filters(SUMMARY + "County of Residence: Alder\n" + BIKE_FILTERS)[
            "County of Residence"
        ]
        == "Alder"
    )
    with pytest.raises(ValueError):
        epicenter.filters(SUMMARY + "County of Residence: A\nCounty of Residence: B")


class Stop(Exception):
    """Ends a fake run at the first step after the agreement."""


class FakePage:
    """Stands in for a Playwright page showing the agreement; records what is asked of it."""

    def __init__(self, agreed, closes=True):
        self.agreed = agreed
        self.closes = closes
        self.calls = []

    def add_init_script(self, script):
        self.calls.append(("init", script))

    def goto(self, url, **kwargs):
        self.calls.append(("goto", url))

    def wait_for_function(self, script, timeout=0):
        self.calls.append(("function", script))

    def wait_for_selector(self, selector, state="visible", timeout=0):
        self.calls.append(("wait", selector, state))
        if state == "hidden" and not self.closes:
            raise TimeoutError("agreement still open")

    def wait_for_timeout(self, ms):
        pass

    def evaluate(self, script, *args):
        self.calls.append(("evaluate", script))
        return self.agreed if script == epicenter._AGREED else None

    def click(self, selector, **kwargs):
        # The agreement is never clicked; the first tab click ends the fake run.
        assert "shiny-modal" not in selector and "Agree" not in selector
        self.calls.append(("click", selector))
        raise Stop


def test_an_agreement_closed_without_i_agree_stops_the_pull():
    with pytest.raises(RuntimeError, match="without"):
        epicenter.await_agreement(FakePage(agreed=None), timeout_ms=1)


def test_the_pull_waits_for_the_agreement_to_show_before_waiting_for_it_to_close():
    # It fades in: waiting for "hidden" before it is visible would end at once.
    page = FakePage(agreed=None)
    with pytest.raises(RuntimeError):
        epicenter.await_agreement(page, timeout_ms=1)
    waits = [c for c in page.calls if c[0] in ("wait", "function")]
    assert waits == [
        ("function", epicenter._SHOWN_OR_AGREED),
        ("function", epicenter._VISIBLE_OR_AGREED),  # visible or already agreed, in one wait
        ("wait", "#shiny-modal", "hidden"),
    ]
    assert "__bscAgreed === true" in epicenter._VISIBLE_OR_AGREED


def test_an_agreement_left_open_stops_the_pull():
    with pytest.raises(TimeoutError):
        epicenter.await_agreement(FakePage(agreed=True, closes=False), timeout_ms=1)


def test_the_agreement_watch_counts_only_a_persons_click_on_i_agree():
    script = epicenter._WATCH_AGREEMENT
    assert "e.isTrusted" in script  # a script's .click() is not trusted
    assert "=== 'I Agree'" in script and "includes(" not in script
    assert "#shiny-modal button" in script
    assert ".click(" not in script


def _fake_playwright(monkeypatch, page, launched):
    import sys
    import types

    class Browser:
        def new_page(self, **kwargs):
            return page

        def close(self):
            pass

    class Chromium:
        def launch(self, **kwargs):
            launched.update(kwargs)
            return Browser()

    class Playwright:
        chromium = Chromium()

        def __enter__(self):
            return self

        def __exit__(self, *exc):
            return False

    fake = types.ModuleType("playwright.sync_api")
    fake.sync_playwright = Playwright  # type: ignore[attr-defined]
    monkeypatch.setitem(sys.modules, "playwright", types.ModuleType("playwright"))
    monkeypatch.setitem(sys.modules, "playwright.sync_api", fake)


def test_the_pull_waits_for_the_persons_agreement_in_a_visible_browser(tmp_path, monkeypatch):
    launched: dict = {}
    page = FakePage(agreed=True)
    _fake_playwright(monkeypatch, page, launched)
    with pytest.raises(Stop):
        epicenter.download("Alder", tmp_path)
    assert launched["headless"] is False
    steps = [c[0] for c in page.calls]
    # Watching before the site loads, the agreement checked before the first tab is touched.
    assert page.calls[0] == ("init", epicenter._WATCH_AGREEMENT)
    assert steps.index("init") < steps.index("goto")
    assert page.calls.index(("evaluate", epicenter._AGREED)) < steps.index("click")


def test_the_pull_stops_before_any_table_without_the_persons_agreement(tmp_path, monkeypatch):
    page = FakePage(agreed=False)
    _fake_playwright(monkeypatch, page, {})
    with pytest.raises(RuntimeError, match="without"):
        epicenter.download("Alder", tmp_path)
    assert not [c for c in page.calls if c[0] == "click"]
    assert not list(tmp_path.iterdir())


def test_the_default_plan_pulls_six_tables_and_skips_the_surveillance_tab():
    pulled = [
        f"{outcome}_{q[0]}"
        for outcome, scoped in epicenter.plan("Alder", names=epicenter.REPORT_TABLES)
        for _where, _span, queries in scoped
        for q in queries
    ]
    assert sorted(pulled) == sorted(epicenter.REPORT_TABLES)
    tabs = [outcome for outcome, _ in epicenter.plan("Alder", names=epicenter.REPORT_TABLES)]
    assert tabs == ["ed", "hosp"]


def test_the_full_plan_is_every_table_once():
    names = epicenter.table_names()
    assert len(names) == len(set(names)) == len(_files())
    assert {f"{n}.csv" for n in names} == set(_files())


def test_statewide_tables_are_pulled_statewide_and_county_ones_for_the_county():
    for _outcome, scoped in epicenter.plan("Alder", names=epicenter.REPORT_TABLES):
        for where, span, queries in scoped:
            for q in queries:
                state = q[0].startswith("state_")
                assert (where is None) == state
                # Trends span the county years; the rest of the statewide tables, 2023-2024.
                trend = q[0].startswith("state_trend_")
                assert span == (
                    epicenter.STATEWIDE_YEARS if state and not trend else epicenter.YEARS
                )


def test_the_profile_plan_pulls_the_state_tables_for_the_county_alone():
    names = {n for n in epicenter.REPORT_TABLES if "_state_" in n}
    steps = epicenter.plan("Alder", names=names, profile=True)
    pulled = {
        f"{outcome}_{query[0]}"
        for outcome, scoped in steps
        for _where, _span, queries in scoped
        for query in queries
    }
    assert pulled == names  # the same names the statewide profile reads
    # Every scope is filtered to the county; none is statewide.
    assert {where for _o, scoped in steps for where, _s, _q in scoped} == {"Alder"}


class CountingPage(FakePage):
    """An agreed page that serves every table it is asked for, and counts the agreements."""

    def __init__(self):
        super().__init__(agreed=True)
        self.queried = []

    def click(self, selector, **kwargs):
        assert "shiny-modal" not in selector and "Agree" not in selector
        self.calls.append(("click", selector))

    def evaluate(self, script, *args):
        self.calls.append(("evaluate", script))
        return True if script == epicenter._AGREED else None


def _serve_tables(monkeypatch, page):
    """Answer each query with a one-row table for the county the page is set to."""

    def query(page_, outcome, ids, ages, groups, county, years):
        page.queried.append(county)
        return {"columns": ["Select", *groups, "Count"], "rows": [["", 1, 12]], "filter": county}

    monkeypatch.setattr(epicenter, "_query", query)


def _profile_names():
    return {n for n in epicenter.REPORT_TABLES if "_state_" in n}


def test_several_counties_are_pulled_after_a_single_agreement(tmp_path, monkeypatch):
    page = CountingPage()
    _fake_playwright(monkeypatch, page, {})
    _serve_tables(monkeypatch, page)
    names = _profile_names()
    pulls = [(c, tmp_path / epicenter.folder_name(c, True)) for c in ("Alder", "Birch Hill")]
    manifests = epicenter.download_many(pulls, names=names, profile=True)
    # One page, one wait for the agreement, then both counties.
    assert [c for c in page.calls if c[0] == "goto"] == [("goto", epicenter.URL)]
    assert page.calls.count(("evaluate", epicenter._AGREED)) == 1
    assert (tmp_path / "birch_hill_profile").is_dir()
    per_county = len(names)
    assert page.queried == ["Alder"] * per_county + ["Birch Hill"] * per_county
    for county, out in pulls:
        assert manifests[county]["county_of_residence"] == county
        assert {f"{n}.csv" for n in names} <= {p.name for p in out.iterdir()}
        files = manifests[county]["files"].values()
        assert {f["county_of_residence"] for f in files} == {county}
        assert epicenter.complete(county, out, names=names, profile=True)


def test_a_complete_county_is_skipped_and_the_rest_pulled(tmp_path, monkeypatch):
    page = CountingPage()
    _fake_playwright(monkeypatch, page, {})
    _serve_tables(monkeypatch, page)
    names = _profile_names()
    alder, birch = tmp_path / "alder_profile", tmp_path / "birch_profile"
    epicenter.download_many([("Alder", alder)], names=names, profile=True)
    (birch).mkdir()
    page.calls.clear()
    pulled = epicenter.download_many(
        [("Alder", alder), ("Birch", birch)], names=names, profile=True, skip_complete=True
    )
    assert list(pulled) == ["Birch"]
    # A complete county with a table missing on disk is pulled again.
    next(alder.glob("*.csv")).unlink()
    assert not epicenter.complete("Alder", alder, names=names, profile=True)
    # Nothing to do opens no browser at all.
    page.calls.clear()
    assert (
        epicenter.download_many([("Birch", birch)], names=names, profile=True, skip_complete=True)
        == {}
    )
    assert page.calls == []


def test_another_countys_folder_is_refused_before_the_browser_opens(tmp_path, monkeypatch):
    page = CountingPage()
    _fake_playwright(monkeypatch, page, {})
    _serve_tables(monkeypatch, page)
    names = _profile_names()
    epicenter.download_many([("Alder", tmp_path / "a")], names=names, profile=True)
    page.calls.clear()
    with pytest.raises(ValueError, match="another county"):
        epicenter.download_many(
            [("Birch", tmp_path / "b"), ("Cedar", tmp_path / "a")], names=names, profile=True
        )
    assert page.calls == []
    with pytest.raises(ValueError, match="folder of its own"):
        epicenter.download_many([("Birch", tmp_path / "c"), ("Cedar", tmp_path / "c")])


def test_the_command_line_gives_each_county_its_own_folder(tmp_path, monkeypatch):
    from bike_safety_ca.hospital.population import NAMES

    seen = {}

    def fake(pulls, **kwargs):
        seen["pulls"], seen["kwargs"] = pulls, kwargs

    monkeypatch.setattr(epicenter, "download_many", fake)
    _made_up_residents(monkeypatch)
    epicenter.main(
        ["--county", "Alameda", "San Mateo", "--profile", "--into", str(tmp_path)]
        + ["--residents", str(tmp_path)]
    )
    # Largest first: the made-up San Mateo is the larger.
    assert seen["pulls"] == [
        ("San Mateo", tmp_path / "san_mateo_profile"),
        ("Alameda", tmp_path / "alameda_profile"),
    ]
    assert seen["kwargs"]["skip_complete"] is True
    epicenter.main(
        ["--county", "all", "--profile", "--into", str(tmp_path), "--residents", str(tmp_path)]
    )
    assert [c for c, _ in seen["pulls"]] == list(reversed(NAMES))
    epicenter.main(["--county", "Alameda", "--out", str(tmp_path / "x")])
    assert seen["pulls"] == [("Alameda", tmp_path / "x")]
    assert seen["kwargs"]["skip_complete"] is False
    with pytest.raises(SystemExit):
        epicenter.main(["--county", "Alameda", "San Mateo", "--out", str(tmp_path)])


def test_a_changed_or_differently_scoped_table_is_not_complete(tmp_path, monkeypatch):
    page = CountingPage()
    _fake_playwright(monkeypatch, page, {})
    _serve_tables(monkeypatch, page)
    names = _profile_names()
    out = tmp_path / "alder_profile"
    epicenter.download_many([("Alder", out)], names=names, profile=True)
    assert epicenter.complete("Alder", out, names=names, profile=True)
    # A table recorded as pulled for other years does not count for this pull's.
    import json

    record = out / "epicenter_manifest.json"
    saved = record.read_text()
    manifest = json.loads(saved)
    trend = next(n for n in manifest["files"] if "_trend_" in n)
    manifest["files"][trend]["years"] = [2016, 2023]
    record.write_text(json.dumps(manifest))
    assert not epicenter.complete("Alder", out, names=names, profile=True)
    record.write_text(saved)
    # A file that no longer matches its manifest checksum (a refresh stopped
    # between the two writes) is not complete.
    path = next(out.glob("*.csv"))
    path.write_text(path.read_text() + "2025,99\n")
    assert not epicenter.complete("Alder", out, names=names, profile=True)
    pulled = epicenter.download_many(
        [("Alder", out)], names=names, profile=True, skip_complete=True
    )
    assert list(pulled) == ["Alder"]
    assert epicenter.complete("Alder", out, names=names, profile=True)


def test_one_folder_under_two_spellings_is_refused_before_the_browser_opens(tmp_path, monkeypatch):
    page = CountingPage()
    _fake_playwright(monkeypatch, page, {})
    real = tmp_path / "real"
    real.mkdir()
    (tmp_path / "alias").symlink_to(real)
    with pytest.raises(ValueError, match="folder of its own"):
        epicenter.download_many([("Alder", real), ("Birch", tmp_path / "alias")])
    with pytest.raises(ValueError, match="folder of its own"):
        epicenter.download_many([("Alder", real), ("Birch", tmp_path / "x" / ".." / "real")])
    assert page.calls == []
    assert not list(real.iterdir())


def test_the_command_line_refuses_a_county_named_twice_or_all_with_others(tmp_path, monkeypatch):
    monkeypatch.setattr(epicenter, "download_many", lambda *a, **k: pytest.fail("pulled"))
    for counties in (["Alameda", "Alameda"], ["Alameda", "all"], ["all", "all"]):
        with pytest.raises(SystemExit):
            epicenter.main(["--county", *counties, "--into", str(tmp_path)])
        # The same counties over two --county options.
        with pytest.raises(SystemExit):
            epicenter.main(
                ["--county", counties[0], "--county", counties[1], "--into", str(tmp_path)]
            )


def test_counties_over_several_county_options_are_all_pulled(tmp_path, monkeypatch):
    seen: dict = {}
    monkeypatch.setattr(epicenter, "download_many", lambda pulls, **k: seen.update(pulls=pulls))
    _made_up_residents(monkeypatch)
    epicenter.main(
        ["--county", "Alameda", "--county", "San Mateo", "--into", str(tmp_path)]
        + ["--residents", str(tmp_path)]
    )
    assert [c for c, _ in seen["pulls"]] == ["San Mateo", "Alameda"]


def _made_up_residents(monkeypatch):
    """Residents for every county, made up: each county larger than the one before it
    alphabetically, so largest first is reverse alphabetical.  An older year with the
    opposite order shows that only the latest year counts."""
    import pandas as pd

    from bike_safety_ca.hospital import population

    rows = []
    for i, name in enumerate(population.NAMES):
        rows += [
            {"county": name, "year": 2023, "age_group": "0-4", "residents": 1000 - i},
            {"county": name, "year": 2024, "age_group": "0-4", "residents": 10 * i},
            {"county": name, "year": 2024, "age_group": "5-9", "residents": 10 * i + 1},
        ]
    monkeypatch.setattr(population, "residents", lambda folder: pd.DataFrame(rows))


def test_largest_first_orders_by_the_latest_years_residents(tmp_path, monkeypatch):
    _made_up_residents(monkeypatch)
    assert epicenter.largest_first(["Alameda", "Yuba", "Kern"], tmp_path) == [
        "Yuba",
        "Kern",
        "Alameda",
    ]
    with pytest.raises(ValueError, match="no residents"):
        epicenter.largest_first(["Alameda", "Atlantis"], tmp_path)


def test_several_counties_need_the_census_files_to_be_ordered(tmp_path, monkeypatch):
    monkeypatch.setattr(epicenter, "download_many", lambda *a, **k: pytest.fail("pulled"))
    with pytest.raises(SystemExit):
        epicenter.main(
            ["--county", "Alameda", "Kern", "--into", str(tmp_path)]
            + ["--residents", str(tmp_path / "missing")]
        )


class Interrupted(BaseException):
    """Stands in for Ctrl-C: a BaseException, as KeyboardInterrupt is (pytest stops on the real one)."""


def test_a_county_stopped_partway_carries_on_from_its_next_table(tmp_path, monkeypatch, caplog):
    page = CountingPage()
    _fake_playwright(monkeypatch, page, {})
    names = _profile_names()
    served: list[str] = []
    stops = [True]  # one stop only

    def query(page_, outcome, ids, ages, groups, county, years):
        if county == "Birch" and served.count("Birch") == 3 and stops:
            stops.pop()
            raise Interrupted("stopped by hand")  # on Birch's fourth table
        served.append(county)
        return {"columns": ["Select", *groups, "Count"], "rows": [["", 1, 12]], "filter": county}

    monkeypatch.setattr(epicenter, "_query", query)
    pulls = [
        ("Alder", tmp_path / "alder"),
        ("Birch", tmp_path / "birch"),
        ("Cedar", tmp_path / "c"),
    ]
    with caplog.at_level("INFO"), pytest.raises(Interrupted):
        epicenter.download_many(pulls, names=names, profile=True, skip_complete=True)
    stop = caplog.records[-1].getMessage()
    assert "Stopped during Birch (stopped by hand)" in stop
    assert "Finished: Alder." in stop and "Not finished: Birch, Cedar." in stop
    assert "run the same command again" in stop
    # What was finished is kept and intact.
    assert epicenter.complete("Alder", tmp_path / "alder", names=names, profile=True)
    assert len(list((tmp_path / "birch").glob("*.csv"))) == 3
    # The restart pulls nothing for Alder, Birch's remaining tables, then Cedar.
    served.clear()
    pulled = epicenter.download_many(pulls, names=names, profile=True, skip_complete=True)
    assert list(pulled) == ["Birch", "Cedar"]
    assert served == ["Birch"] * (len(names) - 3) + ["Cedar"] * len(names)
    for county, out in pulls:
        assert epicenter.complete(county, out, names=names, profile=True)


def test_a_lost_session_stops_at_once():
    class Disconnected:
        def evaluate(self, script, *args):
            return {"disconnected": True} if script == epicenter._READ else None

        def wait_for_timeout(self, ms):
            pass

    ids = epicenter.OUTCOMES["ed"]
    with pytest.raises(RuntimeError, match="ended the session"):
        epicenter._query(Disconnected(), "ed", ids, (0, 17), ["Year"], "Alder", (2016, 2024))
    assert "shiny-disconnected-overlay" in epicenter._READ


def _stopping_query(stop_county, after, served):
    """A stand-in ``_query`` that stops once, on ``stop_county``'s table after ``after``."""
    stops = [True]

    def query(page_, outcome, ids, ages, groups, county, years):
        if county == stop_county and served.count(county) == after and stops:
            stops.pop()
            raise Interrupted("stopped by hand")
        served.append(county)
        return {"columns": ["Select", *groups, "Count"], "rows": [["", 1, 12]], "filter": county}

    return query


def test_the_stop_message_counts_counties_finished_before_the_run(tmp_path, monkeypatch, caplog):
    page = CountingPage()
    _fake_playwright(monkeypatch, page, {})
    names = _profile_names()
    served: list[str] = []
    monkeypatch.setattr(epicenter, "_query", _stopping_query("Birch", 1, served))
    alder, birch = ("Alder", tmp_path / "alder"), ("Birch", tmp_path / "birch")
    epicenter.download_many([alder], names=names, profile=True)
    with caplog.at_level("INFO"), pytest.raises(Interrupted):
        epicenter.download_many([alder, birch], names=names, profile=True, skip_complete=True)
    stop = caplog.records[-1].getMessage()
    assert "Finished: Alder. Not finished: Birch." in stop


def test_a_stop_after_the_last_county_is_reported_not_masked(tmp_path):
    todo = [("Alder", tmp_path / "a"), ("Birch", tmp_path / "b")]
    message = epicenter.stopped(KeyboardInterrupt(), ["Cedar"], ["Alder", "Birch"], todo, True)
    assert message == (
        "Stopped after the last county (KeyboardInterrupt). Every county is finished:"
        " Cedar, Alder, Birch."
    )


def test_a_stopped_out_pull_names_its_own_folder_and_missing_tables(tmp_path, monkeypatch, caplog):
    page = CountingPage()
    _fake_playwright(monkeypatch, page, {})
    names = _profile_names()
    served: list[str] = []
    monkeypatch.setattr(epicenter, "_query", _stopping_query("Alder", 2, served))
    out = tmp_path / "custom-county-tables"
    with caplog.at_level("INFO"), pytest.raises(Interrupted):
        epicenter.download_many([("Alder", out)], names=names, profile=True)
    stop = caplog.records[-1].getMessage()
    assert "--into" not in stop
    assert str(out) in stop and "--only" in stop
    saved = {p.stem for p in out.glob("*.csv")}
    assert len(saved) == 2
    assert set(stop.split(": ")[-1].split()) == names - saved


def test_a_stopped_out_refresh_of_a_full_folder_names_the_tables_not_reached(
    tmp_path, monkeypatch, caplog
):
    page = CountingPage()
    _fake_playwright(monkeypatch, page, {})
    names = _profile_names()
    out = tmp_path / "alder"
    _serve_tables(monkeypatch, page)
    epicenter.download_many([("Alder", out)], names=names, profile=True)
    served: list[str] = []
    monkeypatch.setattr(epicenter, "_query", _stopping_query("Alder", 3, served))
    with caplog.at_level("INFO"), pytest.raises(Interrupted):
        epicenter.download_many([("Alder", out)], names=names, profile=True)
    unreached = set(caplog.records[-1].getMessage().split(": ")[-1].split())
    assert len(unreached) == len(names) - 3 and unreached < names


def test_the_out_advice_works_with_all_tables_and_when_nothing_is_left(tmp_path):
    todo = [("Alder", tmp_path / "a")]
    every = epicenter.table_names()
    message = epicenter.stopped(
        Interrupted("x"), [], [], todo, False, names=None, written={"Alder": set(every[:5])}
    )
    assert "--only in place of --all: " in message
    assert message.split(": ")[-1].split() == sorted(every[5:])
    # Every table saved before the stop: nothing to name.
    done = epicenter.stopped(
        Interrupted("x"), [], [], todo, False, names=None, written={"Alder": set(every)}
    )
    assert "nothing needs pulling again" in done and "--only" not in done


def test_a_stop_at_the_next_countys_start_does_not_borrow_the_last_countys_tables(tmp_path):
    # Alder finished; the stop comes as Birch starts, before any Birch table is saved.
    every = epicenter.table_names()
    todo = [("Alder", tmp_path / "a"), ("Birch", tmp_path / "b")]
    message = epicenter.stopped(
        Interrupted("x"), [], ["Alder"], todo, False, names=None, written={"Alder": set(every)}
    )
    assert "Stopped during Birch" in message and "nothing needs pulling again" not in message
    assert message.split(": ")[-1].split() == sorted(every)
