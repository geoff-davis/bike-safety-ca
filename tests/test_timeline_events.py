"""Changes at corners from local knowledge on the crash timeline (#252). Made-up events."""

from __future__ import annotations

import datetime
import json
import logging
import re
import shutil
import subprocess
from pathlib import Path
from typing import Any

import pytest
import yaml

from bike_safety_ca import config as settings
from bike_safety_ca.checks import change_files
from bike_safety_ca.report import events as local
from bike_safety_ca.report import movement
from bike_safety_ca.report.places import CALIFORNIA

NODE = shutil.which("node")
# The page as California has it: the template also marks what other places leave out.
TEMPLATE = movement.for_place(
    (Path(movement.__file__).parent / "movement_map.html").read_text(), CALIFORNIA
)
MARKS = {
    "a": "2015-01",
    "b": "2026-09",
    "s": [["2020-03", "2021-12", "covid"], ["2026-07", "2026-09", "ccrs"]],
}


def _draw(
    rows: list[dict[str, Any]], marks: dict[str, Any] | None, ev: list[list[Any]] | None
) -> str:
    """The page's ``timeline`` run in node, as ``test_crash_timeline`` runs it."""
    start = TEMPLATE.index("function timeline(")
    end = TEMPLATE.index("${list}</div>`;}", start) + len("${list}</div>`;}")
    esc = re.search(r"^const esc=.*$", TEMPLATE, re.M)
    assert esc
    script = "\n".join(
        [
            esc.group(0),
            TEMPLATE[start:end],
            f"console.log(JSON.stringify(timeline({json.dumps(rows)},{json.dumps(marks)},"
            f'v=>"#"+(v||"0"),v=>"#000",{json.dumps(ev)})));',
        ]
    )
    out = subprocess.run([NODE or "node", "-"], input=script, capture_output=True, text=True)
    assert out.returncode == 0, out.stderr[-2000:]
    return str(json.loads(out.stdout))


BOX = ((37.0, 38.0), (-123.0, -122.0))
ONE = {
    "corner": "First St and Elm Ave",
    "at": [37.5, -122.5],
    "date": "2021-03",
    "label": "Protected bike lane opened",
    "kind": "protected_bike_lane",
    "source": "https://example.org/minutes",
}


def _write(tmp_path: Path, entries: Any) -> Path:
    path = tmp_path / "events.yaml"
    path.write_text(yaml.safe_dump(entries))
    return path


def test_a_good_file_loads(tmp_path: Path) -> None:
    ranged = {**ONE, "date": datetime.date(2022, 5, 9), "until": "2022-11", "kind": "construction"}
    found = local.load(_write(tmp_path, [ONE, ranged]), *BOX)
    assert [(e.start, e.until, e.kind) for e in found] == [
        ("2021-03", None, "protected_bike_lane"),
        ("2022-05-09", "2022-11", "construction"),
    ]
    assert local.load(_write(tmp_path, None), *BOX) == ()


@pytest.mark.parametrize(
    ("change", "says"),
    [
        ({"colour": "red"}, "unknown key colour"),
        ({"source": None}, "missing source"),
        ({"date": "2021-13"}, "no such date"),
        ({"date": "March 2021"}, "YYYY-MM or YYYY-MM-DD"),
        ({"until": "2020-01"}, "before date"),
        ({"label": "x" * 81}, "at most 80"),
        ({"source": "javascript:alert(1)"}, "web address"),
        ({"source": "https://a b"}, "web address"),
        ({"source": "https:///"}, "web address"),  # TE-02: no host
        ({"source": "https://[example.org"}, "web address"),
        ({"source": "https://example.org:abc/project"}, "web address"),  # TE-02, round 2
        ({"source": "https://example.org:70000/project"}, "web address"),
        ({"source": "https://exam|ple.org/project"}, "web address"),  # TE-02, loop 2
        ({"source": "https://example.org%zz/project"}, "web address"),
        ({"source": "https://192.168.0.999/project"}, "web address"),  # TE-02, loop 2 round 2
        ({"source": "https://example.0x7f/project"}, "web address"),
        ({"source": "https://-example.org/"}, "web address"),
        ({"source": "https://exa_mple.org/"}, "web address"),
        ({"date": datetime.datetime(2021, 3, 15, 12)}, "YYYY-MM or YYYY-MM-DD"),  # TE-01
        ({"at": [-122.5, 37.5]}, "latitude first"),
        ({"at": [37.5]}, "[latitude, longitude]"),
        ({"kind": "paint"}, "kind: must be one of"),
        ({"corner": 5}, "corner: must be text"),
    ],
)
def test_each_mistake_is_an_error_naming_the_entry(
    tmp_path: Path, change: dict[str, Any], says: str
) -> None:
    with pytest.raises(ValueError, match=r"event 2: .*" + re.escape(says)):
        local.load(_write(tmp_path, [ONE, {**ONE, **change}]), *BOX)


