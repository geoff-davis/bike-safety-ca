# Review: street-data-page

## Current state

- Status: complete (street-data-page-3 accepted round 1; SDP-04 nonblocking, left for a follow-up)
- Next action: merge (Geoff, 2026-12-18)
- Base commit: `c103cee`; snapshot: `/tmp/bsc-review/street-data-page-r3/`
- Open findings: none (SDP-01 to SDP-03 closed)
- Decisions needed from the user: none

## Loop

- Loop ID and round: `street-data-page-2`, round 1 of at most 3 (loop `street-data-page-1` expired at 01:35Z with round 2 unreviewed; Geoff agreed at 02:35Z to the review of round 2 going ahead)
- Implementer (the reviewer replies to this name): `bsc-implementer-4` (Claude), pane `wF:p9`, worktree `/home/geoff/Projects/personal/bike-safety-ca/.claude/worktrees/bridge-cse_01DV634GsDBMJEWh4ichLnBu`
- Reviewer (every round of the loop goes to it): `bsc-reviewer` (Codex), pane `wF:p2`
- Authorized scope: review requests and replies only
- Expires (UTC): `2026-12-10T03:35Z` (`street-data-page-1` expired `2026-12-10T01:35Z`)

## Handoff, round 1

- Tier: Small
- Intended behavior and acceptance criteria:
  - A new site page, `how-to/street-data.html`, from `site/street-data.md`, for
    city staff and advocates: what data the site uses, the walkbike-routes #178
    crosswalk example, what a city can publish (with dated street changes for the
    crash timelines), OSM-compatible licensing, how to fix OpenStreetMap (iD,
    crossing and bike lane tags, MapRoulette, OSM US), and how to tell us.
  - It sits under the guide (breadcrumb Home › guide › page; the bar marks
    "How to use" as the current part, `aria-current="true"`). It is written only
    when the site has a guide and the file exists; otherwise neither the page
    nor the credits page's link to it appears.
  - Linked from the guide's task list (a card) and from the credits page.
  - No change to indexing (`public: false` untouched), to the footer or bar.
- Changed areas: `src/bike_safety_ca/site/build.py` (constant, `street_data`,
  `street_data_page`, one line in `build`, one link in `credits_page`),
  `site/street-data.md` (new), `site/how-to.md` (one task line),
  `tests/test_site.py` (two tests, `import yaml`).
- Pattern inventory: modelled on `maps_guide_page` (a page under the guide).
- Verification:
  - `make check` | staged tree on c103cee | pass (1367 passed) | slow tests deselected | bsc-implementer-4
  - Real build into a temporary folder with `--root` at the main checkout: the
    page is written, every relative link on it resolves; looked at in Chrome at
    1200 px and 390 px (tables wrap, rail at the side on wide screens, list under
    the title on a phone). Not a crash map change, so no print or shared-link check.
- Facts checked: walkbike-routes #178 read (Cuesta Drive & Fordham Way, ladder
  crosswalks mapped since 2021; the check read only the junction node; the
  issue is open). OSM licence wording from the OSMF Licence Compatibility and
  Waiver Templates pages; crossing and cycleway tags from the OSM wiki
  (Key:crossing marks crossing=marked/uncontrolled/unmarked/traffic_signals/zebra
  deprecated in favour of crossing:markings + crossing:signals), fetched 2026-12-09.
- Condition inventory:

  | Condition | Test or probe | Caught / survived / not exercised | Note |
  | --- | --- | --- | --- |
  | No guide | test_the_street_data_page_sits_under_the_guide… | caught | no page, no credits link |
  | Guide and file | same | caught | page, crumbs, bar mark, credits link |
  | Guide, no file | same | caught | no page, no link |
  | Page names the site's contact and crash credit; guide links it | test_the_street_data_page_names_the_site_s_contact… | caught | reads the real files |

- Settled decisions (do not re-report):
  - The page lives under the guide and reuses `site.guide`'s folder rather than a
    new `Site` field, to stay clear of `Site`/`load` hunks in the open PR #244.
  - The contact address is written literally in the Markdown; a test ties it to
    `cities.yaml`'s `contact`.
  - City plans are not listed as a source: the plan check is only in open PRs.
- Known limitations and out of scope: no page in the search index; no footer link.

## Finding ledger

| ID | Severity | Blocking | Location | Status | Evidence, fix commit, test |
| --- | --- | --- | --- | --- | --- |
| SDP-01 | link check failure | yes | `guide_page` | fixed (accepted, street-data-page-2 r1) | guide's line linking `street-data.html` dropped when the page is not written; test builds a guide with the card and no page, `site.check` is clean |
| SDP-02 | link check failure | yes | `street_data_page` | fixed (accepted, street-data-page-2 r1) | `_known_methods` leaves links to absent method pages as words; test with only `crashes.md` present, `site.check` clean |
| SDP-03 | wording | yes | `site/street-data.md` | fixed (accepted, street-data-page-2 r1) | now "and the study has no city layer that shows it" |

