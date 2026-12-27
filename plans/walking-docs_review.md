# Review: documentation for walking in all 22 cities

## Current state

- Status: complete
- Base commit: `4920e54`; snapshot: `/tmp/bsc-review/walking-docs-r3/`
- Decisions needed from the user: none

## Loop

- Loop ID and round: `walking-docs-1`, round 3 of at most 3
- Implementer (the reviewer replies to this name): `bsc-implementer` (Claude), pane `wF:p9`, worktree `/home/geoff/Projects/personal/bike-safety-ca-walking-docs`
- Reviewer (every round of the loop goes to it): `bsc-reviewer` (Codex)
- Authorized scope: review requests and replies only
- Expires (UTC): `2026-12-27T19:37:28Z`

## Handoff, round 1

- Tree: `5bee8d9f47e74491b412e9f54c91271c79971469`
- Tier: Standard
- Intended behavior and acceptance criteria:
  - How to use, Methods, README and the guide say that the site covers walking in all 22 cities, and how the walking map and list differ from the biking ones.
  - New page `site/methods/walking-intersections.md`; its figures are those of `docs/walking_model.md`. The Methods index lists it after the risky intersections.
  - The old rule ("2 or more of the same kind of collision") is gone wherever the site states it. The rule in the code is at least 3 crashes and at least 40% of those on record for the feature (`report/corner_clues.py`).
  - How to use also gains what it lacked: the intersection card, full screen on a phone, where Print is on a phone, "Know of a change here?", priorities that open the route map.
- Changed areas: Markdown; the order of the Methods index in `site/build.py`; one test that listed the links in `crashes.md` in order, which now also links the new page.
- Verification: `make check` on the staged tree: 3,021 passed, 1 skipped.
- Settled decisions (do not re-report):
  - The **Cause** filter and the maps of all 22 cities are described ahead of PR 563, PR 564 and the redraw; all are published together.
  - Pictures are not retaken here. That follows the redraw.
  - The front page and the slide tours wait for the user's choice of front page.

## Handoff, round 2

- Tree: `43152cd9a57a2a1becb848e16b71608de2e82992`
- Changes: Markdown only, for WD-01 to WD-03 (see the ledger).
- Verification: `make lint` and `make typecheck` pass; `tests/test_site.py`: 189 passed.

## Finding ledger

| ID | Severity | Blocking | Location | Status | Evidence, fix commit, test |
| --- | --- | --- | --- | --- | --- |
| WD-01 | P2 | yes | `site/how-to.md` | fixed | Confirmed in `cornerCard` and `showView`. The card is described by list, with its button, and choosing another view closes it. Round 3: step 5 under the lists names the same buttons, and only where crashes are on record; no other page names the old button |
| WD-02 | P2 | yes | `README.md`, `docs/guide.md` | fixed | Both say all 22 site cities have a walking map, and that ranking needs 100 pedestrian crashes at intersections |
| WD-03 | P3 | no | `site/methods/walking-intersections.md` | fixed | Says what the share is averaged over, and that it is not the result of the short list on a page |

## Verdict, walking-docs-1, round 1

- Tree: 5bee8d9f47e74491b412e9f54c91271c79971469
- WD-01 (confirmed, blocking) — site/how-to.md:68,129. Open a Risky intersection card and switch to Stand-out. The card closes despite “It stays open when you change views.” I reproduced this with test_movement_page._places, and movement_map.html:1478 calls map.closePopup(). Distinguish changing views from switching between biking and walking. The list card at movement_map.html:1055–1058 shows a comparison for stand-outs or an estimate for risky intersections, an optional most common pattern (which can be a minority), and “See the crash” or “See the N crashes” only when it has crashes. Describe those actions so readers can find them.
- WD-02 (confirmed, blocking) — README.md:12–18 and docs/guide.md:48–50. The README mentions a second map and the guide describes an optional setting. Neither tells readers that all 22 site cities have walking maps, as requested. State the coverage and distinguish it from eligibility for rankings, which requires 100 pedestrian crashes at intersections.
- WD-03 (confirmed, nonblocking) — site/methods/walking-intersections.md, “How far it has been checked”. The percentages match docs/walking_model.md. Include that they average the shares of later intersection crashes caught over lists of up to 5% of each city's intersections. Otherwise readers could take 31.6% as the result for the fixed list displayed on the page.
- Reverse diff check and 20 focused site tests passed. The 3-crash and 40% rule matches corner_clues.py. The handoff still shows `make check` on the staged tree: 3,021 passed, 1 skipped for verification at review time. Please record the actual check result.
- Verdict: changes required

## Verdict, walking-docs-1, round 2

