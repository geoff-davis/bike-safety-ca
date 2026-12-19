# Review: site-order

Every report (staff full report, briefing, residents' report, findings deck) lists the
strong stand-out corners in the site's order, by the model's extra crashes, as the city
page, the crash map and the tour deck do. Stacked on PR #455 (`report-align`, 4ff8ae2).

## Current state

- Status: complete (loop `site-order-1` accepted in round 2)
- Next action: commit, push and open the PR on `report-align` (not to be merged until Geoff says)
- Base commit: `4ff8ae237900201b74f2b6339ba7d946e0f5f7df`; snapshot: `/tmp/bsc-review/site-order-r2/`
- Open findings: SO-02 (non-blocking, pre-existing: the heavy-use threshold's wording), left for a documentation follow-up; SO-01 fixed
- Decisions needed from the user: none

## Loop

- Loop ID and round: `site-order-1`, round 2 of at most 3
- Implementer (the reviewer replies to this name): `bsc-implementer-3` (Claude), pane `wF:p9`, worktree `/home/geoff/Projects/personal/bike-safety-ca-site-order`
- Reviewer (every round of the loop goes to it): `bsc-reviewer` (Codex), pane `wF:p2`
- Authorized scope: review requests and replies only
- Expires (UTC): `2026-12-19T15:03:00Z`

## Handoff, round 1

- Tree: `1796777049ed86b6f455a57e7d9401ab567afa6f`
- Snapshot: `/tmp/bsc-review/site-order-r1/` (`staged.diff` is against `4ff8ae2`)
- Tier: Small
- Intended behavior and acceptance criteria (Geoff's decision, 2026-12-19): in every
  report the stronger stand-out corners are ranked by the model's extra crashes (their
  `standout` place), as on the site. A serious or fatal crash is still said at its
  corner but no longer adds 1 or moves the corner up, reversing the 2026-12-09 report
  order. Grouping corners on one street into one place stays. The order of the places to
  watch (too few crashes) is unchanged.
- Changed areas:
  - `report/corner_states.py`: `ORDER["strong"]` is `{"site": "extra"}`; new
    `strong_how(order)` returns the site's order, which `_listing` (pages, crash map) and
    `actions.facts.choose` (every report) both read. A states file written before this
    may still say `"report": "score"`: it is ignored, so saved states need no rebuild.
    `strong_key` takes only "extra" now (raises on anything else). The `score` field is
    no longer written into new states files (no reader used it but the old report order).
  - `model/crash_history.py`, `actions/facts.py`: `SEVERE_WEIGHT`, `Corner.score` and
    `severe_words()` ("Each serious or fatal crash counts double.") removed.
  - Wording: the report's order sentence (`city_report.order`) and the facts' `rule`
    now say the list is in the site's order, by how many more bike crashes the model
    expects, and that a serious or fatal crash is said at its place but does not move it
    up. The rule's tie sentence ("Where two intersections are equal, the one with more
    students on estimated school routes comes first.") is dropped: stand-out places are
    unique, so the tie never arises (the tie-break key stays in `choose` for corners
    with no stand-out place). `facts.py`'s docstring and `docs/guide.md` say the same.
- Verification:
  - `make check` | this snapshot | pass, 2302 tests (one test of `severe_words` removed) | slow deselected | bsc-implementer-3
  - Tests (made-up data): `test_the_report_lists_the_stronger_corners_in_the_sites_order`
    (three made-up corners whose old score order differs; also an old states order
    naming "report": "score" is read as the site's), the ORDER assertion, the order
    sentence. Two fixtures that watched "the first two corners in list order" now watch
    the first corners of places 2 and 3 with room for two, since in the site's order the
    first two corners are both in the Main Street group (place 1) and the tests'
    premise (two corners in a row, room for one) needs them in separate places.
  - Local check, not committed: the 10 report cities' facts built with the base and with
    this snapshot (scratch, deleted). In all 10 the places are in the site's order once
    grouping is allowed for (each place's highest corner in increasing site order, no
    site corner skipped above the last listed), and the findings deck's first corner is
    the tour deck's first corner. 8 of 10 change order; in 3 the 25 change members
    (3 in, 3 out each); in 3 the briefing's 10 change. Corner names and ranks only, in
    the PR body.
- Settled decisions (do not re-report): the order is Geoff's decision; saved reports are
  not rebuilt here; the order of the places to watch is untouched.
- Known limitations: none known.

## Verdict, site-order-1, round 1

- Tree: 1796777049ed86b6f455a57e7d9401ab567afa6f
- The staged diff passed the reverse check. All 245 focused tests passed, including the separate Chrome two-page briefing test.
- I wrote and reloaded synthetic state files with both the new schema and the old report order and deliberately conflicting scores. At limits of 1, 2, 3 and 25 places, the reports followed the site order without skipping a stronger corner, keeping the three Main Street corners together. I did not repeat the ten-city comparison.
- SO-01 (confirmed, pre-existing, nonblocking). The adjacent paragraph in docs/guide.md around line 1358 excludes serious or fatal two-crash corners from places to watch and says modeled trips come first. In actions/facts.py, _watch_order prioritizes a serious or fatal crash, then school use, then extra crashes. A two-crash corner with one serious crash can lead the watch list. The new module introduction also describes trips to any destination where the ordering uses school routes. A documentation follow-up can align both descriptions without changing the watch order.
- Verdict: accepted

## Handoff, round 2

- Tree: `77f66fac41bfcc9b10d4b05205bca02eea9cb973`
- Snapshot: `/tmp/bsc-review/site-order-r2/` (`staged.diff` is against `4ff8ae2`, the whole change)
- SO-01 fixed (documentation only; the watch order is unchanged): `docs/guide.md`'s
  places-to-watch paragraph now says two-crash corners are watched however serious, in
  every page's order (`corner_states.ORDER["few"]`: serious or fatal first, then
  students on modeled school routes, then extra crashes). `actions/facts.py`'s module
  docstring says the same order, keeps the busiest-destination trips only as the
  heavy-use measure, and drops "Use by school routes only breaks ties", which was stale.
  Nothing else changed since round 1.
- Verification: `make lint` pass; `make typecheck` pass; `pytest tests/test_actions.py
  tests/test_city_summary.py tests/test_corner_states.py tests/test_report_align.py`
  222 passed (bsc-implementer-3, this snapshot). The full `make check` runs again before
  the commit.

## Finding ledger

| ID | Severity | Blocking | Location | Status | Evidence, fix commit, test |
| --- | --- | --- | --- | --- | --- |
| SO-01 | low | no | `docs/guide.md` watch paragraph; `actions/facts.py` docstring | fixed | round 2 snapshot; wording only |

## Verdict, site-order-1, round 2

- Tree: 77f66fac41bfcc9b10d4b05205bca02eea9cb973
- SO-01 resolved. The guide and module introduction now match the watch ordering in _watch_order and few_key. Verified the executable code is unchanged from round 1. The staged diff passed the reverse check and 221 focused tests passed. I excluded the Chrome print test that passed in round 1.
- SO-02 (confirmed, pre-existing, nonblocking). The adjacent heavy-use descriptions in docs/guide.md around line 1362 and src/bike_safety_ca/actions/facts.py around line 32 retain the median of stand-outs. In facts.py:1458–1478, heavy_use takes the 75th percentile of positive demand across the city’s ranked intersections. For 10, 20, 30, 40 and 50 trips the cutoff is 40, whereas the median is 30. Correct the threshold and population in a documentation follow-up. This does not affect the ranking change.
- Verdict: accepted
| SO-02 | low | no | `docs/guide.md` and `actions/facts.py` heavy-use wording | deferred | pre-existing; the threshold is not part of the ranking change; reported to the coordinator for a follow-up issue |

## Handoff, site-order-merge, round 1 (merge recheck)

- Implementer: bsc-implementer-3 (pane wF:p9)
- Reviewer: bsc-reviewer
- Loop: site-order-merge, limits 3 rounds and 60 minutes, started 2026-12-19T15:35:18Z
- Accepted head: `5b05146a29bccf2d4e51d6e4675a33672337987b`; new head: `40dd6a6de990f8e30627904e79b4409fb67b1ff6`
- Snapshot: `/tmp/bsc-review/site-order-merge-r1` (tree/, since_accepted.diff, pr_vs_main.diff)
- Tree: `7f02c610260991c80870b017e6208031e0b89daa`
- Purpose: the lower pull request squash-merged into main. I merged its final
  GitHub head (`23951e5502170b6070265034f2b2305f2d44aa55`) into this branch, then main; main's tree equals that
  head's tree, so the main merge kept the branch side. Please confirm
  `since_accepted.diff` holds only files main already had (no change to this
  pull request's own work), and that `pr_vs_main.diff` is this pull request's
  accepted change and nothing else.
- Checks: make check passed on the merged head (ruff, mypy, 2302 passed).

## Verdict, site-order-merge, round 1

- Tree: 7f02c610260991c80870b017e6208031e0b89daa
- Confirmed the merge preserved the PR’s work. Both diffs reverse cleanly. The eight files changed since acceptance are already on main and have no overlap with the PR diff. The PR contains the eight accepted documentation, source and test files plus the review handoff.
- Verified the merged tree hash. Reversing main’s eight updates in memory and excluding the handoff reproduced the exact accepted round 2 tree 77f66fac41bfcc9b10d4b05205bca02eea9cb973. No tests rerun for this merge-only review.
- Verdict: accepted
