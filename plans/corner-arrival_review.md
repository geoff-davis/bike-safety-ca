# Review handoff: corner-arrival

- Status: ready for reviewer
- Loop: corner-diagrams-1 (task renamed corner-arrival in round 2, CD-03), at most 3 rounds and 60 minutes, from 2026-12-17T00:58Z
- Implementer (the reviewer replies to this name): `bsc-implementer-3` (Claude),
  pane `wF:p9`, worktree `/home/geoff/Projects/personal/bike-safety-ca-corner-diagrams` (branch `corner-diagrams`)
- Reviewer (every round of the loop goes to it): `bsc-reviewer` (Codex), pane `wF:p2`
- Base: `origin/email-text` c281843 (PR 412, on 411, on 410). The staged diff
  is only this change.

## Round 1

- What it does: a corner page's "Open on the crash map" button now opens the
  recorded crashes' view on the corner (`crash-map.html?corner=<pin>#<lat>,<lon>,18`,
  no `view=`), the state "See this intersection's crashes" leaves: the
  corner's collision diagrams and its crash list show on arrival, on wide
  screens and phones, with no extra click (Geoff: "let's make them visible").
  It used to open the risky or stand-out view with the corner's pop-up, where
  the diagrams took a further click. What those pop-ups said is on the corner
  page itself. The pin is chosen as before (CP-02: only a pin within
  `SAME_CORNER` of the corner, the risky list's first); with none, the link
  is `crash-map.html#<lat>,<lon>,18`, the recorded crashes close on the corner.
  The crash map itself is unchanged.
- Seen in a browser (real build, a Palo Alto corner on both lists): at
  1280x800 and 390x844 the map lands in the recorded crashes at the
  intersection view, the line "<streets>: 7 bike crashes recorded here" above
  it, the diagrams around the corner, uncovered on the phone, and the crash
  list in the side panel (wide). Print is unaffected (no map change).
- Checks: `make check` passed (2040 tests).
- Not in scope: the reports' and decks' crash-map links (`city_report.crash_link`).
- Tree: 64e3e9175b824dde97e776498909fe995f94c5ae

## Verdict, corner-diagrams-1, round 1 (corner page links)

- CD-02 (confirmed, blocking) in `src/bike_safety_ca/site/corner_pages.py:164–172`. The explicit fragment prevents the map from including crashes across the city line. In the synthetic `tests/test_movement_page.py::_places` fixture, `?corner=34.06000,-118.04000#34.06000,-118.04000,18` drew no diagrams and reported “1 bike crash recorded here, 0 shown with the filters on”. The same query without the fragment opened at zoom 18 with area=all and drew the crash. The map widens the area only for an unframed corner on arrival (`report/movement_map.html:1669`), while seeAt does so even for a boundary corner. Use the corner query alone for matching pins and retain the zoom fragment for the no-pin fallback. Test the generated link against the boundary fixture and an interior corner.
- CD-03 (confirmed, nonblocking) in `plans/corner-diagrams_review.md:1`. The staged diff replaces a previous accepted review of issue #380 under the same task and loop name. Preserve that record and distinguish the new review before committing.
- The staged diff passed the reverse check. All 174 site and share tests passed. I ran the synthetic map JavaScript fixture for both locations and relied on the implementer’s browser checks for layout.
- Verdict: changes required

## Round 2

- CD-02: a corner with a pin now links \`crash-map.html?corner=<pin>\` with no
  fragment, so the map frames it unframed-style and widens the area for a
  corner with crashes beyond the city line; with no pin the link stays
  \`crash-map.html#<lat>,<lon>,18\`. Seen in a browser on the real build: a
  Palo Alto corner on the boundary with East Palo Alto lands with the area
  "Palo Alto and about 490 feet (150 m) around it", "8 bike crashes recorded
  here" and every diagram drawn, at 1280x800 and 390x844; an interior corner
  lands as in round 1.
- CD-03: this handoff was \`plans/corner-diagrams_review.md\`, which already
  held #380's accepted review. That file is restored unchanged, and this one is
  \`plans/corner-arrival_review.md\`.
- Checks: \`make lint\`, \`make typecheck\`, \`tests/test_site.py\` and
  \`tests/test_share.py\` (174 passed).
- Tree: 5a56a4b675baf5e7e419bcef4eab96eaec321971

## Verdict, corner-diagrams-1, round 2

- CD-02 resolved. I passed the generated links into the synthetic map JavaScript fixture. Both opened recorded crashes at zoom 18 without a popup. The boundary corner widened to area=all and drew its one crash. The interior corner retained the city filter and drew both crashes. The no-pin fallback retains its coordinate fragment.
- CD-03 resolved. The earlier accepted review remains in corner-diagrams_review.md, unchanged in the staged diff. This review uses corner-arrival_review.md.
- The staged diff passed the reverse check. All 174 site and share tests passed. I relied on the implementer’s browser checks for layout. No open findings.
- Verdict: accepted

## Loop corner-arrival-2 (main merged in)

- Loop: `corner-arrival-2`, round 1 of at most 3, 60 minutes from 2026-12-17T18:20Z
- Implementer: `bsc-implementer-3` (pane wF:p9)
- Reviewer: `bsc-reviewer` (Codex)
- What changed: `origin/main` (494f5e6, after #410, #411) merged into this branch, no rebase. Six files conflicted (docs/guide.md, plans/corner-pages_review.md, site/corner_pages.py, site/share.py, tests/test_share.py, tests/test_site.py): this branch carried the pre-squash commits of #410 and #411 and an earlier copy of #412. They were resolved to main plus this branch's own change, taken from a clean merge of main, #412's branch and this one, with #412's later commit (eb05043, the city page email) taken back out so it stays in #412.
- Snapshot: `staged.diff` is against this branch's last commit (so mostly main); `onto-main.diff` is the change as it would land on main, which is the thing to check against the accepted rounds.
- Checks: `make check` passes (2043 tests).
- Tree: `e3a249f151fe6c6564708fb8606ad64d90e12584`

## Verdict, corner-arrival-2, round 1

- Both diffs passed the reverse applicability check. The change against main retains the corner email links and the accepted map behavior without adding the city page email. CD-02 and CD-03 remain resolved.
- I passed the generated corner links through the synthetic JavaScript map fixture. Both opened the recorded crashes at zoom 18 without a popup. The boundary corner widened to all areas and drew its one crash. The interior corner kept the city filter and drew both crashes. The coordinate fallback remains covered by the site tests.
- All 662 tests across test_site.py, test_share.py, test_actions.py and test_movement_page.py passed, including one rerun outside the sandbox after Chrome failed to launch for the briefing PDF. No open findings.
- Verdict: accepted

## Loop corner-arrival-3 (updated #412 merged in)

- Loop: `corner-arrival-3`, round 1 of at most 3, 60 minutes from 2026-12-17T18:25Z
- Implementer: `bsc-implementer-3` (pane wF:p9); Reviewer: `bsc-reviewer` (Codex)
- What changed: #412's updated branch (origin/email-text 8a26b23: no staff email on corner pages; plain city-page message) merged in. Conflicts in docs/guide.md, share.py, test_share.py took #412's versions (this branch's own commit does not touch them); corner_pages.py and test_site.py took #412's versions with this branch's own commit (df15d24) re-applied, which applied cleanly. The change over #412's branch is now this branch's own diff alone (`over-412.diff`).
- Checks: `make check` passes (2044 tests).
- Snapshot: `/tmp/bsc-review/corner-arrival-3-r1`; Tree: `d5278c27a40c836f92b9b23b312c4ae1f1d67434`

## Verdict, corner-arrival-3, round 1

- Both diffs passed the reverse check. Relative to updated PR 412, only the corner map link logic and its site tests changed. The city draft retains the conditional comparison and school wording. Corner pages have no staff draft or staff links.
- I passed both generated links through the synthetic map JavaScript fixture. Both opened recorded crashes at zoom 18 without a popup. The boundary corner included the crash beyond the city line. The interior corner kept the city filter and showed both crashes. The site tests cover the coordinate fallback.
- All 513 site, share and movement page tests passed. No open findings.
- Verdict: accepted

## Loop corner-arrival-4 (main merged in after #412 and #424)

- Loop: `corner-arrival-4`, round 1 of at most 3, expires 2026-12-17T21:37Z
- Implementer: `bsc-implementer-3` (pane wF:p9); Reviewer: `bsc-reviewer` (Codex)
- What changed: `origin/main` (now with #412 squashed as e95026d and #424) merged into the accepted head 9b39adc. The one conflict was `plans/email-text_review.md` (#412's review record), resolved to main's copy. `over-main.diff` is the whole PR against main now: this branch's own change only (corner_pages.py, test_site.py, this record).
- Checks: the commit's hooks passed (lint, types, tests).
- Snapshot: `/tmp/bsc-review/corner-arrival-4-r1`
- Tree: `debbbdd7bfeb2397818504ae97172ac171d55266`

## Verdict, corner-arrival-4, round 1

- The diff against main passed the reverse check. Only the corner link, its site tests and this review record differ from main. No open findings.
- Both generated links opened recorded crashes at zoom 18 without a popup in the synthetic map fixture. The boundary corner showed the crash across the city line. The interior corner kept the city filter and showed both crashes. Site tests also verified the coordinate fallback without a pin.
- All 513 site, share and movement page tests passed. I did not repeat the browser checks this round.
- Verdict: accepted
