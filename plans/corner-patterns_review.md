# Review: corner-patterns

## Current state

- Status: complete (accepted, round 1)
- Next action: commit and push when the user asks
- Base commit: `208d4e1`; snapshot: `/tmp/bsc-review/corner-patterns-r1/`
- Open findings: none
- Decisions needed from the user: none

## Loop

- Loop ID and round: `corner-patterns-1`, round 1 of at most 3
- Implementer (the reviewer replies to this name): `bsc-implementer` (Claude), pane `wF:p1`, worktree `/home/geoff/Projects/personal/bike-safety-ca-corner-patterns`
- Reviewer: `bsc-reviewer` (Codex), pane `wF:p2`
- Authorized scope: review requests and replies only
- Expires (UTC): `2026-12-04T05:30:14Z`

## Handoff, round 1

- Tier: Light
- Intended behavior and acceptance criteria:
  - Part of issue #73. The crash map already says, in the pop-up and the
    list of the corners with unusually many crashes, what a corner's
    crashes share ("5 of its 6 cyclist crashes on this map: cyclist going
    straight; car or truck right turn, same direction."). The city's page
    on the site lists the first five of those corners without it. The
    page's lines now say it too: "On the crash map, 5 of its 6 cyclist
    crashes share a pattern: ...", after the corner's record and before
    "Also among the risky intersections above."
  - One implementation. The map page worked the pattern out in its
    script (`shared`, from `DATA`). It is now worked out when the page
    is made, `movement.shared(rows, site)`, and kept with each corner as
    `p`: `[how many share it, the corner's crashes on the map, the
    pattern]`, left out when no two share one. The page's script words
    `p` as before. The rule is unchanged: the corner's crashes are those
    at its intersection; a pattern of the cyclist alone is not counted
    as shared but its crashes count among the corner's; most shared
    first, ties by name; at least two.
  - The site reads `UNUSUAL` from the city's crash map
    (`site.map_shared`) and gives a corner its line only if the map holds
    a corner with the same number in the list and the same streets, so a
    map made from another ranking gives nothing rather than another
    corner's pattern. A map made before this change, or one that cannot
    be read, gives no lines; nothing else on the page changes.
  - `site/how-to.md`, `site/methods/risky-intersections.md` and
    `docs/guide.md` say so. Two of the guide's pictures of the demo city
    are retaken: `two-lists.png` (the list with its new lines) and
    `corner.png`.
- Changed areas and affected producers and consumers:
  - Every crash map built after this holds `p`; a city's page shows the
    lines once its map is rebuilt.
- Pattern inventory (class-level fixes): the map's two uses of `shared`
  (pop-up, list) read the same `p`.
- Verification:

  | Command | Revision | Result | Skips | Run by |
  | --- | --- | --- | --- | --- |
  | `make check` | staged tree on `208d4e1` | 799 passed | slow tests deselected | implementer |
  | the previous page's own `shared` and `counted`, word for word, run in Node over each of the four site cities' live maps, against `p` in maps rebuilt from this tree (counts only; no record shown) | staged tree | the sentence is identical for every corner: 11, 9, 20 and 271 corners, of which 1, 5, 7 and 106 have a shared pattern; the crash table and the corners are otherwise identical | none | implementer |
  | each city's first five corners of the page looked up in its rebuilt map by number and streets | staged tree | all five found in every city; 1, 4, 3 and 5 of them gain a line | none | implementer |
  | `scripts/guide_screenshots.py`, each picture compared with the committed one | staged tree | `two-lists` changed as meant; `corner` see below; the rest identical or rendering noise (committed files kept) | none | implementer |

- Condition inventory:

  | Condition | Test or probe | Caught / survived / not exercised | Note |
  | --- | --- | --- | --- |
  | Most shared pattern; cyclist-alone patterns not shared but counted in the total; fewer than two alike; no crashes; unknown intersection | `test_what_a_corner_s_crashes_share_is_worked_out_when_the_page_is_made` | caught | |
  | A tie goes to the first by name, whatever the records' order | same test | caught | |
  | The page holds `p` only where something is shared; the caller's corners are not changed | same test | caught | |
  | The pop-up's and the list's words are unchanged | existing `test_the_corners_with_unusually_many_crashes_have_a_view_of_their_own` | caught | |
  | The city page's line, its place in the line, and escaping | `test_a_city_page_lists_the_corners_with_unusually_many_crashes` | caught | |
  | No line: nothing shared; another number; other streets; `p` of the wrong form | same test | caught | |
  | A map from before this change | same test (its earlier maps hold no `p`) | caught | |

- Settled decisions (do not re-report):
  - The line is inline in the corner's entry, not on a line of its own.
  - The map's count ("its 6 cyclist crashes" on the map) can differ from
    the ranking's count in the record before it (the map shows every year
    it holds; the ranking uses its own years and placing). Each is named
    for what it is, as on the map.
- Known limitations and out of scope:
  - `corner.png` differs from the committed picture in its "in view"
    counts (23 where it had 24). That comes from #77, not from this
    change: since #77 the page has the map measure itself before it
    counts what is in view, and the pictures were last retaken before
    that fix. The guide quotes neither figure.
  - A print of the unusual-corners view and the school-route mark (the
    rest of #73) are separate changes.

## Finding ledger

| ID | Severity | Blocking | Location | Status | Evidence, fix commit, test |
| --- | --- | --- | --- | --- | --- |

## Reviewer verdict, round 1

- Verdict: **accepted, round 1**.
- No correctness findings. The extracted shared-pattern calculation preserves the map's counting, solo exclusion and deterministic tie rule. The site's lookup matches both list number and streets, escapes the added text, and omits lines for absent or malformed pattern data.
- Validation: **67 passed** across `tests/test_movement_page.py` and `tests/test_site.py`. An independent synthetic producer-to-consumer probe generated a map through `movement.page` and read its pattern through `site.map_shared`, confirming the expected count including solo crashes in the total; malformed JSON returned no patterns. Checked the ranking producer and city list use the same ordering and corner numbering.
- Review confined to `/tmp/bsc-review/corner-patterns-r1/` and this handoff, with temporary made-up inputs only. Real-city equivalence and screenshot regeneration remain the implementer's reported verification; no real records inspected.
- Review acceptance does not authorize a commit, push, merge or deployment.
