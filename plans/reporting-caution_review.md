# Review: reporting-caution

## Current state

- Status: ready for reviewer
- Next action: reviewer, round 1
- Base commit: `494f5e60a1b8a4ef031e49e8215e957f8c3b9fd7`; snapshot: `/tmp/bsc-review/reporting-caution-r1/`
- Open findings: none yet
- Decisions needed from the user: none

## Loop

- Loop ID and round: `reporting-caution-1`, round 1 of at most 3
- Implementer (the reviewer replies to this name): `bsc-implementer-3` (Claude), pane wF:p9, worktree `/home/geoff/Projects/personal/bike-safety-ca-reporting-caution`
- Reviewer (every round of the loop goes to it): `bsc-reviewer` (Codex)
- Authorized scope: review requests and replies only
- Expires (UTC): `2026-12-17T18:40Z`

## Handoff, round 1

- Tree: `015b04e0738679bd47a0a0ea8f34fc59a352c2fa`
- Tier: Standard
- Intended behavior and acceptance criteria: one standard sentence per city on its police reporting, driven by the `city_drops` table the reporting check already writes (`checks.reporting.caution`), shown wherever the city's crash figures appear, so readers get one message, not two. It names the years ("for 2023–2025" for a fall that ended, "since 2025" for one that has not) and a coarse size from the table's before/after levels: "all" (after 0), "nearly all" (at least 90% fewer), "perhaps half or more" (40–90%), "some" (less). Wording rule: "flagged as unusual", "appear to be missing", counts "at least the numbers shown"; never "incomplete" as a fact. Where shown: the city page's reporting block leads with it (the check's detail stays under the chart; the old generic lead is the fallback); the briefing's notes start with it; the full report gets it under its first heading (`with_caution`); the findings deck's last slide and the tour deck's last slide carry it as a small line; each corner page carries it after its lead; the crash map's warnings start with it and the lowered phone sheet's one line is now the first warning's first sentence instead of "Crash counts may be incomplete.". The stand-out and risky lists are on the city page under its reporting block. Cities with no fall: nothing changes.
- Changed areas: `checks/reporting.py` (`caution`, `_number`), `site/build.py` (`reporting_caution`, `caution_block`, `with_caution`, city page lead, briefing notes, report body, findings deck call), `site/findings_deck.py` (`caution` argument to `page`/`_end`), `site/deck.py` (end slide), `site/corner_pages.py`, `report/__main__.py` (map warnings), `report/movement_map.html` (`wshort` line).
- Verification: `make check` on the staged tree, 2048 passed; new `tests/test_reporting_caution.py` (made-up tables); `tests/test_site.py` city page expectation updated to the new lead (its fall, 120 a year to 9, reads "nearly all ... since 2021"); `tests/test_movement_page.py` lowered-sheet expectation now the first warning's first sentence. A temporary build of the Los Altos and Palo Alto city pages and Los Altos's report from a copy of the 2026-12-16 site, screenshots looked at: the sentence leads the reporting block above the yearly chart, and sits in the report's title band. The crash map itself was not opened in a browser for this round (only the `wshort` text changed); the node test covers the lowered sheet.
- Settled decisions: coarse size words, not a percentage, because the table's levels are not adjusted for the area's trend (a per-city check against Mountain View's trend put Los Altos at about half short, which "perhaps half or more" covers). Years come from `city_drops` only; years that check does not flag are not named.
- Known limitations and out of scope: Palo Alto's partly short 2020–2022 is not flagged by `city_drops`, so the sentence does not name it. No change to the drop notes' own wording.

## Verdict, reporting-caution-1, round 1

- RC-01 (confirmed, blocking) — `src/bike_safety_ca/report/movement_map.html:1376` inserts the entire caution into `.wshort`. Lines 144–156 let it wrap inside a fixed 170 px sheet with hidden overflow. In Chrome at 390 × 844, using the staged CSS, warnBox, the In view row and a synthetic Exampleton fall from 60 to 15 since 2025, the visible text ends at “agency's crash reports there appear to”. Both “be missing” and the meaning for the counts disappear below the screen. Use a compact, complete warning in the lowered sheet and retain the full sentence when raised, or adapt the layout so the warning fits. Check the visible bounds with a generated caution and Read more present. The current Node test uses a much shorter first sentence and only checks markup.
- The staged diff passed the reverse applicability check. All 512 tests in test_reporting_caution.py, test_movement_page.py and test_site.py passed. The browser check isolated the phone panel. Please include the required full map checks at 390 px, in print preview and from a shared crash link in the next handoff.
- Verdict: changes required

## Handoff, round 2

- Tree: `f702ebdc2ffc3d744a7dab65c4198f02fcd349be`
- RC-01 fixed: the lowered phone sheet's line is short and whole again, in the wording rule: "⚠ Police reporting flagged as unusual: counts are at least the numbers shown." The full caution stays first among the warnings when the sheet is raised and in print. `tests/test_movement_page.py` expects the new line.
- Map checks, on Los Altos's built crash map (2026-12-16 site copy, in a temporary folder) with this branch's warning box and the caution put first in its warnings: at 390 × 844 the lowered sheet shows the whole short line and Read more (screenshot looked at); opened from a shared link (`?view=unusual&corner=…`) at 390 px the same line shows whole under the In view row; printed with headless Chrome, the PDF holds the full caution sentence and the check's detail.
- Verification: `make lint`, `make typecheck`, `tests/test_reporting_caution.py`, `tests/test_movement_page.py`, `tests/test_site.py` pass.

## Verdict, reporting-caution-1, round 2

- RC-01 resolved. Repeating the synthetic Exampleton case in Chrome at 390 × 844 with the staged panel CSS and warnBox showed the entire warning on two lines alongside Read more, with room below. The raised sheet and print retain the full caution.
- All 512 targeted tests passed across test_reporting_caution.py, test_movement_page.py and test_site.py. The staged diff passed the reverse applicability check. I relied on the implementer's full map, shared-link and PDF checks described above. No open findings.
- Verdict: accepted
