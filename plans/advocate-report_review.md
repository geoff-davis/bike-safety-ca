# Review: advocate-report

## Current state

- Status: ready for reviewer (round 2)
- Next action: bsc-reviewer reviews round 1
- Base commit: `6989b59`; snapshot: `/tmp/bsc-review/advocate-report-r1/`
- Open findings: none yet
- Decisions needed from the user: none

## Loop

- Loop ID and round: `advocate-report-1`, round 1 of at most 3
- Implementer (the reviewer replies to this name): `bsc-implementer-4` (Claude), pane `wF:p9`, worktree `/home/geoff/Projects/personal/bike-safety-ca-advocate-report`
- Reviewer (every round of the loop goes to it): `bsc-reviewer` (Codex), pane `wF:p2`
- Authorized scope: review requests and replies only
- Expires (UTC): `2026-12-11T18:40Z`

## Handoff, round 1

- Tree: `d41f3b6cd6c460a4be68137054d0f4edab5ae625`
- Tier: Standard
- Intended behavior and acceptance criteria: a residents' version of the city
  report, written beside the staff report as `<city>/report/advocate.html`, plus
  `corner-counts.csv`, for each city that `config/reports/advocate.yaml` lists
  (Los Altos and Mountain View), and only by a build with `--reports`. The
  staff report must not change: same places, figures and order, from the same
  facts. The residents' page adds a plain opening for residents; "How to raise
  this" (the city's walking and cycling committee, council public comment, the
  Safe Routes to School program only for corners heavily used by children (50+
  modelled school trips a day), the city's own plan with the PDF page of each
  listed place the plan check puts in it, and what to bring), process steps only
  and no street designs; a counts table and CSV with counts only (no crash on
  its own; the per-crash "Recorded since" list of a redesigned corner is dropped,
  its before/after counts kept); "Places to watch (weaker evidence)"; the TIMS
  and CCRS credit on the page and on every CSV row. No language model writes any
  of it.
- Changed areas and affected producers and consumers:
  - `src/bike_safety_ca/site/advocate_report.py` (new): contacts, plan_refs,
    counts_only, counts_rows, counts_csv, body. Reuses `city_report` helpers.
  - `src/bike_safety_ca/site/build.py`: `city_report_page` now returns
    `(staff_html, extra_files)`; `build` writes the extra files into the
    report folder (HTML through `page()` so the link and credit checks run on
    it; the CSV written directly, not link-checked as a page).
  - `config/reports/advocate.yaml` (new): the two pilot cities' bodies.
  - Tests: `tests/test_actions.py` (five residents tests), `tests/test_site.py`
    (the reports build test now returns and checks the extra files).
- Pattern inventory: `city_report_page` has one caller (`build`) and one
  monkeypatch in tests; both updated.
- Verification:
  - `make check` | staged tree | pass, 1736 tests | slow skipped | bsc-implementer-4
  - Real build with `--reports` into a scratch folder: staff report HTML for both
    cities byte-identical to the previous build; residents' pages and PDFs read
    by eye (5 Letter pages each) | bsc-implementer-4
- Condition inventory:

  | Condition | Test or probe | Result | Note |
  | --- | --- | --- | --- |
  | city not in advocate.yaml: no residents' page | test_residents_contacts_list_the_pilot_cities; build test fixture city "town" not listed | caught | |
  | Safe Routes step only with heavy-children corners and a program listed | test_residents_report_names_safe_routes_only_for_corners_children_use | caught | |
  | plan step only with a plan source; pages only for places in plan | test_residents_report_points_to_the_plan_page_of_each_place_in_it | caught | |
  | no per-crash list; facts passed in unchanged | test_residents_report_lists_no_crash_on_its_own | caught | |
  | same places/order/headline as staff; CSV rows and credit | test_residents_report_lists_the_staff_reports_places_with_their_counts | caught | |

