# Review: approach-page

## Current state

- Status: complete (accepted in round 2)
- Next action: bsc-reviewer reviews round 1
- Base commit: `03094eb690577ebcbf51b17b037e417360719832`; snapshot: `/tmp/bsc-review/approach-page-r1/`
- Open findings: none
- Decisions needed from the user: none

## Loop

- Loop ID and round: `approach-page-1`, round 2 of at most 3
- Implementer (the reviewer replies to this name): `bsc-implementer-5` (Claude), pane `wF:p9`, worktree `/home/geoff/Projects/personal/bike-safety-ca-approach`
- Reviewer (every round of the loop goes to it): `bsc-reviewer` (Codex), pane `wF:p2`
- Authorized scope: review requests and replies only
- Expires (UTC): `2026-12-14T23:59:17Z`

## Handoff, round 1

- Tree: `7b41f20669fe0304f19906d068728dc7ecb053ae`
- Tier: Standard (mostly copy)
- Intended behavior: a new method page `site/methods/approach.md` ("How we pick places, and why": aim, the network screening principle with the FHWA reference, the two lists, the evidence, how to check it, the limits, where judgment comes in), which the user approved as a draft. `methods_index` lists it first; the home page's About links it (`_how_link`, so only when the page exists); the guide's "What the site can and cannot tell you" links it. The city report's model section gains `city_report.CHOSEN`, a short version with a link to the page (`APPROACH`), before the "How the model works" link.
- Accuracy rule: every figure on the page and in CHOSEN is taken from `site/methods/risky-intersections.md` (test `test_the_approach_page_s_links_and_figures_match_the_methods` checks the quoted figures appear there, and that the page's links within the methods open existing pages). Please check the wording does not claim more than that page shows.
- Verification: `make check` | staged tree | 1966 passed | bsc-implementer-5.
- Settled decisions (do not re-report): no details about the author; "a few corners looked at in person, none systematically"; FHWA guidance named first, the Highway Safety Manual named without a link (no free official copy); no mention of crash-type flags.

## Verdict, approach-page-1, round 1

- AP-01 (confirmed, blocking) at `site/methods/approach.md:20`. “41% of their later crashes” uses the wrong denominator. The 200 listed corners had 84 later crashes. Only 68 qualified for the repeat comparison, and 28 of those repeated an earlier kind. Specify two-party crashes with both movements known at corners with a comparable earlier crash. The 20% baseline comes from shuffling kinds within cities. See `risky-intersections.md:120–129`.
- AP-02 (confirmed, blocking) at `approach.md:19–21,30`. The blanket claim that the tests were written down in advance includes the 28.3% textbook comparison, which was added after the final results were read (`docs/forecasting_model.md:228–235,376–380`). Limit the claim to the prespecified tests. Describe the threefold excess as a pooled result and disclose that the persistence test did not formally pass. Only four cities qualified for the city-level check requiring five, and the favorable interpretation came afterward (`risky-intersections.md:134`).
- AP-03 (confirmed, blocking) at `approach.md:7,27` and `src/bike_safety_ca/site/city_report.py:1719–1725`. The report says the model uses police records alone. It also uses OpenStreetMap intersections and named street lengths (`risky-intersections.md:37–44`). The site uses a standard screening principle and empirical Bayes step with its own background calculation. Calling the entire method standard conflates it with the textbook comparator (`docs/forecasting_model.md:115–124,1815–1824`). Name both inputs and distinguish the shared principle from the implementation.
- AP-04 (confirmed, blocking) at `approach.md:9,14,40`. “Traffic does not explain their extra crashes” rules out the very possibility the next sentence gives. Only estimated traffic is accounted for. Likewise small counts are partly affected by chance, with no general finding that every corner's count is mostly chance. The quarter between intersections refers to located bike crashes. See `risky-intersections.md:138,159–165`.
- AP-05 (confirmed, nonblocking) at `approach.md:18,29`. Clarify that 29.3% and 21.3% are average capture scores across list lengths up to 5% and then across cities (`docs/forecasting_model.md:160–177`). The map shows placed crashes with month and year, omitting the exact day (`report/movement.py:469`). Describe what readers can check at that precision.
- The staged diff matched the snapshot. I rendered the home page, methods index, guide and approach page with synthetic site inputs and verified their links, including omission from home without the page. All 290 site and actions tests passed across runs after retrying the sandbox-blocked Chrome print test. I checked claims against the supplied methods and technical write-up only.
- Verdict: changes required

## Handoff, round 2

- Tree: `f35c73f9e3cf9fc47ee41a8a54b2bf7cc6c1d60c`
- AP-01: the repeat figure now says "where the kind of collision could be read for earlier and later crashes, 41% of the later ones (28 of 68)", against 20% "when kinds were shuffled among the city's corners".
- AP-02: "The main tests were written down before they were run"; the textbook comparison is "compared after the main results were in"; the threefold result is "taken together"; the city-by-city check is disclosed as not judgeable (five cities needed, four had enough crashes).
- AP-03: the page and the report paragraph name OpenStreetMap streets as an input; the page says we apply the principle "with our own way of working out what is typical for a corner"; the report paragraph says "principle", not "method"; the checking list says "the principle is the standard one".
- AP-04: "a small count is partly chance"; "the traffic on their streets, as the model estimates it, does not explain the extra crashes"; "about a quarter of the bike crashes that can be placed, in the median city".
- AP-05: the capture figures are described as averages over list lengths from 1 corner to 5% of intersections, of later bike crashes at intersections; the map shows each crash "with its month and year".
- Verification: `make lint`, `make typecheck` clean; `pytest tests/test_site.py tests/test_actions.py` 290 passed | bsc-implementer-5.

## Verdict, approach-page-1, round 2

- AP-01 and AP-02 resolved. The repeat figure now identifies the 28 of 68 eligible crashes and the shuffled baseline. The summary dates the textbook comparison after the main results and distinguishes the pooled threefold excess from the city check that required five cities and had four. I read “held up” as a description of the pooled result. As the linked methods explain, the full persistence test did not formally pass.
- AP-03 through AP-05 resolved. The page and report distinguish the screening principle from the site's calculation and identify OpenStreetMap alongside police records. The revisions qualify traffic estimates, small counts, located crashes, the capture measure and the map's date precision.
- All 290 site and actions tests passed. The diff matched the snapshot. I checked the revised claims against the supplied methods and technical write-up and verified the rendered home, guide and methods links with synthetic inputs. No blocking findings remain.
- Verdict: accepted
