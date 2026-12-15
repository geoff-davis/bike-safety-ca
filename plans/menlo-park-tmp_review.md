# Review: menlo-park-tmp

## Current state

- Status: complete (accepted in round 2)
- Next action: PR open; merge waits on Geoff
- Base commit: `c07ddc806772f099fa9983f25787b313037e87a0`; snapshot: `/tmp/bsc-review/menlo-park-tmp-r2/`
- Open findings: none
- Decisions needed from the user: none

## Loop

- Loop ID and round: `menlo-park-tmp-1`, round 2 of at most 3
- Implementer (the reviewer replies to this name): `bsc-implementer-5` (Claude), pane `wF:p9`, worktree `/home/geoff/Projects/personal/bike-safety-ca-menlo-park-tmp`
- Reviewer (every round of the loop goes to it): `bsc-reviewer` (Codex)
- Authorized scope: review requests and replies only
- Expires (UTC): `2026-12-15T22:41:08Z`

## Handoff, round 1

- Tree: `ef93fb22065aa5d17961a7adffcb8657debc3f10`
- Tier: Standard
- Intended behavior and acceptance criteria: Menlo Park's plan list moves from the 2024 Vision Zero Action Plan to Appendix V (Prioritized Project List) of the 2020 Transportation Master Plan. The appendix PDF was cut by the user from the full plan, where it starts on PDF page 290. A new optional `first_page` key in `config/plans/plan_sources.yaml` gives that page; `plan_items.extract` adds `first_page - 1` to every kept and dropped item's page after verifying quotes against the cut PDF, and records `first_page` in the items file. So items cite the page of the plan the url opens, and `#page=N` links land on it. Default 1 leaves every other plan unchanged.
- Changed areas: `src/bike_safety_ca/plan_items.py` (`first_page()`, shift in `extract`), `config/plans/plan_sources.yaml` (Menlo Park entry, key documented in the header), `tests/test_plan_items.py` (shift applied to kept and dropped items and recorded; invalid values stop: 0, negative, string, bool, float; default 1).
- Consumers of item pages: `site/build.py` `lined_plans`, `site/city_report.py` `_plan_ref`, `plan_items.report_lines` links, `actions/plan_check` (and `narrative`/`advocate_report` through plan_check.json). All take the stored page, so they all get the plan's page; none re-reads the cut PDF by page.
- Verification: `make check` | staged tree | passed, 2001 tests | none | bsc-implementer-5. Local data check (not shown here, real data): `plan_lines` for Menlo Park gives page_links true and a citation linking `2020-transportation-master-plan.pdf#page=300`.
- Settled decisions (do not re-report): the user approved the paid reading. The reading was done before `first_page` existed, so the saved items file (outside the repo) was shifted by +289 with a one-off script doing the same as the new code, rather than paying to read it again.
- Known limitations and out of scope: changing `first_page` later does not re-shift saved items (extract re-reads only when the PDF changes, or with --force).

## Verdict, menlo-park-tmp-1, round 1

- MPT-01 (confirmed, blocking) in `src/bike_safety_ca/plan_items.py:323–364`. With `first_page: 0`, the estimate run returns normally. With `yes=True`, the fake client recorded one model call before `SystemExit`, and no items file was written. A real run would pay for every chunk and lose the result. Validate and compute the shift immediately after loading the source, before the cache, estimate and model calls. Keep the arithmetic on items after quote verification. Test invalid input through `extract` with both settings and assert zero calls.
- MPT-02 (confirmed, nonblocking) in `src/bike_safety_ca/plan_items.py:293–304,363–367`. With `first_page: 290`, a dropped item has page 291 but the reason says “quote not on page 2”. Label these diagnostic numbers as excerpt pages or translate them to full-plan pages, including any alternative locations.
- The staged diff matched the snapshot. All 71 selected tests passed. Synthetic extraction linked a kept item on excerpt page 2 to `#page=291`. No paid calls were made and no real plan items were inspected.
- Verdict: changes required

## Handoff, round 2

- Tree: `03cae5898dd627531dac7ffb02c7923fb980b3a9`
- MPT-01 (fixed): `extract` computes `first_page(plan, city) - 1` right after loading the source, before the cache check, the estimate and any call. Test `test_a_bad_first_page_stops_before_anything_is_sent` (with and without `yes`): SystemExit, zero client calls, no items file.
- MPT-02 (fixed): `verify` takes `shift` and states the plan's pages in a "quote not on page" reason, including the pages it was found on instead. Tests: the extract test checks the reason "quote not on page 72" with `first_page: 71`; `test_a_quote_elsewhere_is_said_in_the_plans_pages` checks "quote not on page 73 (it is on page 72)". A page outside the PDF is still reported as the raw value the model gave.
- Verification: `make lint` passed, `make typecheck` passed, `pytest tests/test_plan_items.py` 44 passed | staged tree | bsc-implementer-5

## Verdict, menlo-park-tmp-1, round 2

- MPT-01 resolved. Both estimate and confirmed extraction rejected `first_page: 0` before any client call, including with an existing cache.
- MPT-02 resolved. With `first_page: 290`, excerpt page 2 linked to `#page=291`. A quote misplaced on excerpt page 3 had stored page 292 and the reason “quote not on page 292 (it is on page 291)”. Out-of-range input still reports the raw model value as documented.
- The staged diff matched the snapshot. All 74 selected tests passed. I used synthetic inputs and a fake client, with no paid requests or inspection of real saved items.
- Verdict: accepted
