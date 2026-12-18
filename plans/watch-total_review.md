# Review: watch-total

## Current state

- Status: complete
- Next action: none; accepted in round 1
- Base commit: `1a6534b9748d6e07744c8c780996e405e9b37786`; snapshot: `/tmp/bsc-review/watch-total-r1/`
- Open findings: none
- Decisions needed from the user: none

## Loop

- Loop ID and round: `watch-total-1`, round 1 of at most 3
- Implementer (the reviewer replies to this name): `bsc-implementer` (Claude), pane `wF:p1`, worktree `/home/geoff/Projects/personal/bike-safety-ca-watch-total`
- Reviewer (every round of the loop goes to it): `bsc-reviewer` (Codex), pane `wF:p2`
- Authorized scope: review requests and replies only
- Expires (UTC): `2026-12-14T00:10Z`

## Handoff, round 1

- Tree: `310f6f3f82addf449389c17001d135e81bd6c2f8`
- Tier: Small
- Intended behavior and acceptance criteria:
  - The places to watch are ordered by trips in all (`facts.choose`:
    `-routes.demand` first). Since #364, a school-only place to watch
    (destination kinds `["school"]`) showed only its school count, so the
    figure its list is ordered by was missing (Geoff's question: how are
    they ordered?).
  - Now `_trips_once(..., by_total=True)`, used by `_watch` only, gives a
    school-only place to watch the trips in all alone: "<badge> An estimated
    T walking and cycling trips in all pass through each day on modeled
    routes to schools (modeled, not counted)." No school count beside it
    (the same trips by another count, "92 in all, 90 to school").
  - Cards in the places list are unchanged (school figure alone, as #364).
  - Every other path of a place to watch already showed the total: the
    merged sentence (schools and other kinds) and the fallbacks.
- Changed areas: `city_report._trips_once` (new keyword `by_total`),
  `city_report._watch` (passes it).
- Verification:
  - `make check` | staged tree | 1883 passed | slow tests deselected | bsc-implementer
  - `test_a_places_trips_and_school_trips_are_said_once`: its school-only
    check now looks only at the card (the old slice ran on into the places to
    watch, where the total now belongs: a narrowed assertion, same intent),
    and a new check that the place to watch shows the total alone, without
    the school count or split.
  - Real-data trimmed build: Palo Alto's places to watch (all school-only)
    now each show trips in all, in descending order; all briefings still
    print on 2 pages.
- Settled decisions (do not re-report): Geoff chose to show the ordering
  figure on places to watch; the places list keeps the school figure.
- Known limitations and out of scope: none.

## Review, round 1

## Verdict, watch-total-1, round 1

- No blocking findings. The displayed total is the rounded demand used to rank places to watch. Verified four synthetic school-only cases in both the full and residents’ reports, including single-mode travel and counts below the school threshold. Cards retain their school figures. All 15 targeted tests passed.
- Verdict: accepted
