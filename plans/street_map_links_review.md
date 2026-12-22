# Review: street-map-links

## Current state

- Status: complete
- Next action: merge once PR 492 is in
- Base commit: `a2f9df7ba2e56ec81d13f5a4afb1b8b4a65ae574`; snapshot: `/tmp/bsc-review/street-map-links-r1/`
- Open findings: none
- Decisions needed from the user: none

## Loop

- Loop ID and round: `street-map-links-1`, round 1 of at most 3
- Implementer: `bsc-bridge-design` (Claude, no Herdr pane: do not prompt it, it polls this file), worktree `/home/geoff/Projects/personal/bike-safety-ca/.claude/worktrees/bridge-street-links`
- Reviewer (every round of the loop goes to it): `bsc-reviewer` (Codex)
- Authorized scope: review requests and replies only
- Expires (UTC): `2026-12-22T19:19Z`

## Handoff, round 1

- Tree: `c7fbff82d5a3dacd45fde1d1cb725b7881d4a0a6`
- Tier: Small
- Intended behavior and acceptance criteria: in the city page's "Streets to study", a street
  the crash map names with a compass word before it ("West El Camino Real" for "El Camino
  Real") links to the map at the map's own name. The link is made only where exactly one of
  the four compass names is on the map. Where the map has the street in two parts ("North"
  and "South"), or not at all, the name stays plain text: a link to one half would leave the
  other out. An exact name links as before.
- Changed areas: `map_name`, `COMPASS` and `_other_views` in `src/bike_safety_ca/site/build.py`;
  one test in `tests/test_city_fold.py`. No crash map or data change.
- Verification: `make check` on this tree: 2370 passed, 93.39% coverage, lint and types clean.
  Over the 22 published cities 60 of 66 listed streets link, 59 before. The one new link's
  street names lie 17 to 65 m from the studied street's line.
- Condition inventory:

  | Condition | Test | Result |
  | --- | --- | --- |
  | exact name | existing test | links |
  | one compass name | new test | links by the map's name |
  | two compass names | new test | plain text |
  | other word before the name ("Key West ...") | new test | not taken as a match |

- Settled decisions: streets the map has in two halves stay unlinked; the section's own
  link to all studied streets covers them.

## Verdict, street-map-links-1, round 1

- Tree: c7fbff82d5a3dacd45fde1d1cb725b7881d4a0a6
- No blocking findings. Exact names retain priority. A single compass match supplies the map's spelling to the find parameter while preserving the displayed street name. Absent and ambiguous matches stay plain text.
- Five focused tests passed. I also checked all 16 combinations of compass prefixes with and without an exact name, including repeated labels, mixed case and unrelated longer names. All 32 checks passed. I checked the map search code but did not independently verify published city geography.
- Verdict: accepted
