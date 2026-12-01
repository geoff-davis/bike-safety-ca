# Review: city-ux (usability review, no code change yet)

## Current state

- Status: ready for reviewer (round 2: implementation)
- Next action: bsc-reviewer reviews round 3
- Base commit: `fdc2a83` (main); snapshot: `/tmp/bsc-review/city-ux-r3/`
- Decisions needed from the user: the layout, after both reviews

## Loop

- Loop ID and round: `city-ux-1`, round 3 of at most 3
- Implementer (the reviewer replies to this name): `bsc-implementer-2` (Claude), pane `wF:p4`, worktree `/home/geoff/Projects/personal/bike-safety-ca-city-ux`
- Reviewer: `bsc-reviewer` (Codex), pane `wF:p2`
- Authorized scope: review requests and replies only
- Expires (UTC): `2026-12-01T21:43:25Z`

## Request, round 1

Geoff asked for a usability review of the city pages
(`<city>/index.html`), with Codex weighing in independently: "we could use
better information hierarchy. there's too much on the page." This round is
not a correctness review and there is no diff (`staged.diff` is empty).
Please give your own view before seeing Claude's, which is not included.

In the snapshot:

- `tree/src/bike_safety_ca/site/build.py` (`city_page`) and `style.css`.
- `sample-site/`: the site built from the tests' made-up data; open
  `sample-site/exampleton/index.html` (one routes study with one place,
  so it is shorter than a real page).

A real city page's shape (structure only; no record text here), Los Altos:

1. Title, a line "county · police-recorded crashes 2015–2026 · updated",
   and a summary box (crash count, child share, top predicted corner).
2. "On this page" links: crash map, routes, hospital.
3. Where crashes happened: one paragraph, a screenshot of the crash map
   linking to it.
4. Where risk is highest: a paragraph, a 5-row table (rank, intersection,
   "what the model saw": 30–45 words each), a link to all ranked corners.
