# Review handoff: corner-pages

- Status: ready for reviewer
- Next action: bsc-reviewer reviews round 1
- Loop: corner-pages-1, at most 3 rounds and 60 minutes, from 2026-12-17T00:55Z
- Implementer (the reviewer replies to this name): `bsc-implementer-3` (Claude),
  pane `wF:p9`, worktree `/home/geoff/Projects/personal/bike-safety-ca-corner-pages`
- Reviewer (every round of the loop goes to it): `bsc-reviewer` (Codex), pane `wF:p2`
- Base: branch `corner-pages`, HEAD 4248f1a, which is `origin/main` a4d8d83
  with `origin/share-control` (PR 410, cfa5b2e) merged in. The staged diff is
  the corner pages alone.

## Round 1

- Snapshot: `/tmp/bsc-review/corner-pages-r1/`
- Tree: ad6552320736d40791c4339a4560083b927a8c0a
- Purpose: each corner a city page lists (top `TOP` = 5 of each list, risky
  and more than similar) gets a page of its own at
  `<city>/corner/<streets-slug>/index.html`. This is item 2 of Geoff's
  sharing picks: a stable address to send someone about one intersection,
  which a later share card can hang on.
  - The page holds what the city page already says, and no crash record:
    - the stand-out sentence (`ranking.stands_out`) when the corner is on
      that list, then the model's words (`why`) when it is ranked;
    - its rank on each list, with the city page's line and road notes;
    - "Open on the crash map" with `view=` and, where the map holds the
      corner, `corner=`;
    - the credit line `build.CRASH_CREDIT`.
  - A corner on both lists gets one page; corners match by streets plus
    place rounded to 4 places.
  - A corner with unnamed streets gets no page. A slug that is taken gets
    `-2`, `-3`.
  - The city page's risky tables (the list and the "why" table) and the
    stand-out table link each corner to its page under its name.
  - `build.py` imports `corner_pages` at the end of the module, because
    `corner_pages` imports `build`.
- Seen: a real build without reports writes 195 corner pages and passes the
  site's own checks: no missing links, and the credit is on every city page.
  Screenshots of a Palo Alto page at 1100 and 390 px look right.
- Checks: `make check` passes, 2037 tests. New tests:
  - `test_each_listed_corner_has_its_own_page_linked_from_the_city_page`
  - `test_two_corners_of_one_name_keep_apart_addresses`
  Exact-HTML assertions in older tests now include the link.

## Verdict, corner-pages-1, round 1

- CP-01 (confirmed, blocking) in `src/bike_safety_ca/site/corner_pages.py:60–70`. Collision suffixes follow rank order. In the Exampleton fixture I gave both intersections the name A Street / B Street and latitudes 37.0 and 37.1. Changing only their ranks swapped the destinations of both published addresses. A saved link now describes a different intersection. Assign suffixes by stable intersection identity independently of ranking and list membership, accounting for a corner moving out of the top five. Test the address-to-location mapping across rebuilds.
- CP-02 (confirmed, blocking) in `site/corner_pages.py:113–116`. With Elm ranked risk #2 and unusual #1, a corner-capable map holding Elm only as unusual #1 returned a valid unusual pin from map_places. The page still linked to view=risk without corner=, so the popup could not open. Prefer a view with a matching pin across both ranks, retaining risk as the tie-breaker. Test a missing or stale risk entry with a matching unusual entry.
- CP-03 (confirmed, nonblocking) in `site/corner_pages.py:36–56`. A higher-precision ranking latitude of 37.0000498 produces two Elm pages. Risk markers round to six decimals before the four-decimal key, while unusual rows go directly to four. The current model writes six decimals, so this only affects higher-precision inputs. Normalize both paths consistently.
- The staged diff passed the reverse check. All 171 site and share tests passed. I used synthetic inputs and inspected generated links. I did not open real reports or independently render the pages in a browser.
- Verdict: changes required

## Round 2

- Snapshot: `/tmp/bsc-review/corner-pages-r2/`
- Tree: 6f5bda12c4d4771de4443a1bf5aa44362e34f822
- CP-01: suffixes no longer follow rank. `_shared(city)` lists the streets
  that name more than one corner anywhere in the city's ranking
  (`ranking.top(path, 10**9)`), not just the listed five. Each such corner's
  slug ends in `_at(lat, lon)`, the first six hex digits of
  `sha1("lat.4f,lon.4f")`. The address stays the same however the ranks move,
  and when the other corner drops off the list. The `-2` loop stays only as a
  last guard. Test:
  `test_two_corners_of_one_name_keep_their_own_addresses_whatever_their_ranks`
  checks swapped ranks and a single listed corner.
- CP-02: the button uses the first view whose map holds a pin for the
  corner's number and streets, risk first, then unusual. With no pin it falls
  back to risk if ranked, else unusual. Test:
  `test_a_corner_page_opens_the_map_where_either_list_pins_it`.
- CP-03: stand-out rows round lat and lon to 6 places, as
  `ranking.markers` does, before the 4-place key.
- `docs/guide.md` now describes the place tag.
- Checks: `make lint` and `make typecheck` pass. `pytest tests/test_site.py
  tests/test_share.py -m "not slow"` gives 172 passed.

