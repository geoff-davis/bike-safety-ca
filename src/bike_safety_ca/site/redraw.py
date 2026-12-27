"""Redraw every city on the site with the code as it is now, and show what changed.

    make redraw [DATE=2027-01-05] [CITIES="berkeley oakland"] [STEPS="maps compare"]

For a change to how the maps or reports look. The rankings are not fitted again: each
city's folder in ``site/cities.yaml`` is copied to one named for the date, and its maps
and PDFs are made again there from the ranking and the crash tables it was made from.
The steps, in order, each of which can be run alone (``STEPS``):

``maps``      the new folders, several cities at a time; an existing folder is never
              written over, and a city already finished under this date is skipped
``compare``   the crashes, rankings, lists and data files of the new folders against the
              old ones; stops on any difference that ``--allow`` does not name
``config``    the new folders written into ``site/cities.yaml``, not committed
``pictures``  the how-to guide's pictures, retaken into ``site/images/how-to``,
              before the site that shows them is built
``site``      the public site, built with its own checks into the redraw's folder
``reports``   the city reports and decks, into a private folder there
``page``      a page of before-and-after pictures

Everything it keeps besides the city folders is in ``output/redraw_<date>/``. It never
commits, uploads or publishes.
"""

from __future__ import annotations

import argparse
import datetime
import filecmp
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from collections.abc import Callable, Iterable, Sequence
from concurrent.futures import ThreadPoolExecutor
from html import escape
from pathlib import Path
from typing import Any

import yaml

from bike_safety_ca.checks.calibration import processed_folder
from bike_safety_ca.site import build
from bike_safety_ca.site.publishable import private_files

MAP = "crash_movement_map.html"
# A city with a walking map has both, each drawn from its own ranking and naming the other's.
WALKING_MAP = "walking_map.html"
WALKING_RANKING = "intersection_ranking_walking.csv"
# In a new folder until it is finished: only a folder with it, naming that folder, is this
# command's to clear away and begin again.
BEGUN = ".redraw-begun"
DATE = re.compile(r"\d{4}-\d{2}-\d{2}[a-z]?$")
# Made again in the new folder, so not copied from the old one.
REMADE = ("*.log", "unusual_list*", "top_corners*", "*.pdf", "rough_change.json", "rough_change_walking.json",
          "corner_states.json", "street_notes.json", BEGUN, MAP, WALKING_MAP)  # fmt: skip
# The crash map's own data, by the names its script gives them.
EMBEDDED = ("DATA", "SITES", "RANKED", "UNUSUAL", "CHANGED", "KINDS", "STUDY", "CIRCLES")
# The cities pictured: the largest, a dense one, a small one and a spread-out one.
PICTURED = ("san-francisco", "berkeley", "los-altos", "oakland")
VIEWS = {"crashes": "Crashes", "risk": "Risky", "unusual": "Stand-out"}
ZOOMS = (13, 15)  # after the map's opening view
WINDOWS = {"phone": "390,844", "desktop": "1200,800"}