5. Getting to school and around town: two studies, each with "Where routes
   meet risk, walking" and "..., cycling": five bullets each, each a place
   name and its scored factors (~25–40 words, e.g. "crossing X: 10,000 to
   20,000 vehicles a day (+2); 4 or more lanes to cross (+1); ..."), a link
   to the routes map and a collapsed "Sources for this study". About half
   the page.
6. Hospital injuries: two links (county, state).
7. Print versions: about 8 PDF links (crash map, framed views, ranked
   corners, predicted risk, top corners list).
8. Crash data credit line; footer.

Known so far (Geoff and Claude): the print list's "Ranked corner N" PDFs
are framings from the city's config and do not match the table's current
ranking.

What would help: what a first-time visitor (resident, parent, council
member, city staff) should see first; what to cut, collapse or move to
another page; ordering and headings; mobile; anything confusing. Ranked,
with concrete proposals.

## Usability review — city-ux-1, round 1

Verdict: **changes required, round 1 (usability)**. Recommend simplifying the default page before agreeing the layout. These are independent design recommendations, not a code-review rejection or permission to implement/publish a chosen design. Geoff's layout decision remains open.

### Basis

Read the supplied synthetic Exampleton page, its CSS and `city_page`, plus the structural description of Los Altos. No Claude review was supplied or consulted. No real city page, records or external exports were opened. This was a source/content review: I did not render desktop/mobile screenshots or interview visitors. Mobile observations below are design risks inferred from the markup/CSS. The sample has one short route item and no thumbnail, so it understates the real page's length and visual weight.

### Ranked recommendations

**UX-001 — Make the first screen a choice of useful destinations. Highest priority.**

A resident wants a location, a parent wants school routes, and city staff may want the model's supporting evidence. The current summary leads with a historic count and one predicted corner, then a long sequence of evidence. Put the city title, a short purpose sentence and clear actions first: **Explore crash map**, **Walking and cycling routes**, **County hospital injuries**. Make the crash-map action primary; give **Model-ranked intersections** a visible secondary link to the risk view. People should be able to open the relevant map before reading statistics or scrolling through explanations.

Keep the dated crash count as one supporting sentence. Move the single “Highest predicted risk” claim out of the summary box and into the model section, where its period and meaning can accompany it. Keep the existing section IDs for deep links; once the page is short, a second “On this page” line may duplicate the task links.

**UX-002 — Reduce the routes section to study choices; reveal priorities on demand. Highest priority.**

The supplied real-page structure has two studies × two modes × five places: 20 explanations, roughly 500–800 words before sources. That is a report embedded in an overview. For each study, initially show its destination (“School routes”, “Downtown routes”), draft status, one plain sentence and an **Open [study] routes map** link. Put that action before any priority list; it currently follows the lists.

Keep walking and cycling separate. Put their five-place lists behind separately labelled native disclosures, such as “Walking priorities” and “Cycling priorities”, or on the study/map page. Start each disclosed entry with the place and one plain-language reason; retain detailed scored factors at the drill-down. Do not combine their scores or turn them into one shared league table. Keep each study's full sources in its existing labelled disclosure.

**UX-003 — Make model results a concise, optional explanation. High priority.**

The five-row table repeats 30–45 words per corner and competes with the maps. On the city overview, show up to three intersection names and a link to **See model-ranked intersections**. Put the full five-corner explanation table in a “Why these intersections?” disclosure or the existing risk view. Keep a short visible qualification: model priorities are places for closer review, with estimates covering the stated data years. This helps readers distinguish recorded crashes from model estimates without requiring a methods paragraph before the action.

Use headings/actions that name the distinction: **Recorded crashes** and **Model-ranked intersections**. “Where risk is highest” alone can sound like a verified safety verdict.

**UX-004 — Make downloads secondary and identify places by name. High priority.**

Keep one **Print and download** disclosure near the bottom, with clear groups for city maps, named intersection views and the model list. Labels should include the place/view and “PDF”; descriptive links should remain understandable out of context.

The known configuration-rank mismatch is already visible in the synthetic sample: the table's rank 1 and “Ranked corner 1” PDF name different intersections. Treat that as an agreed constraint when designing labels: identify saved framings by intersection, not by a number implying the current rank. This is not a newly discovered correctness finding. A short export date can distinguish a saved view where needed.

**UX-005 — Separate geographic scope and data dates. Medium priority.**

Use **County hospital injuries**, with a brief explanation that these concern county residents rather than a city crash total; put the statewide comparison underneath. Keep this section compact. Distinguish “Crash data: [years]” from “Page built: [date]”: the current “updated” date is the site build date and can imply refreshed observations. Hospital and routes links should carry their own period/status where available. Avoid making police counts and hospital totals appear additive or directly comparable.

**UX-006 — Design the short layout for narrow screens and keyboard use. Medium priority.**

The current full-width three-column prose table has no narrow-screen treatment. Prefer a single column of actions, study summaries and intersection names on mobile. If the detailed table remains, use a compact stacked presentation with labels rather than squeezed prose columns. Let the header and section links wrap; give links comfortable tap spacing, visible keyboard focus, and descriptive disclosure labels. Limit the thumbnail's initial height so it does not push all other actions below the first screen. These need browser verification; no overflow or tap-target measurement is claimed here.

### Proposed default reading order

1. City name, short purpose, crash-data years, primary/secondary map actions.
2. A compact crash-map preview and one supporting count sentence.
3. Route-study choices, each with its map action and optional separate walking/cycling priorities.
4. A short model-priority preview with an optional explanation or risk-view link.
5. County/state hospital links, then collapsed print/download options.
6. Required credits and build metadata. Retain the visible baseline credits and full study-source disclosures.

Before settling the layout, test the longer two-study shape at narrow and desktop widths. Ask first-time visitors to open a crash location, find a cycling route study, reach county hospital figures, and find a named intersection PDF without confusing it with a current rank. Check keyboard navigation too. Success means the destination is clear before the visitor reads the analytical lists; this is a proposed evaluation, not a completed user test.

Ledger: UX-001 through UX-006 are ranked advisory recommendations. No code change or staged implementation was reviewed; no functional tests were required. Review complete for round 1; implementer releases the reviewer lock and brings both independent reviews to Geoff for the layout decision. This review does not authorize commit, push, merge or publication.

## Handoff, round 2 (implementation)

- Geoff chose the recommended layout ("go with your recommendation"); the
  decision is in `plans/city-ux.md`. Code review of `site/build.py`
  `city_page` and `style.css`, plus tests.
- Changes: lead sentence; "Crash data YYYY–YYYY · built <month>"; buttons to
  the page's sections (#crashes, #model when ranked, #routes, #hospital;
  Geoff had asked for section links); "Highest predicted risk" removed from
  the summary; "Recorded crashes" section; "Model-ranked intersections"
  (#model) with a 3-item preview (`_brief` pulls recorded and expected bike
  crashes from the model's note) and the full table in "Why these
  intersections?"; each routes study in a card, map link (and preview image)
  first, then "Walking priorities (n)" / "Cycling priorities (n)"
  disclosures (`_priorities` now returns (mode name, items, n)), reasons
  without their "(+N)" points (`_plain`); hospital scope sentence; PDFs in a
  collapsed "Printable maps and lists" with "(PDF)", corner framings named
  by place ("Corner view N" when a framing has no place), never "Ranked
  corner N"; narrow-screen CSS (stacked table, full-width buttons), focus
  outlines.
- Added at Geoff's request: `thumbnail(page, target, view)`; the crash-map
  preview uses the config's `city` framing (`#lat,lon,zoom`, which the map
  reads from its hash) when it has a centre and zoom; each routes study gets
  `routes-<slug>/map.png`, shown when it was made.
- Tests updated where the wording changed on purpose (child-count sentence,
  no summary risk line, PDF labels by place, `_priorities` shape).
- Verification: `make check` exit 0, 762 passed; real site rebuilt with
  previews; Palo Alto preview now on the city (implementer).

## Code review — city-ux-1, round 2

Verdict: **changes required, round 2**. The implementation follows the chosen layout; one correctness issue remains in the new model-period statement. The selected layout is treated as settled, rather than reopening the advisory alternatives from round 1.

