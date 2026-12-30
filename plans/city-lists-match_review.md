# Review: city-lists-match

## Current state

- Status: accepted in round 3; the loop is closed
- Base commit: `a8a6635b70ea9e8c000ae8e3e29646d19215d1a9`; snapshots deleted
- Decisions needed from the user: none for the review. Merging waits for Geoff's word.

## Loop

- Loop ID and round: `city-lists-match-1`, round 3 of at most 3
- Implementer: `bsc-implementer` (Claude), pane `wF:p9`, worktree `/home/geoff/Projects/personal/bike-safety-ca/.claude/worktrees/bridge-cse_01DV634HEhWVXttB5hqxfUqv`. That pane runs a remote-control host, not a prompt: **append the verdict to this file and send no prompt**.
- Reviewer (every round of the loop goes to it): `bsc-reviewer` (Codex)
- Authorized scope: review requests and replies only
- Expires (UTC): 2026-12-30T20:10:17Z

## Handoff, round 1

- Tree: `17181913d3ff2d7f930178b2de6be3344d807e13`
- Tier: Standard
- Intended behavior: a city page's walking lists match its biking ones.
  1. "Walking: risky intersections" (`id="model-walking"`), from the walking map's `RANKED`, in the biking list's form: five rows, the rest folded, a picture, the switch, "Also ..." notes, city-line tags, the map's dated change note. None where the map has no such list (one city, whose stand-out section already says it has too few crashes).
  2. "Walking: streets to study" (`id="walking-streets"`): the walking map's first three streets by recorded crashes. No model orders them, and the text says so.
  3. Each street, both modes: miles, first and last cross street with a crash, crashes between intersections, and the most common way the driver was moving where one passes the existing bar (`corner_clues.enough`). New module `site/city_streets.py`, from the map's own `STUDY` and `DATA`.
  4. A school line on every listed row with 50 or more students a school day in that list's own mode, never summed, rounded as `route_links.count` rounds. `school_line` (corners kept for school routes) now names the mode. Which corners are listed, and their order, must not change.
  5. The order of the lists is set in one place, `_list_order`; the walking risky introduction is `WALKING_RISKY_WHAT`.
- Affected consumers: city pages; an intersection page's one line on students biking (same words and rounding now). No map, report or deck change is intended.
- Verification: `make check` passed (3584 tests). All 22 city pages were built from the real maps; 258 street and risky figures were compared with the maps, none differed. At 390 px no page checked scrolls sideways (the four-button switch did at first; it is now two rows).
- Settled decisions (do not re-report): the walking list is ordered by the model's estimate; stand-outs come before risky lists; expected values in changed tests differ only where the wording changed.
- Out of scope: "Why here" on risky rows, first and later crash counts, road owners on walking rows, the contents line (later pull requests).

## Finding ledger

| ID | Severity | Blocking | Location | Status | Evidence, fix commit, test |
| --- | --- | --- | --- | --- | --- |
| CLM-01 | bug | yes | `city_streets.py` `_kind` | fixed in round 2 | counted by `patterns.count`; `test_the_most_common_way_is_named_only_where_it_is` |
| CLM-02 | bug | yes | `city_streets.py` `_kind` | fixed in round 2 | the same |
| CLM-03 | bug | yes | `city_streets.py` `_kind` | fixed in round 3 | `test_other_movements_can_be_the_most_common` |

## Verdict, city-lists-match-1, round 1

- Tree: 17181913d3ff2d7f930178b2de6be3344d807e13
- CLM-01 (confirmed, blocking) — `site/city_streets.py:27–31,104–119`. With four walking crashes marked “driver turning left” and six marked “driver turning right”, `_kind` returns “a driver turning left”, 4 of 10. Left passes the 40% bar and suppresses the combined turn category, but right is never compared. Compare both directions before naming one as most common. Test the right-majority case and an even split so a tie cannot favor left.
- CLM-02 (confirmed, blocking) — `site/city_streets.py:110–119`. For biking, use four right turns, three drivers going straight in the cyclist’s direction and three going straight with “direction not stated”. The function selects same direction (3/7) over right turns (4/10) because the fractions have different denominators. The page also says only seven reports give the driver's movement, although all ten do. Keep the evidence threshold but compare counts on a consistent basis or omit the superlative when the comparison is uncertain. Test mixed direction availability and make the denominator description match the information required.
- Verification: The reverse patch check and 269 focused tests passed across test_city_fold, test_city_streets, test_school_kept, test_walking_list, test_why_here and test_site. Both failures above were reproduced separately with synthetic inputs. I did not inspect generated city maps.
- Verdict: changes required

## Handoff, round 2

- Tree: `a6d2bfc2c98c6ee5e20039eb3c3bb2789ed6dd95`; snapshot: `/tmp/bsc-review/city-lists-match-r2/`
- CLM-01 and CLM-02: fixed. `city_streets._kind` no longer has its own classification. It uses `patterns.count`, the counter behind "What could help", so every way of moving is a share of the same crashes: one driver and one other person, with the movement on record. A turn one way is named only where it is above the other way and above going straight; else turning either way, where that is above going straight; ties name nothing or the combined turn. The sentence now says "crashes with one driver where the report says how the driver was moving". `test_the_most_common_way_is_named_only_where_it_is` covers both reported cases, an even split and mixed cases, for both modes.
- Checks: `make lint`, `make typecheck`; tests/test_city_streets.py, test_city_fold.py, test_walking_list.py, test_why_here.py, test_school_kept.py (96 passed).

## Verdict, city-lists-match-1, round 2

- Tree: a6d2bfc2c98c6ee5e20039eb3c3bb2789ed6dd95
- CLM-01 and CLM-02 resolved for the reported cases. Six right turns beat four left turns, and six straight movements beat four right turns regardless of missing direction.
- CLM-03 (confirmed, blocking) — `src/bike_safety_ca/site/city_streets.py:94–106`. With four left turns and six drivers backing up, both biking and walking render “Most common: a driver turning left, in 4 of the 10 crashes”. Backing up counts toward the denominator but cannot compete for the lead. Reproduced through `read(...)[0].detail()` using `keys.MOVEMENT["backing"]` for biking and “driver backing up” for walking. Compare the other known movements too, or suppress the claim when the remaining count (`total - turn - straight`) could tie or beat the chosen count. Cover both modes.
- Verification: All 96 focused tests passed across the five files named in the handoff. The reverse patch check passed. The additional synthetic case failed in both modes.
- Verdict: changes required

## Handoff, round 3

- Tree: `28bc06cb66a6de5656b80b194511c15732b0d378`; snapshot: `/tmp/bsc-review/city-lists-match-r3/`
- CLM-03: fixed in `city_streets._kind`. Every known movement that is not a turn or straight ahead (`total - turn - straight`) is taken together, and a way is named only where it is above that count as well; a tie names nothing. One way of turning that is not above it falls back to turning either way where that is. `test_other_movements_can_be_the_most_common` covers the reported case, ties and the fallback, in both modes.
- Checks: `make lint`, `make typecheck`; the same five test files (108 passed). No sentence on the 22 real city pages changed with this fix.

## Verdict, city-lists-match-1, round 3

- Tree: 28bc06cb66a6de5656b80b194511c15732b0d378
- CLM-03 resolved. Four left turns and six drivers backing up now produce no “Most common” claim in either mode. CLM-01 and CLM-02 remain resolved. No open findings.
- Verification: All 108 focused tests passed. I also checked 2,401 synthetic combinations per mode of left turns, right turns, straight movements and backing up. Every displayed claim met the threshold, used the full known count and strictly beat the competing categories. The reverse patch check passed.
- Verdict: accepted
