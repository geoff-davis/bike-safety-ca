# Review: corner-names

## Current state

- Status: complete (accepted, round 1)
- Next action: commit and push when the user asks
- Base commit: `5b18435`; snapshot: `/tmp/bsc-review/corner-names-r1/`
- Open findings: none
- Decisions needed from the user: none

## Loop

- Loop ID and round: `corner-names-1`, round 1 of at most 3
- Implementer (the reviewer replies to this name): `bsc-implementer` (Claude), pane `wF:p1`, worktree `/home/geoff/Projects/personal/bike-safety-ca-corner-names`
- Reviewer: `bsc-reviewer` (Codex), pane `wF:p2`
- Authorized scope: review requests and replies only
- Expires (UTC): `2026-12-04T07:18:53Z`

## Handoff, round 1

- Tier: Light
- Intended behavior and acceptance criteria:
  - The follow-up noted in `plans/unusual-print_review.md`. A corner of
    streets with no name on the map has no `streets` in the ranking;
    read back from the file that is a missing value, and `str()` of it
    is "nan". #79 named such a corner "unnamed" in the map's view of the
    corners with unusually many crashes only.
  - Every list that shows a ranked corner now names it the same way,
    through one function, `report.ranking.named`: the map's ranked
    corners (`markers`, which the city page's short list and table also
    read), the risk circles (`circles`), the one-page list
    (`top_corners.md` and its PDF), the map's unusual-corners view
    (`standouts`) and the city page's list of those corners
    (`site.build._unusual`).
  - The city page looks up a corner's shared pattern in the map by the
    corner's number and its streets. Before this change the page's key
    for an unnamed corner was "nan" and the map's was "unnamed", so its
    pattern line was not found. Both now use `named`.
  - A corner with streets is unchanged everywhere.
- Changed areas and affected producers and consumers:
  - `report/ranking.py` (four call sites and the function) and two lines
    of `site/build.py`. Nothing is written in a new form.
- Pattern inventory (class-level fixes): every use of a ranking's
  `streets` as text under `src/` was searched for; the five above are
  all of them. The crash map's own list of intersections by crashes
  (`SITE[i].n||"unnamed"`) is built from the street network, not from
  the ranking, and already says "unnamed".
- Verification:

  | Command | Revision | Result | Skips | Run by |
  | --- | --- | --- | --- | --- |
  | `make check` | staged tree on `5b18435` | 802 passed | slow tests deselected | implementer |
  | The two new tests with each half of the fix taken out | staged tree | fail without the `site/build.py` lines; fail without `named`'s rule | none | implementer |
  | The real site built with and without the change, the two builds compared file by file | staged tree and `5b18435` | identical apart from two small map pictures that differ by rendering | none | implementer |

- Condition inventory:

  | Condition | Test or probe | Caught / survived / not exercised | Note |
  | --- | --- | --- | --- |
  | Missing streets in the ranked corners, the circles and the one-page list | `test_a_corner_of_streets_without_names_is_unnamed_wherever_it_is_listed` | caught | |
  | Missing streets in the unusual-corners view | `test_corners_with_unusually_many_crashes_are_listed_by_their_extra_crashes` (from #79) | caught | |
  | Missing streets on the city page: its short list, its table and the corners list, and the pattern still found | `test_a_city_page_lists_the_corners_with_unusually_many_crashes` | caught | |
  | Empty or blank text as streets | `named("  ")` in the first test | caught | a ranking file cannot hold one after a round trip, but a table in memory can |
  | Named corners unchanged | the existing tests, and the real site's build | caught | |

- Settled decisions (do not re-report):
  - The word is "unnamed", as the crash map already calls an
    intersection without a name.
  - `named` takes `Any`: pandas hands it text or a missing value, and
    the type checker has no overload of `pd.notna` for `object`.
- Known limitations and out of scope:
  - None of the four site cities' listed corners is unnamed today, so
    nothing on the site changes; the maps need no rebuild for this.

## Finding ledger

| ID | Severity | Blocking | Location | Status | Evidence, fix commit, test |
| --- | --- | --- | --- | --- | --- |

## Reviewer verdict, round 1

- Verdict: **accepted, round 1**.
- No correctness findings. All five ranking-name presentation paths use `ranking.named`, including the city page's shared-pattern lookup key, so unnamed corners retain their pattern lines. Existing text and output escaping are preserved.
- Validation: **51 passed** across `tests/test_report_ranking.py` and `tests/test_site.py`. Independent scalar probes confirmed `None`, `pd.NA`, NaN, empty strings and whitespace yield `unnamed`, while named text (including surrounding whitespace and HTML characters) is preserved for the existing output escaping.
- Review confined to `/tmp/bsc-review/corner-names-r1/` and this handoff, with synthetic inputs only. Real-site comparisons remain the implementer's reported verification; no real records inspected.
- Review acceptance does not authorize a commit, push, merge or deployment.
