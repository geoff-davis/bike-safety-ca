# Review: city-actions

Issue #313: city page scan and meeting actions.

## Current state

- Status: complete
- Next action: none; accepted in round 2
- Base commit: `ba3123c525b497ec14ad635fa748e62f4d240d79`; snapshot: `/tmp/bsc-review/city-actions-r1/`
- Open findings: none
- Decisions needed from the user: none

## Loop

- Loop ID and round: `city-actions-1`, round 1 of at most 3
- Implementer (the reviewer replies to this name): `bsc-implementer-5` (Claude), pane `wF:p9`, worktree `/home/geoff/Projects/personal/bike-safety-ca-city-actions`
- Reviewer (every round of the loop goes to it): `bsc-reviewer` (Codex), pane `wF:p2`
- Authorized scope: review requests and replies only
- Expires (UTC): `2026-12-13T02:18:33Z`

## Handoff, round 1

- Tree: `31bebef4cec96cca7c3d9e888b962cb616d94698`
- Tier: Standard
- Intended behavior and acceptance criteria (city page, `site/build.py` `city_page`, `site/style.css`):
  - Under the figures, a row of main actions: "Open the crash map" (always; every city page links `crash-map.html`) and "Print the two-page briefing" only when the build made a report and briefing (`report and briefing`, the same condition as before).
  - The one-sentence "Taking this to a meeting? …" line becomes a folded `<details class="meeting">` titled "Preparing for a meeting?", one action a line: the briefing (if built), the full report (if built), printable maps and lists (if the city has PDFs), credit this page (always; the `#cite` section is always written), the guide's tips (if the guide link exists). Only actions backed by something the page publishes are listed.
  - Section list `nav.actions` gets `id="sections"`; under each section it links to (crashes, model if any, routes if any, hospital) a "Back to the list of sections" link (`BACK`), shown only on a phone (max-width 480px block) and hidden in print, with lead actions and the meeting list.
  - Cards: the young-cyclist card reads "70 of 166" with "(about 42%) involved a cyclist 18 or under, 2015–2026" (`_young`): no share when the total is 0 or the young count exceeds it. The stand-out card defines the term and gives the ranking's years: "stand-out corners: more bike crashes recorded there than is typical for corners like them, <ranked years>" (years omitted when the ranking gives none).
- Changed areas: `city_page`, new `BACK` and `_young`; CSS for `p.lead-actions`, `details.meeting`, `p.back`; print rule now hides `details.meeting, p.lead-actions, p.back` (was `p.meeting`). `p.back { display: none; }` sits after the print block, because `test_a_narrow_screen_keeps_a_table_s_headings…` forbids `display: none` between the first 640px block and `@media print`.
- Pattern inventory: `p.meeting` had one CSS rule (replaced); "print the two-page briefing" assertions in tests updated; the region page's own lists are untouched.
- Verification: `make check` | staged tree above | 1862 passed | slow tests deselected | bsc-implementer-5. Built the real site (with reports) into a temporary folder: Los Altos shows both buttons, a meeting list of five with briefing and report links that exist on disk, 4 back links; Berkeley and Alameda (no report) show the crash map button alone, a meeting list of three, 4 and 3 back links (Alameda has no route study). Screenshots at 390 px and 1000 px looked right (buttons full width on a phone, folded meeting list, chips unchanged).
- Condition inventory:

  | Condition | Test or probe | Caught / survived / not exercised | Note |
  | --- | --- | --- | --- |
  | briefing built / not built | test_a_city_page_offers_the_two_page_briefing; test_the_site_has_a_page_per_city… | caught | lead button + meeting line |
  | young share valid / total 0 / count above total | test_the_young_cyclists_card_gives_a_share_only_where_it_means_one | caught | |
  | young count 0 of N | test_a_city_page_lists_the_corners_with_unusually_many_crashes | caught | "0 of 10 (about 0%)" |
  | back link per linked section | test_the_site_has_a_page_per_city… | caught | count 4, one per section |
  | ranked years missing on stand-out card | not exercised | not exercised | falls back to no years |

- Settled decisions (do not re-report): the crash map button repeats the one in the crash map section on purpose (issue asks for prominent actions); back links are phone-only; the share is rounded to a whole percent with "about".
- Known limitations and out of scope: page height on a phone drops only by the folded meeting list; deeper trimming is not in this change.

## Finding ledger

| ID | Severity | Blocking | Location | Status | Evidence, fix commit, test |
| --- | --- | --- | --- | --- | --- |

## Verdict, city-actions-1, round 1

- CA-01 (confirmed, blocking regression) — `src/bike_safety_ca/site/style.css:300` hides every `p.back`, including the existing `<p class="how back">` from `site/build.py:2234`. At 768 px a four-section guide rendered through `_text(_reading(...))` shows its contents list, hides the rail and now loses the return link at the foot. In Chromium the link computed to `display: none` and returned to `block` when I disabled just the new global rule. This affects long reading pages from 481 px up to the desktop rail breakpoint.
- Give the city link a distinct class and scope its default, phone and print styles to that class. Keep the existing reading-page behavior. Check that at 768 px the guide return link shows and the city return links stay hidden.
- All 126 tests in `tests/test_site.py` passed. They did not catch CA-01.
- Verdict: changes required

## Handoff, round 2

- Tree: `4cf84205f64a050948c4b089adbe879282ca299e`; snapshot `/tmp/bsc-review/city-actions-r2/`
- CA-01 fixed: the city page's link is now `<p class="to-sections">` (`BACK`), and every new rule targets `p.to-sections`: hidden by default, shown in the 480px phone block, hidden in print. No new rule names `p.back`. The only `p.back` rule left is the reading pages' existing `main.page:has(> .rail) p.back`, as on main, so at 768 px a guide's return link shows again, and the city links stay hidden there.
- Test: `test_the_site_has_a_page_per_city_and_copies_only_named_files` checks that BACK uses `to-sections`, that the default hide rule exists, and that `p.back` appears only in the rail rule.
- Verification: `make lint`, `make typecheck`, `pytest tests/test_site.py` (126 passed) | bsc-implementer-5.

## Verdict, city-actions-1, round 2

- CA-01 resolved. The city link now uses its own class. In Chromium both return links showed at 390 and 480 px. Only the guide link showed at 481 and 768 px. At 1000 px the guide rail showed and both return links were hidden.
- All 126 site tests passed. A synthetic print omitted the city return link, lead actions and expanded meeting list. No blocking findings remain.
- Verdict: accepted
