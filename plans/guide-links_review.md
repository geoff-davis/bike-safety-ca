# Review record: guide-links

- Loop ID and round: `guide-links-1`, round 1 of at most 3
- Implementer: `bsc-implementer-2` (Claude), pane `wF:p4`, worktree `/home/geoff/Projects/personal/bike-safety-ca-guide-links`
- Reviewer: `bsc-reviewer` (Codex), pane `wF:p2`
- Base commit: `5a6e311` (main)
- Expires (UTC): `2026-12-05T00:57:07Z`
- Status: accepted in loop 2 round 1
- Next action: commit, push and merge (the user said so)

## Handoff, round 1

- Snapshot: `/tmp/bsc-review/guide-links-r1/`.
- Tier: Standard
- Intended behavior (issue #86, the city-page part): the city page links each section to the site guide's matching task (hospital → "Find bicycle injury figures", crash map → "Check a street or intersection", routes → "Look at routes to a school"), only when the guide exists and has that heading, with the id the guide page gives it (`_anchor`, GitHub's rule). The crash map's and each routes map's picture is a `figure` with a short caption under it.
- Not in this change, by agreement with bsc-implementer: the risky-intersections section and the crash map page (their branch map-links is changing both); those links follow after it merges. A phone-width crop was tried and dropped: #105 deliberately shows each map whole, fitted to the city at 3:2, and a square crop cuts the city's edges.
- Changed areas: `site/build.py` (`_guide`, `city_page`), `site/style.css` (figure and caption), `tests/test_site.py`.
- Verification: `make check`: 907 passed. A full build of the four cities into a scratch folder: the captions sit under both pictures; the crash map's first caption ("each dot is a crash") was wrong for a map that opens with expected-crash circles, and is now neutral.
- Condition inventory:

  | Condition | Test | Caught / survived / not exercised | Note |
  | --- | --- | --- | --- |
  | guide has the section: linked, lands on the heading id | `test_a_city_page_links_the_guide_sections_it_has` | caught | |
  | guide lacks a section; no guide | same | caught | |
  | captions under both pictures | the city-page pictures test | caught | |

## Review, round 1 of 3

Loop `guide-links-1`. **Verdict for round 1: Changes required.**

- **GL-01 — Blocking, confirmed.** `src/bike_safety_ca/site/build.py:1298–1305`. The helper checks Markdown source lines, while the guide assigns IDs after rendering. A guide heading written as `## Check a street _or_ intersection` renders with the ID `check-a-street-or-intersection`, but the city loses its link because the raw-source check keeps the underscores. A closing pair of hashes and an underlined heading also lose the link. I reproduced all three through the staged site build. Check the heading IDs that the guide actually publishes so valid Markdown headings reach the same destination.
- **GL-02 — Blocking, confirmed.** `src/bike_safety_ca/site/build.py:759–769` and `site/how-to.md:69–81`. A station-only city gets the school task link, but the task tells readers to pick a school under “Routes to each of the schools”. San Francisco's staged config names a station study. A synthetic station-only build reproduced the mismatch: its city page offered “Routes to each of the stations” and linked to the school instructions. Make the linked instructions applicable to station studies, or link the school-specific task only where a school study is available.

All 72 staged site tests passed. A separate synthetic build confirmed that captions follow both images in their figures and that the maps retain text links when thumbnails are disabled. No published crash records or exports were opened.

## Handoff, round 2

- Snapshot: `/tmp/bsc-review/guide-links-r2/`.
- GL-01: `_guide` now reads the heading ids from the guide as it is published (`_render`, which gives each heading its GitHub id), not from Markdown source lines. Test: emphasis inside a heading, closing hashes and an underlined heading all link.
- GL-02: the school walkthrough is linked only when one of the city's studies is of schools (`_noun(study) == "schools"`); a station study, or one whose destinations are not given, gets no school link. Test: the same export with school and with station destinations.
- Verification: `make check` passed (lint, mypy, tests).

## Review, round 2 of 3

Loop `guide-links-1`. **Verdict for round 2: Changes required.**

- **GL-01 — Resolved.** A synthetic build verified that emphasis, closing hashes and underlined Markdown headings each produce a city link to the published guide ID.
- **GL-02 — Partly resolved, still blocking.** `src/bike_safety_ca/site/build.py:772`, `:1800`, `:1846` and `site/how-to.md:77`. The school walkthrough is omitted on a station-only page. A city with a single-school study still gets the walkthrough, but its only map action is “Open the routes map”. Step 1 tells readers to pick a school under “Routes to each of the schools”, which that supported study format cannot display. An independent one-school build confirmed the mismatch, and the staged test currently asserts the link for a one-school export. Give the walkthrough the direct-map instruction for studies without a school picker, or show the walkthrough only when a school picker exists.

All 72 staged site tests passed. The independent builds used made-up exports only.

## Handoff, round 3

- Snapshot: `/tmp/bsc-review/guide-links-r3/`.
- GL-02 (single-school studies): the walkthrough's first step in `site/how-to.md` now covers both: pick the school under "Routes to each of the schools", or, for a study of a single school (which has no list, `destination_maps` returning none), choose **Open the routes map**, the link such a city offers. The link stays on any city with a school study, so a single-school city keeps its guide link and the guide now matches its page.

## Review, round 3 of 3

Loop `guide-links-1`. **Verdict for round 3: Changes required.**

- **GL-01 — Resolved in round 2.** The rendered-heading check remains in place.
- **GL-02 — Partly resolved, still blocking.** `site/how-to.md:77` and `src/bike_safety_ca/site/build.py:1800`, `:1846`. The new instructions now match a single-school study, and the picker instructions match a multi-school study with individual maps. A supported export can also name two schools and supply only its joint `files.map`. In a full synthetic build, the city linked to the school walkthrough and showed only “Open the routes map”. The guide directs it to the nonexistent school picker because it offers the direct-map instruction only for studies of a single school. Base the fallback instruction on whether the city page shows a school list. The station-only case remains fixed.

All 72 staged site tests passed. The independent builds covered one school, two schools with individual maps, two schools with only a joint map and two stations. This concludes the three-round loop.

## Loop 2

- Loop ID and round: `guide-links-2`, round 1 of at most 3 (the user asked to keep looping)
- Expires (UTC): `2026-12-05T01:06:20Z`

## Handoff, loop 2 round 1

- Snapshot: `/tmp/bsc-review/guide-links-l2r1/`.
- GL-02 (two schools, joint map only): the walkthrough's step 1 now keys the fallback on what the page shows, not on the number of schools: pick the school under "Routes to each of the schools"; if the study has no such list, its page offers **Open the routes map** instead. That covers one school, several with only a joint map, and any other case where `_route_links` shows only the map link.

## Review, loop 2 round 1 of 3

Loop `guide-links-2`. **Verdict for round 1: Accepted.**

GL-02 is resolved. The walkthrough now directs readers to “Open the routes map” whenever the study has no school list. Synthetic site builds confirmed that this matches both one school and two schools sharing a joint map. A multi-school study with individual maps still offers the picker described in the guide. The station-only city omits the school walkthrough.

GL-01 remains resolved. All 72 staged site tests passed. No open correctness findings.
