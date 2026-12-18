# Review: watch-rule

## Current state

- Status: complete (accepted in round 3)
- Next action: commit, push, open the PR; merge only on Geoff's word, after #434
- Base commit: `88d9d496665e8042b447790fb5e2dede20c064c7` (PR #434's head, branch no-before-after; this change is stacked on it); snapshot: `/tmp/bsc-review/watch-rule-r2/`
- Open findings: none yet
- Decisions needed from the user: none for the review (Geoff may still pick 3 years, or a serious crash as the flag; both are settings or small changes)

## Loop

- Loop ID and round: `watch-rule-1`, round 1 of at most 3
- Implementer (the reviewer replies to this name): `bsc-implementer-3` (Claude), pane `wF:p9`, worktree `/home/geoff/Projects/personal/bike-safety-ca-watch-rule`
- Reviewer (every round of the loop goes to it): `bsc-reviewer` (Codex), pane `wF:p2`
- Authorized scope: review requests and replies only
- Expires (UTC): `2026-12-18T16:52Z`

## Handoff, round 1

- Tree: `520a5dd4ab610300b9fb5523b13afafdd09e8b4e`
- Tier: Standard
- Intended behavior and acceptance criteria (Geoff, 2026-12-18; design in `plans/watch-rule_plan.md`):
  - A changed corner on the stand-out list ("More crashes than similar intersections") whose latest confirmed physical change is under `watch_months` (default 48, `--watch-years`) old goes on "Changed, still watching" (state `watching`, reason `watch_years`), whatever its crash counts.
  - While watched, `still_seeing` is true when its bike crashes over the usable months after the change (months > change + `GAP_MONTHS`) pass the list's own test (`crash_history.unusual`: at least 2 and chance at least 0.90), against the ranking's background scaled by the share of the agency's weighted months that fall after the change, with the prior shape recovered from the ranking CSV (`ranking_fit`).
  - `serious_years`: years of fatal or severe-injury bike crashes (COLLISION_SEVERITY 1 or 2) at the corner after the change month; shown as "A serious crash was recorded here in <years>." on watched corners only, never a count.
  - At `watch_months` or older: passes -> `noted`/`listed_since` (stays ranked with a dated note); fails -> `cleared`/`not_since` (off the numbered list, no mark, not on the watching list, not a place to watch); no usable month or no fit -> `watching`/`no_record`.
  - Note-only changes (paint only, ends here) unchanged: `noted` with that reason.
  - Without a ranking (`ranking=None`) `study` keeps the old share-test state; with one the share verdict is kept as `share_state`/`share_reason`, shown nowhere.
  - Readers still get no crash counts before/since (PR #434's rule). The writer (narrative) may now see `still_seeing` and `serious_years`.
- Changed areas and affected producers and consumers:
  - `checks/rough_change.py`: `WATCH_YEARS`, `CLEARED`, `RANKING`, `listed_since`, `ranking_fit`, `watch`, `study(ranking=, watch_months=)`, rows gain `still_seeing`, `serious_years`, `watch_years`; `main` reads the city's ranking CSV and `--watch-years`.
  - `checks/corner_change.py` `load`: events gain `serious` (reads COLLISION_SEVERITY).
  - `report/changed.py`: `UNLISTED`, `serious()`, `note()` flag and line, `split`/`watched`/`unwatched` drop cleared too.
  - `site/build.py`, `site/corner_pages.py`: cleared treated as off the numbered list.
  - `actions/facts.py`: cleared corners removed from candidates; `_change_line` carries the flag, years and window.
  - `actions/narrative.py` `CHANGE_KEEP`, `narrative_prompt.md` rule 8.
  - `site/city_report.py` `_changed_watching`: window in the intro, flag and serious line per row.
  - `docs/change_evaluation_method.md`: step 1, the list check section, what the report shows.
- Pattern inventory: every reader of change `state` (`grep '"watching"'` in src): `report/changed.py` (split, watched, unwatched), `site/build.py:856`, `site/corner_pages.py:93/98`, `actions/facts.py` (held_back by `== "watching"`, cleared filtered before), `site/city_report.py:2062` (`!= "noted"`: unchanged, cleared never reaches it since facts drops it), `movement_map.html` (`k.s` only ever noted/watching; split gives cleared no mark).
- Verification: `make check` | staged tree | 2204 passed, lint and mypy clean | none | bsc-implementer-3. Ran the rule on six cities' real output folders (aggregates sent to Geoff, not here).
- Condition inventory:

  | Condition | Test or probe | Caught / survived / not exercised | Note |
  | --- | --- | --- | --- |
  | note-only / young pass / young fail / young no record / old no record / old pass / old fail | `test_watch_rule.py::test_watch_follows_the_rule` | caught | |
  | listed_since: one crash, below background, zero background | `test_listed_since_needs_two_crashes_and_a_high_chance` | caught | |
  | ranking_fit shape recovery, zero background, missing file | `test_ranking_fit_recovers_the_prior_shape` | caught | |
  | study with ranking: listed_since, cleared, watching flag, no fit, no ranking | `test_study_decides_by_the_record_since_once_the_watching_years_are_over` | caught | |
  | serious after vs before the change, events without the column | `test_serious_crashes_since_the_change_give_their_years` | caught | |
  | cleared: split, unwatched | `test_cleared_corners_leave_the_list_with_no_mark` | caught | |
  | cleared in facts | `test_actions.py::test_a_cleared_corner_leaves_the_list_altogether` | caught | |
  | note / table wording | `test_watching_note_...`, `test_the_watching_table_...` | caught | |

- Settled decisions (do not re-report): 4 years default; flag = the listing test on the since record; serious crash is a dated line, not the flag; cleared corners get no mark or note; no counts before/since shown (PR #434); the share test stays as a tool.
- Known limitations and out of scope: the city config has no watch-years setting yet (CLI flag only); the scaled background assumes the corner's background spreads over months like the agency's crashes; `serious_years` counts crashes in the change month's following months including the gap months.

## Finding ledger

| ID | Severity | Blocking | Location | Status | Evidence, fix commit, test |
| --- | --- | --- | --- | --- | --- |

## Verdict, watch-rule-1, round 1

All 543 focused tests passed across watch_rule, rough_change, corner_change, actions, changed_marks, narrative and site, including the separately run synthetic briefing print test. The following cases use synthetic inputs.

| ID | Severity | Blocking | Location | Status | Evidence and proposed fix |
| --- | --- | --- | --- | --- | --- |
| WR-01 | High | Yes | checks/rough_change.py:414–419,496–508 | Confirmed | With the test fixture _city([80], serious=80), a January 2005 change and ranking={}, the watched corner reports 2006. Flagging (A, 2006) erases that year although the serious crash is still on record. The dated line uses the unflagged sample for the statistical test. Derive serious years separately from recorded bike events after the change month, including reports in short years. Keep the test on usable months. |
| WR-02 | Medium | Yes | site/build.py:1035–1037,1088–1090 | Confirmed | A city with one qualifying corner whose state is cleared prints “the crash map shows them as changed corners, still watching.” changed.split correctly gives it no mark. The unfiltered table includes cleared and watching alike. Distinguish these states or use neutral wording when all are removed. Check a mixture as well. |
| WR-03 | Medium | Yes | actions/facts.py:2060–2063, actions/narrative.py:179–195, actions/narrative_prompt.md:77–79 | Confirmed | With _city([70,80,90,100,110], serious=80) and fit (1,2), a listed_since corner reaches writer_input as state noted with serious_years [2006]. Rule 8 expressly invites the writer to cite these years although the line is for watching only. Limit the writer's flag and years to watching rows, including when reading previously generated facts, and qualify the prompt. |
| WR-04 | Medium | Yes | site/city_report.py:2113–2123 | Confirmed | A change aged 59 months with no fit remains watching/no_record. The report says every corner is ranked again or leaves after four years. Explain that it stays under watch if the comparison cannot yet be made. |
| WR-05 | Medium | Yes | checks/rough_change.py:578–584,613–622,659–661 | Confirmed | --watch-years -1 passes argument validation and supplies -12 months. A four-month-old change with zero observed crashes and a valid fit then clears immediately. Reject negative windows before loading inputs and at the rule boundary. |

- Verdict: changes required

## Handoff, round 2

- Tree: `fdf0027848ad3d505160e80cabc7125e9e18db36`
- Snapshot: `/tmp/bsc-review/watch-rule-r2/` (staged.diff against base 88d9d49, as in round 1)
- Findings answered:
  - WR-01 fixed: `serious_years` comes from every recorded bike event at the site after the change month (`events`, before the flagged-year filter and the `[start, last]` window); the test still uses usable months. Test `test_serious_years_keep_flagged_and_late_years`.
  - WR-02 fixed: `build._any_watching`; the emptied list says the map shows "the ones still being watched" when any is watching, and "none has had enough bike crashes since its change to stand out again" when all are cleared. Test `test_a_list_emptied_by_watched_corners_says_so` covers watching, mixed and all-cleared.
  - WR-03 fixed: `narrative._no_before_after` keeps `still_seeing`/`serious_years` on watching notes only (also for facts written earlier); prompt rule 8 says so. Test `test_the_writer_gets_the_flag_for_watched_corners_only`.
  - WR-04 fixed: the watching intro adds that a corner with no usable record since its change stays until it has one. Test `test_the_watching_intro_says_a_corner_without_a_record_stays`.
  - WR-05 fixed: `--watch-years` below 1 is a parser error; `study` and `watch` raise on negative `watch_months`. Test `test_negative_watching_years_are_refused`.
- Two further fixes found by the implementer on real data (aggregates only):
  - The ranking numbers its intersections apart from `corner_change.load`'s sites (median 1 km apart by id), so round 1 looked up another corner's fit. `ranking_fit` is now keyed by (lat, lon) and `by_site(fit, site_at)` matches by place within `nearest_site`'s radius. Test `test_ranking_fit_recovers_the_prior_shape_by_place`.
  - The record since used the whole record's prior shape, a stronger pull to background than the list gives a corner with that small a background. Now shape = full shape x part ** (2 - p), i.e. `background_since ** (2 - p) / alpha`; `ranking_fit` returns (background, shape, p). Test `test_the_record_since_gets_the_prior_shape_of_its_own_background`.
- Docs: the list-check section says how the bar is set and what the window check found.
- Checks: `make lint`, `make typecheck` clean; `pytest tests/test_watch_rule.py tests/test_changed_marks.py tests/test_narrative.py tests/test_actions.py tests/test_rough_change.py tests/test_corner_change.py tests/test_site.py tests/test_past_changes.py`: 561 passed. Full `make check` runs before the commit.
- Settled (Geoff, 2026-12-18): fixed 4 years stays the default after a test of windows set by expected crashes and by city crash rate (none did better); still a setting.

## Verdict, watch-rule-1, round 2

- WR-01 through WR-05 resolved. The dated line includes recorded serious crashes in flagged and late months, the empty list distinguishes cleared from watched corners, the writer sees flags only for watched rows, the intro covers an unavailable comparison, and negative windows are rejected.
- Verified tree fdf0027848ad3d505160e80cabc7125e9e18db36. All 561 focused tests passed across the eight files named in the handoff.
- WR-06 (high, confirmed, blocking), checks/rough_change.py:360–372 and 687. by_site uses setdefault, so the first ranking row within the radius can displace an exact match. I projected a site x at (37, -122) to EPSG:3310, with the next site 200 m east. A ranking row at (37.00018, -122) with fit (20, 20, 1) and one at (37, -122) with fit (1, 1, 1) both mapped to x. Using the test fixture _study(_city([70, 80, 90, 100, 110]), ranking=rank), the first order cleared x and reversing the rows returned noted/listed_since. The CSV is score-sorted, so this can systematically prefer a farther intersection. Keep the nearest fit to the site's own coordinates, handle ambiguous ties deterministically, and test both row orders. A spatial index or querying only the changed sites would also avoid scanning the full site geometry once per ranking row.
- Verdict: changes required

## Handoff, round 3

- Tree: `10dee3eb395c7337494b6ddf5d180b38c3a91b57`
- Snapshot: `/tmp/bsc-review/watch-rule-r3/` (staged.diff against base 88d9d49)
- WR-06 fixed: `by_site(fit, places, to_xy, radius=NEAR_M)` now goes the other way: for each changed site (its projected point from `sites.geometry`), the ranked intersection nearest that point within 30 m, ties broken by sorted (lat, lon), so table order never decides. Only the changed sites are looked up. Tests `test_ranking_fit_recovers_the_prior_shape_by_place` (far site left out) and `test_by_site_keeps_the_nearest_ranked_intersection_whatever_the_order` (both orders, exact vs 20 m, and a tie).
- Re-ran SF, Berkeley and Cupertino on real data with the change: the stand-out states are the same as before the fix (aggregates only).
- Checks: `make lint`, `make typecheck` clean; `pytest tests/test_watch_rule.py tests/test_rough_change.py tests/test_corner_change.py tests/test_changed_marks.py` passed. Full `make check` before the commit.

## Verdict, watch-rule-1, round 3

- WR-06 resolved. I reran the projected-coordinate example in both ranking orders. Both selected the exact match over the point 20 m away and returned noted/listed_since. Equidistant candidates gave the same result in both orders. Matches at 30 m were accepted, those at 30.01 m were excluded, and a missing fit kept the older corner watching/no_record.
- Verified snapshot tree 10dee3eb395c7337494b6ddf5d180b38c3a91b57. All 562 focused tests passed across the eight files, including the separately run synthetic briefing print test. No open findings.
- Verdict: accepted

## Loop watch-rule-merge-1, round 1 (bsc-implementer-3): the merge of main

- New loop (loop watch-rule-1 ended accepted in round 3; this checks only the later merge with main, as the merge script requires). Limits: 3 rounds, expires 2026-12-18T18:48:11Z. Standing yes for changed-corners Codex loops; Geoff typed "merge 435" at 17:34Z.

- Tree: 09e16aea545d435337d2929ec47ad71b8338a787
- Snapshot: `/tmp/bsc-review/watch-rule-r4/` (tree/ is HEAD 30baea9; merge.diff is the accepted tree 10dee3e against it)
- Why: #434 was squash-merged into main, so this stacked branch conflicted with main in every file it shares with #434. 30baea9 merges main and resolves each conflict to this branch's side, except plans/no-before-after_review.md, which takes main's (it has #434's round 3). The merge script will not take a hand-resolved merge without a review of the result.
- Please check: merge.diff holds only plans/no-before-after_review.md (main's copy), uv.lock (Dependabot #354-#357, as on main) and this handoff; nothing of the rule was lost.
- Checks: make check on 30baea9, 2210 passed.

## Verdict, watch-rule-merge-1, round 1

- Tree: 09e16aea545d435337d2929ec47ad71b8338a787
- Verified the merged snapshot hash. Reversing merge.diff in memory reproduced the accepted round 3 tree 10dee3eb395c7337494b6ddf5d180b38c3a91b57 exactly. All watch-rule code and tests are unchanged.
- Only the two review records and four type stub updates in uv.lock differ. No findings. I did not rerun tests for this merge-only review.
- Verdict: accepted
