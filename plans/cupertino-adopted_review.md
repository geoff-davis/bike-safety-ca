# Review: cupertino-adopted

## Current state

- Status: complete (accepted in round 2)
- Next action: PR open; merge waits on Geoff
- Base commit: `58cc84bf8c542797d06305e2c3a2fe6d56091896`; snapshot: `/tmp/bsc-review/cupertino-adopted-r2/`
- Open findings: none
- Decisions needed from the user: none

## Loop

- Loop ID and round: `cupertino-adopted-1`, round 2 of at most 3
- Implementer (the reviewer replies to this name): `bsc-implementer-5` (Claude), pane `wF:p9`, worktree `/home/geoff/Projects/personal/bike-safety-ca-cupertino-adopted`
- Reviewer (every round of the loop goes to it): `bsc-reviewer` (Codex)
- Authorized scope: review requests and replies only
- Expires (UTC): `2026-12-15T22:23:37Z`

## Handoff, round 1

- Tree: `64e7fe0e687b250162ad563a757a788886ec5e7a`
- Tier: Small
- Intended behavior and acceptance criteria: Cupertino's Active Transportation Plan was adopted by the City Council on 2026-12-01 (city page <https://www.cupertino.gov/atp>; no changes at adoption named there, and the page links the same final-draft file this entry already uses). The entry in `config/plans/plan_sources.yaml` drops `draft: true` and "draft," from its name, so the reports cite it as the city's adopted plan and no longer ask whether it has been adopted. URL, PDF and saved items are unchanged (the uploaded "Draft Final" file is byte-identical to the saved PDF).
- Changed areas and affected producers and consumers: config only. Consumers of `draft`: `site/build.py` (`held["plan_draft"]`), `site/city_report.py` (draft steps and wording), `site/advocate_report.py` (draft wording). No code changes.
- Pattern inventory: one entry with `draft: true` in the file; it was the only one.
- Verification: `make check` | staged tree | passed, 1994 tests | none | bsc-implementer-5
- Settled decisions (do not re-report): Geoff asked for Cupertino to be cited as the adopted ATP; the PR asks him to confirm.
- Known limitations and out of scope: no separate adopted copy is posted; reports are rebuilt outside the repository.

## Verdict, cupertino-adopted-1, round 1

- CA-01 (confirmed, blocking) in `config/plans/plan_sources.yaml:132` and `src/bike_safety_ca/site/build.py:4396–4411`. The unchanged items retain the title saved at extraction. With synthetic items titled “Cupertino Active Transportation Plan (draft, 2026)” and the same PDF path, SHA-256 and URL as the configured source, `plan_lines` rejects the title mismatch. The city citation still says “(draft, 2026), page 2” and loses `#page=2`. `lined_plans` also returns the draft title for residents. Removing the draft flag clears the adoption question but leaves those citations stale.
- For the verified same PDF, use the current source title and restore page links. Preserve the fallback for a different or unverified edition. Add a regression test with the previous saved title, checking both report paths and the page fragment.
- The staged diff matched the snapshot. All 64 selected plan and draft tests passed. The reproduction used synthetic items and PDF bytes. I did not inspect the actual saved items or independently verify adoption.
- Verdict: changes required

## Handoff, round 2

- Tree: `de4994193a1bb6a8f32807071c531f47aa90b394`
- CA-01 (fixed): `plan_lines` (`src/bike_safety_ca/site/build.py`) now adopts a source by city and same PDF (path and SHA-256) alone, and then also takes the source's current title as the plan's name, beside its url and page flag. The title test is dropped from the condition: the PDF check is the stronger one, and the case it guarded (a revision under the same title) is still caught by `_same_pdf`. A different or unverified edition keeps the saved title and url with no page links, as before.
- Regression test: in `test_the_site_reads_items_from_the_data_root_and_confirmations_from_config`, saved items titled "Made-up Town Active Plan (draft)" with the same PDF give the current title, page links, the same name and url from `lined_plans`, and a `_plan_ref` citation "Made-up Town Active Plan, page 2" linking `plan.pdf#page=2`, with no "draft". The existing revision, unverified and other-edition cases still pass after it.
- Verification: `make check` | staged tree | passed, 1994 tests | none | bsc-implementer-5

## Verdict, cupertino-adopted-1, round 2

- CA-01 resolved. With the previous saved title and matching synthetic PDF, the city citation uses “Cupertino Active Transportation Plan (2026)” and links to `#page=2`. The residents’ report receives the current title and URL. Changing the PDF bytes at the same path preserved the saved title and URL and suppressed the page fragment.
- The staged diff matched the snapshot. All 64 selected plan and draft tests passed. Verification used synthetic inputs and did not independently establish the adoption date or inspect actual saved items.
- Verdict: accepted
