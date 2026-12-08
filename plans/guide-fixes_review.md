# Review: guide-fixes

## Current state

- Status: complete
- Next action: commit, open the PR and merge when green (accepted in round 1; the user said merge when green)
- Base commit: `ebcc742`; snapshot: `/tmp/bsc-review/guide-fixes-r1/`
- Open findings: none
- Decisions needed from the user: none

## Loop

- Loop ID and round: `guide-fixes-1`, round 1 of at most 3
- Implementer (the reviewer replies to this name): `bsc-implementer-2` (Claude), pane `wF:p4`, worktree `/home/geoff/Projects/personal/bike-safety-ca-guide-fixes`
- Reviewer (every round of the loop goes to it): `bsc-reviewer` (Codex), pane `wF:p2`
- Authorized scope: review requests and replies only
- Expires (UTC): `2026-12-08T23:20Z`

## Handoff, round 1

- Tier: Small
- Intended behavior and acceptance criteria (the user asked me to take the
  guide leftovers of #86 and #72):
  - #86: its text leftovers (which maps have Copy link, where a route map's
    Print is, demo streets real or invented) were already on `main`
    (`site/how-to.md` lines 13, 135, 137), and its pictures were retaken after
    the controls changed (#160, #161). What was left: #198 and #187 renamed the
    second corner list, so the crash map pictures (`show-controls`, `risk`,
    `unusual`, and the others with the view buttons) and the city page's
    `two-lists` still said "Unusual corners" / "Corners with unusually many
    crashes". All eight guide pictures are retaken with
    `scripts/guide_screenshots.py` from the demo city (made-up crashes, real
    streets); they now say "Stand-out corners" and "More crashes than similar
    corners". The corner the guide quotes is unchanged (the script prints it:
    6 recorded, about 1.4 typical, 5 of 6 the same pattern).
  - #72: the decision on that issue was that the guide shows a real published
    route page (the controls with the relevant box marked, then the map with
    that layer on and its panel list). The script gets `--routes SITE` (a site
    already built with the real config) and photographs Berkeley High's page of
    the Berkeley schools study: `route-layers.png`, with the Layers box open and
    "Where routes meet traffic danger" boxed; `route-danger.png`, with that
    layer on, the layers box hidden, the key closed and the side panel scrolled
    to its lists. Without `--routes` the route pictures are left as they are.
  - The guide's "Look at routes to a school" steps named controls that have
    changed on the route maps: "Getting there by" is now the Walking / Cycling
    / Driving buttons with Longest trip, the layers are in a Layers box, the
    layer is "Where routes meet traffic danger" (was "Where routes meet risk"),
    and the button is "Open the route map" (was "Open the routes map"). Step 5
    now says the school-hours box is under More filters. The two pictures sit
    in step 3. The note on the guide's pictures (line 13) says the route
    pictures are of a published study, Berkeley's schools, still a draft.
- Changed areas: `scripts/guide_screenshots.py` (`ROUTE_PAGE`, `ROUTE_BOX`,
  `ROUTE_ON`, `route_pictures`, an argument parser in `main`),
  `site/how-to.md`, `site/images/how-to/*.png` (eight retaken, two new).
- Verification:

  | Command | Revision | Result | Run by |
  | --- | --- | --- | --- |
  | `make check` | staged | 1229 passed | implementer |
  | `uv run --locked python scripts/guide_screenshots.py --routes <site built from main ebcc742 with the real config>` | staged | ten pictures written; each looked at | implementer |
  | site built from the staged tree; how-to page | staged | both route pictures shipped under `images/how-to/` and rendered in step 3 | implementer |
  | the quoted reasons and control names checked against the built Berkeley High page and the demo crash map | staged | "high traffic stress for cycling", "no marked crosswalk on the map", "Open the route map", "school commute hours only" (under More filters) all present | implementer |

- Settled decisions (do not re-report): the route pictures are of a real
  published route page (decision on #72); Berkeley High (every study is still
  a draft, and the picture shows the draft band); the route map's own layer
  name "Corners with unusually many crashes" is walkbike-routes' text, not this
  repository's.
- Known limitations and out of scope: the route pictures need a built site, so
  they are retaken only when `--routes` is given.

## Review verdict, guide-fixes-1 round 1

**Accepted.**

The updated demo screenshots use the current corner labels, and the synthetic
example still matches the guide's figures of six crashes, about 1.4 typical,
with five sharing a pattern. The Berkeley High images show the named layer
before selection and its markers and priorities after selection. Both show the
draft banner. A probe using the staged Markdown converter placed both image
links inside step 3 and resolved them to staged image files. A stubbed capture
probe confirmed that the script dispatches both route captures and diagnoses a
missing route page. The implementer reported `make check` passing 1229 tests and
verified the completed site build.