def test_a_file_that_is_not_a_list_is_refused(tmp_path: Path) -> None:
    with pytest.raises(ValueError, match="a list of events"):
        local.load(_write(tmp_path, ONE), *BOX)


def test_an_event_goes_to_the_nearest_listed_corner_within_reach(
    caplog: pytest.LogCaptureFixture,
) -> None:
    near, other = (37.50010, -122.50010), (37.50030, -122.50000)  # about 14 m and 33 m away
    far = {**ONE, "at": [37.51, -122.5], "label": "Signal retimed"}  # over a kilometre away
    events = local.load_entries([ONE, far], "made-up", *BOX)
    with caplog.at_level(logging.WARNING):
        placed = local.attach(events, [other, near])
    assert placed == [[*near, "2021-03", None, "Protected bike lane opened", ONE["source"]]]
    assert "Signal retimed" in caplog.text and "not drawn" in caplog.text
    assert local.attach(events, []) == []


def test_events_come_in_date_order_with_months_only() -> None:
    later = {**ONE, "date": "2023-06-30", "until": "2023-08-01", "label": "Crossing rebuilt"}
    placed = local.attach(local.load_entries([later, ONE], "made-up", *BOX), [(37.5, -122.5)])
    assert [p[2:5] for p in placed] == [
        ["2021-03", None, "Protected bike lane opened"],
        ["2023-06", "2023-08", "Crossing rebuilt"],
    ]


def test_the_page_carries_the_events() -> None:
    ev = [[37.5, -122.5, "2021-03", None, "A </script> label", "https://example.org/"]]
    page = movement.page(
        [],
        {key: [] for key in "MTLSP"},
        [],
        settings.load(Path("config/los_altos.yaml")),
        (37.5, -122.5),
        events=ev,
    )
    found = re.search(r"const EVENTS=(.*?);const ", page)
    assert found and "</script>" not in found.group(1)
    assert json.loads(found.group(1).replace("<\\/", "</")) == ev
    bare = movement.page(
        [], {key: [] for key in "MTLSP"}, [], settings.load(Path("config/los_altos.yaml")), (0, 0)
    )
    assert "const EVENTS=[];" in bare


def test_the_config_names_its_events_file_relative_to_itself(tmp_path: Path) -> None:
    raw = yaml.safe_load(Path("config/demo_claremont.yaml").read_text())
    for key in ("city_limit_file", "area_file", "streets_file", "timeline_events"):
        if raw.get(key):
            raw[key] = str((Path("config") / raw[key]).resolve())
    (tmp_path / "events").mkdir()
    (tmp_path / "events" / "here.yaml").write_text("[]\n")
    raw["timeline_events"] = "events/here.yaml"
    path = tmp_path / "city.yaml"
    path.write_text(yaml.safe_dump(raw))
    assert settings.load(path).timeline_events == (tmp_path / "events" / "here.yaml").resolve()
    raw["timeline_events"] = "events/missing.yaml"
    path.write_text(yaml.safe_dump(raw))
    with pytest.raises(ValueError, match="timeline_events not found"):
        settings.load(path)