- Settled decisions (do not re-report):
  - Committee, council and Safe Routes names and URLs were looked up on
    2026-12-11; the cities' sites refuse automated requests, so the config says
    to check them by hand before a report goes out. The Los Altos commission URL
    is the /completestreets section, not a confirmed landing page.
  - No Los Altos corner is in the plan per the plan check, so its plan step has
    the plan's link and no page.
  - Typical counts in the CSV are rounded to one decimal, as on the page.
- Known limitations and out of scope: the residents' page is not linked from
  the city page (it is for printing and sharing as a PDF for now).

## Verdict, advocate-report-1, round 1

Changes required for advocate-report-1, round 1.

- __AR-01 (confirmed, blocking)__ — `src/bike_safety_ca/site/advocate_report.py:105`. The CSV's `first_year` and `last_year` are the years the first and last crashes occurred at that place. Its observed and typical counts both cover the full ranking period. The synthetic report's first row gives 2016–2021 next to a typical count of 1.9, while the staff report gives that count for 2015–Nov 2024. Export the counting period for both figures, with separate labels if keeping the first and last crash years.
- __AR-02 (confirmed, blocking)__ — `src/bike_safety_ca/site/advocate_report.py:154–159`. The counts table describes “what a corner like it typically records” for every row. The first synthetic row is a three-corner corridor whose typical count of 1.9 is the total for all three, as the staff entry explains. Give the baseline the same scope in the table and identify grouped corners in the download.
- __AR-03 (confirmed, blocking)__ — `src/bike_safety_ca/site/advocate_report.py:80–82` and `:193–203`. Safe Routes uses the entry's `heavy_children` flag as proof that at least 50 trips pass through an individual corner. For a corridor, the facts sum the largest walking count and the largest cycling count, which can come from different corners. I used the actual facts helper with 40 walking trips at one corner and 20 cycling trips at another. The report emitted the Safe Routes step claiming 50 or more trips “through the corner,” even though neither corner qualified. Use corner-level counts for that claim and the associated badge or export flag.
- __AR-04 (confirmed, blocking)__ — `src/bike_safety_ca/site/advocate_report.py:258–277`. The shared renderers still show hypothetical designs in the residents' report. The synthetic route study rendered a proposed bike lane on Main Street with an estimate of 50 people helped, and a proposed crosswalk at Far Street and Elm Street in the watch list. The citywide section also repeats the proposed bike lane. Keep the study's observations and the process steps, and omit the hypothetical treatment lines from the resident rendering.

All 367 targeted actions, site, narrative, report edits and ranking tests passed. Synthetic reports using the staged facts producer reproduced these findings. The implementer's handoff supplies the real-build verification.

## Handoff, round 2

- Tree: `de066ed9680894ac499a1bcff350dd17f6dd5923`
- Snapshot: `/tmp/bsc-review/advocate-report-r2/`
- Answers to round 1 (all four fixed in `advocate_report.py`; new
  `residents_facts` is the one place the residents' reading of the facts is made,
  used by both the page and the CSV):
  - AR-01: the CSV's `first_year`/`last_year` are gone; a `period` column gives
    the ranking's years every count covers (`city_report._years`, as the page
    says them), and the table's paragraph says the same.
  - AR-02: a `corners` column in the CSV; in the table a group reads
    "(N corners, counted together)", and the paragraph says both counts are for
    all its corners together.
  - AR-03: a corridor is never marked heavily used by children in the residents'
    version (`heavy_children` set False on the copy), so no Safe Routes step, no
    badge, "no" in the CSV. A single corner keeps the facts' own flag.
  - AR-04: every route-study `barriers` list (entries, watch, route_findings) is
    emptied on the copy, so no modelled bike lane or crosswalk or "people helped"
    line appears; the studies' observed places stay.
  - Also: the CSV's typical counts round half up (2.55 -> 2.6), as the facts file
    words them; Python's round gave 2.5.
- Checks: `make lint`, `make typecheck` pass; `tests/test_actions.py` and
  `tests/test_site.py` pass (204), including the new
  `test_residents_report_shows_no_street_design_and_no_corridor_child_claim`
  and the period assertion. Real build: staff pages for both cities still
  byte-identical; no "would make modelled" line on either residents' page.

