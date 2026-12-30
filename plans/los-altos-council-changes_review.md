# Review: los-altos-council-changes

## Current state

- Status: complete (both loops accepted)
- Next action: none; the pull request waits for Geoff's word to merge
- Base commit: `4ac76279de2f234dc9e5a27ece5fd61bb08ab6a6`; snapshot: `/tmp/bsc-review/los-altos-council-changes-r2/`
- Open findings: none
- Decisions needed from the user: whether an all-way stop should count for people walking (in the pull request text; not for the reviewer)

## Loop

- Loop ID and round: `los-altos-council-changes-1`, round 1 of at most 3
- Implementer: `bsc-implementer` (Claude), pane `wF:p9`, worktree `/home/geoff/Projects/personal/bike-safety-ca/.claude/worktrees/los-altos-council-changes`. That pane runs a remote-control host, not a prompt: **please append the verdict to this file and send no prompt to the pane.** I poll this file.
- Reviewer (every round of the loop goes to it): `bsc-reviewer` (Codex)
- Authorized scope: review requests and replies only
- Expires (UTC): `2026-12-30T15:36:06Z`

## Handoff, round 1

- Tree: `a94418e12b238546cc422c96d82aa23de28579df`
- Tier: Small (data only: two YAML files, no code)
- Intended behavior and acceptance criteria: `config/streets/changes.yaml` gains Los Altos street changes confirmed in the city council's packets, at the corners on the city's risky and stand-out lists (biking and walking) that lie on a changed stretch, and at four corners on no list with a new all-way stop or beacon. Every new confirmed change has one answer in `walking_answers.yaml` with the same month and exact label. No corner enters or leaves a list, and no number on a list changes.
- Changed areas and affected producers and consumers: read by `checks.rough_change` (biking and `--walking`), `checks.change_files`, `checks.past_changes`, `report.events`, `report.corner_states`, `actions.facts`, `site.build`. The Los Altos map on disk was made from the old lists, so the site build stops until Los Altos is redrawn; that is intended.
- Verification (all on this tree, run by the implementer):
  - `make lint`, `make typecheck`, `make test`: pass (3549 passed, 1 skipped).
  - `rough_change` and `rough_change --walking` on a scratch copy of the current Los Altos folder: 25 corners, 0 not placed. The old lists run the same way give the live file's corners exactly.
  - `corner_states.decide` on both rankings with the old and new change files: every place, stand-out place and list number is the same.
  - Biking: Covington / South Springer, Arboretum / Foothill / Grant, Berry / Miramonte and East Portola / Jordan become "watching"; North El Monte / South Clark and Mills / North El Monte "cleared"; none is a stand-out. The rest are notes. Walking: only Mills / North El Monte counts ("cleared"); the rest are notes.
- What the sources say, for checking the wording (I read each page):
  - June 9, 2026 packet p. 163, under "BICYCLE LANE INSTALLATION": "Class II with delineators - Springer Road from 905 Springer to Fremont Road"; "Class II with delineator - Grant from Grant Road/Foothill Expressway to Homestead Road"; "Class III Main Street from Foothill Expressway to State Street"; "Class II with delineators-S. El Monte Ave from Cuesta Drive to Clar Ave". The list before it is headed "NEW RECTANGULAR RAPID FLASHING BEACON (RRFB) - PENDING INSTALL".
  - October 13, 2026 packet p. 132: the project is complete; "delineators have been installed along Springer Road".
  - June 28, 2022 packet pp. 22-24: Fremont Avenue "from Grant Road to easterly the City Limit near Stevens Creek"; "Construction began in October 2021 and was completed in March 2022"; "adding buffered green bike lanes and crosswalks".
  - Award report pp. 55-56: "extensive new high visibility striping and enhanced signage"; Edith Ave, Cypress Dr to 4th St, Gardner Bullis Elem.; Covington Rd, Miramonte Ave to Grant Rd, Blach Middle; "Miramonte Ave & Berry Ave All-Way STOP"; "Jordan Ave & E Portola Ave All-Way STOP". November 14, 2023 packet pp. 134-139: construction completed per plans and specifications.
  - August 23, 2022 packet pp. 10-13: El Monte between Almond and S. Clark; buffered bike lanes, low-profile rubber curbing, all-way stop at N. El Monte and S. Clark, flashing beacon at El Monte and Mills; substantially complete September 2021, fully complete May 2022.