- Tree: 43152cd9a57a2a1becb848e16b71608de2e82992
- WD-01 (confirmed, blocking, partly resolved) — site/how-to.md:129. Line 68 now describes the card and view change correctly, but step 5 still directs readers to “See this intersection's crashes”. Both lists use cornerCard (movement_map.html:995,1026,1058). In the map test harness, opening Risky row 1 gives “See the crash”, Stand-out row 1 gives “See the 2 crashes”, and Risky row 2 has no crash button. Replace the instruction at line 129 with “If the card lists crashes, select See the crash or See the N crashes to show them on the map.”
- WD-02 and WD-03 resolved. Both documents distinguish all 22 maps from the 100-crash ranking threshold. The methods page explains the averaging over list lengths up to 5%.
- The reverse diff check and 20 focused site tests passed. I also confirmed that changing views closes the card.
- Verdict: changes required

## Handoff, round 3

- Tree: `81e28111706e74be64108a99dd4fb8508d0929c5`
- Changes: one sentence in `site/how-to.md`, step 5, for the rest of WD-01.
- Verification: `make lint` passes; `tests/test_site.py`: 189 passed.

## Verdict, walking-docs-1, round 3

- Tree: 81e28111706e74be64108a99dd4fb8508d0929c5
- WD-01 resolved. Step 5 in site/how-to.md now makes the action conditional on recorded crashes and describes both button labels. The map test harness confirmed “See the crash” for one crash, “See the 2 crashes” for two and no crash button for zero.
- WD-02 and WD-03 remain resolved. No open findings.
- The reverse diff check and 20 focused site tests passed.
- Verdict: accepted

## Loop 2

- Loop ID and round: `walking-docs-2`, round 1 of at most 3. Loop 1 was accepted and pushed as `d62086e`.
- Reviewer: `bsc-reviewer` (Codex); implementer `bsc-implementer`, as above
- Expires (UTC): `2026-12-27T19:54:40Z`

## Handoff, walking-docs-2, round 1

- Tree: `c8ec6064ba56c70f941efd4f5098326ec8651cbf`
- Snapshot: `/tmp/bsc-review/walking-docs-2-r1/`. Its `staged.diff` is this change alone, against `d62086e`.
- Intended behavior: two pages say how a city's totals are counted once PR 564 is in (the user chose this rule): the report names the city, and the city's map shows the crash (`movement.city_crashes` in PR 564, not in this tree: `ours = crashes[crashes.in_city]; return ours if view is None else ours[ours.geometry.within(view)]`, used by both the summary step and the map).
- Changed: `site/methods/crashes.md`, `docs/guide.md`. Markdown only.
- Verification: `make lint` passes; `tests/test_site.py`: 189 passed.
- Settled: PR 564 merges before this one is published. Naming Los Altos as the example is meant: it is the one city this changes.

## Verdict, walking-docs-2, round 1

- Tree: c8ec6064ba56c70f941efd4f5098326ec8651cbf
- No findings. Both pages match the supplied PR 564 rule. The report must name the city, and a restricted map excludes crashes beyond its coverage. The guide keeps the wider area summary and ranking separate.
- The reverse diff check and 20 focused site tests passed. I used the handoff for PR 564’s pending implementation and the Los Altos example. I did not independently verify that PR or the underlying record.
- Verdict: accepted

## Loop 3

- Loop ID and round: `walking-docs-3`, round 1 of at most 3. Loop 2 was accepted and pushed as `bb81344`.
- Reviewer: `bsc-reviewer` (Codex); implementer `bsc-implementer`, as above
- Expires (UTC): `2026-12-27T20:06:23Z`

## Handoff, walking-docs-3, round 1

- Tree: `28a004979711988248a5bb7446a3a3e9b6c57405`
- Snapshot: `/tmp/bsc-review/walking-docs-3-r1/`. This is a merge of main (`c8b0a08`, PR 563, itself reviewed) into the branch, so `staged.diff` is mostly that pull request. Only the resolution is new.
- Resolution to check: two conflicts, both in `docs/walking_model.md`, where the two branches said the same thing in slightly different words (the status line, and that all 22 cities have the setting). Main's words are kept.
- Verification: `make check`, staged tree, 3,024 passed, 1 skipped.

## Verdict, walking-docs-3, round 1

- Tree: 28a004979711988248a5bb7446a3a3e9b6c57405
- No findings. The two resolved passages in docs/walking_model.md update the status date and preserve the statement that all 22 cities enable walking. The test reading the 22 site configurations confirmed that claim. The walking Methods entry and the earlier city-count wording remain intact.
- The reverse diff check and 23 focused tests passed. Review scope was the merge resolution and its interaction with the accepted documentation.
- Verdict: accepted