class Redraw:
    """One redraw: the checkout (``repo``) whose code and ``cities.yaml`` are used, the
    folder ``root`` that output/ and data/ are in, its date and its cities."""

    def __init__(self, repo: Path, root: Path, date: str, cities: Sequence[str] = ()) -> None:
        if not DATE.fullmatch(date):
            raise SystemExit(f"DATE is a day and perhaps a letter, like 2027-01-05b: not {date}")
        self.repo, self.root, self.date = repo, root, date
        self.config = repo / "site" / "cities.yaml"
        self.out = root / "output" / f"redraw_{date}"
        self.entries: dict[str, dict[str, Any]] = {
            c["id"]: c for c in yaml.safe_load(self.config.read_text())["cities"]
        }
        if unknown := [c for c in cities if c not in self.entries]:
            raise SystemExit(f"not in {self.config}: {', '.join(unknown)}")
        # The folders compared are kept from the first run, since ``config`` then points
        # cities.yaml at the new ones.
        self.folders: dict[str, list[str]] = {}
        if self._state.exists():
            self.folders = json.loads(self._state.read_text())
        self.ids = list(dict.fromkeys(cities)) or list(self.folders) or list(self.entries)

    @property
    def _state(self) -> Path:
        return self.out / "folders.json"

    def old(self, city: str) -> Path:
        return self.root / self._pair(city)[0]

    def new(self, city: str) -> Path:
        return self.root / self._pair(city)[1]

    def _pair(self, city: str) -> list[str]:
        if city not in self.folders:
            raise SystemExit(f"{city} has not been redrawn as {self.date}: run the maps step first")
        return self.folders[city]

    def _done(self, city: str) -> Path:
        return self.out / "done" / city

    def _is_done(self, city: str) -> bool:
        new = self.new(city)
        return new.is_dir() and not (new / BEGUN).exists() and self._done(city).exists()

    def _finished(self) -> None:
        if left := [c for c in self.ids if not self._is_done(c)]:
            raise SystemExit(f"not redrawn yet: {', '.join(left)}. Run the maps step again.")

    def notes(self) -> dict[str, str]:
        """What each step last said, by step, in the steps' order (``summary.txt``)."""
        file = self.out / "summary.txt"
        lines = file.read_text().splitlines() if file.exists() else []
        held = {line.split(":")[0]: line for line in lines}
        return {step: held[step] for step in STEPS if step in held}

    def note(self, step: str, said: str) -> None:
        print(f"{step}: {said}", flush=True)
        self.out.mkdir(parents=True, exist_ok=True)
        held = self.notes() | {step: f"{step}: {said}"}
        (self.out / "summary.txt").write_text("".join(f"{held[x]}\n" for x in STEPS if x in held))

    # The steps.

    def maps(self, workers: int) -> str:
        started = dict(self.folders)
        for city in self.ids:
            if city in started:
                continue
            old = self.entries[city]["folder"]
            new = DATE.sub(self.date, old)
            if new == old:
                raise SystemExit(f"{city}: {old} is already of {self.date}, or has no date. Give another DATE.")  # fmt: skip
            if (self.root / new).exists():
                raise SystemExit(f"{city}: {new} is there already. Give another DATE.")
            self.folders[city] = [old, new]
        self.out.mkdir(parents=True, exist_ok=True)
        self._state.write_text(json.dumps(self.folders, indent=1))
        todo = [c for c in self.ids if not self._is_done(c)]
        with ThreadPoolExecutor(workers) as pool:
            failed = [f for f in pool.map(self._city, todo) if f]
        if failed:
            raise SystemExit("not redrawn:\n  " + "\n  ".join(failed))
        return f"{len(todo)} cities redrawn, {len(self.ids) - len(todo)} already done"

    def _city(self, city: str) -> str:
        """Redraws one city; what went wrong, or nothing."""
        old, new, entry = self.old(city), self.new(city), self.entries[city]
        try:
            tables = processed_folder(old, self.root / "data" / "processed")
            if new.exists():
                begun = new / BEGUN
                if not begun.is_file() or begun.read_text() != new.name:
                    return f"{city}: {new} is there already, and not from an unfinished redraw"
                shutil.rmtree(new)
            self._done(city).unlink(missing_ok=True)  # of a folder that has since gone
            new.mkdir()  # fails if another program has just made it
            (new / BEGUN).write_text(new.name)
            shutil.copytree(old, new, ignore=shutil.ignore_patterns(*REMADE), dirs_exist_ok=True)
        except OSError as e:
            return f"{city}: {e}"
        given = ["--config", self.config.parent / entry["config"], "--processed", tables]
        crashes = ["--crashes", tables / "crashes",
                   "--ranking", new / "ranking" / "intersection_ranking.csv"]  # fmt: skip
        routes = [a for r in entry.get("routes") or [] for a in ("--routes", self.root / r)]
        steps: list[tuple[str, list[object]]] = []
        if (old / "rough_change.json").exists():
            steps.append(("checks.rough_change", [*given, "--out", new]))
        steps.append(("model.street_note", [*given, *crashes]))
        report = [*given, *crashes, "--out", new, "--pdf", *routes]
        if (old / WALKING_MAP).exists():
            biking, walking = crashes[-1], new / "ranking" / WALKING_RANKING
            # A city with too few pedestrian crashes to rank has a walking map all the same.
            ranked = walking.is_file()
            if ranked and (old / "rough_change.json").exists():
                steps.append(("checks.rough_change", ["--walking", *given, "--out", new]))
            report += ["--other-ranking", walking] if ranked else ["--other-unranked"]
        steps.append(("report", report))
        if (old / WALKING_MAP).exists():
            steps.append(("report", ["map", "--walking", *given, *crashes[:2],
                                     *(["--ranking", walking] if ranked else []),
                                     "--other-ranking", biking, "--out", new]))  # fmt: skip
        for module, args in steps:
            foot = "-walking" if "--walking" in args else ""
            log = self.out / "logs" / f"{city}-{module}{foot}.log"
            if not self.run(["-m", f"bike_safety_ca.{module}", *args], log):
                return f"{city}: {module} failed, see {log}"
        self._done(city).parent.mkdir(parents=True, exist_ok=True)
        (new / BEGUN).unlink()
        self._done(city).touch()
        print(f"  {city}: {new.name}", flush=True)
        return ""

    def run(self, args: Iterable[object], log: Path) -> bool:
        """Runs Python with ``args`` in the checkout, its output in ``log``."""
        log.parent.mkdir(parents=True, exist_ok=True)
        with log.open("w") as out:
            done = subprocess.run(
                [sys.executable, *map(str, args)],
                cwd=self.repo, stdin=subprocess.DEVNULL, stdout=out, stderr=subprocess.STDOUT, check=False,
            )  # fmt: skip
        return done.returncode == 0

    @property
    def _compared(self) -> Path:
        return self.out / "compared.json"

    def compare(self, allowed: Iterable[str] = ()) -> str:
        """Compares the cities, and keeps which passed and with what allowed."""
        allowed = sorted(set(allowed))
        said = self._same(allowed)
        self._compared.write_text(json.dumps({"cities": self.ids, "allowed": allowed}))
        return said

    def _same(self, allowed: Iterable[str]) -> str:
        """The comparison itself. Until it passes, no earlier one counts (``configure``)."""
        self._compared.unlink(missing_ok=True)
        self._finished()
        known = set(allowed)
        found: list[str] = []
        expected: list[str] = []
        crashes = 0
        for city in self.ids:
            differ, n = differences(self.old(city), self.new(city))
            crashes += n
            for what in differ:
                ok = f"{city}:{what}" in known or f"all:{what}" in known
                (expected if ok else found).append(f"{city}:{what}")
        if found:
            raise SystemExit(
                "the new folders differ from the old in more than how they look:\n  "
                + "\n  ".join(found)
                + "\nIf a difference is meant, name it: ALLOW=" + f'"{found[0]}"'
            )  # fmt: skip
        return (
            f"{len(self.ids)} cities, {crashes:,} crashes: crashes, rankings, lists and data"
            f" files the same{' but for ' + ', '.join(expected) if expected else ''}"
        )

    def configure(self) -> str:
        self._finished()
        passed = json.loads(self._compared.read_text()) if self._compared.exists() else {}
        if set(self.ids) - set(passed.get("cities", [])):
            raise SystemExit("run the compare step on these cities first")
        # Compared again, since a folder may have changed since then.
        self._same(passed["allowed"])
        self._compared.write_text(json.dumps(passed))
        text, changed = self.config.read_text(), 0
        for city in self.ids:
            old, new = self._pair(city)
            if self.entries[city]["folder"] == new:
                continue
            line = re.compile(rf"^(\s+folder: ){re.escape(old)}$", re.M)
            text, n = line.subn(lambda m, new=new: m[1] + new, text)  # type: ignore[misc]
            if n != 1:
                raise SystemExit(f"{city}: {old} is on {n} lines of {self.config}, not one")
            changed += 1
        self.config.write_text(text)
        return f"{changed} folders changed in {self.config}, not committed"

    def site(self, reports: bool = False) -> str:
        name = "reports_private" if reports else "site"
        out, log = self.out / name, self.out / "logs" / f"{name}.log"
        args = ["-m", "bike_safety_ca.site", "--config", self.config, "--root", self.root,
                "--out", out, *(["--reports"] if reports else [])]  # fmt: skip
        if not self.run(args, log):
            raise SystemExit(f"the site build failed, see {log}")
        held = private_files(out)
        if bool(held) != reports:
            raise SystemExit(f"{out}: {len(held)} report files")
        return f"{out}{', private: not for upload' if reports else ', no report files in it'}"

    def pictures(self) -> str:
        log = self.out / "logs" / "pictures.log"
        if not self.run([self.repo / "scripts" / "guide_screenshots.py"], log):
            raise SystemExit(f"the guide's pictures failed, see {log}")
        return f"the guide's pictures retaken, not committed; what they show: {log}"

    def page(self, workers: int) -> str:
        self._finished()
        shots = self.out / "before-and-after"
        shots.mkdir(exist_ok=True)
        cities = [c for c in PICTURED if c in self.ids] or self.ids[:4]
        jobs: list[Callable[[], str]] = []
        rows: list[tuple[str, str]] = []
        for city in cities:
            here = centre(self.new(city) / MAP)
            for view, label in VIEWS.items():
                for window, size in WINDOWS.items():
                    for zoom in (None, *ZOOMS):
                        name = f"{city}-{view}-{window}-{zoom or 'opening'}"
                        address = f"?view={view}" + (f"#{here[0]},{here[1]},{zoom}" if zoom else "")
                        for side, folder in (("before", self.old(city)), ("after", self.new(city))):
                            target = shots / f"{name}-{side}.png"
                            jobs.append(_shot(folder / MAP, target, address, size))
                        title = f"{self.entries[city]['name']}, {label}, {window}, "
                        rows.append(
                            (title + (f"zoom {zoom}" if zoom else "opening view"), name + "-{}.png")
                        )
        listed = [c for c in cities if self.entries[c].get("report")][:1]
        for city in listed:
            jobs.append(lambda city=city: self._report_map(city, shots))  # type: ignore[misc]
            title = f"{self.entries[city]['name']}, the map at the top of its report"
            rows.append((title, f"{city}-report-{{}}.webp"))
        with ThreadPoolExecutor(workers) as pool:
            missing = [m for m in pool.map(lambda job: job(), jobs) if m]
        if missing:
            raise SystemExit("no picture of " + ", ".join(missing) + "; is Chrome installed?")
        target = self.out / "before-and-after.html"
        target.write_text(before_and_after(self.date, rows))
        return f"{target}, {len(rows)} pairs"

    def _report_map(self, city: str, shots: Path) -> str:
        """The picture at the top of a report, drawn from the old map and the new."""
        from bike_safety_ca.actions import facts

        site = build.load(self.config, self.root)
        one = next(c for c in site.cities if c.id == city)
        held = facts.facts(
            one,
            changes=facts.street_changes(site.changes, city),
            local=facts.local_facilities(site.local, city),
        )
        for side, folder in (("before", self.old(city)), ("after", self.new(city))):
            with tempfile.TemporaryDirectory() as copy:  # small_map writes beside the page
                page = Path(shutil.copy(folder / MAP, copy))
                if not build.report_picture(page, shots / f"{city}-report-{side}.webp", held):
                    return f"{city} report"
        return ""


