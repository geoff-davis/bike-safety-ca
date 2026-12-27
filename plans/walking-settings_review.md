# Review: walking on in every city's settings

## Current state

- Status: complete
- Base commit: `4ac7aeb`; snapshot: `/tmp/bsc-review/walking-settings-r2/`
- Decisions needed from the user: none

## Loop

- Loop ID and round: `walking-settings-1`, round 1 of at most 3
- Implementer (the reviewer replies to this name): `bsc-implementer` (Claude), pane `wF:p9`, worktree `/home/geoff/Projects/personal/bike-safety-ca-walking-settings`
- Reviewer (every round of the loop goes to it): `bsc-reviewer-2` (Codex)
- Authorized scope: review requests and replies only
- Expires (UTC): `2026-12-27T18:57:45Z`

## Handoff, round 1

- Tree: `7c5f95f85e13e67a1306b539025da859fd49b7b5`
- Tier: Small
- Intended behavior and acceptance criteria:
  - The other 21 cities on the site get `walking: true`, as Oakland has, so the next redraw makes both maps for all 22; six get the sentences their walking maps say first (`walking_notes`). The bike outputs do not change.
  - The evaluation's own copies of held-back cities (`selection`, `final_test`) are untouched; only the site's copies change, and the test now says so.
  - A city page with a walking map says biking and walking in its browser title, description and share tags; one without is as it was.
  - The home page's share title and description, which its structured data repeats, say biking and walking.
- Verification: `make check`, staged tree: 3,008 passed, 1 skipped.
- Changed tests: `test_oakland_alone_has_a_walking_ranking` asserted the rule this change replaces (Oakland alone); its other half stays, and `test_walking_settings.py` asserts all 22. The held-back site copies' test allows the two walking keys in the site's copy and asserts they are absent from the evaluation's.
- Settled decisions (do not re-report):
  - The map folders in `site/cities.yaml` are not switched here: that follows the next redraw. This is to be merged with that redraw, not published before it.
  - The site's name and the home page's own words stay; the home page has its own proposal.
- Known limitations and out of scope: the share picture still shows a biking map.

## Finding ledger

| ID | Severity | Blocking | Location | Status | Evidence, fix commit, test |
| --- | --- | --- | --- | --- | --- |

## Verdict, walking-settings-1, round 1

- Reviewer: bsc-reviewer-2
- Tree: 7c5f95f85e13e67a1306b539025da859fd49b7b5
- No blocking findings in the settings or metadata changes. All 22 site settings enable walking, six add notes, and the evaluation copies are untouched. A synthetic build with the staged share settings verified the home page’s Open Graph and Twitter tags and JSON-LD description, and the city tags both with and without a walking map.
- Rollout note for the planned redraw: site/redraw.py:178–189 checks for an existing walking_map.html. The setting enables the initial walking build documented in docs/walking_model.md. Running make redraw alone on biking-only folders would keep those cities biking-only. I treated the initial map generation and folder switch as the separate rollout described in the handoff.
- The staged diff passed the reverse application check. The walking settings, config, walking model and redraw tests had 150 passes and one skip. I did not check the notes against private records or regenerate real maps.
- Verdict: accepted

## Handoff, round 2

- Tree: `51c780018cd4be07f278b2299f985fed2d805433`; the round 1 change is committed as `7297d6e`, so this snapshot's diff is only what changed since.
- One rename in `city_page` (`walking` to `both`): PR 562 uses `walking` for a string in the same function, and mypy failed on the two merged together. Nothing else changed.
- Verification: mypy passes on this branch and on this branch merged with 562; `test_walking_settings.py` and `test_site.py` pass.

## Verdict, walking-settings-1, round 2

- Reviewer: bsc-reviewer-2
- Tree: 51c780018cd4be07f278b2299f985fed2d805433
- No findings. The diff only renames the local boolean in city_page and both references. The walking map check, title and description are unchanged.
- The reverse diff check and all 32 selected walking, city page and share tests passed. I reviewed this snapshot only and did not independently test the merge with PR 562.
- Verdict: accepted