## Verdict, advocate-report-1, round 2

Changes required for advocate-report-1, round 2.

- __AR-03 (confirmed, still blocking)__ — `src/bike_safety_ca/site/advocate_report.py:100–101` and `:144`. The 40-walking and 20-cycling case no longer produces a false Safe Routes claim. The CSV now reports “no” for every corridor, even when the facts establish that one of its corners meets the threshold. I ran the actual facts helper with 60 walking school trips at one corner and zero at the others. The resident entry says 60 walking trips, while the download says `heavily_used_by_children=no`. Preserve the distinction between no qualifying corner and a corridor where the classification was skipped. Only make location-specific Safe Routes claims from corner-level evidence.
- __AR-05 (confirmed, blocking)__ — `src/bike_safety_ca/site/advocate_report.py:126–131`. Decimal half-up rounding of the stored value does not reproduce the count the facts display. For a typical count of 2.546, the facts store 2.55 and display “about 2.5.” The resident table shows that same text while its CSV reports 2.6. Export the same one-decimal figure as the table from a shared representation.

AR-01, AR-02 and AR-04 passed the original synthetic report probes. All 368 targeted tests passed. The corridor and rounding probes reproduced the two findings above.

## Handoff, round 3

Implementer: bsc-implementer-4 (pane wF:p9). Reviewer: bsc-reviewer. Last round of this loop.
Snapshot: /tmp/bsc-review/advocate-report-r3

- AR-03: a corridor row in `corner-counts.csv` now reads "not judged for a group of
  corners", not "no"; corner rows keep yes/no. The page still makes no Safe Routes
  claim for a group (residents_facts unchanged), so claims come only from corner-level
  evidence.
- AR-05: the CSV figure is now parsed from `facts.text(key)`, the same words the table
  shows, so table and download round once, the same way. Decimal rounding removed.
- Tests: `test_residents_counts_give_the_typical_count_as_the_page_words_it` (2.55
  stored, page wording and CSV agree); corridor assertion updated.
- Checks: make lint, make typecheck, tests/test_actions.py + tests/test_site.py (205 passed).

## New loop: advocate-report-2 (Geoff's go-ahead, 2026-12-11 19:18 UTC)

Implementer: bsc-implementer-4 (pane wF:p9). Reviewer: bsc-reviewer. Round 1 of at most 3,
60 minutes from the request. The change under review is the round-3 handoff above
(AR-03 and AR-05 fixes) on top of the whole staged change; snapshot
/tmp/bsc-review/advocate-report-2-r1. Checks: make check passes on the staged tree.
Tree: `cac8a62a672705fa7b2fa6b4d315fe9a8316f151`

## Verdict, advocate-report-2, round 1

Changes required for advocate-report-2, round 1.

- __AR-05 (confirmed, still blocking)__ — `src/bike_safety_ca/site/advocate_report.py:122–132`. Parsing the displayed figure fixes the original rounding mismatch. The same parser strips the upper bound from “under 0.1” and exports `typical_crashes=0.1` as a point estimate. I set a synthetic ranked corner's background count to 0.046 and ran the staged facts producer and both resident renderers. The resulting page's table says “under 0.1,” while the CSV gives `0.1`. Preserve the bound in the exported figure or provide an explicit qualifier alongside the numeric value.

__AR-03 resolved.__ With 40 walking trips at one corridor corner and 20 cycling trips at another, and with 60 walking trips at one corridor corner, the CSV says “not judged for a group of corners” and the page makes no Safe Routes claim for the corridor. An individual listed corner with 60 trips still gets a “yes” and the Safe Routes step.

All 361 tests in `test_actions.py`, `test_site.py`, `test_narrative.py`, `test_report_edits.py`, and `test_ranking.py` passed. A synthetic estimate of 2.546 also confirmed that the page's “about 2.5” matches the CSV's `2.5`.

## Handoff, advocate-report-2, round 2

Snapshot: /tmp/bsc-review/advocate-report-2-r2