def test_the_example_file_is_good() -> None:
    found = local.load(Path("config/events/example.yaml"))
    assert found and all(e.label.startswith("Example") for e in found)


EV = [
    [37.5, -122.5, "2018-06", None, "Bike lane & <b>paint</b>", "https://example.org/a?x=1&y=2"],
    [37.5, -122.5, "2022-04", "2022-10", "Construction", "https://example.org/b"],
    [37.5, -122.5, "2012-01", None, "Before the records", "https://example.org/c"],
]


@pytest.mark.skipif(NODE is None, reason="needs node")
def test_a_change_is_a_numbered_line_and_listed_with_its_source() -> None:
    svg = _draw([{"ym": "Mar 2019", "sv": "3"}], MARKS, EV[:1])
    assert svg.count('stroke-dasharray="3 2"') == 1
    assert re.search(r'class="tl-n"[^>]*>1</text>', svg)
    assert "<li>Jun 2018: Bike lane &amp; &lt;b&gt;paint&lt;/b&gt; (" in svg
    assert 'href="https://example.org/a?x=1&amp;y=2" target="_blank" rel="noopener"' in svg
    assert "does not judge what any change did" in svg
    assert "One change here, listed below." in svg


@pytest.mark.skipif(NODE is None, reason="needs node")
def test_a_change_that_took_time_also_has_a_bar_and_one_off_the_axis_is_only_listed() -> None:
    svg = _draw([{"ym": "Mar 2019", "sv": "3"}], MARKS, EV)
    # Lines for the two on the axis; the 2012 one is before it.
    assert svg.count('stroke-dasharray="3 2"') == 2
    assert re.findall(r'class="tl-n"[^>]*>(\d)</text>', svg) == ["1", "2"]
    # The construction bar, above the city's two (COVID-19, reports still coming in).
    assert svg.count("<rect ") == 3
    assert "<title>2. Construction</title>" in svg
    assert "Apr 2022–Oct 2022: Construction" in svg and "Jan 2012: Before the records" in svg


@pytest.mark.skipif(NODE is None, reason="needs node")
def test_a_corner_with_changes_and_no_dated_crash_still_lists_them() -> None:
    for rows, marks in (([], MARKS), ([{"ym": "Mar 2019", "sv": "3"}], None)):
        shown = _draw(rows, marks, EV[:1])
        assert "<svg" not in shown and "Jun 2018: Bike lane" in shown


@pytest.mark.skipif(NODE is None, reason="needs node")
def test_without_changes_the_chart_is_as_before() -> None:
    rows = [{"ym": "Mar 2019", "sv": "3"}]
    assert _draw(rows, MARKS, []) == _draw(rows, MARKS, None)
    assert "tl-ev" not in _draw(rows, MARKS, [])


def test_both_pop_ups_pass_their_corner_s_changes() -> None:
    # Both lists' pop-ups are one card, whose crashes and changes are of the same corner.
    assert "const riskPop=(n,e,k,la,lo)=>cornerCard({" in TEMPLATE
    assert 'const unPop=k=>cornerCard({v:"unusual",n:k.n,k,la:k.lat,lo:k.lon});' in TEMPLATE
    card = TEMPLATE[TEMPLATE.index("function cornerCard(") :]
    assert "key=at(la,lo)" in card and "rs=crashesAt(key)" in card
    assert "ev=k&&EV.get(key)||[],T=k?timeline(rs,TIMELINE,sevc,edge,ev,true)" in card