def _shot(page: Path, target: Path, view: str, size: str) -> Callable[[], str]:
    return lambda: "" if build.thumbnail(page, target, view, size) else target.name


def embedded(page: Path) -> dict[str, Any]:
    """The data in a crash map's script (``EMBEDDED``)."""
    text, found = page.read_text(), {}
    for name in EMBEDDED:
        at = re.search(rf"\b(?:const |,){name}\s*=\s*", text)
        if at is None:
            raise SystemExit(f"{page} has no {name}: is it a crash map?")
        found[name] = json.JSONDecoder().raw_decode(text[at.end() :])[0]
    return found


def centre(page: Path) -> tuple[float, float]:
    """The city's first risky corner, which the closer pictures are centred on."""
    first = embedded(page)["RANKED"][0]
    return first["lat"], first["lon"]


def differences(old: Path, new: Path) -> tuple[list[str], int]:
    """What differs between a city's two folders besides how its pages and PDFs look, and
    the number of crashes on the old map: a file only one has, a data file, or a part of
    the map's data (``EMBEDDED``). Logs are left out."""
    a, b = ({str(p.relative_to(f)) for p in f.rglob("*") if p.is_file() and p.suffix != ".log"} for f in (old, new))  # fmt: skip
    found = [f"{name}({'old' if name in a else 'new'}-only)" for name in sorted(a ^ b)]
    found += [
        name
        for name in sorted(a & b)
        if not name.endswith((".pdf", ".html"))
        and not filecmp.cmp(old / name, new / name, shallow=False)
    ]
    if MAP in a ^ b or MAP not in a:
        return found, 0
    was, now = embedded(old / MAP), embedded(new / MAP)
    found += [name for name in EMBEDDED if was[name] != now[name]]
    if (old / WALKING_MAP).exists() and (new / WALKING_MAP).exists():
        on_foot = embedded(old / WALKING_MAP), embedded(new / WALKING_MAP)
        found += [f"walking {name}" for name in EMBEDDED if on_foot[0][name] != on_foot[1][name]]
    return found, len(was["DATA"])


