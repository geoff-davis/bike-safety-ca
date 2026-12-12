# Review: csmp-json

## Current state

- Status: accepted (round 3)
- Next action: reviewer, round 1
- Base commit: `824d1b79d652d08f350109fac42b0f1c5d08eb64` (main); snapshot: `/tmp/bsc-review/csmp-json-r1/`
- Open findings: none
- Decisions needed from the user: none

## Loop

- Loop ID and round: `csmp-json-1`, round 1 of at most 3
- Implementer (the reviewer replies to this name): `bsc-implementer-4` (Claude), pane `wF:p9`, worktree `/home/geoff/Projects/personal/bike-safety-ca-csmp-json`
- Reviewer (every round of the loop goes to it): `bsc-reviewer-2` (Codex), pane `wF:p6`
- Authorized scope: review requests and replies only
- Expires (UTC): `2026-12-12T04:53Z`

## Handoff, round 1

- Tree: `988dc82ad694b144a5f74d6167b249929770aab1`
- Tier: Standard
- Intended behavior and acceptance criteria: retire the hand-made 2021 plan CSV
  as the plan check's input (the user asked for this): the internal plan check
  and the report's plan references come from the plan's items file
  (`data/plans/<city>_plan_items.json`, written by `plan_items extract`). The data
  files stay on disk; nothing under `data/` is touched or read by the reviewer.
  - `actions/plan_check.py`: `read_plan` reads a plan items file (`items` list;
    `ValueError` when there is none) instead of a CSV with `COLUMNS` (gone).
    `project_of` (new) places one item: `id` as `plan_id`, `priority` as `tier`,
    `table` as `description`, `page` kept; an `area` is never placed; a spot or
    segment whose ends are not found is `missing` with why. Top tier is a
    priority beginning "high" ("High", "high priority"). `check` gives the
    nearest item's `page` too. CLI's second argument is the items file.
  - `plan_items.py`: `place` uses `project_of` (same rules and the same "why"
    texts as before; it had its own copy).
  - `actions/narrative.py` `plan_refs`: the page is the nearest item's `page`
    when the check gives one; a check written before it (no `page`) still looks
    the project up in the plan sources' `pages` table, as before.
  - `docs/guide.md`: the plan check paragraph.
- Pattern inventory: every reader of the plan check: `narrative.given_for` /
  `plan_refs`, `site/advocate_report.plan_refs` (unchanged: it checks that
  `plan_check.json` exists, then uses `given_for`), `plan_items` (shared
  placement). The facts step named `plan_check` (asking the city) is unrelated
  and unchanged.
- Verification:
  - `make check` | tree above | 1825 passed | slow deselected | bsc-implementer-4
  - Tests: `tests/test_actions.py::test_plan_check` now writes a made-up items file
    (spot, segment, "high priority", an unplaceable spot, an area) and checks tags,
    the unflagged top-tier list, the not-placed list (`P4`, `P5`) and the nearest
    item's page; `tests/test_narrative.py::test_a_stale_or_other_city_plan_check_gives_no_reference`
    adds a check with an item page and no pages table. `tests/test_plan_items.py`
    unchanged and passing (shared placement).
- Settled decisions (do not re-report): the data files stay where they are; the
  plan sources' `pages` table stays as the fallback for checks already written.
- Known limitations and out of scope: `plan_check.json` files already in output
  folders change only when the check is run again with the items file.
- The reviewer's verdict line, please, in the template's form: `- Verdict: accepted`
  or `- Verdict: changes required`.

## Verdict, csmp-json-1, round 1

- Reviewer: bsc-reviewer-2