@pytest.mark.parametrize(
    ("written", "says"),
    [
        ("2021-03-15T12:00:00Z", "YYYY-MM or YYYY-MM-DD"),
        ("2021-02-29", "no such date"),
        ("2021-03-15 12:00", "YYYY-MM or YYYY-MM-DD"),
        ("!!timestamp 2021-02-29", "no such date"),  # TE-01, round 2: a tagged one
        ("!!timestamp 2021-03-15T12:00:00Z", "YYYY-MM or YYYY-MM-DD"),
    ],
)
def test_an_unquoted_date_is_checked_as_a_quoted_one_is(
    tmp_path: Path, written: str, says: str
) -> None:
    # TE-01: YAML read these as a time (accepted) or failed on them naming no entry.
    text = yaml.safe_dump([ONE]) + yaml.safe_dump([{**ONE, "date": "X"}]).replace(
        "date: X", f"date: {written}"
    )
    path = tmp_path / "events.yaml"
    path.write_text(text)
    assert written in path.read_text() and f"'{written}'" not in path.read_text()
    with pytest.raises(ValueError, match=r"events.yaml: event 2: date: .*" + re.escape(says)):
        local.load(path, *BOX)
    path.write_text(text.replace(written, "2021-03-15"))
    assert local.load(path, *BOX)[1].start == "2021-03-15"


def test_a_range_within_one_month_stays_a_range() -> None:
    # TE-04: an end in the start's month was dropped, so the change drew as a single month.
    short = {**ONE, "date": "2021-03-01", "until": "2021-03-25"}
    same = {**ONE, "date": "2021-03-01", "until": "2021-03-01"}
    placed = local.attach(local.load_entries([short, same], "made-up", *BOX), [(37.5, -122.5)])
    # In date order, then by end: the one ending on its first day comes first.
    assert [p[3] for p in placed] == [None, "2021-03"]


@pytest.mark.skipif(NODE is None, reason="needs node")
def test_a_range_within_one_month_has_its_bar() -> None:
    svg = _draw(
        [{"ym": "Mar 2019", "sv": "3"}],
        MARKS,
        [[0, 0, "2021-03", "2021-03", "Short works", "https://example.org/"]],
    )
    assert "<title>1. Short works</title>" in svg and svg.count('stroke-dasharray="3 2"') == 1
    assert "Mar 2021 (within the month): Short works" in svg


@pytest.mark.skipif(NODE is None, reason="needs node")
def test_changes_in_one_month_share_a_readable_number() -> None:
    # TE-03: two numbers were drawn on top of each other.
    ev = [
        [0, 0, "2021-03", None, "First", "https://example.org/1"],
        [0, 0, "2021-03", None, "Second", "https://example.org/2"],
        [0, 0, "2024-01", None, "Third", "https://example.org/3"],
    ]
    svg = _draw([{"ym": "Mar 2019", "sv": "3"}], MARKS, ev)
    assert re.findall(r'class="tl-n"[^>]*>([\d,]+)</text>', svg) == ["1,2", "3"]


@pytest.mark.skipif(NODE is None, reason="needs node")
def test_a_range_begun_before_the_axis_is_numbered_at_its_bar() -> None:
    # TE-03: its number was only in a tooltip.
    ev = [[0, 0, "2014-12", "2016-01", "Long works", "https://example.org/"]]
    svg = _draw([{"ym": "Mar 2019", "sv": "3"}], MARKS, ev)
    assert 'stroke-dasharray="3 2"' not in svg  # it did not begin on the axis
    assert re.findall(r'class="tl-n" x="([\d.]+)"[^>]*>1</text>', svg) == [
        "9.3"
    ]  # held inside the chart: P + half its width
    assert re.search(r'<rect x="6.0"[^>]*><title>1. Long works</title>', svg)


def test_a_file_that_is_not_yaml_is_an_error_naming_it(tmp_path: Path) -> None:
    path = tmp_path / "events.yaml"
    path.write_text("- corner: [unclosed\n")
    with pytest.raises(ValueError, match="events.yaml: not readable as YAML"):
        local.load(path, *BOX)


