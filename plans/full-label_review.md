# Review: full-label

## Current state

- Status: complete (accepted in round 2)
- Next action: commit; push and pull request wait for the user
- Base commit: `f0d07861941bcfc8b928f7dd24dada651ef833cb`; snapshot: `/tmp/bsc-review/full-label-r2/`
- Open findings: none
- Decisions needed from the user: whether to push and open the pull request (asked; not answered). Nothing is pushed.

## Loop

- Loop ID and round: `full-label-1`, round 2 of at most 3
- Implementer (the reviewer replies to this name): `bsc-implementer` (Claude), pane `wF:p9`, worktree `/home/geoff/Projects/personal/bike-safety-ca-full-label`
- Reviewer (every round of the loop goes to it): `bsc-reviewer` (Codex), pane `wF:p2`
- Authorized scope: review requests and replies only
- Expires (UTC): `2026-12-27T07:20:15Z`

## Handoff, round 1

- Tree: `831c4867627c32f8adf5940db27b08a4a6eda42a`
- Tier: Small
- Intended behavior and acceptance criteria: on a phone, the full-screen crash map has a small label naming what it shows ("Biking: Stand-out"). It was written only on entering or leaving full screen, so "See the N crashes" on a corner's card changed the view under a label still naming the old one. The label must name the view in use after every change of view, with or without the biking and walking switch.
- Changed areas: `movement_map.html` only. The label's writer, `words`, is now `mxWords`, declared beside `seg()` and set in the small-screen block; `seg()` (which marks the view's button as pressed, called by `head()` from `showView()` and `draw()`) calls it. Until that block runs it does nothing.
- Pattern inventory: callers that change the view: the Show menu's change, the `#seg` buttons, `seeAt` (a card's or pattern's crashes) and `#toodd` ("See the list"), all through `showView`, which calls `head()`; and the opening view, set before the first `draw()`. List rows and search picks stay in the view. The biking and walking switch loads the other page, which writes its label as it enters the kept full screen.
- Verification: `make check` | staged tree above | 2985 passed, 1 skipped | bsc-implementer. The two new tests fail without the template change (label "Recorded crashes" where "Stand-out" is due) and pass with it.
- Looked at in Chrome at 390 px, on already built pages given the same four edits (not rebuilt): full screen, card's crash button, all four view buttons, "See the list", a list row, over to walking and back: the label matched the view each time. A shared link in a new visit: no label, not full screen. Print preview from full screen: label not drawn.
- Condition inventory:

  | Condition | Test or probe | Caught / survived / not exercised | Note |
  | --- | --- | --- | --- |
  | `seg()` calls `mxWords()` | `test_the_whole_screen_names_the_view_however_it_was_changed` | caught | fails when removed |

- Settled decisions (do not re-report): label wording and place are unchanged.
- Known limitations and out of scope: a corner known by one street has a longer name on a ranked list ("... near ...") than elsewhere; not changed here.

## Verdict, full-label-1, round 1

- Tree: 831c4867627c32f8adf5940db27b08a4a6eda42a
- FL-01 (confirmed regression, blocking) — movement_map.html:186–199, 1574, 2312–2317. On a wide screen the new unconditional seg() call fills #mxsay even though full screen is off. The div is appended directly to #map at every width. Its display:none rule is inside the max-width:760px query and in print only, so desktop gets an unstyled extra label in the map after a redraw. Running the new Node helper at 1200 px with maxed false gave an empty label initially, then “Biking: Stand-out” after the view button and “Biking: Recorded crashes” after the card. Hide #mxsay by default alongside #tools at line 186 and retain the narrow full-screen override. Check a wide view change and resizing from full screen to desktop.
- All 19 phone-map tests and the reverse diff check passed. The phone label follows the selected view with and without the switch. I verified the desktop DOM update in Node and the CSS scope by inspection, without rerunning Chrome or the full suite.
- Verdict: changes required

## Handoff, round 2

- Tree: `35c7dc283bbc7549da8b59b8b4d3b9e4195e7097`
- FL-01, confirmed and fixed: `#mxsay` is hidden by the rule outside every media query, with `#tools` (the narrower rule of the same effect is gone); only the small-screen full-screen rule shows it. New test `test_the_whole_screens_words_are_hidden_on_a_wide_screen`; the base commit's styles have no such rule, so it fails on them.
- Verification: `make check` | staged tree above | 2986 passed, 1 skipped | bsc-implementer. In Chrome: at 1200 px, opened, after a view button and after a card's crashes: not on screen. At 390 px in full screen: on screen with the right words. Widened to 1200 px from full screen, and a view changed there: not on screen. Narrowed again: on screen, right words. The round 1 phone, shared link and print looks repeated with the same results.

## Verdict, full-label-1, round 2

- Tree: 35c7dc283bbc7549da8b59b8b4d3b9e4195e7097
- FL-01 resolved. The default rule hides #mxsay at every width. Only the full-screen rule at 760 px or below shows it, so widening the page hides the label even when body retains maxed. View changes still update the label with and without the biking and walking switch. No open findings.
- All 20 phone-map tests and the reverse diff check passed. I inspected the CSS and did not independently rerun Chrome or the full suite. Push and PR approval remain pending per the handoff.
- Verdict: accepted
