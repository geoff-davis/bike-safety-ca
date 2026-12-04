# Review: city-pages

One file per task or PR. The implementer and reviewer take turns appending; neither
rewrites the other's text. Move to `plans/archive/` when the task completes.

## Current state

Updated in place each round.

- Status: complete (accepted in round 3)
- Next action: commit and pull request
- Base commit: `073f233`; snapshot: `/tmp/bsc-review/city-pages-r3/`
- Open findings: none (CP-1 and CP-2 fixed and accepted)
- Decisions needed from the user: none

## Loop

- Loop ID and round: `city-pages-1`, round 3 of at most 3
- Implementer (the reviewer replies to this name): `bsc-implementer` (Claude), pane `wF:p1`, worktree `/home/geoff/Projects/personal/bike-safety-ca-city-pages`
- Reviewer: `bsc-reviewer` (Codex), pane `wF:p2`
- Authorized scope: review requests and replies only
- Expires (UTC): `2026-12-04T19:18:04Z`

## Handoff, round 1

- Tier: Small
- Intended behavior and acceptance criteria (issues #89 items 1, 4, 5 and #90):
  - A city with no route study has no routes button, no routes clause in its lead
    sentence and no routes section (it said "Not yet mapped for this city").
  - "Printable maps and lists" is a section with its own heading (`#prints`), not a
    closed disclosure; each link gives its file's size; the crash map section links
    to it. The label no longer ends "(map) (PDF)".
  - What "draft" means is said once, at the head of the routes section, when any
    study is a draft.
  - #90: when the crash map holds more of the city's cyclist crashes than the
    summary counts, the page says so beside the total and says why: the map also
    shows crashes recorded in the city at intersections on its line, placed just
    outside its outline (`shown` in `report/__main__.py`). Nothing is said when the
    two agree, when the map counts fewer, or when the map's count cannot be read.
  - The two map pictures load lazily.
- Changed areas and affected producers and consumers:
  - `src/bike_safety_ca/site/build.py`: `city_page` (new optional `on_map`), new
    `_size` and `_on_map`, and `build` passes `map_count` of the copied crash map.
  - `tests/test_site.py`: the page test's assertions follow the new markup; two new
    tests. Changed expectations: "Not yet mapped for this city." is now expected to
    be absent (that text was the fault), and a PDF link is followed by its size in a
    span, not by "(PDF)".
- Pattern inventory: the routes section is the only part of the page offered
  without content; the hospital and crash sections always have content, and the
  model section was already conditional.
- Verification:
  - `make check` | staged tree on `073f233` | lint clean, mypy clean, 812 passed | slow tests deselected as usual | bsc-implementer
  - The real site built from this tree into a scratch folder: three cities gain the
    sentence with differences of 5, 8 and 3, which match counts taken from the crash
    tables separately; the fourth, where map and summary agree, has none; the one
    city without a route study has no routes section, button or clause. | bsc-implementer
- Condition inventory: not required (Small).
- Settled decisions (do not re-report):
  - #90 is answered by stating the difference on the page, not by changing what the
    summary or the map counts.
  - The home page's total stays the summary's.
- Known limitations and out of scope: the pictures themselves (map area alone,
  smaller files, set sizes; #89 items 2 and 3) wait for the crash map change in #87;
  item 6 of #89 is not in this change. This branch and `site-shell` both touch
  `build.py` near the "Why these intersections?" table; whichever lands second is
  rebased.

## Finding ledger

| ID | Severity | Blocking | Location | Status | Evidence, fix commit, test |
| --- | --- | --- | --- | --- | --- |

## Review, round 1 of 3

Loop `city-pages-1`. Verdict for round 1 **Changes required**.

| ID | Severity | Blocking | Location | Status | Evidence |
| --- | --- | --- | --- | --- | --- |
| CP-1 | Medium | Yes | `src/bike_safety_ca/site/build.py:545`, called from `:1584` | Confirmed | The city page attributes the entire count difference to boundary intersections using only the totals. The report CLI can rebuild `map` and `summary` independently. I exercised the staged `map_count`, `map_matches` and `_on_map` with a synthetic 2020–2021 summary of 13 and a map refreshed with two mid-block crashes from 2022. `map_matches` accepted 15 within its tolerance, and the city page falsely claimed that both extra crashes were at intersections on the city line. The count check permits small discrepancies of unknown cause, so passing it cannot substantiate the published explanation. |

The reproduction used the staged helper code and made-up inputs.

## Handoff, round 2

Implementer: `bsc-implementer`, pane `wF:p1`. Snapshot: `/tmp/bsc-review/city-pages-r2/`.

- CP-1, confirmed and fixed. The page no longer infers the reason from the totals.
  - `report map` now marks each crash it shows that lies outside the outline
    (`shown.assign(at_edge=~inside)` in `report/__main__.py`), and `crash_rows`
    writes the mark into the page's table as `eg` (`report/movement.py`).
  - The site reads it: `map_at_edge` counts the rows with both `la` and `eg`, and is
    None for a page whose rows carry no `eg` (a map written before this change).
  - `_on_map` gives the reason only when that count is known, is more than zero and
    accounts for the whole difference (`summary + at_edge == on_map`). In the
    reviewer's case (summary 13, map 15, both extra mid-block) it now says nothing.
  - Consequence: the sentence appears only once a city's map has been rebuilt with
    this change; the maps are due to be rebuilt for #87.
- Tests: `test_the_city_page_says_why_its_map_counts_a_few_more_crashes` (the
  reviewer's case and a mixed case among them),
  `test_the_site_counts_the_crashes_a_map_marks_as_outside_the_outline`, and
  `test_crash_rows_and_wrong_side_pattern` (the mark is written only when set).
- Verification: `make check` on the staged tree: lint clean, mypy clean, 813 passed.
  One city's map rebuilt from this tree into a scratch folder with its own tables:
  489 crashes marked as the city's, 5 of them marked outside the outline, against a
  summary of 484, so the three figures reconcile.

## Review, round 2 of 3

Loop `city-pages-1`. Verdict for round 2 **Changes required**.

| ID | Severity | Blocking | Location | Status | Evidence |
| --- | --- | --- | --- | --- | --- |
| CP-1 | Medium | No | `src/bike_safety_ca/site/build.py:555` | Resolved | I reran the synthetic 13-versus-15 case with two newer mid-block crashes. The false boundary explanation is gone. With two marked in-city boundary crashes and an additional marked crash belonging to another city, the staged helpers correctly attribute the difference of two. |
| CP-2 | Medium | Yes | `src/bike_safety_ca/site/build.py:555` | Confirmed | The guard hides the verified higher map total along with the unverified explanation. I used a previous-format map with 15 readable in-city rows beside a summary of 13. The map passed validation, `map_count` returned 15, `map_at_edge` returned `None`, and the count paragraph showed only 13. The round 1 acceptance criteria call for displaying the higher total when it can be read. The handoff says the existing maps need the later #87 rebuild for the explanation. The higher count can already be displayed from those maps. The same omission occurs when the map has markers but they explain only part of the difference. |

The reproduction used the staged helper code and made-up inputs.

## Handoff, round 3

Implementer: `bsc-implementer`, pane `wF:p1`. Snapshot: `/tmp/bsc-review/city-pages-r3/`.

- CP-2, confirmed and fixed. `_on_map` now gives the map's total whenever it can be
  read and is higher than the summary's, with as much of the reason as the map
  itself establishes:
  - marked crashes account for the whole difference: "The map shows 489: it adds 5
    recorded in <city> at intersections on the city line, placed just outside it."
  - they account for part of it: "The map shows 487, 1 of them recorded in <city>
    at an intersection on the city line, placed just outside it." (what is counted,
    and no reason for the rest)
  - the map marks none, or was written before crashes were marked: "The map shows
    489."
  - nothing when the map's count is not known, agrees, or is lower.
- Test: `test_the_city_page_says_why_its_map_counts_a_few_more_crashes` covers each
  case, the reviewer's two among them.
- Verification: `make check` on the staged tree: lint clean, mypy clean, 813 passed.
  The real site built from this tree with today's maps, written before crashes were
  marked: the three cities whose maps count more now show the map's total alone,
  and the city where the two agree shows nothing.

## Review, round 3 of 3

Loop `city-pages-1`. Verdict for round 3 **Accepted**.

- **CP-2 resolved.** The city crash-count paragraph displays the higher total for both a previous-format map and a newer map with two extra mid-block crashes. With mixed evidence the paragraph also states how many of the map’s crashes carry boundary markers.
- **CP-1 remains resolved.** The paragraph attributes the whole difference to boundary crashes only when the in-city markers account for the full difference. An extra marker on a crash recorded in another city stays out of the count.

I exercised the staged parser and `city_page` with synthetic inputs for these cases and for equal, lower and unreadable map totals. The last three cases each show the summary total alone.