@pytest.mark.skipif(NODE is None, reason="needs node")
def test_a_wide_shared_number_does_not_touch_the_next() -> None:
    # TE-03, round 2: "1,2,3,4" for March 2021 ran into "5" for November 2021.
    ev = [[0, 0, "2021-03", None, f"Change {i}", "https://example.org/"] for i in range(4)]
    ev.append([0, 0, "2021-11", None, "Later", "https://example.org/"])
    svg = _draw([{"ym": "Mar 2019", "sv": "3"}], MARKS, ev)
    labels = re.findall(r'class="tl-n" x="([\d.]+)"[^>]*>([\d,–]+)</text>', svg)
    spans = [(float(x) - len(t) * 6.5 / 2, float(x) + len(t) * 6.5 / 2) for x, t in labels]
    assert [t for _, t in labels] in (["1–4", "5"], ["1–5"])
    assert all(b[0] >= a[1] + 3 for a, b in zip(spans, spans[1:], strict=False))


@pytest.mark.parametrize(
    "source",
    [
        "https://example.org/a?b=c#d",
        "http://sub.example-city.ca.gov:8080/x",
        "https://192.0.2.7/minutes",
        "https://[2001:db8::1]/minutes",
        "https://xn--bcher-kva.example/",
        "https://bücher.example/",
        "https://example.org./",
    ],
)
def test_good_addresses_are_accepted(tmp_path: Path, source: str) -> None:
    assert local.load(_write(tmp_path, [{**ONE, "source": source}]), *BOX)[0].source == source


@pytest.mark.skipif(NODE is None, reason="needs node")
def test_a_long_run_of_close_changes_reads_as_a_span_inside_the_chart() -> None:
    # TE-03, loop 2: 16 changes a quarter apart became one 37-character label past the chart.
    months = [f"{2015 + q // 4}-{1 + 3 * (q % 4):02d}" for q in range(16)]
    ev = [[0, 0, m, None, f"Change {i}", "https://example.org/"] for i, m in enumerate(months)]
    svg = _draw([{"ym": "Mar 2019", "sv": "3"}], MARKS, ev)
    labels = re.findall(r'class="tl-n" x="([\d.]+)"[^>]*>([\d,–]+)</text>', svg)
    assert labels and all("," not in t or t.count(",") == 1 for _, t in labels)
    spans = [(float(x) - len(t) * 6.5 / 2, float(x) + len(t) * 6.5 / 2) for x, t in labels]
    assert all(6 - 0.05 <= a and b <= 254 + 0.05 for a, b in spans)  # within the plot (P to W-P)
    assert all(b[0] >= a[1] + 3 - 0.05 for a, b in zip(spans, spans[1:], strict=False))
    # Every change's number is shown once, in order.
    shown: list[int] = []
    for _, t in labels:
        if "–" in t:
            lo, hi = map(int, t.split("–"))
            shown += range(lo, hi + 1)
        else:
            shown += map(int, t.split(","))
    assert shown == list(range(1, 17))


@pytest.mark.skipif(NODE is None, reason="needs node")
def test_a_shared_label_keeps_the_gap_of_a_change_before_the_axis() -> None:
    # TE-03, loop 2 round 2: change 2 is before the axis and in the list alone, yet "1–4" named it.
    ev = [
        [0, 0, "2014-06", "2015-02", "Clipped one", "https://example.org/1"],
        [0, 0, "2014-05", None, "Before the axis", "https://example.org/2"],
        [0, 0, "2014-08", "2015-03", "Clipped two", "https://example.org/3"],
        [0, 0, "2015-01", None, "On the axis", "https://example.org/4"],
    ]
    svg = _draw([{"ym": "Mar 2019", "sv": "3"}], MARKS, ev)
    assert re.findall(r'class="tl-n"[^>]*>([\d,–]+)</text>', svg) == ["1,3,4"]
    assert "Before the axis" in svg  # still listed


