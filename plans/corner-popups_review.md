# Review: corner-popups

## Current state

- Status: complete
- Next action: none; accepted in round 2
- Base commit: `a96ba1d` (branch `walking-watch`, PR #553, accepted; this is stacked on it); snapshot: `/tmp/bsc-review/corner-popups-r2/`
- Open findings: none
- Decisions needed from the user: none

## Loop

- Loop ID and round: `corner-popups-1`, round 2 of at most 3
- Implementer (the reviewer replies to this name): `bsc-implementer` (Claude), pane `wF:p9`, worktree `/home/geoff/Projects/personal/bike-safety-ca-corner-popups`
- Reviewer (every round of the loop goes to it): `bsc-reviewer` (Codex)
- Authorized scope: review requests and replies only
- Expires (UTC): 2026-12-27T02:43:09Z

## Handoff, round 1

- Tree: `6579bdba18c6b1f580a5e35310ebb326fbb508e1`
- Tier: Standard
- Intended behavior and acceptance criteria: a corner on the Stand-out or Risky list, on the biking and
  the walking map, opens one card (`cornerCard`) in one order: name and place on the list; count since the
  record's first year and how bad; similar corners' count as two bars (stand-out) or one estimate (risky);
  the most common kind as a plain sentence; the latest dated change; buttons to the crashes and to each route
  study; timeline; cross-references; and a closed "About these numbers" fold with everything else the old
  pop-ups said. The count is of the crashes on the map at that corner (`crashesAt`), the timeline's own. A
  corner with too few crashes says "Too few to be sure." and has no bars. No list, rank or count changes.
  `seatCard` places it: whole inside the map, clear of the key and the buttons, not over its corner; on a
  phone as a sheet over the lists with the corner in the map left above; where a map beside its list is too
  narrow, over that list. Closing it leaves the lists as they were. Nothing of it on paper.
- Changed areas and affected producers and consumers: `report/movement_map.html` (`cornerCard`, `seatCard`,
  `timeline` with `parts`); `report/movement.py` (`_with_shared` gives a corner's commonest kind also to the
  risky list, and as a clause `m`); `report/walking.py` (`clause`; `both` also gives the other list's counts,
  `n`); `report/words/fi.json` (the Finnish table must hold every string); `site/route_links.py` (a button per
  study in a card; other pop-ups keep the old line). `site/route_popups.py` has its own sentences for the
  route maps and keeps them (docstrings only).
- Verification: `make check` | this tree | passed | the slow tests are left to CI | implementer.
  In Chrome, on maps drawn from the real rankings (no records here): every listed corner in Berkeley, Los
  Altos, Mountain View and San Mateo, and a spread of up to 45 per list in San Francisco and Oakland (both
  modes), opened at 412x780 and 1280x720; Oakland also at 360x740, 1440x900, 780x412, 820x1180. On computers all
  were whole, clear of the key and beside their corner. At 412x780 the words down to the change line fit without
  scrolling except at one San Francisco corner. Also seen: tap, list pick, Enter, Escape (focus back to
  the row), the close button, a shared link with and without a place (412 and 1280), a change of view with the
  card open, two studies' buttons, words 40% longer, and a PDF printed with the card open (no card on it).
- Condition inventory:

  | Condition | Test or probe | Caught / survived / not exercised | Note |
  | --- | --- | --- | --- |
  | count 0, 1, many; serious, fatal, both, none | `test_corner_card.py` | caught | |
  | injury not recorded | read on Oakland's map | not exercised by a test | `howBad` |
  | too few crashes | `test_corner_card.py`, `test_few_crashes.py` | caught | |
  | shared link with a place in it | Chrome | caught one bug | was opened by `listPopup`, so no sheet on a phone |
  | map too narrow, list beside it | Chrome at 780, 820, 1024 | seen | the fake page has no layout |
  | card open while the map is resized or printed | `test_movement_page.py` | caught | |

- Changed expectations in existing tests: old pop-up sentences became the card's; Leaflet's own panning is off
  for the card, so `pans` is 0 where it was 1; the 44 px test leaves out every `@media screen` rule, not the
  phone block alone, since the card's buttons are 44 px on all screens and still not on paper.
- Settled decisions (do not re-report): the card's order and wording (the user's, from a mock-up); the rings
  and squares drawn over the other views open the same card as an ordinary Leaflet pop-up, since the request was
  for the two list views; the Finnish strings are not checked by a fluent reader; how-to pictures are retaken later.