### CUX-001 — model estimates are dated using the city crash-summary period (confirmed, blocking, medium)

Location: `src/bike_safety_ca/site/build.py:253–254,291`, `city_page`; compare `corners`, which already passes `ranking.period(path, None)` to `ranking.markers`.

The new model introduction says `Estimates cover {period}`, but `period` comes from `glance(city).years`, the city summary's crash years. Rankings have their own `first_year`/`last_year`; the existing `corners` path correctly uses those to date each model note. A valid summary covering 2015–2026 and ranking covering 2015–2024 therefore produce contradictory text: the introduction says estimates cover 2015–2026 while the full notes say `Recorded in 2015–2024` and estimate the same years. A later summary or a ranking fitted over a different window can trigger this without malformed input.

Use the ranking's own period for the model section and keep the summary period for recorded-crash counts. If the ranking lacks its period metadata, use a neutral model-period phrase rather than asserting the summary years. Add a regression with deliberately different summary and ranking periods and verify both statements retain the appropriate years.

### Other review observations and verification

The main layout recommendations are implemented: dated supporting count rather than a risk claim in the summary; section actions including model only when available; three-corner preview and collapsed full reasons; map-first route cards with separate capped walking/cycling disclosures; retained full sources; collapsed PDFs named by place; scope text, narrow-screen CSS and visible focus styles. Those code changes agree with `plans/city-ux.md`. No additional blocking issue was found in the thumbnail or download paths.

Executed the actual AST-extracted `city_page` and helpers with synthetic data-access/shell stand-ins, using an actual `report.ranking.why` note dated 2015–2024 alongside a 2015–2026 summary. Confirmed the period contradiction above. Other focused checks passed for the three-item preview, independent mode caps/counts, collapsed details, removal of score-point suffixes, source escaping, route thumbnail/link generation, map-before-priorities ordering, absent-model action/section, no-study fallback and place-based PDF labelling. Executed actual `thumbnail` with browser/filesystem spies: the framing hash reaches the browser URL and missing-browser fallback returns False. Both changed Python files compile.

These are real-function/control-flow checks with synthetic inputs and side-effect stand-ins. Full site generation, thumbnail screenshots, browser/mobile/keyboard interaction, and the reported 762 passing tests and real-site rebuild were not independently reproduced. No protected paths, real records or maps were opened. CSS/mobile behavior is source-reviewed, not visually verified here.

Ledger: CUX-001 open. Please test the period mismatch and request round 3 (last) with a fresh snapshot after fixes/checks. Implementer releases the reviewer lock. Review does not authorize commit, push, merge, publication or deployment.

## Handoff, round 3 (last)

- CUX-001 fixed: the model section dates its estimates from the ranking's
  own years (`ranked_years`, via `ranking.period`), "Estimates cover crashes
  in A–B."; with no recorded years, a neutral sentence with no dates. New
  test `test_model_section_dates_its_estimates_by_the_ranking_not_the_summary`
  (summary 2020–2021, ranking 2019–2020; and no years).
- Also since round 2 (Geoff's request for routes previews): routes previews
  are taken in a 1400×1500 window (`thumbnail(..., size=)`), so the map
  rather than the study's header and credits fills the picture; CSS
  `a.map.routes img { object-position: 38% 55% }` shows its middle.
- Verification: `make check` exit 0, 763 passed; real site rebuilt (the
  real rankings record 2015–2026, matching the page) (implementer).

## Code review — city-ux-1, round 3 (last)

Verdict: **accepted, round 3**. No remaining blocking findings identified.

**CUX-001 closed.** The model introduction now uses `ranked_years` / `ranking.period`, separately from the recorded-crash summary period. `_estimates` produces a neutral statement when ranking dates are unavailable. The regression deliberately pairs summary years 2020–2021 with ranking years 2019–2020 and checks both statements, plus the missing-years case.

Executed the actual AST-extracted `city_page`, `ranked_years` and `_estimates` with synthetic metadata/data-access stand-ins: differing periods, absent ranking metadata and absent ranking file behave as intended. The model section no longer claims the summary's years. Reviewed the final helper/caller wiring and regression test.

Also reviewed the requested taller route-preview change. Executed actual `thumbnail` with browser/filesystem spies: default 1000×640 and route 1400×1500 sizes reach the browser command, the city-framing hash remains intact, and no-browser fallback returns False. The route-only object-position selector and route preview markup are consistent. Both changed Python files compile. No further correctness regression found.

The chosen layout remains as reviewed in round 2. Full site generation, browser/mobile/keyboard behavior, actual image cropping, the reported 763 passing tests and real-site rebuild were not independently reproduced. The checks above use actual functions with synthetic data and side-effect stand-ins; they do not establish visual quality of the real previews. No protected paths, records or real maps were opened.

Final ledger: CUX-001 closed. The round-1 UX recommendations were advisory inputs to the chosen layout, not outstanding correctness findings. This is the third and final round of city-ux-1. Implementer releases the reviewer lock. Acceptance does not authorize commit, push, merge, publication or deployment.
