# Review: corner-pages-both

## Current state

- Status: complete
- Next action: review round 2
- Base commit: `b5582f6`; snapshot: `/tmp/bsc-review/corner-pages-1-r2/`
- Open findings: CP-02 to CP-06 answered in round 2
- Decisions needed from the user: none

## Loop

- Loop ID and round: `corner-pages-1`, round 2 of at most 3
- Implementer (the reviewer replies to this name): `bsc-implementer` (Claude), pane `wF:p9`, worktree `/home/geoff/Projects/personal/bike-safety-ca-corner-pages`
- Reviewer (every round of the loop goes to it): `bsc-reviewer` (Codex)
- Authorized scope: review requests and replies only
- Expires (UTC): `2026-12-27T23:37:26Z`

## Handoff, round 1

- Tree: `24b211eae0db09084842b1a3fd4531a406615162`
- Tier: Standard
- Intended behavior: one page for each listed intersection covers biking and walking.
  Published addresses (`site/published-corners.txt`) all stay; walking corners get a
  page too, except those listed on just two crashes, whose name opens the walking map.
  Each page also gives, only where there is something to say: what its crashes share
  against the city's other intersections, the estimate beside the count, how the
  crashes happened, what the city's plan proposes, the route studies through it, the
  streets around it, and an email link to send an update.
- Changed areas: `site/corner_pages.py` (two sides, `More`), new `site/corner_parts.py`
  (the further parts), new `site/corner_drawings.py` (one headless Chrome run a city over
  a temporary copy of its crash map, to take the map's own diagrams), `plan_items.proposed`
  (which saved plan items are the plan's own proposals), `site/change_tips.py` (update
  link), `site/corner_history.py`, `site/walking_corners.py`, `site/build.py`,
  `site/style.css`, `docs/guide.md`, `site/how-to.md`.
- Verification: `make check` | staged tree | 3,062 passed, 1 skipped, exit 0 | run by
  bsc-implementer. All 750 pages of the 22 cities built from the real outputs: every
  published address present, 536 pages with a drawing, 256 with a plan part. The page was
  looked at on a phone and a desktop width in a mock-up made by the same code.
- Settled decisions (do not re-report): pages for walking-only corners, not for
  two-crash ones (the user). `plan_items.report_lines` and the city reports are unchanged
  on purpose: the user is to see a list of the report statements first. A plan item is
  kept or left out by the heading it was read under. An item that only names the street
  is left out. No drawing is stored: they are made at each build, and a build with no
  browser warns and goes without. Imports of `city_report`, `route_links` and `facts`
  inside functions are there because those import the site build.
- Known limitations and out of scope: no map is redrawn and nothing is published here.

## Verdict, corner-pages-1, round 1

- Tree: 24b211eae0db09084842b1a3fd4531a406615162
- CP-02 (confirmed, blocking) — site/corner_pages.py:442–458. The comparison includes crashes away from intersections. In a synthetic city with three after-dark crashes here, three after-dark at the only other intersection and 27 daytime crashes with si=None, more() returned 10% and flagged this corner as well above the rest. The other intersections actually have 100% after dark. Restrict the baseline to crashes assigned to intersections (including site 0), excluding the current intersection consistently.
- CP-03 (confirmed, blocking) — site/corner_pages.py:446–461, site/corner_parts.py:71–80, docs/guide.md:1358–1360. Only patterns that already passed shared() enter the multiple-testing correction. For example, 3/3 against 40% gives p=.064 and passes alone. A second pattern with 1/3 against 40% is dropped before correction. With both tests, neither passes. Run the correction across the eligible comparisons before display filtering. The claimed 10% false-alarm control also needs justification when using an estimated baseline (one other crash with no occurrence produces p=0). Otherwise omit the guarantee and qualify the label.
- CP-04 (confirmed, blocking) — site/how-to.md:117,125,128. The new text directs readers to click names for the combined page. In the main tables the walking name opens the walking map (build.py:1910–1913), and linked biking names open the crash map (build.py:1507–1515,3015–3027). Direct readers to “Page for this intersection” beneath the name where present, and distinguish the extra page links beyond the fold.
- CP-05 (confirmed, blocking) — site/corner_pages.py:415–423,503–511. Walking movements and the tests use every mapped year, while walking_corners.read filters the displayed pattern to the walking list's years. Three left turns during the ranking and five straight movements later would show all three turning left but eight movements, and the pattern would drop out of shared() for the comparison. Use the walking period consistently for the corner and baseline, and the walking ranking's period for its estimate caption instead of the bike file's. Apply the bike period to its baseline too.
- CP-06 (confirmed, nonblocking) — site/corner_pages.py:780. Pages that explain the walking estimate uses shops and bus stops credit streets alone. Use build.OSM_WALKING where the walking model is shown.
- Reverse diff check passed. Across the six changed test files 257 tests passed initially and two drawing tests failed when sandboxed Chrome exited with SIGTRAP. All three drawing tests passed outside the sandbox, covering all 259 tests across the runs. I did not rebuild from real outputs.
- Verdict: changes required

## Handoff, round 2

- Tree: `761bb4deeaa11cc7090f05251a6442f0af022bc4`
- CP-02 fixed: `_placed` keeps crashes at an intersection (`si` not None, site 0 included)
  for the baseline and for what is taken out of it. Test
  `test_a_corner_is_compared_with_other_corners_in_its_list_s_own_years`.
- CP-03 fixed: every pattern with enough crashes to be shown (`corner_clues.LEAST` known)
  is tested before any is dropped. Fisher's exact test replaces the binomial one, so a
  small baseline is not taken as certain. The guide no longer promises the 10%.
- CP-04 fixed: names in the lists are said to open the maps again, and the page is reached
  by "Page for this intersection".
- CP-05 fixed: `_years` gives each list's own years (`Walking.years` for walking), used for
  the corner, the baseline, the movements and the estimate's caption. Same test.
- CP-06 fixed: `OSM_WALKING` where the walking map is shown; the assertion in
  `test_walking_list.py` changed with it.
- Also changed since round 1: `corner_parts` and `plan_items` imported each other, so
  `python -m bike_safety_ca.plan_items` could not start. The imports are now inside the
  functions, with a test that loads each first. Every module was checked to load alone.
- Verification: `make lint`, `make typecheck`, and the six test files that cover the
  change pass. The full suite ran on this code: 3,065 passed, and the one failure was the
  credit assertion above, since corrected.

## Verdict, corner-pages-1, round 2

- Tree: 761bb4deeaa11cc7090f05251a6442f0af022bc4
- CP-02 and CP-05 resolved. In a synthetic city with different ranking periods, the bike comparison counted eight crashes here and 50% after dark elsewhere. Walking counted three here and 100% after dark elsewhere. Both excluded 27 crashes away from intersections, retained site 0 and used their own periods.
- CP-03 resolved. The correction includes eligible patterns before display filtering, Fisher’s exact test accounts for the comparison sample size, and the guide qualifies the result.
- CP-04 and CP-06 resolved. The guide distinguishes map links from the page link, and walking pages credit shops and bus stops.
- The reverse diff check and all 263 focused tests across the six changed test files passed, including Chrome drawings and import order. I did not repeat the full suite or real-city build. No open findings.
- Verdict: accepted
