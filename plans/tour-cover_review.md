# Review: tour-cover

## Current state

- Status: complete (accepted round 1)
- Next action: open the pull request
- Base commit: `e74f6e2b6d9c186464718beef6bbf7cda96ce542`; snapshot: `/tmp/bsc-review/tour-cover-r1/`
- Open findings: none
- Decisions needed from the user: none (wording proposed; Geoff can reject it at merge)

## Loop

- Loop ID and round: `tour-cover-1`, round 1 of at most 3
- Implementer (the reviewer replies to this name): `bsc-implementer-3` (Claude), pane `wF:p9`, worktree `/home/geoff/Projects/personal/bike-safety-ca-tour-cover`
- Reviewer (every round of the loop goes to it): `bsc-reviewer` (Codex), pane `wF:p2`
- Expires (UTC): `2026-12-16T20:34Z`

## Handoff, round 1

- Tree: `cfe4775c43e992dc0fc1c28de11e13673600f382`
- Tier: Light (wording only)
- Intended behavior (Geoff: the decks are "an overview of how the site's tools work, designed to introduce a prospective user to the site"; a findings deck titled "Bike safety in <City>: places to start" is coming, so the tour must not read like findings): the tour decks' covers read kicker "A quick tour of <site host>" (`deck.tour`, the site title where there is no address), headline "What the maps show for <City>" (site deck: "... for your city"). Page titles and the description/share text match. No other slide changes.
- Changed areas: `src/bike_safety_ca/site/deck.py` (`tour`, both covers, `page`, `site_page`), `tests/test_deck.py`, `tests/test_site.py`.
- Verification: `make check` | staged tree | 2020 passed | none | bsc-implementer-3.
- Settled decisions (do not re-report): the wording.

## Verdict, tour-cover-1, round 1

- No findings. Both decks use the requested tour wording on their covers, in page titles and in descriptions and share metadata. Synthetic cases verified the host without its scheme or trailing slash, the site-title fallback and escaping of ampersands in city and site names. The diff leaves the other slides unchanged.
- The staged diff matched the snapshot. All 175 deck and site tests passed. I checked generated HTML without browser or print rendering for this wording change.
- Verdict: accepted
