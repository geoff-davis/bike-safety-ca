"""The city reports say what the public site says (one caution, its list names, its road
tags, its watched corners), on made-up data (no real records)."""

from __future__ import annotations

import html
import json
import os
import re
import time
import types
from pathlib import Path
from typing import Any, cast

import pandas as pd
import pytest
from test_actions import _changed, _city
from test_site import CONFIG, _outputs

from bike_safety_ca.actions import facts as F
from bike_safety_ca.checks import reporting
from bike_safety_ca.report import ranking
from bike_safety_ca.site import advocate_report, city_report, deck, findings_deck
from bike_safety_ca.site import build as site

# One department's reports fell for some years and came back; the yearly check flagged
# a longer run around it. Made-up figures.
DROPS = pd.DataFrame(
    {
        "reporting_agency": ["1001"],
        "share": [0.7],
        "from_year": [2023],
        "until_year": [2025],
        "before": [300.0],
        "after": [20.0],
    }
)
YEARS = pd.DataFrame(
    {"year": [2022, 2023, 2024, 2025, 2026], "tier": ["short"] * 5, "level": [0.3] * 5}
)


def test_one_span_of_years_where_both_reporting_checks_found_something() -> None:
    # The yearly check's years are said; the fall check's own "fell in", "picked up" or
    # "by late" words on when are left out, its department and counts kept.
    said = reporting.notes(DROPS, YEARS, "Town")
    assert said[0] == reporting.short_caution(YEARS, "Town")
    assert "2022" in said[0] and "2026" in said[0]
    (detail,) = said[1:]
    assert (
        "One police agency (code 1001)" in detail
        and "70%" in detail
        and "from 2023 to 2025" in detail
    )
    for word in ("fell", "fallen", "picked up", "by late", "changed"):
        assert word not in detail
    # No yearly flag: the fall check's caution and warnings, as before.
    plain = reporting.notes(DROPS, YEARS.iloc[0:0], "Town")
    assert plain == [reporting.caution(DROPS, "Town"), *reporting.drop_notes(DROPS, "Town")]
    assert reporting.notes(None, None, "Town") == []


def test_a_stop_keeps_its_counts_without_a_date_for_the_change() -> None:
    stop = DROPS.drop(columns="until_year").assign(after=[0.0], to_month=["2026-10"])
    (detail,) = reporting.drop_details(stop, "Town")
    assert "filed none in Town in the 12 months to October 2026" in detail
    assert "late" not in detail


