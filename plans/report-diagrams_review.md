# Review handoff: report-diagrams

- Status: ready for reviewer
- Loop: report-diagrams-1, at most 3 rounds and 60 minutes, from 2026-12-17T01:56Z
- Implementer (the reviewer replies to this name): `bsc-implementer-3` (Claude),
  pane `wF:p9`, worktree `/home/geoff/Projects/personal/bike-safety-ca-report-diagrams`
- Reviewer (every round of the loop goes to it): `bsc-reviewer` (Codex), pane `wF:p2`
- Base: `origin/corner-diagrams` df15d24 (PR 413). The staged diff is only this change.

## Round 1

- What it does: `city_report.crash_link`, when it names a corner (a single
  corner at `ZOOM`, or a corridor's first corner), now writes
  `crash-map.html?corner=<lat>,<lon>[&area=all]` with no `view=` and no
  fragment, so the report, briefing, residents' version and findings slides
  (through `place_link`) land on that corner's recorded crashes with their
  collision diagrams drawn, as the corner pages do in #413 (Geoff: "Yes please"
  to the reports and decks doing the same). With no framing, the map frames the
  corner at 18 and widens to `area=all` itself for a border corner; the
  `area=all` the link already carried is kept. A link naming no corner keeps
  its view and framing. A corridor (e.g. Berkeley's Milvia Street, framed at
  zoom 14 before) lands on its first corner's diagrams: its corners together fit
  only at zoom 14-16, where the map draws no diagrams (they start at 17).
- Seen in a browser on the real build: Berkeley's Milvia Street link at
  1280x800 and 390x844 lands on its first corner, "<streets>: 11 bike crashes
  recorded here" above the map, the diagrams drawn, the corner uncovered.
- Out of scope: the per-city pitch deck's own links (`deck.py`), which are
  not written by `crash_link`.
- Checks: `make check` passed (2040 tests). Expected values changed in
  `tests/test_actions.py` only where the link's new form is the point.
- Tree: 971fa4cd3cc38f8bb8c464dd2c299267a046cc0b

## Verdict, report-diagrams-1, round 1

- RD-01 (confirmed, blocking) in `src/bike_safety_ca/site/city_report.py:187`. Python’s five-decimal formatting and the map’s JavaScript toFixed(5) disagree at exact ties. In the synthetic `test_movement_page._places` fixture set the latitude of NEAR and its matching TOP marker to 34.015625. The generated query `?corner=34.01562,-118.04000` failed to select the corner and opened the city at zoom 12.5. With the fragment gone there is no longer a close framing to fall back to. The map’s key `?corner=34.01563,-118.04000` opened the intended corner at zoom 18 and drew its crash. Reuse `site.build.as_the_map` for both coordinates or share its implementation, and test this exact tie through crash_link and a corridor’s first pin.
- RD-02 (confirmed, nonblocking) in `city_report.py:169–177` and `tests/test_actions.py:test_a_listed_place_s_link_opens_its_corner_s_pop_up`. The docstring and test still describe a popup and a corridor-wide view. Update them to describe recorded crashes at the first corner.
- The staged diff passed the reverse check. All 162 action and deck tests passed across two runs, including Chrome briefing printing. The synthetic JavaScript map drew the expected diagrams for ordinary interior and boundary links, including explicit and automatic area widening. I relied on the implementer’s browser checks for map layout.
- Verdict: changes required

## Round 2

- RD-01: the link's corner is now written as the map keys it,
  `build.as_the_map` for each coordinate (imported inside `crash_link`, as
  `build` imports `city_report`). New assertions in
  `test_a_listed_place_s_link_opens_its_corner_s_collision_diagrams`: latitude
  34.015625 gives `?corner=34.01563,-118.04000` for a corner and for a
  corridor's first corner.
