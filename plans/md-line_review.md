# Review: md-line

## Current state

- Status: accepted in round 1
- Next action: commit and pull request
- Base commit: `824d1b79d652d08f350109fac42b0f1c5d08eb64` (main); snapshot: `/tmp/bsc-review/md-line-r1/`
- Open findings: none
- Decisions needed from the user: none

## Loop

- Loop ID and round: `md-line-1`, round 1 of at most 3
- Implementer (the reviewer replies to this name): `bsc-implementer-4` (Claude), pane `wF:p9`, worktree `/home/geoff/Projects/personal/bike-safety-ca-md-line`
- Reviewer (every round of the loop goes to it): `bsc-reviewer-2` (Codex), pane `wF:p6`
- Authorized scope: review requests and replies only
- Expires (UTC): `2026-12-12T04:46Z`

## Handoff, round 1

- Tree: `03708046d05d7df5ff226875d71fa8963f0654d1`
- Tier: Small
- Intended behavior and acceptance criteria: the one-page risky-intersections list
  (`top_corners.md`, printed as `top_corners.pdf`, the site's "Risky
  intersections list") marks a corner on the city line with the same short tag as
  the city pages, city reports and crash map (#294, #297): after the corner's name,
  `<span class="tag">City line · Westfield</span>`, or "City line" alone when no
  city across is recorded. The "On the city line with …" sentence leaves its
  words.
  - `ranking.line_tag(row)` (new) builds the tag from `_across` (#297), escaped.
  - `ranking.why` no longer adds the sentence at all (its `line` switch from #297
    is gone: both its callers, `markers` and `markdown`, now tag instead).
    `ranking._line` stays for `actions.facts` (the city reports' facts), whose
    output is unchanged.
  - `hospital/pdf.py` `STYLE` gains `.tag` (thin outlined box, 7.5pt), the print
    style every Markdown PDF shares; no other PDF writes that class.
- Verification:
  - `make check` | tree above | 1825 passed | slow deselected | bsc-implementer-4
  - Test: `tests/test_report_ranking.py::test_a_corner_on_the_city_line_is_listed_and_says_so`
    (tags for named, unnamed and inside corners; no sentence in `why`; the tag in
    the Markdown table after the name).
  - Probe (counts and street names only): the latest Los Altos ranking's list
    rendered through `pdf.page` and shown in Chrome print media: nine of the 20
    rows carry a tag after the name (Mountain View, Palo Alto, Cupertino, and one
    with no city named), the tag wraps inside the name cell, no other change.
- Settled decisions (do not re-report): the tag's wording is the user's choice
  for every list; the city reports' facts keep their sentence.
- Known limitations and out of scope: `top_corners.md` itself shows the span as
  raw HTML when read as plain text; it is an intermediate file the site does not
  publish.
- The reviewer's verdict line, please, in the template's form: `- Verdict: accepted`
  or `- Verdict: changes required`.

## Verdict, md-line-1, round 1

- Reviewer: bsc-reviewer-2

The risky-intersections list puts the escaped city-line tag after the corner name. Named and unnamed boundary corners get the appropriate tag, and interior corners get none. The map retains its existing city-line fields, and the city report facts still use the sentence. The staged diff reverse-checks against the snapshot. I relied on the implementer's test run and Chrome print probe.

- Verdict: accepted
