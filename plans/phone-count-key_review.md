# Review: phone count and tablet key

## Current state

- Status: complete
- Next action: none; accepted in round 1
- Base commit: `3ba1c0b`; snapshot: `/tmp/bsc-review/phone-count-key-r1/`
- Open findings: none
- Decisions needed from the user: none

## Loop

- Loop ID and round: `phone-count-key-1`, round 1 of at most 3
- Implementer (the reviewer replies to this name): `bsc-implementer` (Claude), pane `wF:p9`, worktree `/home/geoff/Projects/personal/bike-safety-ca-phone-count-key`
- Reviewer (every round of the loop goes to it): `bsc-reviewer` (Codex)
- Authorized scope: review requests and replies only
- Expires (UTC): `2026-12-30T02:02:45Z`

## Handoff, round 1

- Tree: `76116febef0ada601b6999005a6e232333e56716`
- Tier: Standard
- Intended behavior and acceptance criteria:
  1. In the Risky, Stand-out and Streets views the count under the years (`#fsum`, seen on
     phones) counts by the Area chosen, as the Crashes view does. It counted every crash on
     the map, so with the city chosen it included those just beyond the city line. It names
     the area: "1,687 of 1,687 crashes in Oakland".
  2. The key starts closed up to 1,000 px wide (was 760), so it does not cover the map of an
     upright tablet. It still needs a screen 800 px high to start open.
  3. The closed key stays in reach. Over 760 px wide, the credits wrap as far as the lower
     left corner on tablets and small windows and lay over the closed key and the scale bar
     (an older fault that 2 would have shown to more readers). `keyRoom` now lifts that
     corner by the credits' height when they reach it, and shortens the open key by the
     scale bar.
- Changed areas and affected producers and consumers: the crash map template (both maps),
  one Finnish string, the page tests. No data, ranking or list changes.
- Pattern inventory: `#fsum` is written in one place; `lg.getContainer().parentNode` is the
  only corner moved; to 760 px the styles lift it already.
- Verification: `make check` | staged tree | 3466 passed, 1 skipped | the implementer.
  Looked at in Chrome with Oakland's two maps and Los Altos's biking map: counts at 412,
  768, 820, 1000, 1024 and 1280 px, equal in every view; the key at eleven sizes from 412x915
  to 1920x1080: closed and open, tappable, inside the map, clear of the credits and the
  background chooser. The first printed page is the same as before.
- Condition inventory:

  | Condition | Test or probe | Caught / survived / not exercised | Note |
  | --- | --- | --- | --- |
  | Area is the city or the wider area | `test_the_years_panel_counts_the_city_s_crashes_in_every_view` | caught | |
  | Width over 1,000 for an open key | the key's start sizes in `test_movement_page.py` | caught | 820, 1000, 1024 |
  | Credits reach the corner, width over 760 | `test_the_key_stands_on_credits_that_reach_its_corner` | caught | both sides |

- Settled decisions (do not re-report): the limit of 1,000 px; the lift applies on desktop
  widths too, where the credits hid the scale bar.
- Known limitations and out of scope: the maps are not remade in this change.

## Verdict, phone-count-key-1, round 1

- Tree: 76116febef0ada601b6999005a6e232333e56716
- No blocking findings. The model views count the chosen area in both parts of the summary while leaving the drawn rows unchanged. The key starts closed through 1,000 px and below 800 px high. The credit clearance resets when the overlap ends and the print style cancels the lift.
- Verification: 455 tests passed across the movement page, phone map, walking map and map language suites. A separate synthetic Streets probe gave 1 of 2 for narrowed years, 2 of 2 for all city years and 3 of 3 for the wider area. The reverse patch check passed. I did not repeat the browser measurements or print comparison.
- Verdict: accepted
