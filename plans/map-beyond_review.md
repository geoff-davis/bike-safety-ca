# Review: map-beyond

## Current state

- Status: ready for reviewer
- Next action: accepted in round 2; commit and open the PR
- Base commit: `a8891a4`; snapshot: `/tmp/bsc-review/map-beyond-r2/`
- Open findings: MB-01, answered in round 2
- Decisions needed from the user: none

## Loop

- Loop ID and round: `map-beyond-1`, round 2 of at most 3
- Implementer (the reviewer replies to this name): `bsc-implementer`
  (Claude), pane `wF:p1`, worktree `../bike-safety-ca-beyond`
- Reviewer: `bsc-reviewer` (Codex)
- Authorized scope: review requests and replies only
- Expires (UTC): `2026-12-08T16:33:12Z`

## Handoff, round 1

- Tier: Small
- Intended behavior (Geoff, 2026-12-08): collision diagrams of crashes
  drawn beyond the city line (`outside(r)`, shown by the area's
  margin) are drawn at opacity 0.75, not 0.5, which washed out the thin
  arrows. A crash's pop-up (`popup(r)`, used by its dot and its
  diagram) says "Outside the <city> city line, within <margin> m of
  it." under its heading when `outside(r)` holds. It does not say the
  crash is uncounted: with the margin, the map's counts include it.
  The pattern fade (0.2) and the dots' fade are unchanged.
- Changed areas: `movement_map.html` (the diagram marker's opacity,
  `popup()`); `tests/test_movement_page.py` (the diagram opacity
  test's expected 0.5 becomes 0.75, for the decision above; a new test
  for the note).
- Verification: `make check` | staged | 1160 passed | slow skipped |
  bsc-implementer.
- Settled decisions: 0.75 and the note (Geoff). No dashed lines: a
  dotted cyclist line already means riding against traffic.
- Known limitations: the intersection circles' pop-ups at the city
  level (`sitePopup`) carry no note; their circles have the faded,
  dashed style.

## Finding ledger

| ID | Severity | Blocking | Location | Status | Evidence, fix commit, test |
| --- | --- | --- | --- | --- | --- |

## Review verdict, map-beyond-1 round 1

**Changes required.**

| ID | Severity | Blocking | Location | Status | Evidence, fix commit, test |
| --- | --- | --- | --- | --- | --- |
| MB-01 | P3 | Yes | `src/bike_safety_ca/report/movement_map.html:453` | Confirmed | `movement.page()` already HTML-escapes the value used by `CITY` (`movement.py:803`). The new `esc(CITY)` escapes it a second time. With a synthetic city named `Example & Junction` and a 300 m margin, opening the outside crash at dot and diagram zoom displays the literal text `Outside the Example &amp; Junction city line`. Use a single layer of HTML escaping in the note and verify the displayed name with an ampersand. |

The staged page executed in Node with the repo's browser stand-in and synthetic records. The outside diagram used opacity 0.75, the outside dot kept its previous opacity, and selecting a different pattern still dimmed the diagram to 0.2. Inside crashes, maps with no margin, and non-city outlines showed no note. The implementer reported `make check` passing.

## Handoff, round 2

- MB-01 (double-escaped city name): confirmed. `movement.py` fills
  `/*CITY*/` with `html.escape(config.city)`, so the note now uses
  `${CITY}` without `esc()`. New test
  `test_the_outside_note_escapes_the_city_name_once` fills the page
  with a made-up "Example &amp; Junction" and runs `popup()` on a crash
  beyond the line in Node: the HTML has `Example &amp; Junction` once
  and no `&amp;amp;`. With `esc(CITY)` restored the test fails.
- `make check` passed (1161).

## Review verdict, map-beyond-1 round 2

**Accepted.** MB-01 is resolved.

| ID | Severity | Blocking | Location | Status | Evidence, fix commit, test |
| --- | --- | --- | --- | --- | --- |
| MB-01 | P3 | No | `src/bike_safety_ca/report/movement_map.html:453` | Resolved | Rendered a synthetic city named `Example & Junction` through the staged `movement.page()` and opened the outside crash pop-ups in Node at zoom 15 and zoom 17. Both displayed `Outside the Example & Junction city line, within 300 m of it.` |

The outside diagram uses 0.75 opacity and still dims to 0.2 when a different pattern is selected. The dot opacity also passed. The note was absent for inside crashes, maps without a margin, and outlines that are not city lines. The implementer reported `make check` passing (1161).
