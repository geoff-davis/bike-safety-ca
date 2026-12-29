"""Redrawing every city (``site/redraw.py``), with made-up cities and no model or browser."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from bike_safety_ca.site import build, publishable
from bike_safety_ca.site.redraw import BEGUN, EMBEDDED, MAP, WALKING_MAP, Redraw, differences, main

NEW = "2027-01-05"


def _map(crashes: int = 3, ranked: int = 1, look: str = "old") -> str:
    held: dict[str, object] = dict.fromkeys(EMBEDDED)
    held["DATA"] = [{"i": i} for i in range(crashes)]
    held["RANKED"] = [{"c": i + 1, "lat": 37.5, "lon": -122.0} for i in range(ranked)]
    return "".join(f"const {k}={json.dumps(v)};\n" for k, v in held.items()) + f"// {look}\n"


@pytest.fixture
def place(tmp_path: Path) -> Path:
    """A checkout with two cities, their output folders and crash tables."""
    lines = ["# kept", "cities:"]
    for city in ("alpha", "beta"):
        folder = tmp_path / "output" / f"{city}_r3_watch_2026-12-25c"
        (folder / "ranking").mkdir(parents=True)
        (folder / "ranking" / "intersection_ranking.csv").write_text("intersection\nA / B\n")
        (folder / MAP).write_text(_map())
        (folder / "crash_movement_map.pdf").write_text("old")
        (tmp_path / "data" / "processed" / city).mkdir(parents=True)
        lines += [f"  - id: {city}", f"    name: {city.title()}", f"    config: ../config/{city}.yaml",
                  f"    folder: output/{folder.name}"]  # fmt: skip
    (tmp_path / "site").mkdir()
    (tmp_path / "site" / "cities.yaml").write_text("\n".join(lines) + "\n")
    return tmp_path


class Fake(Redraw):
    """Stands in for the programs a redraw runs."""

    fail = ""
    text = _map(look="new")
    reports: tuple[str, ...] = ()

    def run(self, args, log) -> bool:
        said = [str(a) for a in args]
        self.ran = [*getattr(self, "ran", []), said]
        if "bike_safety_ca.checks.rough_change" in said:
            foot = "_walking" if "--walking" in said else ""
            (Path(said[said.index("--out") + 1]) / f"rough_change{foot}.json").write_text("{}")
        if "bike_safety_ca.report" in said:
            out = Path(said[said.index("--out") + 1])
            if self.fail and out.name.startswith(self.fail):
                return False
            (out / (WALKING_MAP if "--walking" in said else MAP)).write_text(self.text)
            (out / "crash_movement_map.pdf").write_text("new")
        if "bike_safety_ca.site" in said:
            out = Path(said[said.index("--out") + 1])
            (out / "alpha" / "report").mkdir(parents=True)
            (out / "index.html").write_text("x")
            if "--reports" in said or self.reports:
                (out / "alpha" / "report" / "index.html").write_text("x")
        return True


def test_the_maps_are_drawn_into_new_folders_and_a_finished_city_is_skipped(place: Path) -> None:
    old = place / "output" / "beta_r3_watch_2026-12-25c"
    before = {p: p.read_bytes() for p in old.rglob("*") if p.is_file()}
    first = Fake(place, place, NEW)
    first.fail = "beta"
    with pytest.raises(SystemExit, match="beta: report failed"):
        first.maps(1)
    with pytest.raises(SystemExit, match="not redrawn yet: beta"):
        first.compare()
    again = Fake(place, place, NEW)
    assert again.maps(1) == "1 cities redrawn, 1 already done"
    assert not any("alpha" in a for run in again.ran for a in run)
    new = again.new("beta")
    assert new.name == f"beta_r3_watch_{NEW}"
    assert (new / "ranking" / "intersection_ranking.csv").exists()
    assert (new / MAP).read_text().endswith("// new\n")
    assert {p: p.read_bytes() for p in old.rglob("*") if p.is_file()} == before
    # The model is never run: only the street notes and the report.
    assert {r[1] for r in again.ran} == {"bike_safety_ca.model.street_note", "bike_safety_ca.report"}  # fmt: skip


def test_a_city_with_a_walking_map_has_both_drawn_each_naming_the_other(place: Path) -> None:
    old = place / "output" / "beta_r3_watch_2026-12-25c"
    (old / WALKING_MAP).write_text(_map())
    (old / "ranking" / "intersection_ranking_walking.csv").write_text("intersection\nA / B\n")
    for name in ("rough_change.json", "rough_change_walking.json"):
        (old / name).write_text("{}")
    redraw = Fake(place, place, NEW)
    redraw.maps(1)
    folder = redraw.new("beta") / "ranking"
    pair = [str(folder / f"intersection_ranking{x}.csv") for x in ("", "_walking")]
    reports = [r for r in redraw.ran if r[1] == "bike_safety_ca.report" and str(folder.parent) in r]
    drawn = {
        "--walking" in r: [r[r.index(o) + 1] for o in ("--ranking", "--other-ranking")]
        for r in reports
    }
    assert drawn == {False: pair, True: pair[::-1]} and len(reports) == 2
    assert not any("--other-ranking" in r for r in redraw.ran if r not in reports)
    # Its changed corners are found for people walking too, before either map is drawn.
    beta = [r for r in redraw.ran if str(folder.parent) in r]
    checks = [r for r in beta if r[1] == "bike_safety_ca.checks.rough_change"]
    assert ["--walking" in r for r in checks] == [False, True]
    assert max(map(beta.index, checks)) < min(map(beta.index, reports))
    assert (redraw.new("beta") / WALKING_MAP).read_text().endswith("// new\n")
    redraw.compare()
    (redraw.new("beta") / WALKING_MAP).write_text(_map(crashes=4))
    assert differences(old, redraw.new("beta"))[0] == ["walking DATA"]


def test_a_walking_map_without_a_ranking_is_drawn_again_without_one(place: Path) -> None:
    (place / "output" / "beta_r3_watch_2026-12-25c" / WALKING_MAP).write_text(_map())
    redraw = Fake(place, place, NEW)
    redraw.maps(1)
    folder = str(redraw.new("beta"))
    first, second = [r for r in redraw.ran if r[1] == "bike_safety_ca.report" and folder in r]
    assert "--other-unranked" in first and "--other-ranking" not in first
    assert "--walking" in second and "--ranking" not in second and "--other-ranking" in second


def test_a_folder_it_did_not_begin_is_never_written_over(place: Path) -> None:
    there = place / "output" / f"beta_r3_watch_{NEW}"
    there.mkdir()
    (there / "mine.txt").write_text("keep")
    with pytest.raises(SystemExit, match="is there already"):
        Fake(place, place, NEW).maps(1)
    assert [p.name for p in there.iterdir()] == ["mine.txt"]
    assert not (place / "output" / f"alpha_r3_watch_{NEW}").exists()
    with pytest.raises(SystemExit, match="already of 2026-12-25c"):
        Fake(place, place, "2026-12-25c").maps(1)
    with pytest.raises(SystemExit, match="DATE is a day"):
        Fake(place, place, "tomorrow")
    with pytest.raises(SystemExit, match="gamma"):
        Fake(place, place, NEW, ["gamma"])


def test_a_planned_folder_that_someone_else_makes_is_left_alone(place: Path) -> None:
    # The first run fails before it makes alpha's folder; another program then makes one.
    tables = place / "data" / "processed" / "alpha"
    tables.rename(tables.with_name("away"))
    with pytest.raises(SystemExit, match="alpha: no processed folder"):
        Fake(place, place, NEW).maps(1)
    tables.with_name("away").rename(tables)
    there = place / "output" / f"alpha_r3_watch_{NEW}"
    there.mkdir()
    (there / "mine.txt").write_text("keep")
    for begun in (None, "another folder"):  # a mark that names another folder is not ours
        if begun:
            (there / BEGUN).write_text(begun)
        with pytest.raises(SystemExit, match="not from an unfinished redraw"):
            Fake(place, place, NEW).maps(1)
        assert (there / "mine.txt").read_text() == "keep"


def test_a_finished_city_begun_again_is_not_finished_until_it_is(place: Path) -> None:
    first = Fake(place, place, NEW, ["alpha"])
    first.maps(1)
    new = first.new("alpha")
    new.rename(new.with_name("aside"))
    again = Fake(place, place, NEW, ["alpha"])
    again.fail = "alpha"
    with pytest.raises(SystemExit, match="report failed"):
        again.maps(1)
    with pytest.raises(SystemExit, match="not redrawn yet: alpha"):
        again.compare()
    last = Fake(place, place, NEW, ["alpha"])
    assert last.maps(1) == "1 cities redrawn, 0 already done"
    assert (new / MAP).exists() and not (new / BEGUN).exists()


def test_a_city_named_twice_is_drawn_once(place: Path) -> None:
    redraw = Fake(place, place, NEW, ["alpha", "alpha"])
    assert redraw.maps(4) == "1 cities redrawn, 0 already done"
    assert not (redraw.new("alpha") / BEGUN).exists()
    assert "1 cities, 3 crashes" in redraw.compare()


def test_a_folder_changed_since_it_was_compared_is_not_put_on_the_site(place: Path) -> None:
    listed = place / "site" / "cities.yaml"
    before = listed.read_text()
    redraw = Fake(place, place, NEW)
    redraw.maps(1)
    redraw.compare()
    (redraw.new("beta") / "extra.csv").write_text("x")
    for _ in range(2):  # and it does not pass the second time either
        with pytest.raises(SystemExit):
            Fake(place, place, NEW).configure()
        assert listed.read_text() == before
    # A failed comparison takes back the one before it.
    (redraw.new("beta") / "extra.csv").unlink()
    redraw.compare()
    (redraw.new("beta") / "extra.csv").write_text("x")
    with pytest.raises(SystemExit, match="extra.csv"):
        redraw.compare()
    with pytest.raises(SystemExit, match="compare step"):
        Fake(place, place, NEW).configure()
    # What was allowed then is allowed now.
    redraw.compare(["beta:extra.csv(new-only)"])
    assert Fake(place, place, NEW).configure().startswith("2 folders")


def test_a_difference_stops_the_redraw_unless_it_is_named(place: Path) -> None:
    redraw = Fake(place, place, NEW)
    redraw.text = _map(crashes=2)
    redraw.maps(2)
    (redraw.new("beta") / "extra.csv").write_text("x")
    with pytest.raises(SystemExit) as stop:
        redraw.compare(["alpha:DATA"])
    assert "beta:DATA" in str(stop.value) and "beta:extra.csv(new-only)" in str(stop.value)
    assert "alpha:DATA" not in str(stop.value)
    with pytest.raises(SystemExit, match="compare step"):
        redraw.configure()
    said = redraw.compare(["all:DATA", "beta:extra.csv(new-only)"])
    assert "2 cities, 6 crashes" in said and "but for alpha:DATA" in said


def test_differences_are_of_the_data_and_not_of_the_look(place: Path) -> None:
    a = place / "output" / "alpha_r3_watch_2026-12-25c"
    b = place / "output" / "beta_r3_watch_2026-12-25c"
    (b / MAP).write_text(_map(look="new"))
    (b / "crash_movement_map.pdf").write_text("new")
    (b / "report.log").write_text("x")
    assert differences(a, b) == ([], 3)
    (b / MAP).write_text(_map(ranked=2))
    (b / "ranking" / "intersection_ranking.csv").write_text("intersection\nC / D\n")
    assert differences(a, b) == (["ranking/intersection_ranking.csv", "RANKED"], 3)
    (b / MAP).write_text("no data")
    with pytest.raises(SystemExit, match="has no DATA"):
        differences(a, b)


def test_only_the_folders_change_in_the_site_s_list(place: Path) -> None:
    listed = place / "site" / "cities.yaml"
    before = listed.read_text()
    redraw = Fake(place, place, NEW, ["beta"])
    redraw.maps(1)
    redraw.compare()
    redraw.configure()
    want = before.replace("beta_r3_watch_2026-12-25c", f"beta_r3_watch_{NEW}")
    assert listed.read_text() == want != before
    # Run alone afterwards, a step still knows both folders, and this one changes nothing.
    later = Fake(place, place, NEW)
    assert later.ids == ["beta"]
    assert later.old("beta").name == "beta_r3_watch_2026-12-25c"
    assert later.configure().startswith("0 folders")
    assert listed.read_text() == want


def test_the_site_and_the_private_reports_are_kept_apart(place: Path) -> None:
    redraw = Fake(place, place, NEW)
    assert "no report files" in redraw.site()
    assert "private" in redraw.site(reports=True)
    publishable.main([str(redraw.out / "site")])
    with pytest.raises(SystemExit, match="alpha/report/index.html"):
        publishable.main([str(redraw.out / "reports_private")])
    with pytest.raises(SystemExit, match="not a site build"):
        publishable.main([str(place)])
    bad = Fake(place, place, "2027-01-06")
    bad.reports = ("x",)
    with pytest.raises(SystemExit, match="1 report files"):
        bad.site()


def test_no_upload_is_made_before_the_check() -> None:
    lines = (Path(__file__).parents[1] / "Makefile").read_text().splitlines()
    uploads = [i for i, line in enumerate(lines) if "pages deploy" in line]
    assert len(uploads) == 2
    assert all("bike_safety_ca.site.publishable $(SITE)" in lines[i - 2] for i in uploads)
    assert all("bike_safety_ca.site.upload $(SITE) $(UPLOAD)" in lines[i - 1] for i in uploads)
    assert all("pages deploy $(UPLOAD) " in lines[i] for i in uploads)


def test_the_page_pairs_every_picture(place: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    def thumbnail(page: Path, target: Path, view: str = "", size: str = "") -> bool:
        target.write_text(f"{page.parent.name} {view} {size}")
        return True

    monkeypatch.setattr(build, "thumbnail", thumbnail)
    redraw = Fake(place, place, NEW, ["alpha"])
    redraw.maps(1)
    assert "18 pairs" in redraw.page(2)  # three views, two windows, three zooms
    shots = redraw.out / "before-and-after"
    text = (redraw.out / "before-and-after.html").read_text()
    assert len(list(shots.iterdir())) == 36
    assert all(f'src="before-and-after/{p.name}"' in text for p in shots.iterdir())
    close = "alpha-risk-phone-15-{}.png"
    for side, date in (("before", "2026-12-25c"), ("after", NEW)):
        assert (shots / close.format(side)).read_text() == (
            f"alpha_r3_watch_{date} ?view=risk#37.5,-122.0,15 390,844"
        )


def test_the_steps_run_in_order_and_are_summed_up(
    place: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.chdir(place)
    monkeypatch.setattr("bike_safety_ca.site.redraw.Redraw", Fake)
    main(["config", "maps", "compare", "--date", NEW, "--root", str(place)])
    said = (place / "output" / f"redraw_{NEW}" / "summary.txt").read_text().splitlines()
    assert [x.split(":")[0] for x in said] == ["maps", "compare", "config"]
    # A step run again later takes its own line's place.
    main(["config", "--date", NEW, "--root", str(place)])
    again = (place / "output" / f"redraw_{NEW}" / "summary.txt").read_text().splitlines()
    assert again[:2] == said[:2] and again[2].startswith("config: 0 folders")
    with pytest.raises(SystemExit):
        main(["publish", "--date", NEW])
