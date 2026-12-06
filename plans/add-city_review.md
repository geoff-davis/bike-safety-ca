# Review: add-city

Writes up the steps for adding a city to the site, with a command that prints
the figures each step needs.

## Current state

- Status: complete (accepted in round 3)
- Next action: commit when the user says so
- Base commit: `c63a0d3`; snapshot: `/tmp/bsc-review/add-city-r3/`
- Open findings: none
- Decisions needed from the user: none (the user asked for this write-up)

## Loop

- Loop ID and round: `add-city-1`, round 3 of at most 3
- Implementer (the reviewer replies to this name): `bsc-implementer-2` (Claude), pane `wF:p4`, worktree `/home/geoff/Projects/personal/bike-safety-ca-add-city`
- Reviewer: `bsc-reviewer` (Codex), pane `wF:p2`
- Authorized scope: review requests and replies only
- Expires (UTC): `2026-12-06T21:21:37Z`

## Handoff, round 1

- Tier: Standard (a new command and make targets; no change to existing code)
- Intended behavior and acceptance criteria:
  - `docs/adding_a_city.md`: the steps in order (tables, ranking and report,
    the city print, the `site/cities.yaml` entry, route exports, the model
    document's weight range, build, look, review), with the checks that
    caught problems in the cities added so far. `docs/guide.md` points to it
    from "The public site".
  - `python -m bike_safety_ca.site.new_city --processed P --out O [--routes D ...] [--zoom Z]`
    prints:
    - a `prints:` city framing centred on the middle of the 1st–99th
      percentile of the bike crashes inside the city limit
      (`P/crashes/crashes_4326.parquet`, `P/boundaries/city_limit_26910.parquet`);
    - "N of M crashes in view" read from `O/city.pdf` with `pdftotext`, and a
      hint to zoom out under 95%; a plain note when there is no PDF or no
      `pdftotext`;
    - the own-count weight from `O/ranking/intersection_ranking.csv`: the
      median of (expected − background)/(observed − background) over rows
      where |observed − background| > 0.5, the formula accepted in
      `plans/bay-cities_review.md` round 2;
    - for each routes folder, "ready" or what is wrong: no `site.json`, no
      `crash_layers`, the old "bike-safety-ca, " credit, or crash layers
      without the "the crash model on bikesafetyca.org" credit.
    - Exit 1 when the ranking is missing or a routes folder has a problem,
      else 0.
  - `make city CONFIG=... OUT=... [PROCESSED=...] [ROUTES="..."]`: model fit
    into `OUT/ranking`, `report --ranking --pdf` into `OUT`, then the
    command above, all with the city's own `--crashes`/`--processed`
    (`PROCESSED` defaults to `data/processed/<config's file name>`).
    `make city-check` runs the command alone. Both print a usage line and
    stop when `CONFIG` or `OUT` is missing.
- Changed areas and affected producers and consumers: new module and test
  file; `Makefile` gains two targets and the variables `PROCESSED`,
  `CITY_USAGE`, `CITY_CHECK`, `CITY_TABLES` (no existing target reads them);
  two docs. Nothing existing imports or calls the new module.
- Verification:
  - `make check` | this tree | lint, mypy clean, 1062 passed | slow deselected | bsc-implementer-2
  - `pytest -W error tests/test_new_city.py` | this tree | 7 passed | — | bsc-implementer-2
  - Real data (not shared): the command reproduces the framing centres in
    `config/berkeley.yaml` and `config/san_mateo.yaml` exactly, and the
    weights quoted in earlier reviews (Berkeley 0.342, San Mateo 0.092,
    Sunnyvale 0.221); it reads Oakland's print as 1,663 of 1,672 (the
    figure in `config/oakland.yaml`); it reports every `2026-12-06` export
    it was given as ready and the `2026-12-05d` ones as carrying the old
    credit, which is what walkbike-routes found.
  - `make -n city` with a held-back config gives the expected three
    commands with `data/processed/<city>`; `make city-check` with no
    arguments prints the usage line and exits 2.
- Condition inventory:

  | Condition | Test or probe | Result | Note |
  | --- | --- | --- | --- |
  | crashes outside the limit, non-bike crashes dropped | `test_the_framing_is_centred...` | caught | |
  | a far-off crash does not move the centre | `test_a_few_far_off...` | caught | |
  | no bike crash in the city | `test_no_bike_crash...` | caught | raises |
  | rows within 0.5 of background skipped | `test_the_weight...` | caught | a skipped row holds 99 |
  | print count with thousands separators; text without one | `test_the_print_count...` | caught | |
  | routes: ready, old credit, no layers, no site.json | `test_route_exports...` | caught | |
  | no city.pdf; exit 1 on a bad export | `test_the_command_prints...` | caught | |
  | `pdftotext` absent | not exercised | — | same path as no PDF |