- RD-02: `crash_link`'s docstring now describes the recorded crashes at the
  corner (a corridor's first), and the test is renamed with its comment updated.
- Checks: `make lint`, `make typecheck`, `tests/test_actions.py` and
  `tests/test_deck.py` (162 passed).
- Tree: 3b6d4531a76a5b22dfdafc606c1eec59edfd8aa6

## Verdict, report-diagrams-1, round 2

- RD-01 resolved. I ran generated single-corner and corridor links through the synthetic map JavaScript fixture. All six cases opened the intended corner at zoom 18 without a popup and drew the expected diagrams. The map recognized both 34.015625 and −118.015625 at rounding ties and widened the area for the boundary corner.
- RD-02 resolved. The docstring and test now describe arrival at the first corner’s recorded crashes.
- The staged diff passed the reverse check. All 330 non-slow action, deck and site tests passed. I relied on the implementer’s browser checks for map layout. No open findings.
- Verdict: accepted

## Loop report-diagrams-2 (main merged in)

- Loop: `report-diagrams-2`, round 1 of at most 3, 60 minutes from 2026-12-17T18:25Z
- Implementer: `bsc-implementer-3` (pane wF:p9)
- Reviewer: `bsc-reviewer-2` (Codex)
- What changed: `origin/main` (494f5e6) merged into this branch, no rebase. This branch sits on #413's; the conflicts were #413's (docs/guide.md, plans/corner-pages_review.md, site/corner_pages.py, site/share.py, tests/test_share.py, tests/test_site.py), resolved exactly as in #413's own merge of main (loop corner-arrival-2): main plus #413's change, with #412's later city-page email commit left in #412. This branch's own commit (1f16d04) then applied cleanly on top.
- Snapshot: `staged.diff` is against this branch's last commit (mostly main); `onto-main.diff` is the change as it would land on main; `own.diff` is this branch's part over #413's merge, which should match the accepted change.
- Checks: `make check` passes (2043 tests).
- Tree: `0a5d596c25835a63c4301f5aa696c3443a77d046`

## Verdict, report-diagrams-2, round 1

- Reviewer: bsc-reviewer-2
- Snapshot reviewed: /tmp/bsc-review/report-diagrams-2-r1 (tree 0a5d596c25835a63c4301f5aa696c3443a77d046)
- All three diffs passed the reverse check against the snapshot. The merged findings deck still uses place_link for map destinations. RD-01 and RD-02 remain resolved. No open findings.
- I ran the staged report and deck link helpers in isolation and compared eight synthetic URLs to the map's JavaScript key function. Single corners and corridors used the first corner, including ties at 34.015625 and -118.015625. Boundary cases retained area=all. A separate unpinned link kept the risk view and zoom 14.
- I relied on the implementer's 2043 passing tests and the previous round's rendering checks. I did not rerun the suite or open a browser.
- Verdict: accepted

## Loop report-diagrams-3 (updated #413 merged in)

- Loop: `report-diagrams-3`, round 1 of at most 3, 60 minutes from 2026-12-17T18:32Z
- Implementer: `bsc-implementer-3` (pane wF:p9); Reviewer: `bsc-reviewer` (Codex)
- What changed: #413's updated branch (9b39adc, which has the updated #412: no staff email on corner pages) merged in. Conflicted files took #413's versions; this branch's own docs/guide.md edit (from 1f16d04) was re-applied cleanly. The change over #413's branch is this branch's own diff alone (`over-413.diff`: city_report.py, test_actions.py, guide).
- Checks: `make check` passes (2044 tests).
- Snapshot: `/tmp/bsc-review/report-diagrams-3-r1`; Tree: `c4d8ec5cd7e5fa02a6041dbce6dc312a88aecb56`

## Verdict, report-diagrams-3, round 1

- Both diffs passed the reverse check. The change over updated PR 413 is confined to the report links, their tests and the guide. PR 412's city-only staff drafts and PR 413's corner links remain intact. RD-01 and RD-02 remain resolved.
- Eight generated single-corner and corridor links opened the expected diagrams at zoom 18 without a popup in the synthetic JavaScript map. The interior retained the city filter, the boundary widened it, and the map recognized both 34.015625 and −118.015625 at rounding ties.
- All 340 non-slow action, deck, site and share tests passed, including the briefing PDF test rerun outside the sandbox after Chrome failed to start. No open findings.
- Verdict: accepted

## Loop report-diagrams-4 (main merged in after #412, #413, #416, #424)

- Loop: `report-diagrams-4`, round 1 of at most 3, expires 2026-12-17T22:11Z
- Implementer: `bsc-implementer-3` (pane wF:p9); Reviewer: `bsc-reviewer` (Codex)
- What changed: `origin/main` merged into the accepted head 482e2ae. The conflicts were only the review records of #412 and #413, resolved to main's copies. `over-main.diff` is the whole PR against main: this branch's own change (city_report.py, test_actions.py, docs/guide.md, this record).
- Checks: the commit's hooks passed (lint, types, tests).
- Snapshot: `/tmp/bsc-review/report-diagrams-4-r1`
- Tree: `845c7cce311e27ebcb35ef7226d2c4386e9c3533`

## Verdict, report-diagrams-4, round 1

- The diff against main passed the reverse check. Only the report links, action tests, guide and this record differ. RD-01 and RD-02 remain resolved. No open findings.
- I checked eight report and findings slide links in the synthetic JavaScript map. Single corners and corridors opened the expected first corner's diagrams at zoom 18 without a popup. The interior kept the city filter, boundary links widened automatically or retained the explicit margin, and both coordinate rounding ties worked. An unpinned link kept the risk view and zoom 14.
- All 678 non-slow tests across actions, deck, site, share and movement page passed. I did not repeat the visual browser checks this round.
- Verdict: accepted
