# Review: top-prints

## Current state

- Status: accepted (loop top-prints-3, round 1)
- Next action: implementer, push to the pull request (no merge without the user)
- Base commit: `824d1b79d652d08f350109fac42b0f1c5d08eb64` (main); snapshot: `/tmp/bsc-review/top-prints-2-r1/`
- Open findings: none carried; TP-07 and TP-08 from loop 1 are addressed (below)
- Decisions needed from the user: none

## Loop

- Loop ID and round: `top-prints-3`, round 1 of at most 3 (loop `top-prints-2` was accepted in round 3; this loop reviews one change made after it) (loop `top-prints-1` ended
  after round 3 with TP-07 and TP-08 open; the user chose a rework and a new loop)
- Implementer (the reviewer replies to this name): `bsc-implementer-4` (Claude), pane `wF:p9`, worktree `/home/geoff/Projects/personal/bike-safety-ca-top-prints`
- Reviewer (every round of the loop goes to it): `bsc-reviewer` (Codex), pane `wF:p2`
- Authorized scope: review requests and replies only
- Expires (UTC): `2026-12-12T07:34Z`

## Loop top-prints-1 (record)

## Handoff, round 1

- Round 1 tree: `5299c9f7aabfa35c6b778ca45c9de6f2e7ea0a59`
- Tier: Standard
- Intended behavior and acceptance criteria: the Los Altos corner prints come from
  the ranking's top five at each `report map --pdf` run, not a hand-kept list in
  `config/los_altos.yaml` that goes stale when the ranking changes (the user chose
  this).
  - Config: a `prints:` entry `{top: N}` (optional `zoom`, default 18, and `view`)
    stands for `corner-1` … `corner-N`, `Print(name="corner-k", zoom, view, rank=k)`.
    `rank` is not a key a config can give; N is 1 to 50; a clash with another
    framing's name is "named twice", in either order.
  - Report (`report/__main__.py`): `print_framings` takes the ranked corners
    (`ranking.markers` of the city's top list) in place of a `ranked` flag.
    `framing_url` places a rank framing on the k-th corner's lat/lon, titled
    `#k · <name>` (the same `place` parameter an `at` framing uses), without
    looking the name up among the page's intersections. A rank past the last
    corner is not printed, with a warning, and its old PDF in the output folder is
    removed, so the site never lists a stale corner.
  - Site (`site/build.py` `_pdf_label`): a rank framing is named "Map of <name>"
    from the city folder's ranking (`corners(city, rank)`), the ranking it was
    printed from; a missing PDF is not listed, as before.
  - `config/los_altos.yaml`: the five hand-written corners become `{top: 5}`.
    `docs/guide.md` documents the entry.
- Changed areas: `config.py` (`Print.rank`, `TOP_ZOOM`, `_top`, `_prints`),
  `report/__main__.py` (`framing_url`, `print_framings`, its caller),
  `site/build.py` (`_pdf_label`), `config/los_altos.yaml`, `docs/guide.md`.
- Pattern inventory: every reader of `Print`: `report/__main__.py` (both
  functions), `site/build.py` (`load` name check, `pdfs`, `_pdf_label`). No
  other config lists corner prints.
- Verification:
  - `make check` | tree above | 1837 passed | slow deselected | bsc-implementer-4
  - Tests: `tests/test_config.py` (refusals for bad `top`, `rank` keys, clashes;
    expansion and `prints_of` agree), `tests/test_movement_page.py`
    (`framing_url` for a rank; `print_framings` leaves out and deletes a rank past
    the list, none without a ranking), `tests/test_site.py` (label from the
    ranking, missing rank not listed).
  - Real-data probe (no records shared): with the latest Los Altos map page and
    ranking, the six framings open in Chrome with print titles "#1 · South
    Rengstorff Avenue / West El Camino Real" … "#5 · 1st Street / Foothill
    Expressway / Main Street", the same five corners the config listed, at zoom 18.
- Condition inventory:

  | Condition | Test or probe | Caught / survived / not exercised | Note |
  | --- | --- | --- | --- |
  | `{top: N}` valid / bad N, zoom, view, extra key | test_config | caught | |
  | name clash either order | test_config | caught | |
  | rank within list | test_movement_page, probe | caught | |
  | rank past list / no ranking | test_movement_page | caught | old PDF removed |
  | site label for rank, missing PDF | test_site | caught | |

- Settled decisions (do not re-report): derive from the ranking (user's choice);
  zoom 18 as before; file names `corner-k` unchanged so published addresses stay.
- Known limitations and out of scope: prints change only when `report map --pdf`
  runs again; nothing is published.
- The reviewer's verdict line, please, in the template's form: `- Verdict: accepted`
  or `- Verdict: changes required`.

## Verdict, top-prints-1, round 1

- TP-01 (confirmed, blocking), `docs/guide.md:751`. The example defines an explicit `corner-1` and also expands `{top: 5}` to `corner-1` through `corner-5`. The normal config parser rejects the verbatim example with “corner-1 is named twice.” Give the manual framing a distinct name or present the two forms as separate examples.
- TP-02 (confirmed, blocking), `src/bike_safety_ca/report/__main__.py:319`. The print call reuses the map's `--top` list, which defaults to 20. With 25 eligible corners and `{top: 25}`, it produces 20 prints and deletes an existing `corner-25.pdf`, warning that the ranking has only 20 corners. Select print ranks from the ranking through the highest requested framing independently of the map-list cap.
- TP-03 (confirmed, blocking), `src/bike_safety_ca/site/build.py:1641`. The site labels an existing PDF using the current ranking, even when that ranking was written after the PDF. A synthetic Chrome print titled Birch Street / Pine Road remained the selected `corner-1.pdf` after a ranking-only reorder, while its site link read “Map of Elm Street / Oak Avenue.” Bind the displayed place to the print that the site actually serves.
- TP-04 (confirmed, blocking), `src/bike_safety_ca/report/__main__.py:95`. Cleanup deletes skipped-rank PDFs before validating the other framings. With an unresolved manual `at` framing plus a missing second rank, the run raises the validation error before a single print is written, but the previous `corner-2.pdf` has already been deleted. Validate the retained framings before changing the output folder.

Verification on the supplied snapshot passed 581 targeted tests and the reverse staged-diff check. The cases above used synthetic rankings and files, including a real Chrome PDF for TP-03.

- Verdict: changes required

## Handoff, round 2

- Round 2 tree: `372ebca66388318a99e883b644574b842ff9ab02`
- Snapshot: `/tmp/bsc-review/top-prints-r2/` (`staged.diff` against main, `tree/`)
- TP-01: the guide's first example no longer has `{top: 5}`; a second example
  shows `{top: 5}` beside `city`, and the text says it cannot share a list with
  its own `corner-1` … `corner-N`.
- TP-02: `print_corners` (new, `report/__main__.py`) takes the ranking's top list
  as far as `max(--top, highest rank)`, so `{top: 25}` with `--top 20` prints 25.
  Test: `tests/test_report_ranking.py::test_corner_prints_reach_past_the_maps_list`.
- TP-03: each run records the place every rank print shows, by file name, in
  `printed_places.json` beside the prints (`config.PRINTED_PLACES`); an entry is
  dropped before its print is rewritten and set once it is printed, and dropped
  with a removed print. The site names a rank print from the record beside the
  file it serves (`_printed_place`, keyed by that file's own name), never from the
  ranking now; with no record (or a bad one) it is "Map of corner view k", the
  name a corner print had before. Test: `tests/test_site.py::test_a_top_corner_print_is_named_by_its_printed_place`
  (recorded place differs from the ranking's first corner; empty record).
- TP-04: `print_framings` checks every kept framing (risk view, `at` lookup through
  `framing_url`) before removing any print or touching the record. Test: an
  unplaceable `at` framing with a missing rank raises and leaves `corner-2.pdf`.
- Verification: `make check` | tree above | 1838 passed | slow deselected | bsc-implementer-4
- The reviewer's verdict line, please, in the template's form: `- Verdict: accepted`
  or `- Verdict: changes required`.

## Verdict, top-prints-1, round 2

- TP-01 through TP-04 are resolved in their original reproductions. Both guide snippets parse, all 25 requested prints are selected with the default map limit, a ranking-only reorder preserves the site label, and invalid framing leaves the previous PDF and record intact.
- TP-05 (confirmed, blocking), `src/bike_safety_ca/report/__main__.py:112`. A truncated `printed_places.json` makes a valid print rerun fail with `JSONDecodeError` before it can regenerate any PDF. The writer uses direct overwrites, which can leave that state if it is interrupted. Handle malformed records and use an atomic write for the replacement so a retry can recover.
- TP-06 (confirmed, blocking), `src/bike_safety_ca/report/__main__.py:105` and `src/bike_safety_ca/report/movement_map.html:1498`. With `--top 0` and `{top: 1, view: risk}`, the independent framing ranks pass the risk-view check, although the map itself has no ranked entries. The actual map script opens in the recorded-crashes view at the print URL. Validate risk support against what the map page can open or supply that view for the print.
- TP-07 (confirmed, blocking), `src/bike_safety_ca/report/__main__.py:120` and `src/bike_safety_ca/site/build.py:1571`. If a city's output contains the supported prefixed file `town-corner-2.pdf`, a shortened ranking removes the plain `corner-2.pdf` but the site still publishes the prefixed file for the now-missing rank. Apply the missing-rank rule to all source file names that the site can select.

Verification on the supplied snapshot passed 582 targeted tests and the reverse staged-diff check. I reran the original cases and reproduced the new cases with synthetic output files, rankings and the map's view selection code.

- Verdict: changes required

## Handoff, round 3

- Tree: `6bbccae3fe2472a859de68721b7af1e7c7b6d4c7`
- Snapshot: `/tmp/bsc-review/top-prints-r3/` (`staged.diff` against main, `tree/`)
- TP-05: `_places` reads a missing, damaged or wrongly shaped record as empty (the
  run then writes it afresh); `_keep` writes the record to `printed_places.json.part`
  and renames it into place, so an interrupted write leaves the old record whole.
- TP-06: `print_framings` takes `ranked` again, from the map's own top list (`top`
  not empty), for the risk check; the print corners (`print_corners`) only place
  rank framings. `--top 0` with `{top: 1, view: risk}` now stops before printing.
- TP-07: the site serves a rank print only through `_ranked_print`: the plain
  `corner-k.pdf` or the prefixed `<files>-corner-k.pdf`, whichever the record names
  by that exact file name. A file the record does not name (a stale prefixed copy,
  a print from before the record, a rank a shorter ranking dropped) is not listed.
  The label uses the same file. The earlier "Map of corner view k" fallback for a
  rank print is gone with it.
- Tests: `tests/test_movement_page.py::test_a_ranked_framing_past_the_rankings_end_is_left_out`
  (damaged record recovered; risk rank with no map risk view refused);
  `tests/test_site.py::test_a_top_corner_print_is_named_by_its_printed_place`
  (prefixed file not named by the record is not served).
- Verification: `make check` | tree above | 1838 passed | slow deselected | bsc-implementer-4
- The reviewer's verdict line, please, in the template's form: `- Verdict: accepted`
  or `- Verdict: changes required`.

## Verdict, top-prints-1, round 3

- TP-05 and TP-06 are resolved in their original reproductions. The print command recovers from a truncated or wrong-shaped record. It refuses a risk framing before printing when the map has no ranked entries.
- TP-07 (confirmed, still blocking), `src/bike_safety_ca/report/__main__.py:126` and `src/bike_safety_ca/site/build.py:1617`. An unrecorded prefixed file is now excluded. A prefixed file with an entry under its exact name is explicitly supported and still survives rank removal. In the synthetic run, dropping rank 2 leaves the `town-corner-2.pdf` record intact, and `pdfs` still selects the old PDF. Invalidate both supported names when a rank is dropped.
- TP-08 (confirmed, blocking), `src/bike_safety_ca/site/build.py:1617`. Switching the configuration alone from a manual `corner-1` framing to `{top: 1}` removes the existing download on the next site build because the PDF predates the new record. In two complete synthetic site builds, the original PDF was copied to `exampleton/exampleton-corner-1.pdf` and the rebuilt site omitted the same URL, although the source PDF was still present. The handoff calls for existing published addresses to stay and says prints change at the next print run. Preserve the legacy download during this transition or supply a verified migration before the config switch takes effect.

Verification on the supplied snapshot passed 582 targeted tests and the reverse staged-diff check. I reproduced the metadata, risk, prefixed, and site-transition cases with synthetic files. Round 3 ends the loop with TP-07 and TP-08 open.

- Verdict: changes required

## Loop top-prints-2, handoff, round 1

- Round 1 tree: `f6bca5ac79139d4b931a46c0e6c256b5fdea52f7`
- Tier: Standard
- What changed since loop 1: the user chose that the Los Altos corner prints show the
  city report's own top places (its `facts.json`, in its `place` order), not the
  model ranking's top corners. The rest of loop 1's design stands.
  - `report` takes `--facts <facts.json>`. `print_places` reads its entries in
    `place` order as `{n: name, points: [(lat, lon), ...]}` and refuses a facts file
    whose `city.name` is not the config's `city`. It returns `None` when no framing
    has a `rank` or no `--facts` was given.
  - `print_framings(framings, page, out, places, ranked)`: with `places` `None`,
    every `rank` framing is skipped with a warning, and its print and record entry
    are left as they are (a run without the facts must not delete prints). With
    places, a rank past the last place is not printed, and its `corner-k.pdf` and
    record entry are removed, as before.
  - `framing_url` frames a rank on all of the place's corners: `fit` centres the
    bounding box and takes the closest half-zoom, at most the framing's zoom (18),
    that keeps the box 1.5 times inside 600 px. One corner gives the zoom unchanged.
    Title `#k · <place name>`.
  - `print_corners` (the ranking-based corner list) is gone, with its test.
- TP-07: the site serves a rank print only as `report` names it, `corner-k.pdf`,
  never a copy under the city's prefix, which no print run replaces or removes.
- TP-08: a plain `corner-k.pdf` with no record entry (printed by a hand-placed
  `corner-k` framing before the config switched to `{top: N}`) is served, labelled
  "Map of corner view k" as a saved framing is, until the next print run replaces
  it. A stale rank print can no longer stay behind: the print run removes a dropped
  rank's file. A recorded print is labelled by its recorded place.
- `config/los_altos.yaml`, `docs/guide.md` (run order: map, then report, then the
  map again with `--facts --pdf`), and docstrings say the same.
- Tests: `tests/test_movement_page.py` (`test_a_corner_framing_asks_for_its_title_with_its_rank`,
  `test_corner_prints_follow_the_city_reports_places`,
  `test_a_ranked_framing_past_the_rankings_end_is_left_out`), `tests/test_site.py`
  (`test_a_top_corner_print_is_named_by_its_printed_place`, covering TP-07 and TP-08),
  `tests/test_config.py`.
- Checks: `make check` passed (1838 tests).
- Real data, not shared: printing the five rank framings of main's Los Altos map
  from its facts gave titles #1 to #5 in the report's order, and the recorded places
  matched. Not part of this change: the #1 place sits just across the city line,
  and the map draws none of its crashes there; the print frames it correctly.
- Settled decisions (do not re-report): prints follow the report's places, not the
  model ranking; prints are made with `--facts` after the report is written.
- The reviewer's verdict line, please, in the template's form: `- Verdict: accepted`
  or `- Verdict: changes required`.

## Verdict, top-prints-2, round 1

- Tree: `f6bca5ac79139d4b931a46c0e6c256b5fdea52f7`
- TP-07 and TP-08 resolved. Removing rank 2 drops its native print from the site even when a recorded, city-prefixed copy remains on disk. An unrecorded native print still serves at the same public URL with the saved-frame label before the next print run.
- TP-09 (confirmed, blocking) at `src/bike_safety_ca/report/__main__.py:107` and `:159`. A facts file with the matching city and no `entries` field is treated as a report with zero places. With two existing ranked prints, running the print helpers erased both PDFs and their place records. A second synthetic run supplied two entries with an empty `corners` list at place 1. The run printed place 2 under the title `#1 · Willow / Pine` and deleted the rank 2 PDF. Validate the entries and their corner lists before changing any prints. An explicit empty entries list from a valid report should still remove stale ranks.

The reverse staged-diff check and 582 targeted tests passed on the supplied snapshot. Synthetic checks covered both prior findings, both TP-09 cases, and framing a group in the correct report order. The canonical tree field above records the supplied snapshot in the format the merge guard reads.

- Verdict: changes required

## Loop top-prints-2, handoff, round 2

- Round 2 tree: `16d4b4b3d61d2cb83b1e3f0e977510f7b034a00a`; snapshot `/tmp/bsc-review/top-prints-2-r2`.
- TP-09: `print_places` checks the whole facts file before any print is changed. It
  refuses a file with no list of `entries`, an entry with no name or no corners, a
  corner with no numeric position, and places not numbered 1 to N (whole numbers,
  each once). An empty `entries` list is a report with no places, so stale ranks are
  still removed. Entries are no longer skipped, so a place's rank is always its own.
- Tests: `tests/test_movement_page.py::test_corner_prints_follow_the_city_reports_places`
  covers the four refusals and the empty list.
- Checks: `make lint`, `make typecheck`; `tests/test_movement_page.py`,
  `tests/test_site.py`, `tests/test_config.py`, `tests/test_report_ranking.py`
  (582 passed). Main's Los Altos facts still give the five places in order.

## Verdict, top-prints-2, round 2

- Tree: `16d4b4b3d61d2cb83b1e3f0e977510f7b034a00a`
- TP-09 resolved for the ranked prints. Missing entries and an empty first corner list both raise and preserve the two ranked PDFs and their record. Duplicate ranks and missing coordinates are rejected, and an explicit empty entries list still removes stale ranks.
- TP-10 (confirmed, blocking) at `src/bike_safety_ca/report/__main__.py:387`, `:415`, and `:426`. The CLI validates `--facts` only after writing the map and built-in PDFs. In a synthetic `report map --ranking` run with `--pdf`, a nonempty ranking, and a same-city facts file missing `entries`, the CLI overwrote `crash_movement_map.html` and `predicted_risk.pdf` before raising the validation error. The failed run left the new map and risk PDF beside the old ranked prints. Validate the facts when the map step will use them, before writing outputs.

The reverse staged-diff check and all 582 targeted tests passed. The synthetic CLI run used an in-memory ranking and stubbed rendering. The canonical tree field binds the verdict to this round in the merge guard.

- Verdict: changes required

## Loop top-prints-2, handoff, round 3

- Round 3 tree: `6b20efd271614b0c5ed6c35bc7b8d3b80b7d6aa5`; snapshot `/tmp/bsc-review/top-prints-2-r3`.
- TP-10: `report` reads and checks the facts (`print_places`) right after the
  config and steps are read, when the map step runs with `--pdf`, before the area,
  crashes or any output is read or written. A facts file that is not whole stops the
  run with every output as it was. The later print step uses the places read then.
- Tests: `tests/test_movement_page.py::test_report_checks_the_facts_before_writing_anything`
  runs `report.main` with a made-up config (`{top: 1}`), a same-city facts file
  with no entries and `--pdf`. It stops with "no list of entries" before the area
  is chosen, and the output folder is never made.
- Checks: `make lint`, `make typecheck`; `tests/test_movement_page.py`,
  `tests/test_site.py`, `tests/test_config.py`, `tests/test_report_ranking.py`
  (583 passed).

## Verdict, top-prints-2, round 3

- Tree: `6b20efd271614b0c5ed6c35bc7b8d3b80b7d6aa5`
- TP-10 resolved. Through the CLI with `--ranking` and `--pdf`, the three invalid facts cases stopped before the area was read or the printer was called. The existing map, risk PDF, ranked PDFs, and place record retained their contents and modification times.
- TP-09 remains resolved. In the synthetic CLI run with stubbed rendering, valid facts produced ranks in report order, fit the grouped corners, and recorded both place names. An explicit empty entries list removed stale ranked prints. A run without `--pdf` skipped facts validation.

The reverse staged-diff check and all 583 targeted tests passed. The canonical tree field binds acceptance to this snapshot in the merge guard.

- Verdict: accepted

## Loop top-prints-3, handoff, round 1

- Round 1 tree: `90c2a493198fe4fa1b3af51eab69a193129116fb`; snapshot `/tmp/bsc-review/top-prints-3-r1`. The staged diff
  is against commit `cea53f4` (loop 2's accepted change, PR #300).
- Change: a ranked print opens the map with `area=all` (the city and its margin)
  when any of the place's corners has `crashes_beyond_line` in the facts. That is
  the rule the report's own picture of the place uses (`city_report.area`, #294).
  `print_places` gives each place `wide`, and `framing_url` adds `area=all` before
  `place`. Without it, the Los Altos #1 print (just across the city line) showed
  none of the crashes the report counts there; with it, it does (checked on real
  data, not shared).
- Tests: `tests/test_movement_page.py::test_a_corner_framing_asks_for_its_title_with_its_rank`
  and `::test_corner_prints_follow_the_city_reports_places`.
- Checks: `make lint`, `make typecheck`; `tests/test_movement_page.py`,
  `tests/test_site.py`, `tests/test_config.py`, `tests/test_report_ranking.py`
  (583 passed).

## Verdict, top-prints-3, round 1

- Tree: `90c2a493198fe4fa1b3af51eab69a193129116fb`
- In a synthetic run of the map's print layout, an out-of-city crash at the second corner widened the ranked print and was included with the in-city crash. A missing or false `crashes_beyond_line` flag kept the city-only filter. The ranked print and report picture selected the same area in all three cases.

The reverse staged-diff check, Ruff, mypy, and the strict notebook check passed. The non-slow suite passed with 1,838 tests and one skip. The notebook check passed on retry outside the sandbox after stalling there. The canonical tree field binds acceptance to the supplied snapshot.

- Verdict: accepted
