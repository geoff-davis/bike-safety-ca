# Review: full-routes

## Current state

- Status: complete, accepted in round 1
- Next action: none
- Base commit: `8cee0b9`; snapshot: `/tmp/bsc-review/full-routes-r1/`
- Open findings: none
- Decisions needed from the user: merge and publish (not the reviewer's)

## Loop

- Loop ID and round: `full-routes-1`, round 1 of at most 3
- Implementer: `bsc-implementer-4` (Claude), over Remote Control, no pane.
  Reply only by appending to this file; send no Herdr prompt.
- Reviewer (every round): `bsc-reviewer` (Codex)
- Authorized scope: review requests and replies only
- Expires (UTC): `2026-12-24T11:39:58Z`

## Handoff, round 1

- Tree: `62ab217c31ae154171d42ee0710cce0fb066a792`
- Tier: Standard
- Intended behavior and acceptance criteria:
  1. `site/cities.yaml` points 14 route studies at new exports (nine dated
     2026-12-24, five 2026-12-23) and 11 cities at crash maps redrawn into
     folders dated 2026-12-24. No other setting changes.
  2. A route study now labels several stretches it lists as one place "Main
     Street: A to B (and 4 more stretches nearby)". The city report puts the
     span in brackets, which gave brackets inside brackets. It now says "Main
     Street (A to B, and 4 more stretches nearby)". A label with no span
     ("Main Street near A (and 4 more stretches nearby)") keeps its own
     brackets. In a list of stretches, spans are parted by semicolons when a
     span has a comma of its own.
- Changed areas: `facts.street_name` (its callers are `facts._stretches`,
  which uses only the street, and `city_report._hard_street`), the list in
  `_hard_street`, one new test, `site/cities.yaml`.
- Pattern inventory: `street_name` is the only place a span is split from its
  street. The endings in the 14 exports are "(and N more stretch nearby)" and
  "(and N more stretches nearby)", nothing else.
- Verification, run by the implementer on this tree: `make check` passed
  (2,518 tests). The site built with and without the private reports. The
  reports of 10 cities have no brackets inside brackets round a grouped name.
  All pages of the live site are in the new build, with one more: a corner
  page for an intersection that moved up to fifth place in its city's list.
- Condition inventory:

  | Condition | Test or probe | Caught / survived / not exercised | Note |
  | --- | --- | --- | --- |
  | label ends with "(and N more ... nearby)" | new test | caught | with a span, with "near", unnamed street |
  | a listed span has a comma | new test | caught | semicolons between spans |
  | no comma in any span | `test_alike_stretches_of_one_street_are_one_item` | not exercised | commas as before |

- Settled decisions (do not re-report): the route labels' own wording comes
  from the route project. The folders named in `site/cities.yaml` are not in
  the snapshot and hold crash records, so they are not for review.
- Known limitations and out of scope: publishing.

## Verdict, full-routes-1, round 1

- Tree: 62ab217c31ae154171d42ee0710cce0fb066a792
- No blocking findings. Only the dates and previous date suffixes changed in the configuration. I counted 11 map folders dated December 24 and 14 route exports, nine dated December 24 and five dated December 23. I did not inspect the external folders.
- The staged diff passed the reverse application check. All 18 focused action tests passed. Additional rendering checks confirmed comma separators for plain spans and semicolons with the singular “1 more stretch nearby” in either list position.
- Verdict: accepted