## Verdict, corner-pages-1, round 2

- CP-01 (confirmed, still blocking) in `src/bike_safety_ca/site/corner_pages.py:38–39,85–91`. Exact duplicate names now keep their addresses through a rank swap and when one drops out of the top five. But “A-Street / B Street” and “A Street / B Street” both produce a-street-b-street. Swapping their ranks in the synthetic CSV reassigned the unsuffixed URL from latitude 37.0 to 37.1 and the -2 URL in reverse. Count collisions by the actual base slug including its fallback across the ranking, and test the rebuild without mocking _shared.
- CP-02 (confirmed, still blocking for stale pins) in `site/corner_pages.py:139–145`. The absent risk pin now falls back correctly. With two same-name corners whose ranks changed, the map held risk #1 at 37.00000,-122.00000 and unusual #1 at 37.10000,-122.00100. The page for the latter, now #1 on both lists, emitted view=risk&corner=37.00000,-122.00000#37.10000,-122.00100,18. That pin opens the other intersection. Check location as well as number and name before preferring a pin. Test a stale same-name risk pin with a correct unusual pin and with no matching pin.
- CP-03 resolved. Latitude 37.0000498 produced a single page with both ranks.
- The staged diff passed the reverse check. All 172 site and share tests passed. I checked synthetic rankings and generated links without a browser.
- Verdict: changes required

## Round 3

- Snapshot: `/tmp/bsc-review/corner-pages-r3/`
- Tree: c94b654d498252c3b91d9a3c2999c7f174af59b0
- CP-01: `_shared` now counts the addresses corners would take
  (`_base(name)`, the slug with its "corner" fallback) across the whole city
  ranking, not their names. "A-Street / B Street" and "A Street / B Street"
  therefore both get their place tag. A new test,
  `test_corner_addresses_stay_with_their_corners_when_their_ranks_swap`, runs
  on the Exampleton fixture's real ranking CSV, with no mocking. It swaps the
  two corners' ranks (streets and place move together) and checks that each
  place keeps its address.
- CP-02: a pin counts only when its place is within `build.SAME_CORNER` of
  the corner's own place. With no such pin the button gets no `corner=`, only
  the view and the hash at the corner. The CP-02 test now also covers a stale
  same-name risk pin next to a correct stand-out pin (the stand-out pin is
  used) and the case with no matching pin (no `corner=`).
- Checks: `make lint` and `make typecheck` pass. `pytest tests/test_site.py
  tests/test_share.py -m "not slow"` gives 173 passed.
- This is round 3 of 3.

## Verdict, corner-pages-1, round 3

- CP-01 resolved. Synthetic ranking changes preserved each location’s URL for exact duplicate names and punctuation variants with the same slug. The remaining listed corner kept its URL when the other dropped out of the top five.
- CP-02 resolved. The generated button ignored a stale same-name risk pin, used the correct unusual pin when available and otherwise linked to the page’s coordinates without a pin. CP-03 stayed resolved for latitude 37.0000498.
- The staged diff passed the reverse check. All 173 site and share tests passed. I checked synthetic rankings and generated links without a browser. No open findings.
- Verdict: accepted

## Loop corner-pages-2 (main merged in)

- Loop: corner-pages-2, at most 3 rounds and 60 minutes, from 2026-12-17T01:00Z
- Implementer: `bsc-implementer-3` (Claude), pane `wF:p9`, same worktree.
- Reviewer (every round of this loop goes to it): `bsc-reviewer-2` (Codex), pane `wF:p6`

## Round 1 (corner-pages-2)

- What it is: the accepted change (round 3 of corner-pages-1) with `origin/main`
  merged in, after PRs 409 (all-places slides) and 410 (Share control, which
  this branch already held as a merge) were squash-merged. The merge
  conflicted only in `docs/guide.md` and `tests/test_site.py`, where main's
  side was the Share control's text and test this branch already had: both
  were resolved to the branch's version. `build.py` and `deck.py` merged
  cleanly. The merge script needs a new accepted Tree because the merge was
  not git's clean merge.
- `staged.diff` is the staged tree against `origin/main`: the whole pull
  request as it now stands.
- Checks: `make check` passed (2042 tests).
- Tree: 83c3ec58b6be1db652e6c32a2ff9d8ddc64981ae

## Verdict, corner-pages-2, round 1

- Reviewer: bsc-reviewer-2
- Snapshot reviewed: /tmp/bsc-review/corner-pages-2-r1 (tree 83c3ec58b6be1db652e6c32a2ff9d8ddc64981ae)
- The staged diff passed the reverse check. The guide and site tests preserve main's Share additions. The diff against main leaves the deck changes intact.
- CP-01 through CP-03 remain resolved. An isolated Python probe verified stable URLs after swapping ranks of two slug collisions, a single page across both lists after coordinate rounding, stale pin rejection, fallback to the matching unusual pin or coordinates alone, and one Share control with the corner URL.
- I used synthetic rankings and stubbed dependencies including pandas and QR rendering. I relied on the implementer's 2042 passing tests and did not rerun the suite or browser checks. No open findings.
- Verdict: accepted
