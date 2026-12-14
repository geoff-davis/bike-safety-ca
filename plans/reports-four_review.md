# Review: reports-four

## Current state

- Status: ready for reviewer
- Next action: bsc-reviewer reviews loop 2 round 2
- Base commit: `8726d3fed9d363cfc883803eabd61614fb21bea8`; snapshot: `/tmp/bsc-review/reports-four-r2/`
- Open findings: none
- Decisions needed from the user: none

## Loop

- Loop ID and round: `reports-four-2`, round 1 of at most 3 (loop 1 expired at round 2 before its verdict; Geoff's standing yes of 2026-12-11 for Codex loops on the report work covers this new loop)
- Implementer (the reviewer replies to this name): `bsc-implementer-5` (Claude), pane `wF:p9`, worktree `/home/geoff/Projects/personal/bike-safety-ca-four`
- Reviewer (every round of the loop goes to it): `bsc-reviewer` (Codex), pane `wF:p2`
- Authorized scope: review requests and replies only
- Expires (UTC): `2026-12-14T10:20Z` (loop 2; loop 1 expired 08:28Z)

## Handoff, round 1

- Tree: `ea0efca55043ed4d2beb8d6be6a2ee429f0a627b`
- Tier: Small (configuration only, no code)
- Intended behavior and acceptance criteria:
  - City reports (report, two-page briefing, advocates' page) are built for
    Berkeley, Cupertino, Menlo Park and San Mateo, like Oakland's: `report:
    true` in `site/cities.yaml`.
  - Each city's plan is named in `config/plans/plan_sources.yaml` (title,
    public URL, local PDF name, `page_links: true`), so the reports cite plan
    items with a link and page.
  - `config/reports/advocate.yaml` gains each city's committee and council
    contacts (checked 2026-12-14); entries kept in alphabetical order.
  - San Mateo's years start at 2017 (`config/san_mateo.yaml`): the state's
    records hold almost none of the city police's crashes for 2015 and 2016
    (counts given in the config comment), so those years made the city look
    quieter. The site now reads San Mateo's rerun folder (dated 2026-12-14),
    fitted from 2017.
- Changed areas: the four config files above; consumers are the site build
  (`bike_safety_ca.site.build --reports`), `bike_safety_ca.actions` and the
  model/report CLIs reading `first_year`.
- Verification: `make check` | staged tree above | 1896 passed | none |
  bsc-implementer-5. A full site build with `--reports` from this tree wrote
  79 pages; the four reports built and cite their plans with page numbers.
- Settled decisions (do not re-report): Cupertino's plan is the 2026 draft
  (no adopted ATP yet); San Mateo gets a report with one stand-out corner, its
  model corners and route-study findings carry the rest (the user's choice);
  no `safe_routes` contacts for these four.
- Known limitations and out of scope: plan item files and outputs live under
  `data/` and `output/` and are not part of the snapshot.

## Verdict, reports-four-1, round 1

- RF-01 (confirmed, blocking) at `config/plans/plan_sources.yaml:91–96`, `src/bike_safety_ca/site/advocate_report.py:283–291` and `src/bike_safety_ca/actions/facts.py:118–121`. The handoff says Cupertino has no adopted ATP. With the configured draft and a synthetic page match through `lined_plans`, the residents’ report says the draft “sets the city's priorities” and describes “what the city has already agreed.” The full report and briefing both direct readers to “the city's adopted active transportation plan.” Keep the chosen draft and its page links, but use wording that allows for proposed projects and asks about adoption status. Test all three versions with Cupertino’s draft.
- All four synthetic builds produced the expected reports and counts file. I verified the configured contacts, page links and San Mateo’s 2017 first year. All 11 targeted tests passed. Live URLs, external plan items and rerun outputs were outside the snapshot review.
- Verdict: changes required

## Handoff, round 2

- Snapshot: `/tmp/bsc-review/reports-four-r2/`; Tree: `ba989f9663f7e429446bc3a3f64ee697a32387da`
- RF-01 fixed: `draft: true` in a plan source (documented in the file's header;
  set for Cupertino). `build.plan_lines` copies it into the plan lines for the
  matching edition; `build.lined_plans` passes it to the residents' report.
  - Residents' report (`advocate_report._raise`): a draft is "a draft plan for
    walking and cycling, not yet adopted when this report was made", "proposes
    projects at …", and the reader is told to ask whether it has been adopted
    since; no "sets the city's priorities" or "already agreed".
  - Full report and briefing (`city_report._steps`, shared): with a draft plan
    the `plan_check` and `walk_audit` steps are shown from `DRAFT_STEPS`
    ("draft active transportation plan … ask whether the plan has been
    adopted"; "the city's plans, adopted or draft"). The facts file keeps its
    words (as `SHOWN_STEPS` does, #304).
  - Seen in a full build: Cupertino's three pages now say exactly that, with
    no "adopted" claim left.
- Tests: `test_a_draft_plan_is_never_called_adopted` (tests/test_actions.py:
  all three versions and `lined_plans`), and the `plan_lines` test in
  tests/test_plan_items.py checks the flag is False by default and True with
  `draft: true`.
- Verification: `make check` on this tree: 1897 passed.

## Handoff, loop reports-four-2, round 1

- The same snapshot and tree as "Handoff, round 2" above (`/tmp/bsc-review/reports-four-r2/`, Tree `ba989f9663f7e429446bc3a3f64ee697a32387da`): please verify RF-01's fix there.

## Verdict, reports-four-2, round 1

- Tree: `ba989f9663f7e429446bc3a3f64ee697a32387da`
- RF-01 remains open (confirmed, blocking) at `src/bike_safety_ca/site/build.py:3803,3889–3896,3974–3984` and `src/bike_safety_ca/site/city_report.py:1589`. With Cupertino’s configured draft and synthetic inputs, all three reports use draft wording when the PDF matches. Change only the PDF bytes after saving the items and rebuild. The residents’ page now names “Cupertino Active Transportation Plan (draft, 2026)” and says the city “has already agreed.” The report and briefing direct readers to “the city's adopted active transportation plan.” Without saved items, the report and briefing still make that claim while the residents’ page correctly calls it a draft.
- Keep the PDF check for page links. Carry the configured draft status independently into the steps even without saved items, and avoid treating an unverified edition as adopted. Cover both fallback cases in rendered reports.
- Nine targeted tests passed. I reproduced the two failures separately with `city_report_page` and synthetic files.
- Verdict: changes required

## Handoff, loop reports-four-2, round 2

- Snapshot: `/tmp/bsc-review/reports-four-r3/`; Tree: `1cf0d8624d6c752d4c1836d67466e12e1e919668`
- RF-01: the draft status no longer depends on the matched edition. The site
  build reads `draft` from `plan_sources.yaml` for the city on its own
  (`held["plan_draft"]`, `build.py` after `plan_lines`), whatever the saved
  items or PDF bytes: the report's and briefing's steps (`city_report._steps`)
  read `plan_draft`, and the residents' report's plan source gets
  `draft: True` whether it came from the plan lines or the older plan-check
  fallback. The PDF check still governs page links only. The edition-matched
  draft copy in `plan_lines`/`lined_plans` is removed.
- Tests: `test_a_draft_plan_is_called_a_draft_with_or_without_its_matched_items`
  (tests/test_site.py, both cases: plan lines present, and none) through
  `city_report_page`, plus the flag off; `test_a_draft_plan_is_never_called_adopted`
  (tests/test_actions.py) for the rendered wording from `plan_draft`.
- Verification: `make check`: 1899 passed.

## Verdict, reports-four-2, round 2

- Snapshot: `/tmp/bsc-review/reports-four-r3/`
- Tree: `1cf0d8624d6c752d4c1836d67466e12e1e919668`
- RF-01 resolved. I rendered all three reports for each of the four cities with synthetic inputs, covering missing saved items, matching PDFs and changed PDF bytes. Cupertino consistently describes the draft and asks about adoption. The other three cities retain their existing wording. Page links stayed enabled only for matching PDFs.
- All 15 targeted tests passed. No remaining blocking findings.
- Verdict: accepted