def before_and_after(date: str, rows: Sequence[tuple[str, str]]) -> str:
    """The page of pairs, from pictures in ``before-and-after/`` beside it."""
    pairs = "\n".join(
        f"<section><h2>{escape(title)}</h2>"
        + "".join(
            f'<figure><img src="before-and-after/{name.format(side)}" alt="{escape(title)}, {side}"'
            f' loading="lazy"><figcaption>{side.capitalize()}</figcaption></figure>'
            for side in ("before", "after")
        )
        + "</section>"
        for title, name in rows
    )
    return (
        '<!doctype html><html lang="en"><head><meta charset="utf-8">'
        f"<title>Redraw {date}: before and after</title><style>"
        "body{font:16px/1.5 system-ui,sans-serif;margin:2rem;color:#14202b}h2{font-size:1rem;margin:2rem 0 .5rem}"
        "section{display:flex;flex-wrap:wrap;gap:1rem}section h2{flex:0 0 100%}figure{margin:0;flex:0 1 auto;max-width:calc(50% - 1rem)}"
        "img{max-width:100%;max-height:85vh;border:1px solid #ccd}</style></head><body>"
        f"<h1>Redraw {date}: before and after</h1>\n{pairs}\n"
        f"<p>{escape(build.CRASH_CREDIT)}</p></body></html>\n"
    )