def test_every_report_carries_the_one_caution(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    # The staff report, the briefing and the residents' report each carry the city page's
    # one sentence, once, in its block.
    from bike_safety_ca.actions import report_edits

    config = _outputs(tmp_path)
    config.write_text(CONFIG.replace("summary: plainville}", "summary: plainville, report: true}"))
    loaded = site.load(config, tmp_path)
    city = loaded.cities[1]
    summary = city.folder / "summary"
    summary.mkdir(parents=True, exist_ok=True)
    YEARS.to_csv(summary / f"{city.summary}_reporting_years.csv", index=False)
    DROPS.to_csv(summary / f"{city.summary}_reporting.csv", index=False)
    said = site.reporting_caution(city)
    assert said == reporting.short_caution(YEARS, city.name)
    monkeypatch.setattr(F, "facts", lambda *_a, **_k: {"entries": []})
    monkeypatch.setattr(city_report, "body", lambda *_a, **_k: "<h1>Report</h1><p>r</p>")
    told: list[Any] = []

    def briefing(*a: Any, **_k: Any) -> str:
        told.append(a[4])
        return "<h1>Brief</h1><p>b</p>"

    monkeypatch.setattr(city_report, "briefing", briefing)
    monkeypatch.setattr(findings_deck, "page", lambda *_a, **_k: "<p>slides</p>")
    monkeypatch.setattr(report_edits, "load", lambda *_a, **_k: None)
    monkeypatch.setattr(site, "small_map", lambda *_a, **_k: False)
    monkeypatch.setattr(site, "plan_lines", lambda *_a, **_k: None)
    monkeypatch.setattr(advocate_report, "contacts", lambda *_a, **_k: {"name": "Town"})
    monkeypatch.setattr(advocate_report, "plan_refs", lambda *_a, **_k: {})
    monkeypatch.setattr(advocate_report, "body", lambda *_a, **_k: "<h1>Yours</h1><p>a</p>")
    staff, extra = site.city_report_page(loaded, city, tmp_path / "out", True)
    block = site.caution_block(city)
    for page in (staff, extra[advocate_report.PAGE]):
        assert page.count(block) == 1
        assert "picked up" not in page and "by late" not in page
    # The briefing says the same sentence in its own short line (``notes``), as before
    # #455, so its two pages keep their parts; and no department detail.
    assert told == [[said]] and block not in extra[city_report.BRIEFING]


def _held_watching(tmp_path: Path) -> dict[str, Any]:
    # The places after the first (a group of three on Main Street), room for two: one
    # watched corner in the list's room, one below the cut.
    city = _city(tmp_path)
    strong = [e["corners"][0] for e in F.facts(city)["entries"][1:3]]
    rows = [_changed([c["lat"], c["lon"]], "watching", "too_soon") for c in strong]
    (city.folder / "rough_change.json").write_text(json.dumps({"corners": rows}))
    return F.facts(city, most=2)


def test_watched_corners_below_the_cut_are_counted_in_every_report(tmp_path: Path) -> None:
    held = _held_watching(tmp_path)
    assert held["changed_watching_below"] == 1
    said = city_report._changed_watching(held)
    assert "1 more intersection the city has rebuilt is still watched" in said
    assert "below the" in said and "#watching" in said
    page = advocate_report.body(held, "December 2026", {"name": "Exampleton"})
    assert "Changed, still watching" in page and "1 more intersection" in page
    assert "Changed, still watching" in city_report.body(held, "December 2026")


def test_a_watched_corner_on_too_few_crashes_is_named_as_on_the_city_page() -> None:
    row = {
        "name": "Ash Street / Birch Street",
        "month": "2021-05",
        "changes": [{"month": "2021-05", "label": "protected bike lane", "source": ""}],
        "state": "watching",
        "reason": "too_soon",
        "few": "Only 2 crashes: too few to be sure.",
        "severe_said": "",
    }
    said = city_report._changed_watching({"changed_watching": [row], "entries": []})
    assert "Ash Street / Birch Street" in said
    assert "Only 2 crashes: too few to be sure." in said
    assert "too few to be sure</strong>" in said
    # Nothing watched and none below: no section.
    assert city_report._changed_watching({"changed_watching": [], "entries": []}) == ""


def test_the_reports_use_the_sites_list_names(tmp_path: Path) -> None:
    held = F.facts(_city(tmp_path))
    full = city_report.body(held, "December 2026")
    brief = city_report.bare(city_report.briefing(held, "December 2026"))
    for page in (full, brief):
        assert f"<h2>{city_report.LIST_HEADING}</h2>" in page
        assert f"<h2>{city_report.RISK_HEADING}</h2>" in page
    assert city_report.LIST_HEADING.endswith("more crashes than similar intersections")
    assert city_report.RISK_HEADING.startswith("Risky intersections")
    resident = advocate_report.body(held, "December 2026", {"name": "Exampleton"})
    assert f"<h2>The places: {city_report.LIST_NAME}</h2>" in resident
    assert f"<h2>{ranking.UNUSUAL}</h2>" in findings_deck._compared(city_report.Facts(held))


def test_the_tour_deck_keeps_expected_for_the_risky_list() -> None:
    # #132: a stand-out corner has more crashes than similar corners; "expected" is the
    # risky list's word.
    assert "More than expected" not in deck._kinds("odd")
    assert "Stand-out corners" in deck._kinds("odd")


def test_school_route_use_is_called_modeled() -> None:
    said = ranking.school_words(120)
    assert said == "On school routes used by about 120 students a day (modeled, not counted)"


def test_a_partial_last_month_is_records_into_it(tmp_path: Path) -> None:
    city = _city(tmp_path)
    table = city.folder / "summary" / "area_records.csv"
    (city.folder / "summary" / f"{city.summary}_crashes_by_year.csv").write_text(
        "year,Cyclist 18 or older\n2024,3\nAll years,3\n"
    )
    # Written long after November 2024: the month was over.
    old = time.mktime((2025, 3, 1, 0, 0, 0, 0, 0, -1))
    os.utime(table, (old, old))
    assert not site.records_partial(city) and not site.glance(city).partial
    # Written during it: the records hold only part of it.
    during = time.mktime((2024, 11, 20, 0, 0, 0, 0, 0, -1))
    os.utime(table, (during, during))
    look = site.glance(city)
    assert look.partial and look.to == "November 2024"


def test_road_owners_are_tagged_in_the_reports(tmp_path: Path) -> None:
    city = _city(tmp_path)
    path = city.folder / "ranking" / "intersection_ranking.csv"
    table = pd.read_csv(path)
    table.loc[table.intersection == 1, "street_keys"] = "ELM STREET; RT 82"
    table.to_csv(path, index=False)
    held = F.facts(city)
    corners = {c["name"]: c for e in held["entries"] for c in e["corners"]}
    assert corners["Elm Street / Main Street"]["road_owner"] == "On a state highway"
    assert "road_owner" not in corners["Main Street / Oak Street"]
    tag = "On a state highway (Elm Street / Main Street)"
    for page in (city_report.body(held, "x"), city_report.briefing(held, "December 2026")):
        assert tag in page or '<span class="tag">On a state highway</span>' in page


def _corner(name: str, streets: list[str]) -> Any:
    return types.SimpleNamespace(name=name, streets=streets, row={"streets": name})


def test_a_corridor_street_keeps_its_ordinal_lower_case() -> None:
    members = [
        _corner("8th Street / Elm Street", ["8TH STREET", "ELM STREET"]),
        _corner("8th Street / Oak Street", ["8TH STREET", "OAK STREET"]),
    ]
    assert F.shared_street(cast(Any, members)) == "8th Street"
    # A key no corner's name writes: title case, ordinals lower case.
    bare = [_corner("A / B", ["21ST AVENUE", "B"]), _corner("A / C", ["21ST AVENUE", "C"])]
    assert F.shared_street(cast(Any, bare)) == "21st Avenue"
    assert F.ORDINAL.sub(lambda m: m[1] + m[2].lower(), "3Rd 2Nd 1St 4Th") == "3rd 2nd 1st 4th"


def test_the_briefing_gives_each_places_chance_or_one_line(tmp_path: Path) -> None:
    held = F.facts(_city(tmp_path))
    page = city_report.briefing(held, "December 2026")
    assert "chance" in city_report.filled(page)
    # Kept: each place's line, and not the line said in its place.
    kept = city_report.settle(page)
    assert 'class="sure"' in kept and city_report.CHANCE_CUT not in kept
    # Cut: the one line instead.
    cut = city_report.settle(city_report.unfill(page, "chance"))
    assert 'class="sure"' not in cut and city_report.CHANCE_CUT in cut
    assert "<!--else:" not in cut
    # Said in the closing line that points to the full report, not a line of its own.
    line = re.search(r'<p class="map-address">.*?</p>', cut, flags=re.S)
    assert line is not None
    assert f"Each place's details, {city_report.CHANCE_CUT}, estimated routes" in line.group(0)
    assert "Each place's details, estimated routes" in kept
    # With more places than the briefing names, in the short "more places" line instead.
    extra = [{**x, "place": 90 + n} for n, x in enumerate(held["entries"] * 5)]
    longer = city_report.briefing({**held, "entries": extra}, "December 2026")
    shorter = city_report.settle(city_report.unfill(longer, "chance"))
    assert f"in the full report. It also says {city_report.CHANCE_CUT}.</p>" in shorter
    assert "Each place's details, estimated routes" in shorter


def test_chance_lines_give_way_to_every_other_part(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    # Follow-up on #455: the chance lines never push out the crash patterns, the risky
    # list, the card facts or any other part; where they do not fit beside all of those,
    # the one sentence pointing to the full report is said instead.
    from bike_safety_ca import plan_items

    held = F.facts(_city(tmp_path))
    page = city_report.briefing(held, "December 2026")
    parts = city_report.filled(page)
    assert {"chance", "risk", "patterns"} <= set(parts)
    target = tmp_path / city_report.BRIEFING

    def print_url(_url: str, out: Path) -> Path:  # the "print" is the page as it stands
        out.write_text(target.read_text())
        return out

    monkeypatch.setattr(site.pdf, "print_url", print_url)
    room = {"left": 0}

    def counted(_path: Path) -> list[str]:
        # Every part but the chance lines takes one unit; the chance lines take two.
        kept = city_report.filled(target.read_text())
        used = sum(2 if p == "chance" else 1 for p in kept)
        return ["page"] * (3 if used > room["left"] else 2)

    monkeypatch.setattr(plan_items, "pdf_pages", counted)
    others = [p for p in parts if p != "chance"]
    # Room for every other part and not the chance lines: all the others kept, the
    # chance lines left out and the pointer said.
    room["left"] = len(others) + 1
    target.write_text(page)
    site.print_briefing(target)
    printed = target.read_text()
    assert city_report.filled(printed) == others
    assert 'class="sure"' not in printed and city_report.CHANCE_CUT in printed
    # Room for all: the chance lines kept, no pointer.
    room["left"] = len(others) + 2
    target.write_text(page)
    site.print_briefing(target)
    printed = target.read_text()
    assert "chance" in city_report.filled(printed) and city_report.CHANCE_CUT not in printed


def test_the_too_few_caveat_stays_on_its_card_whatever_the_briefing_cuts(
    tmp_path: Path,
) -> None:
    """Geoff, 2026-12-20: a corner on 2 crashes is a numbered place, and its "too few to
    be sure" is on its card, never cut to fit the two pages as the chance lines are."""
    held = F.facts(_city(tmp_path))
    few = [x for x in held["entries"][: city_report.BRIEF_PLACES] if city_report.few_line(x)]
    assert few and "watch" not in held
    page = city_report.briefing(held, "December 2026")
    cut = city_report.plain(page)  # every part the build may cut, cut
    for x in few:
        card = cut[cut.index(f'<span class="num">{x["place"]}</span>') :]
        card = card[: card.index("</div></li>")]
        # A single corner's as its tag (coordinator, 2026-12-20), a group's in words.
        said = city_report.few_tag(x) or city_report.few_line(x)
        assert html.escape(said) in card
        assert "too few to be sure" in card and 'class="sure"' not in card.replace("sure few", "")
    assert "Places to watch" not in page and "place to watch" not in page


def test_a_deck_place_carries_its_change_note(tmp_path: Path) -> None:
    city = _city(tmp_path)
    before = F.facts(city)
    spot = {c["name"]: [c["lat"], c["lon"]] for e in before["entries"] for c in e["corners"]}
    rows = [_changed(spot["Cedar Street / Elm Street"], "noted", "no_lower")]
    (city.folder / "rough_change.json").write_text(json.dumps({"corners": rows}))
    held = F.facts(city)
    (entry,) = [e for e in held["entries"] if e["name"] == "Cedar Street / Elm Street"]
    note = city_report._change_notes(entry)
    assert note and note in findings_deck._place(city_report.Facts(held), entry, {})


def test_the_risky_figure_also_gives_the_sites_per_ten_years() -> None:
    held = {
        "numbers": {
            "risk.1.typical": {"value": 9.6, "text": "about 9.6"},
            "risk.1.expected": {"value": 4.8, "text": "about 4.8"},
        }
    }
    facts = city_report.Facts(held)
    r = {"typical_crashes": "risk.1.typical", "expected": "risk.1.expected"}
    per = f"per {ranking.PER} years"
    said = city_report._risk_estimate(facts, {**r, "per": per})
    assert "about 9.6 over these years (about 4.8 per 10 years, as the site's" in said
    brief = city_report._risk_estimate(facts, {**r, "per": per}, brief=True)
    assert brief == " The model's estimate for this intersection is about 9.6."
    # Over ten years the two are one figure, said once.
    same = {**held["numbers"], "risk.1.expected": {"value": 9.6, "text": "about 9.6"}}
    once = city_report._risk_estimate(city_report.Facts({"numbers": same}), {**r, "per": per})
    assert once == " The model's estimate for this intersection is about 9.6."


def test_places_that_group_intersections_say_how_many() -> None:
    def held(corners: int) -> city_report.Facts:
        return city_report.Facts(
            {
                "numbers": {
                    "city.listed": {"value": corners, "text": str(corners)},
                    "city.listed_places": {"value": 25, "text": "25"},
                }
            }
        )

    assert city_report._corners_in(held(28)) == " (28 intersections)"
    assert city_report._corners_in(held(25)) == ""


def test_the_briefing_says_once_why_the_sites_risky_figures_differ(tmp_path: Path) -> None:
    held = F.facts(_city(tmp_path))
    plain = city_report.briefing(held, "December 2026")
    # Reworded in short sentences (Geoff, 2026-12-20).
    assert "gives them per 10 years instead" not in plain  # ten years of records: one figure
    first = held["modelled_risk"][0]
    assert first["per"] == f"per {ranking.PER} years"
    held["numbers"][first["expected"]] = {"value": 1.0, "text": "about 1.0"}
    page = city_report.briefing(held, "December 2026")
    assert page.count("gives them per 10 years instead") == 1
    assert "as the site's risky list gives it" not in page
    assert "(about 1.0 per 10 years, as the site's risky list gives it)" in city_report.body(
        held, "December 2026"
    )


def test_a_partial_december_is_part_of_a_year_on_the_chart(tmp_path: Path) -> None:
    # RA-01: records tabled during December hold only part of it; a December that was
    # over still ends the year, unmarked.
    city = _city(tmp_path)
    summary = city.folder / "summary"
    (summary / f"{city.summary}_crashes_by_year.csv").write_text(
        "year,Other\n2023,4\n2024,3\nAll years,7\n"
    )
    table = summary / "area_records.csv"
    table.write_text("first,last\n2015-01,2024-12\n")
    during = time.mktime((2024, 12, 15, 0, 0, 0, 0, 0, -1))
    os.utime(table, (during, during))
    chart = site.years_chart(city, "December 2024")
    assert ">2024*</text>" in chart and "2024 (January into December): 3." in chart
    assert "the records run into December 2024." in chart
    after = time.mktime((2025, 2, 1, 0, 0, 0, 0, 0, -1))
    os.utime(table, (after, after))
    whole = site.years_chart(city, "December 2024")
    assert "*" not in whole and 'class="part"' not in whole and "2024: 3." in whole


def test_one_place_of_several_intersections_says_how_many(tmp_path: Path) -> None:
    # RA-02: a single corridor is one place of several intersections: the count is said
    # in the headline tile and the summary, as for several places.
    city = _city(tmp_path)
    path = city.folder / "ranking" / "intersection_ranking.csv"
    pd.read_csv(path).head(3).to_csv(path, index=False)
    held = F.facts(city)
    (entry,) = held["entries"]
    assert len(entry["corners"]) == 3
    facts = city_report.Facts(held)
    assert "1</b><span>place listed (3 intersections)</span>" in city_report._headline(facts)
    # Report-wording pass (2026-12-20): the opening first says what the list is.
    assert "This report lists one place (3 intersections) in" in city_report._summary(facts)
    assert "at this place (3 intersections)" in city_report._summary(facts, introduced=True)


def _fit(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, page: str, size: dict[str, int], room: int
) -> str:
    """``print_briefing`` on ``page`` with a fake print: each part or label kept takes its
    ``size`` (1 if not given), and the page is two pages while they sum to ``room``."""
    from bike_safety_ca import plan_items

    target = tmp_path / city_report.BRIEFING

    def print_url(_url: str, out: Path) -> Path:
        out.write_text(target.read_text())
        return out

    def counted(_path: Path) -> list[str]:
        used = sum(size.get(p, 1) for p in city_report.filled(target.read_text()))
        return ["page"] * (3 if used > room else 2)

    monkeypatch.setattr(site.pdf, "print_url", print_url)
    monkeypatch.setattr(plan_items, "pdf_pages", counted)
    target.write_text(page)
    site.print_briefing(target)
    return target.read_text()


RISKY_NOTE = {"state": "watching", "changes": [{"label": "made-up bike lane", "month": "2024-08"}]}


def _labelled(tmp_path: Path, noted: bool = True) -> str:
    city = _city(tmp_path)
    path = city.folder / "ranking" / "intersection_ranking.csv"
    table = pd.read_csv(path)
    # Corner 5 (off Main Street, whose corridor stays) is on a state highway.
    table.loc[table.intersection == 5, "street_keys"] = "CEDAR STREET; RT 82"
    table.to_csv(path, index=False)
    held = F.facts(city)
    # A card fact: what the first place's crashes share (made up).
    first = held["entries"][0]
    first["shared_conflict"] = {"conflict": "made-up kind", "crashes": "city.listed_places"}
    if noted:  # a dated change at the first corner of the risky list (made up)
        held["modelled_risk"][0]["change_note"] = RISKY_NOTE
    return city_report.briefing(held, "December 2026")


def test_the_newer_labels_never_take_a_parts_room(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    # Follow-up on #455: no briefing loses a part (the crash patterns, the risky list, the
    # card facts or any other) to the labels #455 added; they give way first.
    page = _labelled(tmp_path)
    found = city_report.filled(page)
    assert set(city_report.LABELS) <= set(found)
    parts = [p for p in found if p not in city_report.LABELS]
    assert {"patterns", "risk", "facts"} <= set(parts)
    # Room for the parts alone: every part kept, every label cut, the words the briefing
    # had before in their place, the cautions kept.
    printed = city_report.bare(_fit(tmp_path, monkeypatch, page, {}, len(parts)))
    assert city_report.filled(_fit(tmp_path, monkeypatch, page, {}, len(parts))) == parts
    assert f"<h2>{city_report.LIST_HEADING_BEFORE}</h2>" in printed
    assert f"<h2>{city_report.RISK_HEADING_BEFORE}</h2>" in printed
    assert city_report.RISK_STEP_BEFORE in printed
    assert "intersections)" not in printed and "On a state highway" not in printed
    assert 'class="sure"' not in printed and city_report.CHANCE_CUT in printed
    assert "made-up bike lane" not in printed and city_report.CHANGES_CUT in printed
    assert "too few crashes to be sure" in printed
    # The crash patterns as long as all five labels together: the room goes to them,
    # not to the labels, which would fit there in their place.
    big = _fit(tmp_path, monkeypatch, page, {"patterns": 5}, len(parts) - 1 + 5)
    assert city_report.filled(big) == parts


def test_the_newer_labels_give_way_in_their_order(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    # The chance lines go first, then the intersection counts, then the list names, then
    # the risky list's change notes, and the road tags last, since staff need them most.
    page = _labelled(tmp_path)
    parts = [p for p in city_report.filled(page) if p not in city_report.LABELS]
    for room, kept in [
        (len(parts) + 5, ["chance", "count", "names", "changes", "roads"]),
        (len(parts) + 4, ["count", "names", "changes", "roads"]),
        (len(parts) + 3, ["names", "changes", "roads"]),
        (len(parts) + 2, ["changes", "roads"]),
        (len(parts) + 1, ["roads"]),
    ]:
        printed = _fit(tmp_path, monkeypatch, page, {}, room)
        assert city_report.filled(printed) == parts + kept
    # One goes only once every one before it has gone: road tags too long to fit take
    # the rest with them, though a shorter one would fit.
    printed = _fit(tmp_path, monkeypatch, page, {"roads": 9}, len(parts) + 4)
    assert city_report.filled(printed) == parts
    # On screen, the labels stay and only the optional parts go.
    shown = city_report.plain(page)
    assert "On a state highway" in shown and city_report.LIST_HEADING in shown
    assert 'class="sure"' not in shown


def test_a_cut_change_note_stays_findable_and_only_where_one_was_cut(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    # Follow-up on #455: the risky list's change notes give way so the list fits where it
    # did before them; the closing line then says the full report has them.
    page = _labelled(tmp_path)
    parts = [p for p in city_report.filled(page) if p not in city_report.LABELS]
    closing = re.compile(r'<p class="map-address">.*?</p>', re.S)
    kept = city_report.bare(_fit(tmp_path, monkeypatch, page, {}, len(parts) + 2))
    assert "made-up bike lane" in kept and city_report.CHANGES_CUT not in kept
    cut = city_report.bare(_fit(tmp_path, monkeypatch, page, {}, len(parts) + 1))
    assert "made-up bike lane" not in cut
    line = closing.search(cut)
    assert line and city_report.CHANGES_CUT in line.group()
    # The risky list itself cut: its notes go with it, and the pointer too.
    gone = _fit(tmp_path, monkeypatch, page, {"risk": 99}, len(parts) - 1)
    assert "risk" not in city_report.filled(gone)
    assert city_report.CHANGES_CUT not in city_report.bare(gone)
    # No note in the risky list: nothing cut, no pointer.
    unnoted = _labelled(tmp_path / "unnoted", noted=False)
    assert "changes" not in city_report.filled(unnoted)
    bare = city_report.bare(_fit(tmp_path, monkeypatch, unnoted, {}, len(parts)))
    assert city_report.CHANGES_CUT not in bare
    # Other pages are unmarked: the note always stands there.
    held = F.facts(_city(tmp_path / "staff"))
    held["modelled_risk"][0]["change_note"] = RISKY_NOTE
    facts = city_report.Facts(held)
    risky = city_report._risk(facts, {})
    assert "made-up bike lane" in risky and "<!--" not in risky
