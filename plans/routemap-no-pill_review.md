# Review: routemap-no-pill

## Loop

- Loop ID and round: `routemap-no-pill-1`, round 1 of at most 3
- Implementer (the reviewer replies to this name): `bsc-implementer-3` (Claude), pane `wF:p9`, worktree `/home/geoff/Projects/personal/bsc-nopill`
- Reviewer (every round of the loop goes to it): `bsc-reviewer` (Codex)
- Authorized scope: review requests and replies only
- Expires (UTC): `2026-12-21T19:20:18Z`

## Handoff, round 1

- Base commit: `65f3c4487ec70c184811207fe97f4a7724a6c01f` (main after #478)
- Snapshot: `/tmp/bsc-review/routemap-no-pill-r1` (tree/, staged.diff)
- Tree: `d46c6ee64fa5f46932c72c858b0b5232e620be4e`
- Tier: Small
- Intended behavior: Geoff (2026-12-21): "I don't think we need the crash map
  button", now that the route maps' crash pop-ups link to the crash map. This
  takes out the green-outlined "Crash map" button that #476 put in a phone's
  bar on every route map (`a.crash-pill`, its CSS, and its slot before the
  share control). It keeps the rest of #476: "<City> crash map" first among
  the site's links, so first in the phone's ☰ menu, and the phone bar's
  z-index of 1200 that keeps the open menu above the route map's own header.
  `crash_links` now returns that one link, and `add_bar`'s `crash_map` is a
  string. With the button gone, a phone's title gets back the width it had
  before #476. The phone bar's style is the same as before #476 apart from
  that z-index.
- Verification:

  | Check | Revision | Result | Run by |
  | --- | --- | --- | --- |
  | `make check` | staged tree | 2330 passed | implementer |
  | Plain site build, compared with the published build of main 65f3c44 | staged | same files; only the 230 route-study pages and the 22 crash maps (the bar's style) differ, plus the two deck images and `search.json` order that differ on every build | implementer |
  | Headless Chrome at 360 and 390 px: Mountain View and Oakland study maps, a Mountain View destination page | staged build | no "Crash map" button; titles not cut; the ☰ menu opens with "<City> crash map" first, every item on top (none under the route map's header); a stand-out pop-up's "See this on the crash map" opens that corner's pop-up on the city's crash map | implementer |

- Settled decisions: the ☰ menu entry and the z-index fix stay. Not merged or
  published without Geoff's word. No route re-export is needed: the button is
  the site build's.

## Verdict, routemap-no-pill-1, round 1

- Tree: d46c6ee64fa5f46932c72c858b0b5232e620be4e
- No blocking findings. The phone button and its CSS are gone. The city crash map remains first in the wide navigation and phone menu, the bar retains z-index 1200, and the popup links are unchanged.
- The reverse patch check and all 192 focused tests in `tests/test_site.py` and `tests/test_route_popups.py` passed. I also checked synthetic study and destination pages with and without the guide. All four retained Share before the menu and both navigation links after Share was populated. I relied on the handoff for the browser checks on the built site.
- Verdict: accepted