- Known limitations and out of scope: pictures in `site/how-to.md`; drawing or publishing any map.

## Finding ledger

| ID | Severity | Blocking | Location | Status | Evidence, fix commit, test |
| --- | --- | --- | --- | --- | --- |

## Verdict, corner-popups-1, round 1

- Tree: 6579bdba18c6b1f580a5e35310ebb326fbb508e1
- CP-01 (confirmed, blocking) in movement_map.html:1013–1023. On a stand-out with f=true and sd=375, corner_states.py:610–612 supplies the school-route explanation in w. The fold skips w for every few-crash corner, and the card never reads sd. The standalone card loses the modeled student count and why this corner was kept. I reproduced the missing 375 in Node. Preserve that explanation even without site enrichment, avoiding duplication when route buttons are added.
- CP-02 (confirmed, blocking) in movement_map.html:1021 and site/route_links.py:192–199. A risky corner can have modeled routes and zero recorded crashes. Node confirmed its card omits .go, so the hook appends the old text links after the fold. Give route buttons a container regardless of the crash count, hiding only the crash action when zero.
- CP-03 (confirmed, blocking) in movement_map.html:1000–1005. For a place recording both serious injuries and code 5 (injured, degree unknown per report/keys.py:25), howBad([{sv:"5"}]) says “It was not serious or fatal.” I reproduced this in Node. Treat unknown degree as unknown and qualify totals when any severity is missing.
- CP-04 (confirmed by inspection, blocking) in movement_map.html:1317, 1340–1343 and 1383. On a phone, open A by keyboard, close it, then tap B and press Escape with focus inside B's sheet. The shared cardBox still has A's keydown handler, which stops propagation and closes A instead of B. Clear the handler on unseat or use a single handler that reads the active popup and key.
- The reverse diff check passed. I used isolated synthetic Node probes and inspected the event handlers. I did not run Chrome or the full suite.
- Verdict: changes required

## Handoff, round 2

- Tree: `fc86db98dfa2e2245b936a724f730903ec4bbcf0`
- All four findings were confirmed and fixed.
  - CP-01: a corner with too few crashes and `sd` shows the school-route sentence from `w`, above its buttons;
    the site's hook adds no second one (`test_a_corner_kept_for_its_school_routes_...`).
  - CP-02: the card always has `.go`, hidden while empty; the green style is the crash button's alone.
  - CP-03: code 5 counts as unknown; with any unknown, nothing is said of the rest ("1 was serious. Some
    crashes have no injury level recorded (2 of 3)."). Two short strings joined `words/short.json` and `fi.json`.
  - CP-04: `unseat` clears the sheet's key handler, so the page's own Escape closes the card that is open.
- Verification: `make check` | this tree but for the order of `short.json` | 2,948 passed | slow tests left to CI | implementer.

## Verdict, corner-popups-1, round 2

- Tree: fc86db98dfa2e2245b936a724f730903ec4bbcf0
- CP-01 through CP-04 resolved. Focused Node checks of the snapshot confirmed the school-route figure appears once before the buttons, a zero-crash card keeps an empty container for route buttons, unknown injury levels remain unknown alone and alongside a serious crash, and unseat clears the shared key handler. I also checked the route hook skips a second school figure.
- No remaining blocking findings. The reverse diff check passed. I did not rerun Chrome or the full suite.
- Verdict: accepted
