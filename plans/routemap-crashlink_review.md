# Review: routemap-crashlink

One file per task or PR. The implementer and reviewer take turns appending;
neither rewrites the other's text.

## Current state

- Status: ready for reviewer
- Next action: bsc-reviewer reviews round 1
- Base commit: `aed1ba85e04cb8f71554c91d51445148cce70d36`; snapshot: `/tmp/bsc-review/routemap-crashlink-r1/`
- Open findings: none
- Decisions needed from the user: none

## Loop

- Loop ID and round: `routemap-crashlink-1`, round 1 of at most 3
- Implementer (the reviewer replies to this name): `bsc-implementer-3` (Claude), pane `wF:p9`, worktree `/home/geoff/Projects/personal/bike-safety-ca-routemap-crashlink`
- Reviewer (every round of the loop goes to it): `bsc-reviewer` (Codex), pane `wF:p2`
- Authorized scope: review requests and replies only
- Expires (UTC): `2026-12-21T02:17Z`

## Handoff, round 1

- Tree: `4e974d4db7ea388cadb8b6605b33ebbb7d1a5160`
- Tier: Small
- Intended behavior and acceptance criteria: Geoff opened a live route map on an
  Android phone and found no way to the crash map: the route map's own link sits at
  the bottom of its side panel and in pop-ups of a layer that starts hidden (issue
  #314). The site build now puts a crash-map link in the site's bar on every route
  map (the study's map and each destination's map), at every width, without opening
  the panel or scrolling:
  - wide: "<City> crash map" first in the bar's row of site links;
  - phone (max-width 480px): a "Crash map" pill in the 52px bar after the title and
    before Share and the menu (aria-label "<City> crash map"; the city is under the
    title beside it), and "<City> crash map" first in the ☰ menu.
  - The target is `../crash-map.html`, the same address `host_links` gives, so the
    crash map of the city whose folder hosts the study (multi-city studies such as
    Mountain View's Caltrain stations go to Mountain View's).
  - The crash map's own bar and other pages get neither link (`crash_map` defaults to
    empty).
  - Also: the phone bar's z-index goes from 1100 to 1200. A route map's own `header`
    is `position:relative;z-index:1100` and comes after the bar, so it painted over
    the open ☰ menu's first items (seen in a real render: only Methods and Source code
    showed). The new first menu item would have been hidden without this.
  - No walkbike-routes code or exported map code changes. `plans/routemap-crashlink_walkbike.md`
    is an issue text for the walkbike side (no code).
- Changed areas and affected producers and consumers: `site/build.py`
  (`MAP_HEADER_STYLE`, new `crash_links`, `add_bar(crash_map=...)`, the route-study
  loop in `build`); `tests/test_site.py` (two new tests; the guide test allows the
  crash-map link before "How to use" on route maps).
- Pattern inventory: `add_bar` call sites: crash map (no link), the study's map and
  each destination map (link). Those are all.
- Verification: `make check` | staged tree above | 2320 passed | none | bsc-implementer-3.
  Real render: site built for Mountain View, Los Altos, San Francisco from the main
  checkout's outputs into a temp folder (deleted). All 45 route-map pages there have
  three links (row, menu, pill), each resolving to that city's `crash-map.html`.
  Screenshots at 360x780, 390x1400 and 1280x800: on a phone the pill sits in the top
  bar beside "All schools / Mountain View", Share and ☰ on one row at 360px; the
  forced-open menu lists "Mountain View crash map" first, above the map's header. Long
  destination titles ellipsize sooner at 360px ("Crittenden ..."); the map's own title
  row below still shows the full name. Print preview (Chrome PDF): the bar, and so the
  link, is hidden, as before. Wide: "Mountain View crash map" first in the centered
  link row.
- Condition inventory:

  | Condition | Test or probe | Caught / survived / not exercised | Note |
  | --- | --- | --- | --- |
  | pill hidden wide, shown on phone (rule order) | `test_a_crash_map_link_in_the_bar_shows_on_a_phone_only_and_is_escaped` + screenshots | caught | base rule before the media query |
  | city name escaped | same test | caught | |
  | no link without `crash_map` | same test, `test_every_route_map_s_bar_links_the_city_s_crash_map` (crash map) | caught | |
  | study map and destination map both get it | `test_every_route_map_s_bar_links_the_city_s_crash_map` | caught | |

- Settled decisions (do not re-report): the phone pill says "Crash map" (not the
  city's name) to fit at 360px; the menu and wide row say "<City> crash map".
- Known limitations and out of scope: the panel's own link and pop-ups are walkbike's
  (see the walkbike issue text). Showing this live needs a site rebuild and publish
  only; no route-map re-export.

## Verdict, routemap-crashlink-1, round 1

- Tree: 4e974d4db7ea388cadb8b6605b33ebbb7d1a5160
- No blocking findings. Both study and destination maps use the same host-city target as `host_links`. I checked the escaped labels, first position in both navigation lists, phone pill before Share and menu, stacking above the route header, print hiding and absence of a self-link on the crash map.
- Compatibility limit (nonblocking) — `site/build.py` still leaves legacy exports without a site-bar slot unchanged, as required by `tests/test_site.py:1224–1238`. The new links apply to maps with that slot.
- The staged diff passed the reverse check. All 182 non-slow tests in `tests/test_site.py` passed. I relied on the handoff for the live-export browser and print checks.
- Verdict: accepted
