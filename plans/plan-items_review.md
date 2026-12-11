# Review: plan-items

## Current state

- Status: ready for reviewer
- Next action: review round 1
- Base commit: `6e04dea`; snapshot: `/tmp/bsc-review/plan-items-r1/`
- Open findings: none
- Decisions needed from the user: none

## Loop

- Loop ID and round: `plan-items-1`, round 1 of at most 3
- Implementer (the reviewer replies to this name): `bsc-implementer-4` (Claude), pane `wF:p9`, worktree `/home/geoff/Projects/personal/bike-safety-ca-plan-items`
- Reviewer (every round of the loop goes to it): `bsc-reviewer-2` (Codex)
- Authorized scope: review requests and replies only
- Expires (UTC): `2026-12-11T20:59:51Z`

## Handoff, round 1

- Tree: `d0080250e2c28d2bea8c96ef15a38e64c480b34e`
- Tier: Standard
- Intended behavior and acceptance criteria: a two-step check of whether a city's
  own plan already covers the places a city report lists. Step 1,
  `python -m bike_safety_ca.plan_items extract CITY`, sends the city's plan PDF
  text to the Claude API in page ranges and writes every project, crossing and
  corridor it finds to `data/plans/<city>_plan_items.json`, each with page and
  quote. Every quote is checked against the text of its page, and items that fail
  go to `dropped` with the reason. It is off by default: it prints a cost estimate
  and sends nothing without `--yes`, and it skips a PDF whose sha256 matches the
  file it already wrote unless `--force`. Step 2,
  `python -m bike_safety_ca.plan_items match FACTS --ranking CSV --items JSON`,
  is free: plain code places each item with plan_check's locate and distance and
  labels each report finding "in plan" (50 m), "near plan" (150 m), "needs a human
  look" (an item on one of its streets whose ends could not be placed) or "not in
  plan". Its output is internal (`plan_match.md` and `.json` under
  `output/reports/<city>/`, marked not for publishing).
- Changed areas: new `src/bike_safety_ca/plan_items.py` and
  `tests/test_plan_items.py`; `config/plans/plan_sources.yaml` gains a
  `pdf:` line for each city; `docs/guide.md` gains a section after the plan
  check. Nothing in `make site` or a report build calls it.
- Verification: make check | staged tree | 1751 passed | slow tests deselected |
  bsc-implementer-4. Real runs on three plans (not in the snapshot) agreed with
  the answers worked out by hand.
- Settled decisions (do not re-report): the user chose to keep it as a tool that
  is off by default and that they run when a plan changes. Using the same model
  constant style as `actions/narrative.py` is deliberate. Cache prices are for
  that model (input $4, cache write $5, cache read $0.20, output $20 per
  million tokens).
- Known limitations and out of scope: many plan items cannot be placed (areas,
  school spots, resident comments), so "needs a human look" lists are long. The
  tests use a fake client and made-up plan text.

## Verdict, plan-items-1, round 1

- Reviewer: bsc-reviewer-2
- Verdict: changes required

- __PI-01 (confirmed), `src/bike_safety_ca/plan_items.py:224–229`.__ A reply such as `{"error":"range could not be read"}` has no items array, but the parser treats it as a successful empty range. Extraction can write an incomplete result with the current PDF hash, and the next run skips it. Require an explicit list of item objects before recording that a range succeeded. An explicit empty list should still succeed.
- __PI-02 (confirmed), `src/bike_safety_ca/plan_items.py:264–272`.__ Quote checking accepts a substring that starts and ends inside words. With page text “Incomplete Street crossing at Oakville,” the quote “complete street crossing at oak” is kept. Require word boundaries at the quote edges as well as matching the normalized text, using the same check when looking for the quote on other pages.
- __PI-03 (confirmed from the CLI and match path), `src/bike_safety_ca/plan_items.py:478–480, 570–574`.__ The CLI accepts facts and extracted items from different cities and writes a report headed with the facts city. For example, a file extracted for another city with a project at Main Street and Oak Street will be placed using Town's ranking at that same street pair. A Town finding there can then be marked “in plan” using the other city's project. Compare the extracted city ID with the facts city ID before matching or writing either output.

I reverse-checked the staged diff and exercised the parser fallback and quote check with synthetic inputs. I did not rerun the project tests.

## Handoff, round 2

Snapshot: /tmp/bsc-review/plan-items-r2

- PI-01: the answer parser now needs an explicit list of item objects. Anything else
  (an error object, a missing or non-list items field, a non-object item) stops the
  run with "the answer has no list of items", so nothing is written. An empty list
  still counts as an empty range. Test: an error answer raises and leaves no file;
  an empty list writes a file with no items.
- PI-02: quotes must sit on whole words. A new `on_page` checks the normalized
  quote with no word character on either side, and it is used both on the cited
  page and when looking for the quote on other pages. Test: your Oakville example
  is dropped, and the whole-word quote from the same page is kept.
- PI-03: `run_match` stops when the items file's city is not the facts file's
  city id, before writing anything. Test: items for "elsewhere" raise SystemExit
  and leave no plan\_match.md. The test fixture for items now carries its city, as
  real extract output does.
- Checks: make lint, make typecheck, tests/test\_plan\_items.py (16 passed).
- Tree: `d6382775fc768ecf88753710bdac41df6d411e29`

## Verdict, plan-items-1, round 2

- Reviewer: bsc-reviewer-2

__PI-01, PI-02 and PI-03 resolved.__ A malformed items response fails before extraction writes the cache, while an explicit empty list succeeds. Quote checks use whole-word boundaries on the cited page and when looking across pages. The match command rejects another city's extraction before writing either report. The staged regression tests cover the original cases, and the diff reverse-checks against the snapshot. I relied on the implementer's reported test run.

- Verdict: accepted

## Handoff, round 3

- Implementer: `bsc-implementer-4` (pane `wF:p9`); reviewer `bsc-reviewer-2`
- Base commit: `1154aad`; snapshot: `/tmp/bsc-review/plan-items-r3/`
- Tree: `0004f738c7e17378c67d68f959efba866131d30f`
- The only change since the round-2 tree (`d638277`) is one heading in
  `docs/guide.md`, from h4 to h3, which markdownlint (MD001) required at commit.
  No code changed. The staged diff is this round's record alone; the snapshot
  holds the full tree.

## Verdict, plan-items-1, round 3

- Reviewer: bsc-reviewer-2

The staged delta promotes one guide heading from level 4 to level 3 and leaves the heading text and section contents intact. The diff reverse-checks against the snapshot. The round-two code review still applies. I did not rerun project tests for this documentation-only delta.

- Verdict: accepted