STEPS = ("maps", "compare", "config", "pictures", "site", "reports", "page")


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument("steps", nargs="*", metavar="STEP", help=f"of {', '.join(STEPS)}; all if none")  # fmt: skip
    parser.add_argument("--root", type=Path, default=Path("."), help="where output/ and data/ are")
    parser.add_argument("--date", default=datetime.date.today().isoformat())
    parser.add_argument("--cities", nargs="+", default=[], metavar="ID")
    parser.add_argument("--allow", nargs="+", default=[], metavar="CITY:WHAT", help="differences expected, as compare names them; all:WHAT for every city")  # fmt: skip
    parser.add_argument("--workers", type=int, default=min(8, max(1, (os.cpu_count() or 1) // 2)))
    args = parser.parse_args(argv)
    if unknown := [s for s in args.steps if s not in STEPS]:
        parser.error(f"no such step: {', '.join(unknown)}")
    wanted = [s for s in STEPS if s in args.steps or not args.steps]
    redraw = Redraw(Path.cwd(), args.root.resolve(), args.date, args.cities)
    do: dict[str, Callable[[], str]] = {
        "maps": lambda: redraw.maps(args.workers),
        "compare": lambda: redraw.compare(args.allow),
        "config": redraw.configure,
        "site": redraw.site,
        "reports": lambda: redraw.site(reports=True),
        "pictures": redraw.pictures,
        "page": lambda: redraw.page(args.workers),
    }
    for step in wanted:
        print(f"{step} ...", flush=True)
        redraw.note(step, do[step]())
    left = [x for x in STEPS if x not in redraw.notes()]
    print("\n".join(["", f"The redraw of {args.date} so far:", *redraw.notes().values()]))
    print(f"Steps not run: {', '.join(left)}." if left else "Every step is done.")
    print("Left for you: look at the pictures, then review, commit and publish as usual.")


if __name__ == "__main__":
    main()
