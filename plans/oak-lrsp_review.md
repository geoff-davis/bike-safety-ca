# Review: oak-lrsp

- Implementer: bsc-implementer-5 (pane wF:p9)
- Reviewer: bsc-reviewer
- Base commit: 6f4f55462b28080d8ebc53862c4fd8b94307ead8
- Snapshot (round 1): /tmp/bsc-review/oak-lrsp-r1 (`staged.diff`, `tree/`)
- Tree: b1bcdbf9ec44c82f1bbd6f05e4b46e59b8cb5b84
- Limits: 3 rounds, 60 minutes from the round 1 request.

## What the change does

Geoff (2026-12-14) chose Oakland's 2022 Local Roadway Safety Plan over its
2019 bike plan for the reports' plan references. Only the `oakland` entry in
`config/plans/plan_sources.yaml` changes: name, URL (the city's own copy,
which Geoff gave), PDF path and comment. The plan's items file under
`data/plans/` was read beforehand with Geoff's approval and is not part of
the repository; `plan_items extract oakland` reports it is from this PDF
already, so nothing is read again.

## Checks run

- `make check`: 1889 passed.

## Settled

- The LRSP replaces the bike plan for now; citing both plans is a possible
  later change.

## Rounds

## Verdict, oak-lrsp, round 1

- No blocking findings. Only Oakland’s source changed. Both source loaders returned the 2022 Local Roadway Safety Plan. Verified the residents’ link and a synthetic page-specific reference. All 36 targeted tests passed. The external PDF and saved items were outside the snapshot review.
- Verdict: accepted