@pytest.mark.skipif(NODE is None, reason="needs node")
def test_only_consecutive_numbers_read_as_a_run() -> None:
    # Clipped ranges either side of a change before the axis: the run after the gap is still short.
    ev = [
        [0, 0, "2014-06", "2015-02", "Clipped one", "https://example.org/1"],
        [0, 0, "2014-07", None, "Before the axis", "https://example.org/2"],
        [0, 0, "2014-08", "2015-03", "Clipped two", "https://example.org/3"],
        [0, 0, "2014-09", "2015-04", "Clipped three", "https://example.org/4"],
        [0, 0, "2015-01", None, "On the axis", "https://example.org/5"],
    ]
    svg = _draw([{"ym": "Mar 2019", "sv": "3"}], MARKS, ev)
    assert re.findall(r'class="tl-n"[^>]*>([\d,–]+)</text>', svg) == ["1,3–5"]


CHANGES = """
- city: example-town
  streets: [First Street, Elm Avenue]
  at: [37.4, -122.1]
  changes:
    - month: 2021-03
      cutoff: confirmed
      kind: protected_bike_lane
      map_label: Protected bike lane on First St
      label: A longer sentence for the report.
      source: https://example.org/a
    - month: 2022-08
      from: 2022-05
      cutoff: planned
      likely_done_by: 2022-12
      kind: other
      map_label: Second redesign, planned May-Aug 2022
      label: A longer sentence for the report.
      source: https://example.org/b
- city: example-town
  streets: [Oak Road]
  notes:
    - {text: No dated change here., source: https://example.org/c}
- city: other-town
  streets: [Pine Road]
  at: [37.4, -122.1]
  changes:
    - {month: 2020-01, cutoff: confirmed, label: x, source: https://example.org/d}
"""


def test_street_changes_are_read_as_the_citys_events(tmp_path: Path) -> None:
    """A change written once in the street changes file reaches the timeline too: the
    named city's dated changes, from ``from`` when given, until ``likely_done_by``."""
    path = tmp_path / "changes.yaml"
    path.write_text(CHANGES)
    found = local.load(path, city="Example Town")
    assert [(e.corner, e.start, e.until, e.kind) for e in found] == [
        ("First Street / Elm Avenue", "2021-03", None, "protected_bike_lane"),
        ("First Street / Elm Avenue", "2022-05", "2022-12", "other"),
    ]
    assert found[1].label == "Second redesign, planned May-Aug 2022"
    with pytest.raises(ValueError, match="named city"):
        local.load(path)


def test_a_confirmed_change_with_a_start_of_work_runs_to_its_month(tmp_path: Path) -> None:
    """A confirmed change whose work began before its month (``from``) runs from that
    start to its month, so a page or the timeline never reads the start as its end."""
    path = tmp_path / "changes.yaml"
    path.write_text(
        CHANGES.replace("kind: protected_bike_lane", "kind: signal\n      from: 2020-12")
    )
    first = local.load(path, city="Example Town")[0]
    assert (first.start, first.until) == ("2020-12", "2021-03")


def test_a_drawn_street_change_needs_its_map_fields(tmp_path: Path) -> None:
    path = tmp_path / "changes.yaml"
    path.write_text(CHANGES)
    with pytest.raises(ValueError, match="kind: needed"):
        local.load(path, city="Other Town")
    path.write_text(CHANGES.replace("from: 2022-05", "from: 2022-09"))
    with pytest.raises(ValueError, match="from: 2022-09 is after its month"):
        local.load(path, city="Example Town")


def test_a_street_change_with_no_point_is_logged_not_drawn(
    tmp_path: Path, caplog: pytest.LogCaptureFixture
) -> None:
    path = tmp_path / "changes.yaml"
    path.write_text(CHANGES.replace("  at: [37.4, -122.1]\n", "", 1))
    with caplog.at_level(logging.WARNING):
        assert local.load(path, city="Example Town") == ()
    assert "has no `at`" in caplog.text


def test_every_city_s_change_lists_can_be_drawn() -> None:
    """Each list ``change_files.yaml`` names reads as timeline events inside its city's
    config box: any mistake would stop that city's next map."""
    config = Path(__file__).parents[1] / "config"
    for city, files in change_files.load(config / "streets").items():
        its = settings.load(config / f"{city.replace('-', '_')}.yaml")
        assert change_files.of(its.city, config / "streets") == files
        found = local.on_lists(
            change_files.items(files), files, its.city, its.latitude, its.longitude
        )
        assert found, city


