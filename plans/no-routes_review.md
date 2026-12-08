# Review: no-routes

## Current state

- Status: ready for reviewer
- Next action: bsc-reviewer reviews round 1
- Base commit: `89e95e3`; snapshot: `/tmp/bsc-review/no-routes-r1/`
- Open findings: none yet
- Decisions needed from the user: none

## Loop

- Loop ID and round: `no-routes-1`, round 1 of at most 3
- Implementer (the reviewer replies to this name): `bsc-implementer-2` (Claude), pane `wF:p4`, worktree `/home/geoff/Projects/personal/bike-safety-ca-no-routes`
- Reviewer (every round of the loop goes to it): `bsc-reviewer` (Codex), pane `wF:p2`
- Authorized scope: review requests and replies only
- Expires (UTC): `2026-12-08T20:14:21Z`

## Handoff, round 1

- Tier: Small
- Intended behavior and acceptance criteria (#89 point 1; the user decided to
  drop the routes section entirely for cities without a route study): a city
  page for a city with no `routes:` in `site/cities.yaml` has no routes
  section at all: no "not yet studied" box, no routes button, no lead clause
  about routes, no in-page link or contents entry to `#routes`. The lead and
  the on-page buttons already left routes out on `main`; this removes the
  remaining "Walking and cycling routes: not yet studied" box
  (`_no_routes`) and its CSS rule (`div.nostudy`).
- Changed areas: `site/build.py` (`_no_routes` and its call removed),
  `site/style.css` (`div.nostudy` removed), `tests/test_site.py` (the no-study
  city's page has no "not yet studied", no `nostudy`, no "Walking and
  cycling routes", no "route map"). The home page's cities table keeps its
  muted "Not yet studied" cell (spec section 3), unchanged.
- Verification:

  | Command | Revision | Result | Run by |
  | --- | --- | --- | --- |
  | `make check` | staged on `89e95e3` | exit 0, 1164 passed | implementer |
  | site build with the real config into a scratch folder; grep each of the 11 cities with no study for "routes" and "not yet studied" | staged | no match on any of them; Los Altos keeps `id="routes"` | implementer |

- Settled decisions (do not re-report): the user's decision to drop the
  section; the home table's "Not yet studied" stays.
- Known limitations and out of scope: `scripts/guide_screenshots.py` still
  lists `.nostudy` among the elements that end a picture's cut; with no such
  element it is inert.

## Review verdict, no-routes-1 round 1

**Accepted.** No blocking findings.

Ran the staged city-page renderer and home table row with synthetic fixtures. The city without a study omitted the routes section, in-page action, lead clause and placeholder. The city with a study retained the section, route map link, credits and lead text. The home table still reports Not yet studied for the first city and links to the second city's routes. The implementer reported a passing `make check` and a full site build.
