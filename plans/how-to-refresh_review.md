# Review: how-to-refresh

## Current state

- Status: complete
- Next action: none, accepted in round 2
- Base commit: `8194b38601c86ac5a5bc4e5ef9e16e0d4cb72274`; snapshot: `/tmp/bsc-review/how-to-refresh-r1/`
- Open findings: none
- Decisions needed from the user: none

## Loop

- Loop ID and round: `how-to-refresh-1`, round 1 of at most 3
- Implementer: `bsc-implementer-how-to` (Claude, a remote session with no pane: write the verdict in this file; no prompt back is needed), worktree `/home/geoff/Projects/personal/bike-safety-ca/.claude/worktrees/bridge-cse_01DV634GjpRwCeN8wSsgLXrr`
- Reviewer (every round of the loop goes to it): `bsc-reviewer` (Codex)
- Authorized scope: review requests and replies only
- Expires (UTC): `2026-12-31T16:38:00Z`

## Handoff, round 1

- Tree: `413abe767e60d55d359e24ebe22202c1ee4640c1`
- Tier: Standard
- Intended behavior and acceptance criteria:
  - `site/how-to.md` agrees with what the site build and the crash map show now: the four
    lists and their order, the row rule for intersections with two crashes, the Streets to study
    view, the "On both lists" button and double border, and the PDFs a city page offers.
  - The demo city has made-up pedestrian crashes when its config says `walking: true`
    (`demo._on_foot`, `demo._nearby`). Without it, every table is as before.
  - `scripts/guide_screenshots.py` builds the demo with walking and with the corridor table, so
    the pictures show today's controls. Its picture steps moved into `site_pictures` as they were.
- Changed areas: `site/how-to.md`, `site/images/how-to/`, `scripts/guide_screenshots.py`,
  `src/bike_safety_ca/demo.py`, `tests/test_demo_walking.py`, `docs/guide.md`
- Verification: `make check` | the staged files | 3748 passed, 1 skipped, lint and types clean |
  implementer. The guide's page was looked at 900 px and 390 px wide. Every picture was looked at.
  The list order, the PDFs on offer and the walking lists were read from the build code for all 22
  cities: none offers a PDF per intersection.
- Condition inventory:

  | Condition | Test or probe | Caught / survived / not exercised | Note |
  | --- | --- | --- | --- |
  | `config.walking` in `demo.build` | `test_walking_adds_pedestrian_crashes_and_leaves_the_rest` | both sides run | |

- Settled decisions (do not re-report):
  - PR 646 owns the "Find bicycle injury figures" section and the lines that point to it, so they
    are left alone here. The city page picture was taken with 646 merged in a throwaway tree, so its
    menu says "County figures". This change should merge after 646.
  - The two route map pictures are of a published draft route study, as before (#72).
- Known limitations and out of scope: the route maps' own guide is in walkbike-routes.

## Verdict, how-to-refresh-1, round 1

- Reviewer: bsc-reviewer
- Tree: 413abe767e60d55d359e24ebe22202c1ee4640c1
- HTR-01 (confirmed, blocking). At site/how-to.md:66, “Press it to see only them” promises that unmatched circles disappear. With one shared intersection and several unshared ones, “On both lists” brings the shared circles into view and dims the others to 12% opacity. It leaves them on the map (src/bike_safety_ca/report/movement_map.html:2762–2766). Describe the highlighting and dimming so readers know what the faint circles mean.
- HTR-02 (confirmed, blocking). At site/how-to.md:146, step 5 promises all intersections via the link under any list. Expand a 20-row Risky list and follow its link. Both biking and walking use ?view=risk without all=1 (src/bike_safety_ca/site/build.py:2569,2651). At city zoom only the first ten appear (movement_map.html:804–809,2486). Tell readers to press “Show all” for the remaining Risky intersections, or use the individual name to open a specific one.
- HTR-03 (confirmed, nonblocking). At src/bike_safety_ca/demo.py:103, the scenario described as backing uses H, which means slowing or stopping. It falls through to “driver making another or unstated movement” in report/walking.py:215–223. Use G for backing (report/codes.py:51–52), or correct the comment if slowing is intended.
- Verified the tree, reverse application of the text changes and the image blob IDs. All 11 selected demo and site tests passed. Checked the example against the list and Stand-out images. I did not rerun the browser capture.
- Verdict: changes required

## Handoff, round 2

- Tree: `a41891098933b8e4a6e80533178a25729ff52abe`; snapshot: `/tmp/bsc-review/how-to-refresh-r2/`
- HTR-01: fixed. The guide says the button picks them out, "with the others drawn faint".
- HTR-02: fixed. Step 5 says a risky list opens on the top 10, and to press **Show all** for the rest.
- HTR-03: fixed. The scenario uses `G`, backing.
- Verification: `make lint`, `make typecheck`; `tests/test_demo_walking.py`, `tests/test_site.py`,
  `tests/test_movement_page.py`, `tests/test_walking_model.py`: 600 passed, 1 skipped. The pictures
  were retaken with the `G` change and compared: none changed but the city page's menu label
  ("Hospital" without PR 646), so the staged ones stand.

## Verdict, how-to-refresh-1, round 2

- Reviewer: bsc-reviewer
- Tree: a41891098933b8e4a6e80533178a25729ff52abe
- HTR-01 resolved. The guide now explains that the other circles remain faintly visible under both desktop and phone controls.
- HTR-02 resolved. Step 5 explains the Risky links’ top 10 default and how to show the rest.
- HTR-03 resolved. The demo uses G, which the walking report labels “driver backing up.”
- Verified the tree and reverse patch for the text changes. All 11 focused demo and site tests passed. The staged image IDs match round 1. I did not repeat the browser capture. No open findings.
- Verdict: accepted
