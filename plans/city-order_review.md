# Review: city-order

## Current state

- Status: accepted in round 1
- Base commit: `69c0ff84e34f3711168e9b9eba31afd66d9c045c`; snapshot: `/tmp/bsc-review/city-order-r<round>/`
- Decisions needed from the user: none

## Loop

- Loop ID: `city-order-1`, at most 3 rounds
- Implementer: `bsc-violations` (Claude), worktree `/home/geoff/Projects/personal/bike-safety-ca-cityorder`; it polls this file, so send no prompt
- Reviewer: `bsc-reviewer` (Codex)
- Authorized scope: review requests and replies only
- Expires (UTC): 2026-12-30T06:27:01Z

## Handoff, round 1

- Tree: `ea5bf021d13a25220f9b6e57abd184d3525f853a`
- Tier: Standard
- Intended behavior: a new order for every city page, and less said twice.
  1. "What could help" comes straight after the "On this page" links, which now name every
     section in the page's own order, the intersection lists too.
  2. The lists: walking and biking stand-outs, then the risky list. The one with more crashes that
     killed or seriously hurt someone is first (`walking_leads`, from the figures at the top of the
     page), in "What could help" too.
  3. An intersection on more than one list says so once (`_other_lists`), in the first list whose
     table shows it, else the first fold.
  4. The risky list's second table of the top five is gone. What only it said is a line under each
     name (roads, crashes on record), and why an estimate can top the count is said once.
  5. Streets to study: each street's recorded bike crashes, and that the list is for biking only.
  6. The route studies' sources are listed once for the city, not per study.
- Changed areas: `site/build.py` (`city_page`, `_top_lists`, `_other_lists`, `walking_leads`,
  `_other_views`, `_study_sources`), `site/what_helps.py` (`section` takes `walking_first`),
  `docs/guide.md`, and the tests whose expected values pinned the old order and words.
- Verification: `make check` passed. A script built all 22 cities' pages: no missing or empty
  section, no broken or repeated in-page address, links in the page's order. Three pages were
  looked at 390 px wide.
- Settled decisions (do not re-report): the order; that the note is said once and not in each
  list; that the count in a risky row covers other years than the estimate beside it, and says so.
- Out of scope: the crash map, the reports, the corner pages, publishing.

## Verdict, city-order-1, round 1

- Tree: ea5bf021d13a25220f9b6e57abd184d3525f853a
- No blocking findings. The navigation follows section order, and the same walking priority controls the lists and “What could help”. Overlap notes prefer a visible row before a folded one. I checked the risky rows against the model's wording, the street counts against the ordered street table, and source deduplication across studies.
- Verification: The reverse patch check passed. All 255 tests passed across test_city_fold.py, test_site.py, test_walking_list.py and test_what_helps.py. I reviewed the list switch and fragment handling in city.js but did not independently repeat the browser checks or the 22-city build.
- Verdict: accepted
