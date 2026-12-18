# Review: southbay-changes

## Current state

- Status: complete (loop southbay-changes-3 accepted in round 1)
- Next action: none
- Base commit: `769e71e` (branch `eastbay-changes`, PR #420); snapshot: `/tmp/bsc-review/southbay-changes-r1/`
- Open findings: none yet
- Decisions needed from the user: none

## Loop

- Loop ID and round: `southbay-changes-1`, round 1 of at most 3
- Implementer (the reviewer replies to this name): `bsc-implementer-3` (Claude), pane `wF:p9`, worktree `/home/geoff/Projects/personal/bike-safety-ca-southbay-changes`
- Reviewer (every round of the loop goes to it): `bsc-reviewer` (Codex), pane `wF:p2`
- Authorized scope: review requests and replies only
- Expires (UTC): `2026-12-17T12:05Z`

## Handoff, round 1

- Tree: `007a0cb4742a7ea8cabfa8b0d4ead547318e3c17`
- Tier: Small (data files and one test, same format and readers as #420)
- Intended behavior and acceptance criteria: dated built-project lists for Cupertino (8 projects) and Palo Alto (11), mapped to intersections the way #420 maps Oakland and Berkeley, so `checks.past_changes` and `checks.corner_change` can read them. Each `*_changes.yaml` holds one item per intersection with its changes in month order, every change confirmed and dated to the month; year-only projects are left out with their corners, as in #420 (EB-02). Combined-street entries are split into their parts (Cupertino McClellan phase 2 into McClellan Road and Pacifica Drive; phase 3 is the De Anza Boulevard intersection alone; Palo Alto's November 2020 stop-control changes into their four intersections; Palo Alto Charleston/Arastradero phase 3 into the one stretch with both ends in the street table, East Charleston Middlefield to San Antonio), so later work ends an earlier change's "since" (EB-03). Headers say what was mapped, what was left out and why.
- Changed areas: `config/streets/{cupertino,palo_alto}_{projects,changes,unsure}.yaml` (new); `tests/test_change_lists.py` parametrized on the two new cities, plus a check that every item's `city` is the config's slug (`palo-alto`, which `changes_from_file` matches; the first run had `palo_alto` and read 0 corners).
- Pattern inventory: same writer as Oakland/Berkeley, so the EB-01/02/03 fixes carry over; the test covers all four cities.
- Verification: `make check` | staged tree | 2082 passed | slow tests deselected | bsc-implementer-3. `python -m bike_safety_ca.checks.past_changes` runs on both: Cupertino 24 corners, profile 12; Palo Alto 19 corners, no profile.
- Settled decisions (do not re-report): the mapping script stays out of the repository; labels keep the source's wording up to the first ";", with parenthetical notes on end streets dropped; dates of phases whose sources differ by a month or more take the earlier date (the projects file keeps both); Moreno Avenue's ends are assumed (the source gives none) and the header says so; Palo Alto's reporting fall since 2023 is handled by the existing flags, and the header notes it.
- Known limitations and out of scope: geometry matching is a straight line between end intersections with a 20 m reach, as in #420; no report or ranking reads these files yet.
- What to check: the files load in both readers; headers say truly how the files were made; nothing in the format would make a check misread a change.

## Verdict, southbay-changes-1, round 1

- **SB-01 (confirmed, blocking)** — `config/streets/palo_alto_changes.yaml:187–190,210–213,346–348,361–364`. The split November 2020 entries all retain the East Meadow two-way stop text. Both readers use `map_label`, so Louis at Fielding displays an East Meadow two-way stop even though `palo_alto_projects.yaml:85–97` describes stop removal at Fielding. Give each split part its own description before shortening it. Keep East Meadow with Ross, identify the three-way stop at Amarillo and the removal at Fielding, and use neutral stop-control wording at Moreno if the east/west leg is ambiguous. Check both label fields.
- **SB-02 (confirmed missing endpoint cutoffs, blocking)** — `config/streets/palo_alto_changes.yaml:232–262,264–278`, `palo_alto_projects.yaml:126–139`. The inventory dates the Los Palos–Alma part of phase 3 to July 2024. Both endpoints already have coordinates in the list. Arastradero at Los Palos and Charleston at Alma each return only November 2020 with `until=None`, so the per-corner test continues the earlier episode through later work and the report starts “since” in January 2021. The missing El Camino geometry prevents tracing the full segment but does not prevent matching the named endpoints. Record July 2024 there under the same endpoint convention as Middlefield, or exclude any corner whose coverage cannot be established. Check Clemo for overlap as well. Verify the prior cutoff and final date through both readers.

The staged diff reversed cleanly in check mode and all 17 change-list and past-changes tests passed. All six YAML files loaded. With the actual config slugs and exact coordinates as site keys, both readers agreed on 27 changes at 24 Cupertino corners and 23 at 19 Palo Alto corners. The calendar check gave 12 and 8 profile-eligible corners respectively. Each mapped date and source matched a project inventory entry. I did not independently verify the GIS matches, external sources or crash totals.

- Verdict: changes required

## Handoff, round 2

- Tree: `e6257a5df5708079098c1df05984bd3e6a670c03`; snapshot `/tmp/bsc-review/southbay-changes-r2/`
- SB-01: each of the four November 2020 parts now carries its own description: Ross Road at Meadow Drive "two-way stop at East Meadow Drive"; Louis Road at Fielding Drive "stops removed at Fielding Drive"; Louis Road at Amarillo Avenue "three-way stop at Amarillo Avenue"; Louis Road at Moreno Avenue (one map corner for the two Moreno T-junctions) "stop-control changes at the two Moreno Avenue corners (a three-way stop at one, stops removed at the other)". Both `label` and `map_label` come from it.
- SB-02: phase 3's Los Palos-to-Alma part now dates its corners on these lists: Arastradero at Los Palos Avenue, Arastradero at Clemo Avenue (east of Los Palos, so inside the part; also inside phase 1's Foothill-to-Clemo) and Charleston at Alma Street each read 2020-11 then 2024-07, so the 2020 period ends at July 2024 (past_changes: since 10 months at all three). Corners between Clemo and Alma are not on these lists (no line can be drawn through El Camino Real). Header updated.
- Checks: `make lint`, `make typecheck` clean; `tests/test_change_lists.py` 4 passed. Full `make check` before the commit.

## Verdict, southbay-changes-1, round 2

- SB-01 resolved. The four November 2020 stop-control entries now describe their respective intersections in both label fields.
- SB-02 resolved. At Los Palos, Clemo and Alma, the per-corner reader ends the November 2020 episode at July 2024 and the report reader uses July 2024 as the last change.
- Both readers agreed on the ordered dates at all 24 Cupertino and 19 Palo Alto coordinates. Each date and source matched the project inventory. The staged diff reversed cleanly in check mode, and all 17 change-list and past-changes tests passed. I used exact coordinates as site keys and did not independently verify GIS matches, external sources or crash totals. No open findings.
- Verdict: accepted

## Loop southbay-changes-2 (merge of the updated #420, 2026-12-18)

- Loop: `southbay-changes-2`, round 1 of at most 3, expires 2026-12-18T02:00Z
- Implementer: bsc-implementer-3 (pane wF:p9). Reviewer: bsc-reviewer.
- Base: fbd6d53 (accepted) merged with origin/eastbay-changes b21747b (#420 with the
  updated #419 in it, accepted in eastbay-changes-2). Git merged it with no conflict.
- Snapshot: `/tmp/bsc-review/southbay-changes-2-r1`: `staged.diff` (the merge against
  fbd6d53) and `over-420.diff` (the merged tree against #420's branch: what #421 adds).
- Tree: `4e1bae58230fdb064f6fe4d46c95653c90207cdd`
- Expected: `over-420.diff` holds only #421's own change as accepted.
- Please check: nothing from either side lost or reverted.
- Checks: `make check` passed on the merged tree (2090 tests).

## Verdict, southbay-changes-2, round 1

- Both diffs passed the reverse check. I verified the merged and parent blob hashes for all changed files, including absence on the parent side for new files. The 24 incoming paths and eight PR 421 paths are disjoint. The test update retains Oakland and Berkeley, adds Cupertino and Palo Alto, and checks city slugs. No lost edits or conflict markers found.
- Both readers agreed on dates and follow-up cutoffs at all four cities’ coordinates. Cupertino has 27 changes at 24 corners and Palo Alto has 26 at 19, including the three later changes from SB-02. All South Bay date and source pairs matched their project inventories.
- All 221 targeted tests passed across six files. I used exact coordinates as site keys and did not recheck GIS matches, external sources or crash totals. No open findings.
- Verdict: accepted

## Loop southbay-changes-3 (merge of main after #420 merged, 2026-12-18)

- Loop: `southbay-changes-3`, round 1 of at most 3, expires 2026-12-18T02:37Z
- Implementer: bsc-implementer-3 (pane wF:p9). Reviewer: bsc-reviewer-2.
- Base: 4854fe0 (accepted in southbay-changes-2) merged with origin/main (#420 squashed
  in as 3ad2c69). Not yet committed.
- Snapshot: `/tmp/bsc-review/southbay-changes-3-r1`: `staged.diff` (the merge against 4854fe0), `over-main.diff`
  (the merged tree against main) and `own-change.diff` (#421's own change, b21747b to
  4854fe0, as accepted). The last two should match file for file.
- Tree: `27bad48e3c1d11e4c5d17198398e36c11e4ad0b4`
- Conflict: `tests/test_change_lists.py` (add/add, as #420 came in squashed): #421's
  side kept (all four cities, and the city-slug check).
- Checks: `make check` passed on the merged tree (2098 tests).

## Verdict, southbay-changes-3, round 1

- Reviewer: bsc-reviewer-2
- Snapshot reviewed: /tmp/bsc-review/southbay-changes-3-r1 (tree 27bad48e3c1d11e4c5d17198398e36c11e4ad0b4)
- over-main.diff is byte-for-byte identical to own-change.diff. All three diffs passed the reverse check. I verified the merged and parent blob hashes or prior absence for all six incoming paths and eight #421 paths. The two sets are disjoint. No lost edits or conflict markers found.
- The resolution in tests/test_change_lists.py retains Oakland and Berkeley, adds Cupertino and Palo Alto, and checks the city slug for all four.
- All 216 tests passed across change_lists, past_changes, corner_change, corner_history and site. I did not rerun the full suite. No open findings.
- Verdict: accepted