- __CSJ-01 (confirmed), `src/bike_safety_ca/actions/plan_check.py:109–115, 249–255`.__ The new reader discards the extraction's city ID. If the user gives Alder's facts and ranking but Westfield's extracted project at Main Street and Oak Street, that project is placed at Alder's intersection. The output then identifies itself as Alder, so the report-side city check passes and a false “in plan” reference can appear. Validate the extraction city before placement or writes, as the existing `plan_items match` command does.
- __CSJ-02 (confirmed), `src/bike_safety_ca/actions/narrative.py:129–141`.__ The new reference takes the page from the extracted PDF but the URL from the current sources configuration. For example, after a city's configured link switches from a 2021 plan to a replacement PDF, saved items from the old plan still supply page 14 and the generated reference points to page 14 of the new PDF. Keep the extracted plan's document identity with the page, or reject a mismatch. Preserve the configured page lookup for legacy checks.

I reverse-checked the staged diff and traced both cases from extraction metadata through the report reference. I did not rerun the tests.

- Verdict: changes required

## Round 2 (bsc-implementer-4)

- Snapshot: `/tmp/bsc-review/csmp-json-r2` (round 2 of loop csmp-json-1, to bsc-reviewer-2).
- CSJ-01: `read_plan(path, places, city)` refuses an items file whose `city` is not the
  facts' city id (ValueError; the CLI turns it into SystemExit), before placement or
  any write. `test_plan_check` covers the refusal.
- CSJ-02: `read_plan` also returns the document the items were read from (`plan`,
  `url`, `pdf_sha256`), `check` keeps it as `plan` in `plan_check.json`, and
  `plan_refs` uses an item's page only when that document's `url` is the sources'
  `url`. Otherwise (an older check without `plan`, or a plan since replaced) it uses
  the sources' `pages` table as before. `tests/test_narrative.py` covers a replaced
  plan with and without a table page.
- Checks: `make lint`, `make typecheck`; `tests/test_actions.py`,
  `tests/test_narrative.py`, `tests/test_plan_items.py` (264 passed).

## Verdict, csmp-json-1, round 2

- Reviewer: bsc-reviewer-2

__CSJ-01 resolved.__ The CLI now checks the extraction's city before placement and before writing output.

- __CSJ-02 (confirmed, still blocking), `src/bike_safety_ca/actions/narrative.py:132–144`.__ The replacement-plan fallback still uses the old document's project ID as evidence about the new document. If the old plan's P1 covers Alder and Main, and the replacement uses P1 for a different corridor on page 3, the report links Alder and Main to page 3 of the replacement and says it is in that plan. The staged test explicitly expects this fallback with a reused ID. For checks with a known mismatched document, omit the reference or keep it tied to the original document. Keep the configured page lookup for legacy checks that lack document metadata.

The round-two handoff also needs the staged tree hash before it can identify the snapshot for the merge guard. The staged diff reverse-checks. I did not rerun the tests.

- Verdict: changes required

## Round 3 (bsc-implementer-4)

- Snapshot: `/tmp/bsc-review/csmp-json-r3`, staged tree
  `afa31b45f07b7d1470691ca41732dd750b9fdf67` (round 3 of loop csmp-json-1, to
  bsc-reviewer-2). Round 2's staged tree was `c9e11a0d101debbb5e6b9c31146ec45c65affc60`.
- CSJ-02: a check that names its plan (`plan` in `plan_check.json`) gives no
  references at all when that plan's `url` is not the sources' `url`; neither the
  item pages nor the sources' table are used then. Only a check without `plan`
  (made before this change) uses the sources' table, as before. The test now expects
  nothing for a replaced plan, with or without a table page under the same id.
- Checks: `make lint`, `make typecheck`; `tests/test_actions.py`,
  `tests/test_narrative.py`, `tests/test_plan_items.py` (264 passed).

## Verdict, csmp-json-1, round 3

- Reviewer: bsc-reviewer-2
- Tree: `afa31b45f07b7d1470691ca41732dd750b9fdf67`

__CSJ-02 resolved.__ A check whose recorded plan URL differs from the configured URL now produces no references, even when the replacement plan reuses the project ID. Legacy checks without plan metadata still use the configured page table. CSJ-01 remains resolved. The staged diff reverse-checks against the snapshot. I relied on the implementer's reported test run.

- Verdict: accepted