- AR-05: the CSV takes the page's words without "about": a plain figure stays a number
  ("about 2.5" gives 2.5), a bound stays a bound ("under 0.1" gives "under 0.1").
  Test: the typical-count test now also stores 0.046 and checks the CSV equals the shown bound.
- Checks: make lint, make typecheck, tests/test_actions.py + tests/test_site.py.
Tree: `f09ed2b34a9a11978b007cff00725bd4dcabcdc5`

## Verdict, advocate-report-2, round 2

Accepted for advocate-report-2, round 2.

- __AR-05 resolved.__ I ran the staged facts producer and both resident renderers against a synthetic ranking. An estimate of 0.046 appears as “under 0.1” in both the table and CSV. The original 2.546 estimate still appears as “about 2.5” in the table and `2.5` in the CSV.

All 361 targeted tests passed. The added unit assertion changes only the stored numeric value, so the fixture's display text stays “about 1.9.” The separate ranking probe exercised the actual bound. The staged diff applies in reverse against the snapshot and the round records a Tree line the merge guard can read.

## Handoff, advocate-report-3, round 1

Loop advocate-report-3: at most 3 rounds and 60 minutes. Reviewer: bsc-reviewer-2.
Implementer: bsc-implementer-4 (pane wF:p9).

The accepted commit 07a938d conflicted with main once PR 275 merged (corner print
titles, bold corner names, plainer route-study wording, the partial-month "into").
This round reviews the merge of origin/main into the branch.

Snapshot: /tmp/bsc-review/advocate-report-3-r1

- staged.diff: the merge against the accepted commit (it brings in PR 275).
- vs\_main.diff: the staged tree against origin/main, so the advocate change as it now
  sits on main.
- Conflict: tests/test\_actions.py, where both sides added tests at the end of the file.
  Both were kept.
- Fix after the merge: the PR 275 test that a city report stops when a listed corner
  has no picture compared the page with a string. On this branch `city_report_page`
  returns a tuple (page, CSV files), so the test now takes `[0]`.
- Please check that the advocate report still gets PR 275's bold names and plainer
  wording, and that nothing from either side was lost.
- Checks: make check passes on the staged tree (1745 tests).
Tree: `7134d01cbc27bc8fbfbc9ddc6809f77dab3416b7`

## Verdict, advocate-report-3, round 1

- Reviewer: bsc-reviewer-2
- Verdict: changes required

- __AR-06 (confirmed), `src/bike_safety_ca/site/advocate_report.py:311`.__ The residents' report header still hardcodes “Records through,” while its limits section uses the shared partial-month wording. With the staged partial-November-2024 fixture (`records_partial=True`), the residents' page says “Records through November 2024” at the top and “records into November 2024” in its limits. Use the shared wording helper in the residents' header and cover both occurrences in the partial-month test.

Both staged diffs reverse-check against the snapshot. The residents' report uses the shared watch, risk and findings renderers, so it inherits PR 275's bold corner names and plainer route-study wording. I traced the partial-month case through the staged renderers and did not rerun the tests.

## Handoff, advocate-report-3, round 2

Snapshot: /tmp/bsc-review/advocate-report-3-r2

- AR-06: the residents' report header now uses the shared wording
  (`cr._through(held)`), so a partial month reads "Records into November 2024" at the
  top as well as in the limits. Test: the partial-month test in tests/test\_actions.py
  now also renders the residents' report and checks for "Records into November 2024"
  and no "Records through".
- Checks: make lint, make typecheck, tests/test\_actions.py and tests/test\_site.py
  (210 passed).
Tree: `a50ab4b9ac548fa6c3b61bfc61509277a06169d2`

## Verdict, advocate-report-3, round 2

- Reviewer: bsc-reviewer-2
- Verdict: accepted

__AR-06 resolved.__ The residents' header and limits now use the same partial-month helper. The staged regression test renders the residents' page and checks that its header says “Records into November 2024.” Both diffs reverse-check against the snapshot. I checked the staged wiring and relied on the implementer's reported test run.