def test_the_repository_changes_file_reads_as_events() -> None:
    """``config/streets/changes.yaml`` as Los Altos's config names it."""
    los_altos = settings.load(Path(__file__).parents[1] / "config" / "los_altos.yaml")
    assert los_altos.timeline_events is not None
    found = local.load(
        los_altos.timeline_events, los_altos.latitude, los_altos.longitude, los_altos.city
    )
    assert found and all(len(e.label) <= local.LABEL_MAX for e in found)


@pytest.mark.parametrize(
    ("old", "new", "error"),
    [
        ("likely_done_by: 2022-12", "likely_done_by: 2022-07", "not before its month"),
        ("from: 2022-05", "from: 2022-05-15", "from: must be YYYY-MM"),
        ("month: 2021-03", "month: 2021-3", "months must be YYYY-MM"),
        ("cutoff: planned", "cutoff: confirmed", "on a planned change"),
        ("month: 2022-08", "month: null", "months must be YYYY-MM"),
        ("month: 2022-08", "month: 2021-02", "each later than the last"),
        ("cutoff: planned\n      likely_done_by: 2022-12", "cutoff: typo", "cutoff: confirmed or"),
    ],
)
def test_a_street_change_the_reports_would_refuse_is_not_drawn(
    tmp_path: Path, old: str, new: str, error: str
) -> None:
    """CTE-01: the map keeps the reports' rules for the changes it shares with them."""
    path = tmp_path / "changes.yaml"
    path.write_text(CHANGES.replace(old, new))
    with pytest.raises(ValueError, match=error):
        local.load(path, city="Example Town")


def test_a_stray_city_key_is_an_error_not_an_empty_timeline(tmp_path: Path) -> None:
    """CTE-02: a plain events file with a `city` key on one event is refused."""
    entry = (
        "- corner: A\n  at: [37.4, -122.1]\n  date: 2021-03\n  label: x\n  kind: other\n"
        "  source: https://example.org/a\n"
    )
    path = tmp_path / "events.yaml"
    path.write_text(entry + entry.replace("- corner: A", "- city: example-town\n  corner: A"))
    with pytest.raises(ValueError, match="belongs to street changes files"):
        local.load(path, city="Example Town")
    path.write_text(CHANGES + entry)
    with pytest.raises(ValueError, match="mixes them with timeline events"):
        local.load(path, city="Example Town")


def test_an_events_file_that_is_not_a_list_says_so(tmp_path: Path) -> None:
    """CTE-04: a file holding one number is explained, not a crash in format detection."""
    path = tmp_path / "events.yaml"
    path.write_text("42\n")
    with pytest.raises(ValueError, match="list"):
        local.load(path, city="Example Town")


def test_a_change_list_kind_the_timeline_does_not_draw_is_drawn_plain(
    tmp_path: Path, caplog: pytest.LogCaptureFixture
) -> None:
    """A buffered lane is drawn as a bike lane and a bike boulevard as traffic calming; any
    other kind as "other", with a warning, and the rest of the list still reads."""
    path = tmp_path / "changes.yaml"
    text = CHANGES.replace("kind: protected_bike_lane", "kind: buffered_bike_lane")
    path.write_text(text)
    assert [e.kind for e in local.load(path, city="Example Town")] == ["bike_lane", "other"]
    path.write_text(text.replace("kind: buffered_bike_lane", "kind: bike_boulevard"))
    assert local.load(path, city="Example Town")[0].kind == "traffic_calming"
    path.write_text(text.replace("kind: buffered_bike_lane", "kind: sharrows"))
    with caplog.at_level("WARNING"):
        assert [e.kind for e in local.load(path, city="Example Town")] == ["other", "other"]
    assert "'sharrows' is not one the timeline draws" in caplog.text