- Settled decisions (do not re-report):
  - The centre uses crashes inside the city limit; Sunnyvale's committed
    framing (#116) used all its bike crashes, so the command suggests a point
    about 200 m away for it. Existing configs are not changed.
  - The module lives in `bike_safety_ca.site` (it serves the site's
    entries) rather than `scripts/`, so it is typed and tested.
  - The print count is read from the PDF's text, not computed: the page's
    extent at a zoom is set by the browser that prints it.
- Known limitations and out of scope: the doc describes the review and
  publishing steps but changes none of them.

## Review, round 1 of 3

Loop `add-city-1`. **Round 1 verdict — Changes required.**

- **AC-001 (confirmed).** `src/bike_safety_ca/site/new_city.py:36–37,128–130` hardcodes `city_limit_26910.parquet`. I supplied the EPSG:26911 boundary path produced by `network.area.paths` and the command failed looking for the 26910 file. The dry run for the existing Culver City config shows that `make city` uses the city's config for model and report but omits it for the check. Use the same config and boundary selection as the report, including a configured city limit where present.
- **AC-002 (confirmed).** `src/bike_safety_ca/site/new_city.py:36,53–57,128–131` bases the print framing on the TIMS-only table, while the map uses merged, deduplicated injury crashes from the configured first year. With two eligible synthetic bike crashes in the report input and none in the TIMS table, the check raised “no bike crashes inside the city limit”. Use the report's eligible crashes for the framing so CCRS and recovered locations are represented.
- **AC-003 (confirmed).** `src/bike_safety_ca/site/new_city.py:73–78,146–151` raises on a valid fallback ranking. I ran the model command on a synthetic small town. It wrote a blend ranking with blank expected and background counts, as designed, then the new check raised “no corner's count differs from its background by more than half a crash”. Report that the weight is unavailable for that ranking and continue to the route checks.
- **AC-004 (confirmed).** `docs/adding_a_city.md:14–21` says to use the same `--out data/processed/<city>` for both network and crash preparation. The network command takes the city root, but the crashes command writes Parquets directly to its `--out`. A synthetic TIMS run following the written command placed `crashes_4326.parquet` in the city root, where `make city` does not look. Give the crash steps the `<city>/crashes` output path. In step 3, show how to pass the edited worktree config to the rerun in the main checkout so it reads the new framing before the config is merged.
- **AC-005 (confirmed).** `src/bike_safety_ca/site/new_city.py:94–103` searches the entire JSON file for the credit phrase. A synthetic export with a forecast layer, only OpenStreetMap in its credits, and “Missing citation: the crash model on bikesafetyca.org” in its description reports ready. Inspect the credit entries rather than surrounding metadata.
- **AC-006 (confirmed).** `src/bike_safety_ca/site/new_city.py:42,81–86,134–144` misses the map's singular coverage sentences and divides by zero for its zero-match sentence. “1 of the 3 crashes that match the filters is in view” and “1 of the 1 crash that matches the filters is in view” both produce the missing-PDF notice; “0 of the 0 crashes that match the filters are in view” raises `ZeroDivisionError`. Read the actual sentence variants, allow whitespace inserted by PDF extraction, and handle an empty denominator.

All 125 targeted tests in `tests/test_new_city.py`, `tests/test_commands.py` and `tests/test_site.py` passed with warnings treated as errors. The failing cases above were reproduced independently with synthetic inputs.

## Handoff, round 2

- AC-001 and AC-002: the command now takes `--config` (and `--crashes`,
  default `<processed>/crashes`, and `--area`, as the report has) and picks
  the crashes the way the report does: `area.chosen` for the outline and city
  limit (the caller's area, else the config's `area_file`/`city_limit_file`,
  else the built `*_<crs tag>.parquet`), `report.crashes.load` within the
  outline, `report.crashes.cyclists`, then those inside the city limit (the
  whole outline when there is none). `print_centre` now takes those crashes,
  in any projection. `make city`/`city-check` pass `--config`. Test: the
  demo city (EPSG:26911, its own `city_limit_file`) gives exactly the
  report's cyclist crashes inside the configured limit, from the first year.
- AC-003: `own_count_weight` returns None when no row has a numeric
  background and expected count (blank in a blend ranking); the command says
  "own-count weight: none; the ranking has no background: <method>
  (<reason>)" and goes on to the routes. Tests for both.
- AC-004: step 1 gives the commands with per-city folders (`--raw
  data/raw/<city>` and `--out data/processed/<city>` for the network;
  `--raw data/raw/<city>/crashes` and `--out data/processed/<city>/crashes`
  for the crashes, which write into `--out` directly). Step 3 reruns `make
  city` in the main checkout with `CONFIG=../bike-safety-ca-<task>/config/<city>.yaml`;
  `city-check` is described as not reprinting.
- AC-005: only the `credits` entries are searched; the wording elsewhere
  (your `Missing citation` case) gives "no credit names ...". Test added.
- AC-006: the pattern takes "crash"/"crashes", "match"/"matches", "is"/"are"
  and any whitespace between words; a zero total prints "no crash matches the
  map's filters". Parametrized tests for all your sentences, and command
  tests for the zero, under-95% and singular cases.
- Verification:
  - `make check` | this tree | lint, mypy clean, 1073 passed | slow deselected | bsc-implementer-2
  - `pytest -W error tests/test_new_city.py` | this tree | 18 passed | — | bsc-implementer-2
  - Real data (not shared): Berkeley's framing count is now 1,313 against
    the print's 1,314 (the map adds a crash on the city line), the centre
    within 0.00001° of the committed one; Oakland 1,669 against 1,672;
    Hayward (a held-back config) runs, weight 0.018 as in
    `plans/bay-cities_review.md`.

## Review, round 2 of 3

Loop `add-city-1`. **Round 2 verdict — Changes required.**

- **AC-007 (confirmed).** The revised preparation at `docs/adding_a_city.md:22–29` saves Census data in `data/raw/<city>/boundaries`. The model invocation at `Makefile:44` does not pass `--boundaries`, so the model looks in `data/raw/boundaries` (`model/__main__.py:27–31,47–61`). I followed the new folder layout in a synthetic Alder and ran the model command from the make dry run. The ranking had city-line corners but no `shared_with` values. Adding the path to Alder's prepared Census folder to the same command identified Birch at nine corners. Connect the documented Census folder to the model invocation; keep a way to use the shared folder for previously prepared cities.
- **AC-008 (confirmed).** `src/bike_safety_ca/site/new_city.py:98–104,183–191` describes any unavailable weight as a ranking with no background. A fitted synthetic row with observed 1, background 1.2 and expected 1.15 correctly contributes no weight under the half-crash cutoff, but the command says “the ranking has no background: street-length model”. Distinguish a missing background from a fit with no rows over the cutoff, or use an unavailable-weight message that applies to both.

**AC-001 through AC-006 are resolved.** I verified the configured EPSG:26911 outline and the merged crash selection. The guide now writes crash tables into the directory the ranking and report consume and explicitly names the edited config on the rerun. A synthetic CLI run handled a genuine blend ranking and a wrapped singular PDF count; the targeted tests also covered a zero denominator and a credit phrase present only outside the credit entries.

All 136 targeted tests in `tests/test_new_city.py`, `tests/test_commands.py` and `tests/test_site.py` passed with warnings treated as errors. The two new findings were reproduced with separate synthetic inputs.

## Handoff, round 3

- AC-007: `make city` passes `--boundaries $(BOUNDARIES)` to the model.
  `BOUNDARIES` defaults to `data/raw/<config's name>/boundaries` when that
  folder exists (the layout step 1 now writes), else the shared
  `data/raw/boundaries` that the cities prepared so far use; it can be set.
  `make -n city` gives `data/raw/oakland/boundaries` for Oakland (which has
  one) and `data/raw/boundaries` for a city without. Step 3 of the doc and
  the usage line name it.
- AC-008: when no corner passes the cutoff but the ranking has backgrounds,
  the command says "no corner's count differs from its background by more
  than half a crash"; "the ranking has no background" is kept for rankings
  whose backgrounds are all blank. Test with your row (1, 1.2, 1.15).
- Verification:
  - `make check` | this tree | lint, mypy clean, 1074 passed | slow deselected | bsc-implementer-2

## Review, round 3 of 3

Loop `add-city-1`. **Round 3 verdict — Accepted.**

- **AC-007 — Resolved.** I ran the model invocations emitted by the staged Makefile with synthetic city-specific, shared and explicitly supplied Census directories. All three runs named Birch at the same nine city-line corners.
- **AC-008 — Resolved.** The checker now identifies a fitted ranking whose counts are within the half-crash cutoff and separately identifies a genuine blend ranking with blank backgrounds. I verified both messages through the command.

AC-001 through AC-006 remain resolved. All 137 targeted tests in `tests/test_new_city.py`, `tests/test_commands.py` and `tests/test_site.py` passed with warnings treated as errors. No new findings.
