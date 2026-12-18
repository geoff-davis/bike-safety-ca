# Review: brief-fill

## Current state

- Status: complete (accepted in round 2)
- Next action: none
- Base commit: `7f308015ee042af262d029e00cab2cb8110663cb`; snapshot: `/tmp/bsc-review/brief-fill-r2/`
- Open findings: none
- Decisions needed from the user: none

## Loop

- Loop ID and round: `brief-fill-1`, round 2 of at most 3
- Implementer (the reviewer replies to this name): `bsc-implementer` (Claude), pane `wF:p1`, worktree `/home/geoff/Projects/personal/bike-safety-ca-brief-fill`
- Reviewer (every round of the loop goes to it): `bsc-reviewer` (Codex), pane `wF:p2`
- Authorized scope: review requests and replies only
- Expires (UTC): `2026-12-13T20:35Z`

## Handoff, round 1

- Tree: `ccf003923c81078a88c91ec6cb7c8997faba52ee`
- Tier: Standard
- Intended behavior (Geoff, 2026-12-13): the two-page briefing was half empty for a city
  with few places. Three requests:
  1. **Fill the briefing where there is room.** `city_report.briefing` adds optional parts,
     each wrapped in `<!--fill:NAME-->…<!--/fill:NAME-->` (`city_report.fill`), in the order
     `FILL = (watch, findings, risk, details, pictures, patterns)`:
     - `watch`: the places to watch, one line each (`_brief_watch`);
     - `findings`: the route studies' findings without the scoring rules or plan notes
       (`_brief_findings`, from `_finding_lists`, split out of `_findings`; places named
       "place N" / "place to watch N" as in the full report);
     - `risk`: the model's first `BRIEF_RISK = 5` riskiest corners, with the model's
       estimate for the corner itself, never called typical (CR-01), "(listed as place N)"
       rather than "above" since a place past `BRIEF_PLACES` is not shown;
     - `details`: per place, `_existing` + `_in_plan` + `_notes`, as in the full report;
       left out when the city sets `hold_brief_details` (new `City` switch; set for Los
       Altos and Mountain View until #322 / #321 are checked);
     - `pictures`: per place, the full report's crash-map picture (`_figure`, split out of
       `_entry`);
     - `patterns`: the full report's `_patterns`.
     Placement: patterns after the places; watch, findings and risk before Next steps,
     which name them.
     `build.print_briefing` prints with every part; if past two pages, prints the plain
     briefing (stops the build if that is past two, as before), then tries each part in
     `FILL` order and keeps it if the briefing with it and those kept still fits
     (first-fit, so a long part does not crowd out a later short one), and leaves the
     page and PDF as kept. Without a printer (`printing` false), `city_report_page` strips
     every part (`unfill`), so the unprinted page is the briefing as before.
  2. **A link to the full report from the briefing**, on screen: a `p.sub.briefing-link.screen`
     line under the band ("read the full report", `index.html`), mirroring the full
     report's screen-only line to the briefing. On paper the address is already at the end.
  3. **Sources with web links** in the full report, the briefing and the residents'
     version: `city_report.sources_line(credits, links)` writes each credit followed by
     its links from `build.SOURCE_LINKS` (the credits page's table), the address written
     out (`tims.berkeley.edu`, `data.ca.gov/dataset/ccrs`, `openstreetmap.org/copyright`)
     so a printed copy can be followed. Credits without links are as before. In print,
     a kept note's "Source" link shows its address (`.report .context a::after`).
- Changed areas: `site/city_report.py`, `site/advocate_report.py` (`links`), `site/build.py`
  (`City.hold_brief_details`, `print_briefing`, `city_report_page`), `site/style.css`,
  `site/cities.yaml`, `tests/test_actions.py`.
- Changed test: `test_the_briefing_keeps_the_reports_essentials` asserted the second
  place's name was not anywhere before "Next steps" with `BRIEF_PLACES = 1`; the risk list
  (now before Next steps) can name it. The assertion now checks the places list itself,
  which is what it meant.
- Verification:
  - `make check` at the snapshot: lint, types, 1880 passed.
  - New tests: `test_the_briefing_fills_two_pages_where_it_can` (parts and order,
    placement, held details, `unfill`, first-fit with a stubbed page count, all-fit,
    stop when even the plain briefing is over), `test_each_report_links_its_sources_with_their_addresses`
    (all three pages, credit without a link, CSS rule), and briefing findings in
    `test_route_findings_at_each_place_and_city_wide`.
  - Scratch real-data build of Los Altos, Mountain View and Palo Alto with printing
    (deleted): every briefing prints on 2 pages. Kept: Los Altos watch + findings
    (page 2 full); Mountain View watch, risk, pictures; Palo Alto (10 places) risk.
    Looked at Los Altos page 2 and Mountain View page 1: lists read cleanly, pictures sit
    beside each place, Sources show the three addresses.
- Settled decisions (do not re-report): the order of `FILL`; first-fit; details held for
  Los Altos and Mountain View; the briefing's findings leave out plan notes and scoring
  rules; the top link is screen-only.
- Known limitations: a next step may still name a list that did not fit (as it did
  before this change for all of them).

## Finding ledger

| ID | Severity | Blocking | Location | Status | Evidence, fix commit, test |
| --- | --- | --- | --- | --- | --- |

## Verdict, brief-fill-1, round 1

- BF-01 (confirmed, blocking) at `src/bike_safety_ca/site/build.py:3281–3282`. The final reprint overwrites the PDF and returns it even if its measured count exceeds two pages. With watch and risk present, I stubbed page counts of 3, 2, 2, 3, 3 for all, plain, watch, watch plus risk and final watch. The function returned the three-page PDF. This simulates print variation. The normal Chrome test passed. Check the final result and stop on overflow, or preserve the last passing PDF and matching HTML instead of reprinting. Cover the last print changing size.
- BF-02 (confirmed, blocking) at `src/bike_safety_ca/site/city_report.py:1820`. The new risk list drops the city-line qualification that the full report preserves. In the synthetic town fixture, I set the unlisted top-five Ash Street / Birch Street row’s `city_line` to “On the city line with Elsewhere.” Both risk lists named the corner, but only the full report identified the shared boundary. This loses the report-wide city-line context covered by `tests/test_actions.py:624–626,2428`. Append the escaped city-line text when present as in `_risk` and test the briefing too.
- All 13 targeted tests passed, including the long briefing in Chrome.
- Verdict: changes required

## Handoff, round 2

- Tree: `a63ab28a527dc42ebae8939f174451a6b6e44c68`
- BF-01 fixed: `print_briefing` no longer reprints at the end. Each print measured to fit
  records its page text and PDF bytes (`best`); after first-fit, the page and PDF are
  restored from the last one that fitted, which is always the final kept set (a part is
  kept only on a fitting print). Test: the stubbed print now writes the page to the PDF,
  and the test asserts the returned PDF is the kept page's (`printed.read_text() ==
  target.read_text()`) with parts `watch, details, pictures`.
- BF-02 fixed: `_brief_risk` appends the escaped `city_line` text after the line, as
  `_risk` does. Test: `test_the_briefing_fills_two_pages_where_it_can` sets a risk row's
  `city_line` and checks it ends that row in the briefing's risk list.
- Verification: `make lint`, `make typecheck` clean; `tests/test_actions.py`,
  `tests/test_site.py`, `tests/test_city_summary.py`: 266 passed. Full `make check`
  runs again before the commit.

## Verdict, brief-fill-1, round 2

- BF-01 and BF-02 resolved. The varying page-count reproduction now restores the exact two-page PDF and matching HTML after an oversized trial, with no final reprint. An unlisted risk corner retained its escaped city-line note in both the briefing and full report. All 16 targeted tests passed, including the long briefing in Chrome. No new findings.
- Verdict: accepted