- Settled decisions (do not re-report): months are the latest the work can have been finished; plastic-post lanes are `bike_lane`, not `note_only`; all-way stops are `other` (as in the Palo Alto list) and do not count for walking; corners on no list along the bike-lane stretches are left out; the Miramonte Avenue crosswalks (Loraine to A Street) and South El Monte / Hawthorne crosswalks from the same project are left out, no listed corner being there.
- Known limitations and out of scope: redrawing the map and publishing.

## Finding ledger

| ID | Severity | Blocking | Location | Status | Evidence, fix commit, test |
| --- | --- | --- | --- | --- | --- |

## Verdict, los-altos-council-changes-1, round 1

- Tree: a94418e12b238546cc422c96d82aa23de28579df
- No blocking findings. All 15 added change entries match exactly one walking answer per distinct month and label, covering 10 new answers. Only Mills Avenue and North El Monte Avenue counts for walking among the additions. The configured lists have 25 distinct mapped locations, and the original signal change at West Edith remains separate from the later striping note.
- Verification: The reverse patch check and all 78 focused tests passed across test_change_files.py, test_change_lists.py, test_rough_change.py, test_past_changes.py, test_corner_states.py and test_changed_marks.py. I checked the YAML against the supplied packet excerpts and verified answer coverage, map label lengths and date ordering. I did not independently open council packets, rerun real rankings or redraw the map.
- Verdict: accepted

## Handoff, loop 2, round 1

- Loop: `los-altos-council-changes-2`, round 1 of at most 3; expires (UTC) `2026-12-30T16:22:24Z`; same reviewer and same reply rule (append here, no prompt).
- Tree: `39e7f11262121a3082dbdd3335421088c86376e7`
- What changed since the tree accepted above: `main` moved by one merged pull request (#615), and Geoff confirmed one more change, now the last entry of `changes.yaml`, with its answer in `walking_answers.yaml`: the rebuilt Hetch Hetchy path crossing at Los Altos Avenue / Margarita Court, `crossing`, 2025-10, a physical change. Nothing else is different.
- Acceptance criteria: this replaces "no corner enters or leaves a list" above. One biking stand-out, Los Altos Avenue / Margarita Court (number 3 today), moves to "Changed, still watching", and the five below it move up one. The risky lists and the walking stand-outs stay as they are.
- Verification: `make lint`, `make typecheck`, `make test` pass (3550 passed, 1 skipped). `rough_change` and `--walking` place all 26 corners; Margarita Court is "watching" for biking and "noted" for walking. `corner_states.decide` before and after: only its number goes, and those below it shift by one; the walking result is unchanged.
- What the sources say: June 23, 2026 packet pp. 37-39: "installation of four (4) ADA-compliant curb ramps, signing and striping, curb and gutter installation, rolled curb installation", completed, contract May 1, 2025, no street named. Grant form (file 394, p. 59): "Reconstruction of curb ramps to the Hetch Hetchy Class I Pathway ... including crosswalks, advance yield lines ... where the pathway approaches and intersects with Los Altos Avenue and Estrellita Wy". Complete Streets Commission minutes, October 29, 2025: a commissioner "informed about using the bike path at Hetch Hetchy Trail after the improvement made by the City".
- Settled decisions: `counts: false` for walking, as the acceptance names ramps, signs and striping but no crosswalk; the month is the latest it can have been in use.

## Verdict, los-altos-council-changes-2, round 1

- Tree: 39e7f11262121a3082dbdd3335421088c86376e7
- No blocking findings. Removing only the new crossing and its walking answer in memory reproduced both previously accepted YAML blob IDs. All 15 distinct confirmed month and label pairs have matching answers across 26 mapped locations. A synthetic placement of Margarita Court returned “watching” for biking and “noted” for walking.
- Verification: The reverse patch check and all 78 focused tests passed across test_change_files.py, test_change_lists.py, test_rough_change.py, test_past_changes.py, test_corner_states.py and test_changed_marks.py. I checked the wording against the supplied excerpts. I did not independently open the packets or verify actual list positions against real maps.
- Verdict: accepted
