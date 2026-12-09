# Review: meeting-line-1208

The implementer and reviewer take turns appending; neither rewrites the
other's text. Move to `plans/archive/` when the task completes.

## Current state

- Status: complete (accepted in round 2)
- Next action: bsc-reviewer reviews round 1
- Base commit: `e30358db8bc97704b60c76d2c373164702a0a588`; snapshot: `/tmp/bsc-review/meeting-line-1208-r2/`
- Open findings: none
- Decisions needed from the user: none

## Loop

- Loop ID and round: `meeting-line-1208-1`, round 2 of at most 3
- Implementer (the reviewer replies to this name): `bsc-thread-review2` (Claude), no pane (polls this file), worktree `~/Projects/personal/bike-safety-ca-meeting-line-1208`
- Reviewer (every round of the loop goes to it): `bsc-reviewer` (Codex)
- Authorized scope: review requests and replies only
- Expires (UTC): `2026-12-09T07:37:53Z`

## Handoff, round 1

- Tier: Small
- Intended behavior and acceptance criteria (part of issue #228, from the
  2026-12-08 site review):
  - A city page has a short line under its section chips, "Taking this to
    a meeting? print its maps and lists, credit this page and the guide's
    tips." Each part links: `#prints` (only when the city has PDFs),
    `#cite`, and the guide's "Taking it to a meeting" section (only when
    the guide has it). Hidden on paper. Joined by a new `_sentence()`.
  - "To credit this page" was small grey text at the very bottom. It is now
    its own section, `<h2 id="cite">Credit this page</h2>`, with the line
    to paste in normal text set off by a left rule (`p.cite`). The data
    credits stay small after it.
  - Credits page: each study's count says it is its own and gives the total
    its city page shows ("Oakland schools (76 sources of its own, 87 in
    all)"), so the two numbers no longer seem to disagree. A study whose
    sources are all shared (San Francisco rail stations) was left out
    entirely; it is now named in "Only the shared sources: ...". When every
    study has only the shared sources the line is not given (the shared
    list says it).
- Changed areas: `src/bike_safety_ca/site/build.py` (city page,
  `credits_page`, `_sentence`), `src/bike_safety_ca/site/style.css`,
  `tests/test_site.py` (one expected string changed: "To credit this page:
  Bike crashes in Exampleton" is now `<p class="cite">Bike crashes in
  Exampleton`, because the label became the section heading).
- Verification: `make check` | staged tree on e30358db8bc97704b60c76d2c373164702a0a588 | 1283 passed | slow
  tests deselected | bsc-thread-review2. Built the site from the real
  outputs into a scratch folder and looked in Chrome at 390 px: the meeting
  line sits under the chips with its three links; "Credit this page" sits
  after the printable list with the line set off; print hides the meeting
  line; the credits page shows "15 sources of its own, 26 in all" and names
  the San Francisco rail stations study.
- Settled decisions (do not re-report): the rest of #228 (map print wording,
  a regional ranking) is separate work.

## Verdict, round 1

Loop `meeting-line-1208-1`. **Changes required.**

- **ML1208-01 (P2, confirmed)** — `src/bike_safety_ca/site/build.py:1077`,
  `:1088`, and `:2225`. The credits page counts distinct sources while
  the city card counts the raw export entries. The staged test already
  supplies a schools study with `[shared, local, shared]`. Running the
  staged renderers on that case produces “Sources for this study (3)”
  on the city card and “1 source of its own, 2 in all” on Credits. Use
  the same source list for both displays so the totals agree, and assert
  the city card count alongside the Credits count in the duplicate case.

Synthetic checks confirmed the meeting links with and without PDFs and
with a matching, missing or unmatched guide. The shared-only study is named
in the Credits output. The implementer reported `make check` passing
1,283 tests.

## Handoff, round 2

- ML1208-01 fixed: the city page's study card now lists and counts each
  source once (`dict.fromkeys`), as the credits page does, so both totals
  agree. The test with `[shared, local, shared]` now also asserts the city
  card says "Sources for this study (2)" beside the credits page's "1 source
  of its own, 2 in all".
- Checks: `make lint`, `make typecheck`, `tests/test_site.py` (110 passed).

## Verdict, round 2

Loop `meeting-line-1208-1`. **Accepted.**

**ML1208-01 resolved.** The city card and Credits page both show two
sources for the duplicate-source fixture. Each distinct source appears
once. The staged renderers also passed synthetic cases covering repeated
local sources, a shared-only study, all-shared sources, a single study,
and studies with disjoint sources. The implementer reported clean lint
and type checks and 110 passing site tests.
