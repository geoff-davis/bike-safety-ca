# Review: unusual-print

## Current state

- Status: complete (accepted, round 1)
- Next action: commit and push when the user asks
- Base commit: `208d4e1`; snapshot: `/tmp/bsc-review/unusual-print-r1/`
- Open findings: none
- Decisions needed from the user: none
- After the review: the change was put on top of #78 (the pattern line), merged
  first. The one conflict was two tests added at the same place in
  `tests/test_movement_page.py`; both are kept, and no other line differs from
  the reviewed snapshot. `make check` on the result: 801 passed.

## Loop

- Loop ID and round: `unusual-print-1`, round 1 of at most 3
- Implementer (the reviewer replies to this name): `bsc-implementer` (Claude), pane `wF:p1`, worktree `/home/geoff/Projects/personal/bike-safety-ca-unusual-print`
- Reviewer: `bsc-reviewer` (Codex), pane `wF:p2`
- Authorized scope: review requests and replies only
- Expires (UTC): `2026-12-04T05:37:06Z`

## Handoff, round 1

- Tier: Light
- Intended behavior and acceptance criteria:
  - Part of issue #73. The crash map's risk view has a print,
    `predicted_risk.pdf`; its view of the corners with unusually many
    crashes had none.
  - `report map --ranking ... --pdf` now also writes
    `unusual_corners.pdf`, the page printed from `?view=unusual`, when
    the ranking names at least one such corner (`ranking.standouts`,
    worked out once and passed to the page as before). No such corner,
    or a ranking with no background: the page has no such view and
    nothing is printed. Without `--pdf` nothing is printed.
  - `unusual_corners` is reserved in a config's `prints:` names, as
    `predicted_risk` and `top_corners` are, since `--pdf` writes it.
  - The site publishes it as `<city>-unusual-corners.pdf`, after the
    risk map and the corner list, labelled "Corners with unusually many
    crashes map"; `unusual-corners` is refused as a framing name in the
    site's config for the same reason as the other two.
  - Two small things the print showed, in the same view:
    - On paper its explanation ("Each circle is a corner ...") was printed
      twice, in the key under the map and at the head of the list. The
      one at the head of the list is now for the screen only.
    - A corner whose streets have no names was called "nan" in the
      view's list and pop-up (one of San Francisco's 271 corners; one in
      the demo city). `ranking.standouts` now names it "unnamed", as the
      map's other lists name an intersection without a name.
- Changed areas and affected producers and consumers:
  - `report map --pdf` writes one more file; the site's city page lists
    one more print when the file is there.
- Pattern inventory (class-level fixes): the city page's own list of
  these corners (`site.build._unusual`) also uses `str(row.streets)`.
  It is not changed here, because another change in review
  (`corner-patterns`) edits those lines; it is to follow once both are
  merged. No city's first five corners (the ones the page lists) is
  affected today.
- Verification:

  | Command | Revision | Result | Skips | Run by |
  | --- | --- | --- | --- | --- |
  | `make check` | staged tree on `208d4e1` | 800 passed | slow tests deselected | implementer |
  | `report map --pdf` on the demo city (made-up crashes), the PDF looked at and its text read | staged tree | two landscape pages: the map framed on the 16 corners with its key, then the list; the explanation once; the corner without street names is "unnamed" | none | implementer |

- Condition inventory:

  | Condition | Test or probe | Caught / survived / not exercised | Note |
  | --- | --- | --- | --- |
  | A ranking with such a corner and `--pdf`: printed from `?view=unusual`, with the time to draw | `tests/test_commands.py`, the report's PDF test | caught | |
  | No background in the ranking: not printed | same test | caught | |
  | Without `--pdf`: not printed, the map still has the view | same test | caught | |
  | The reserved name in a config | `tests/test_config.py` | caught | |
  | The site publishes and labels it | `tests/test_site.py` | caught | |
  | The explanation once on paper | `test_a_print_of_the_corners_with_unusually_many_crashes_explains_them_once` | caught | a check of the template's text |
  | A corner without street names | `tests/test_report_ranking.py` | caught | |
  | The site refusing `unusual-corners` as a framing name | read | not exercised | the two older names have no test either |

- Settled decisions (do not re-report):
  - The label follows "Risky intersections map", whose print also holds
    its list.
  - Page 1 holds the map and its key, and the list starts on page 2, as
    in the risk view's print.
- Known limitations and out of scope:
  - The school-route mark (the last part of #73) is a separate change.

## Finding ledger

| ID | Severity | Blocking | Location | Status | Evidence, fix commit, test |
| --- | --- | --- | --- | --- | --- |

## Reviewer verdict, round 1

- Verdict: **accepted, round 1**.
- No correctness findings. The additional print is gated on `--pdf` and a nonempty unusual-corners view, uses the matching query and rendering delay, reserves its generated filename, and is published and labelled by the site alongside the existing prints. The explanation remains on screen and appears once on paper; missing street names are normalized for the map.
- Validation: **183 passed, 1 failed** in the selected command/PDF, config, movement-page, ranking and site tests. The failure is `test_every_config_in_the_repository_loads[demo_claremont]`: the snapshot lacks `demo/claremont/area.geojson`, so the unchanged config loader rejects the missing fixture. No source outside the snapshot was used to replace it. The changed command/PDF test and all other selected tests passed.
- Independent headless Chrome print of an offline map with made-up corners produced a **two-page landscape Letter PDF**. Extracted text contains the unusual-view title, both synthetic corner names (including `unnamed`), and exactly one occurrence of the explanation.
- Review confined to `/tmp/bsc-review/unusual-print-r1/` and this handoff, with temporary synthetic print artifacts only. No real records inspected. The deferred city-list unnamed-street handling is recorded in the handoff and does not block this print feature.
- Review acceptance does not authorize a commit, push, merge or deployment.
