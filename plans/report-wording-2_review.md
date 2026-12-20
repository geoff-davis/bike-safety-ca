# Review: report-wording-2

This loop's record moved here from `plans/report-wording_review.md` after round 1:
that path holds the committed record of an earlier task (#338), which round 1's
handoff overwrote by mistake. It is restored unchanged. The round-1 handoff and the
reviewer's round-1 verdict below are copied verbatim.

## Current state

- Status: complete (accepted in round 2)
- Next action: commit and pull request (no merge without Geoff's word)
- Base commit: `31ec0224a071975f8d519280bcb49fede23bdc4a` (branch `report-2crash`, PR #474; this PR is stacked on it); snapshot: `/tmp/bsc-review/report-wording-2-r2/`
- Open findings: none (RW-01, RW-02, RW-03 fixed in round 2, confirmed by the reviewer)
- Decisions needed from the user: none

## Loop

- Loop ID and round: `report-wording-1`, round 2 of at most 3 (record file `plans/report-wording-2_review.md`)
- Implementer (the reviewer replies to this name): `bsc-implementer-3` (Claude), pane `wF:p9`, worktree `/home/geoff/Projects/personal/bike-safety-ca-report-wording`
- Reviewer (every round of the loop goes to it): `bsc-reviewer` (Codex), pane `wF:p2`
- Authorized scope: review requests and replies only
- Expires (UTC): `2026-12-20T20:42:19Z`

## Handoff, round 1

- Tree: `bb3928b6d8487df50e9abcfeecf9232fec7b0a72`
- Tier: Standard
- Intended behavior and acceptance criteria: a writing pass over the city
  reports (full report, 2-page briefing, residents' report, slides) for a
  council audience, asked for by Geoff ("make sure it reads well"). Wording
  only: no rule, number, ordering, selection or data changes. Every fact,
  figure, caveat ("too few to be sure", "One was serious.", reporting
  cautions), plan reference with its page, and the TIMS/CCRS credits stay.
  Acceptance: each rewritten sentence says what the code computes, in every
  branch (zero, one, many); no templated join reads badly ("1 places",
  "0 of the 1", "the The ...", doubled punctuation); each section says what it
  is before its details; the briefing PDF stays 2 pages with the same parts.
- Changed areas and affected producers and consumers:
  - `site/city_report.py`: opening summary `_summary` (says what the list is
    and what a similar intersection is first, unless the page already said so:
    `introduced=True` for the residents' page, `_defined(told, lead)` for the
    briefing when a written summary leads); `_listed_rule(facts, said)` and the
    body's figure sentence skip what the opening already said; `few_lead` and
    `order()` order sentences; `_usual`, `_chance` ("the other one"),
    `_hard_street` (unnamed street after a comma), `plan_summary` with new
    `_of` ("all 4", "none of the 5", "the one place", "no intersection"),
    `_places` with new `_runs` ("places 1 to 3, 5"), `_plain_change`
    ("Changed." for "Changed:"), `_changed_watching` paragraph order,
    `on_line_count` ("Of the 3 places, 2 are ..."), patterns intro, `_limits`
    bullets, and the "How these places were chosen" paragraph moved from the
    risk section to the limits section, next to the rule it explains.
  - `site/advocate_report.py`: uses `_summary(introduced=True)`; plan step and
    Safe Routes step reworded; plan name through `_the_name` inside its link.
  - `site/findings_deck.py`: three slide sentences.
  - `actions/facts.py`: the listed-places `rule` and the route-findings `rule`
    strings (shown on pages and in the briefing).
  - Consumers: the site build's report pages and briefing PDF only. The site's
    city pages and the reporting cautions (`checks/reporting.py`) are not
    touched.
- Pattern inventory (class-level fixes):
  - Sentences led by a bare count ("2 of the 5 intersections are ...") turned
    into "Of the 5 intersections, 2 are ..." in `_summary` (kids line),
    `on_line_count`, findings deck hurt line.
  - "N of the M" joins with M = 1 or N in {0, M}: `plan_summary` via `_of`;
    `_chance` corridor mixed case via `num()`.
  - Place-number lists: every caller of `_places` gets runs; `_runs` only
    compresses when every item is digits and strictly rising, else lists as given.
  - Repeated caveats: "compared only with this city" kept in the rule, dropped
    from the limits bullet; "serious or fatal does not move it up" kept in the
    limits' chance bullet and at the list start, dropped from the rule.
- Verification:

  | Command | Revision | Result | Skips | Run by |
  | --- | --- | --- | --- | --- |
  | `make check` (lint, typecheck, non-slow tests) | staged tree `bb3928b` | pass, 2317 passed | slow tests deselected as usual | bsc-implementer-3 |
  | site build with `--reports` for the 10 report cities, before (31ec022) and after | staged src | pages written; exit 1 from the known link check (county pages not built) | none | bsc-implementer-3 |
  | briefing PDF check: pages, image count, which optional parts appear (pdftotext), before vs after | same | identical for all 10 cities, all 2 pages | none | bsc-implementer-3 |
  | text extracts scanned for doubled words, doubled punctuation, "1 places/intersections/crashes", "the The", "travelling" | same | no hits except plan project names like "Wolfe Rd., Britton Ave." (plan data, unchanged) | none | bsc-implementer-3 |

  Built pages are not part of the snapshot (they hold crash-derived content);
  the tests use made-up data.
- Condition inventory:

  | Condition | Test or probe | Caught / survived / not exercised | Note |
  | --- | --- | --- | --- |
  | `_summary` one place vs many, introduced or not, partial | `test_city_summary.py`, `test_report_align.py` | caught | |
  | `_summary` kids 0 / 1 / many / many with "among them" | `test_city_summary.py` | caught | |
  | `_of` n=0, n=total, total=1 (n=0, n=1), otherwise | `test_templated_joins_read_for_none_one_and_many`, `test_actions.py` plan tests | caught | |
  | `_runs`: single, pair, run, mixed, out of order | same new test | caught | non-digit labels fall back to the plain list (code path, not separately tested) |
  | `_chance` corridor: all very, 2 of 3, 1 of 3 | same new test | caught | |
  | `_hard_street` unnamed street | `test_actions.py` | caught | |
  | `_listed_rule(said=True)` / briefing with written summary | `test_actions.py` briefing tests | caught by page-level tests | |
  | `order()` with few places ("Among them, ...") | `test_actions.py` | caught | |
  | `_plain_change` one change vs several | `test_past_changes.py` | caught | |
  | `on_line_count` | `test_actions.py` | caught | |

- Settled decisions (do not re-report):
  - The reporting caution sentence (shared with the site's city pages) and the
    "Very unlikely to be chance alone." fragments (the site's own words) are
    left as they are.
  - `facts.py` narrative "unit" strings (LLM-facing, pinned by narrative
    tests, not shown on pages) keep their wording.
  - Digits for counts stay the house style; "one" only where a list of one
    reads better ("the one place listed here", "at the other one").
  - Test expectations changed only in wording, each with a reason comment;
    no expected number changed.
  - Next steps stay at process level (no new claims).
- Known limitations and out of scope: no change to `movement_map.html`, to
  any rule, figure, ordering or selection, or to the site's city pages.

## Verdict, report-wording-1, round 1

- Tree: bb3928b6d8487df50e9abcfeecf9232fec7b0a72
- RW-01 (confirmed, blocking) — `site/city_report.py:2913`. With `summary(made_up(corners=3, kids=1, few=2))` from test_city_summary, the opening reads “They are listed after the others. One of them, Elm Road / Oak Street 1, is on an estimated busy school route.” “They” refers to intersections 2 and 3 with too few crashes. Intersection 1 belongs to the other group. Say “One listed intersection, …” using the appropriate noun, or just name the place. Test the mixed case.
- RW-02 (confirmed, blocking) — `site/advocate_report.py:297,308`. The updated draft test in test_actions now requires “projects at these places, each with its page in the plan's PDF: place 1 (page 12)” for a single match. The adopted branch has the same plural join. For one match, cite the place directly with its page or table row and reserve the list introduction for multiple matches.
- RW-03 (confirmed, blocking) — `site/findings_deck.py:166–169`. Rendering `_places` with one numbered school-route entry gives “1 of the 1 places is …”. With two, “2 of the 2 places are … pass through it” leaves the per-place threshold unclear. The singular count issue predates this edit but remains in the rewritten sentence. Use “The one listed place” for a singleton and say that the modeled routes pass through each qualifying place when several qualify.
- The staged diff passed the reverse check. All 408 focused tests passed across test_actions, test_city_summary, test_report_align, test_past_changes and test_site. I used synthetic examples and did not repeat the ten-city PDF builds.
- Verdict: changes required

## Handoff, round 2

- Tree: `26e9778991206407bee8d1155e641c48f926aa73`
- Snapshot: `/tmp/bsc-review/report-wording-2-r2/` (tree/ and staged.diff, the
  whole change against 31ec022, not only round 2)
- Fixes:
  - RW-01 (`site/city_report.py`, `_summary`): one school-route place is now
    "One of the 3 intersections, X, is on an estimated busy school route."
    (noun from the same `noun` as the many branch: "intersection" or "place");
    the all-on-routes branch says the noun too ("Both intersections are",
    "All 3 places are"), since the sentence before can also be the few-crash
    "They are listed after the others." Test: mixed case
    `made_up(corners=3, kids=1, few=2)` in `test_city_summary.py`, plus the
    one and both cases.
  - RW-02 (`site/advocate_report.py`, new local `projects(verb)`): one place
    in the plan is cited directly: "It has a project at place 1 (page 12 of
    the plan's PDF)." or "(proposed projects, ID 3007, in the plan's project
    tables)"; "It proposes a project at ..." for a draft. Two or more keep
    "It has projects at these places, each with its page in the plan's PDF:
    place 1 (page 12) and place 2 (page 14)." Tests: draft one and two places,
    adopted row and page cases in `test_actions.py`.
  - RW-03 (`site/findings_deck.py`, `_places` note): "The one listed place
    is ...", "Both places are ...", "All 3 places are ...", "One of the 3
    places is ...", "2 of the 3 places are ..."; plural says "estimated busy
    school routes" and "pass through each of them every school day". New test
    `test_slides_school_note_reads_for_one_some_and_all`.
- Verification:

  | Command | Revision | Result | Skips | Run by |
  | --- | --- | --- | --- | --- |
  | `make check` | staged tree `26e9778` | pass, 2318 passed | slow tests deselected as usual | bsc-implementer-3 |
  | `pytest tests/test_city_summary.py tests/test_actions.py tests/test_report_align.py tests/test_past_changes.py tests/test_site.py` | same | 409 passed | none | bsc-implementer-3 |
  | 10-city report rebuild and briefing PDF check | same src | running; re-checked before commit | | bsc-implementer-3 |

- Settled decisions: as in round 1.

## Verdict, report-wording-1, round 2

- Tree: 26e9778991206407bee8d1155e641c48f926aa73
- RW-01 resolved. The mixed three-intersection example now identifies the full group before naming the school-route intersection.
- RW-02 resolved. Single matches cite the place directly in draft and adopted plans. Multiple matches retain their individual references.
- RW-03 resolved. All 14 synthetic combinations of one to four places and zero to all on busy school routes passed. The note gives the threshold per qualifying place and disappears when none qualify.
- No new blocking findings. The reverse diff check passed. All 409 focused tests passed across two runs. Chrome stopped in the sandbox during the two-page briefing test, which passed on rerun outside it. I did not repeat the ten-city builds.
- Verdict: accepted
