# Review: line-pages

## Current state

- Status: accepted in round 2
- Next action: commit and pull request
- Base commit: `ce8a7ef154326c2eee1380e44645cc623fa87842` (main); snapshot: `/tmp/bsc-review/line-pages-r2/`
- Open findings: none (LP-01 fixed in round 2)
- Decisions needed from the user: none

## Loop

- Loop ID and round: `line-pages-1`, round 2 of at most 3
- Implementer (the reviewer replies to this name): `bsc-implementer-4` (Claude), pane `wF:p9`, worktree `/home/geoff/Projects/personal/bike-safety-ca-line-pages`
- Reviewer (every round of the loop goes to it): `bsc-reviewer` (Codex), pane `wF:p2`
- Authorized scope: review requests and replies only
- Expires (UTC): `2026-12-12T03:02Z`

## Handoff, round 1

- Round 1 tree: `7e81b6ba9982e12e88b8e25ecbc67af6a5febb17`
- Tier: Small
- Intended behavior and acceptance criteria: the short "City line" tag the city
  reports gained in #294 (instead of a sentence) now also marks a corner on the city
  line on the site's city pages and in the crash map.
  - City pages (`site/build.py` `line_note`): `<span class="tag line">City line ·
    Mountain View (#2 there)</span>` in place of `<span class="sub">On the city line
    with …</span>`; same names and ranks as before, joined by " · ". Style:
    `.tag.line` shares the reports' `.report .tag` rule (`site/style.css`).
  - Crash map: `ranking.markers` (risky list) and `ranking.standouts` (stand-out
    corners) give a corner on the city line `l`, the cities across it (from
    `shared_with`, split on "; "; empty list when none is recorded); nothing for a
    corner inside the city. The map draws `lineTag(k)` after the corner's name in
    both printed tables and both pop-ups (`riskPop`, `unPop`). `why(..., line=False)`
    for the map's words, so the pop-up does not say it twice; the one-page markdown
    list keeps its sentence (`why` default `line=True`).
  - The map's tag corners are `.7em` rather than a pill, so a tag that wraps in a
    narrow table cell stays a rounded box.
- Changed areas and affected producers and consumers: `report/ranking.py`
  (`_across`, `markers`, `standouts`, `why`), `report/movement_map.html` (CSS,
  `lineTag`, `rankTable`, `unusualTable`, `riskPop`, `unPop`), `site/build.py`
  (`line_note`; `_counted(c["w"])` reads only counts, unaffected by the dropped
  sentence), `site/style.css`.
- Pattern inventory: every place a corner's city-line state is written for
  readers: city report (tag since #294), city page (`line_note`, now tag), map
  ranked table and pop-up, map stand-out table and pop-up (now tag), one-page
  markdown list (sentence, unchanged, out of scope).
- Verification:
  - `make check` | staged tree above | 1825 passed | slow deselected | bsc-implementer-4
  - New tests: `tests/test_movement_page.py::test_a_corner_on_the_city_line_is_tagged_in_the_lists_and_pop_ups`
    (node: tag in both tables and pop-ups, named city escaped, unnamed one
    "City line" alone, none for an inside corner); `tests/test_report_ranking.py`
    (`markers` gives `l` and no sentence in `w`); `tests/test_site.py` expectations
    changed to the tag (same names and ranks).
  - Browser (Chrome, synthetic page with three ranked corners, one on the line with
    two cities, one with none named, and one stand-out on the line): at 390 px the
    tag wraps under the name inside the cell, page width stays 390, no errors; print
    preview of the risky and stand-out views shows the tags in the tables; opened
    from a shared link (`?view=risk&corner=…`) the pop-up shows the tag after the
    name.
- Condition inventory:

  | Condition | Test or probe | Caught / survived / not exercised | Note |
  | --- | --- | --- | --- |
  | `on_city_line` true, `shared_with` names | ranking test, node test | caught | |
  | `on_city_line` true, no name | ranking test, node test | caught | "City line" alone |
  | not on line | ranking test, node test | caught | no `l`, no tag |
  | name with `&` | node test | caught | escaped |

- Settled decisions (do not re-report): the tag text ("City line · X") was chosen
  by the user for the reports, city pages and the map's print view; the one-page
  markdown list is left as it is.
- Known limitations and out of scope: published maps and pages change only when
  rebuilt; nothing is published here.

## Verdict, line-pages-1, round 1

- LP-01 (confirmed, blocking), `src/bike_safety_ca/report/movement_map.html:782` and `src/bike_safety_ca/report/ranking.py:357`. All qualifying model circles have a clickable risk pop-up, but only the ranked table's records carry city-line metadata. The default map includes a circle for a synthetic corner ranked 21st and marked on the city line with Oakton. Its pop-up opens and shows the model's estimate with no city-line tag, while the listed border corner has one. Carry the city-line state to risk pop-ups for circles outside the ranked table.

Verification on the supplied snapshot passed 454 targeted tests and the reverse staged-diff check. I reproduced LP-01 with the default top-20 payload and the circle callbacks, then confirmed the same distinction on two shared-link pop-ups in Chrome at 390 px using a synthetic offline map.

- Verdict: changes required

## Handoff, round 2

- Tree: `1e4cd319c663c96ad21ae357b6b63f5c65277db5`
- Snapshot: `/tmp/bsc-review/line-pages-r2/` (`staged.diff` against main, `tree/`)
- LP-01: `ranking.circles` now gives `l`, `[lat, lon, cities across]` for each
  circle on the city line (from `_across`, so the same names and the same
  "nothing for an inside corner"); `[]` when none is. The map keys them by `at(la, lo)`
  (`lineAt`), and `riskPop` tags from the ranked entry's `l` or, for a circle not in
  the list, from `lineAt`. A page built without `l` (older payloads) reads it as none.
- Tests: `tests/test_report_ranking.py` (circles' `l` for the line corner; `[]` in
  the plain circles test, a new key, not a changed value);
  `tests/test_movement_page.py::test_a_corner_on_the_city_line_is_tagged_in_the_lists_and_pop_ups`
  (an unlisted circle on the line with Oakton gets "City line · Oakton").
- Verification: `make check` | tree above | 1825 passed | slow deselected | bsc-implementer-4

## Verdict, line-pages-1, round 2

- LP-01 is resolved. With synthetic ranking data and the default top-20 list, shared links at 390 px show the named city-line tag at rank 21 and the unnamed tag at rank 22. The inland risk circle at rank 23 has no tag, and the ranked border corner retains its tag.
- No blocking findings remain. All 454 targeted tests and the reverse staged-diff check passed. I verified the generated payloads and the resulting pop-ups in Chrome on a synthetic offline map.

- Verdict: accepted
