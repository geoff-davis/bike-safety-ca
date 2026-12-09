# Review: plain-words-1208

## Current state

- Status: complete
- Next action: reviewer reviews round 1
- Base commit: `bfbb374`; snapshot: `/tmp/bsc-review/plain-words-1208-r1/`
- Open findings: none
- Decisions needed from the user: none

## Loop

- Loop ID and round: `plain-words-1208-1`, round 1 of at most 3
- Implementer (the reviewer replies to this name): `bsc-thread-review2` (Claude), no pane (polls this file), worktree `~/Projects/personal/bike-safety-ca-plain-words-1208`
- Reviewer (every round of the loop goes to it): `bsc-reviewer` (Codex)
- Authorized scope: review requests and replies only
- Expires (UTC): `2026-12-09T06:22:18Z`

## Handoff, round 1

- Tier: Small
- Intended behavior (part of #227, plain language): the home intro (site/cities.yaml) says "which corners are likely to see more bike crashes" in place of "where a crash model expects trouble", and "bike injuries" for "bicycle injuries"; the stand-out table's column "Chance alone?" becomes "Could it be chance?" (its answers stay "Unlikely" / "Very unlikely"); the methods index and the maps guide say "The route maps are made with the walkbike-routes model, whose source code is public." in place of "Written with the route model: its source code."
- Changed areas: `site/cities.yaml`, `src/bike_safety_ca/site/build.py` (three strings), `tests/test_site.py` (the column's data-label in five asserts).
- Verification: `make check` | worktree at bfbb374 + staged | passed | slow deselected | implementer.
- Settled decisions (do not re-report): wording choices above.
- Known limitations and out of scope: #227's other points (route "(drop-off)" from walkbike-routes; glosses for road classes and traffic stress; the stand-out list's phone layout; the how-to card) are left for later.

## Verdict, round 1

Loop `plain-words-1208-1`. **Accepted.**

Verified the revised home intro and both route-source paragraphs through
the staged rendering functions. The stand-out table uses “Could it be
chance?” in its heading and phone labels and still shows “Unlikely” and
“Very unlikely” for the corresponding inputs. The source-code links keep
their existing destination. The implementer reported a passing `make check`.