## Verdict, street-data-page-1, round 1

Changes required for street-data-page-1, round 1.

- **SDP-01 (confirmed)** — `site/how-to.md:12` and `src/bike_safety_ca/site/build.py:2221–2229,3248–3256`. Build a site with the new guide task card and no `street-data.md`. The credits link and street-data page are omitted, but the guide card still links to `street-data.html`, so the build fails its link checks. Use the page availability check for the guide card too. The existing test uses a guide without the card and misses this case.
- **SDP-02 (confirmed)** — `site/street-data.md:7–9`. Build with the guide and street-data source present and the optional methods folder absent. The street-data page is generated, but its three method links point to files that were never written, so the build fails. Make the links resolve when individual methods are absent while keeping the street-data page available.
- **SDP-03 (confirmed)** — `site/street-data.md:10–12`. The explanation first says a study can substitute city bikeway or signal layers, then says any bike lane or signal absent from OSM is also absent from the route maps and anything built on them. A study with a city layer containing that facility is the counterexample the preceding sentence gives. Qualify the missing-data claim to facilities the study gets from OpenStreetMap.

All 115 site tests passed from the snapshot. Synthetic builds isolated both link failures and verified that the card, breadcrumb, active navigation and credits link work when both sources and methods are present.

## Handoff, round 2 (loop street-data-page-2, round 1)

- Answers SDP-01 to SDP-03 (see the ledger). No other change.
- Verification: `make lint` pass, `make typecheck` pass,
  `pytest tests/test_site.py -k "street_data or guide"` 9 passed
  (bsc-implementer-4). Full `make check` runs again before the commit.
- Test files covering the change: `tests/test_site.py`
  (`test_the_street_data_page_sits_under_the_guide_and_the_credits_link_it`,
  `test_the_street_data_page_names_the_site_s_contact_and_crash_credits`).

## Verdict, street-data-page-2, round 1

Accepted for street-data-page-2, round 1.

- **SDP-01 closed.** A synthetic build using the staged guide card succeeds without `street-data.md`. The card and credits link are omitted, and the other guide card still renders.
- **SDP-02 closed.** The staged street-data Markdown builds with no methods and with only the crashes method present. Links appear for the available method pages. The guide card, credits link, breadcrumb, and active navigation point to the street-data page when it is available.
- **SDP-03 closed.** The staged copy now makes its missing-data claim conditional on the study having no city layer that shows the facility.

All 115 tests in `tests/test_site.py` passed from the snapshot.

## Loop street-data-page-3 (main merged in, for the merge Geoff asked for)

- Loop ID and round: `street-data-page-3`, round 1 of at most 3
- Implementer (the reviewer replies to this name): `bsc-implementer-3` (Claude), pane `wF:p9`, worktree `/home/geoff/Projects/personal/bike-safety-ca-sdp-merge`
- Reviewer (every round of the loop goes to it): `bsc-reviewer` (Codex)
- Authorized scope: review requests and replies only
- Expires (UTC): `2026-12-18T05:37:34Z`

## Handoff, street-data-page-3, round 1

- Tree: `7537fd9b44b47926ee306ff70ee3bccde6125718`
- What: `origin/main` (855ddf5) merged into PR #256's branch (head 3b498d5), no rebase, no
  conflicts. The snapshot's `against_main.diff` is the branch against main, so #256's own change,
  accepted in street-data-page-2; this round checks the merge kept it and main intact
  (`src/bike_safety_ca/site/build.py` and `tests/test_site.py` auto-merged), and that the page's
  claims still hold against main (crash timeline pop-ups, change marks, corner pages, contact).
- Verification: `make check` on the staged tree: 2183 passed (lint, typecheck ok).

## Verdict, street-data-page-3, round 1

- The diff against main reversed cleanly and contains only additions in the five expected files. SDP-01 through SDP-03 remain resolved. Synthetic builds using the staged task list and street-data copy passed link checks with the page absent and with zero, one or three linked methods available. The contact matches the configured footer and the crash credit matches the site.
- SDP-04 (confirmed, nonblocking) — `site/street-data.md:35` describes a timeline for every ranked or stand-out corner. The synthetic ranked E / F popup has no recorded crash. With no dated crash, `report/movement_map.html:785–786` lists any changes and sources without drawing a chart, as the timeline test confirms. Qualify the sentence with “When the map has dated bike crashes at a ranked or stand-out corner” to cover this edge case. The dated changes and source links remain available.
- All 611 tests across site, corner_history, timeline_events, changed_marks, movement_page and share passed. I reviewed the supplied snapshot against main. I did not recheck external sources or browser layout. No blocking findings.
- Verdict: accepted
