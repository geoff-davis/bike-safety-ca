# Review: map-credit-name

## Current state

- Status: complete (accepted in round 1)
- Next action: commit, push, pull request
- Base commit: `a64d1f8`; snapshot: `/tmp/bsc-review/map-credit-name-r1/`
- Open findings: none
- Decisions needed from the user: none

## Loop

- Loop ID and round: `map-credit-name-1`, round 1 of at most 3
- Implementer (the reviewer replies to this name): `bsc-implementer` (Claude), pane `wF:p1`, worktree `/home/geoff/Projects/personal/bike-safety-ca-city-d9`
- Reviewer: `bsc-reviewer` (Codex), pane `wF:p2`
- Authorized scope: review requests and replies only
- Expires (UTC): `2026-12-05T18:37:28Z` (sent `2026-12-05T17:37:28Z`)

## Handoff, round 1

- Tier: Small
- Intended behavior and acceptance criteria: Geoff asked that readers not
  meet the repositories' names, which mean nothing to them. Links to the code
  now say what they lead to:
  - Crash map (`report/movement_map.html`): the on-screen credit's
    "made with bike-safety-ca" link reads "source code"; the print title's and
    footer's "Made with bike-safety-ca: github.com/…" read "Source code:
    github.com/…" (the address stays visible on paper).
  - Site (`site/build.py`): the home page's About links read "crash maps, the
    crash model and the hospital reports" and "walking and cycling routes"
    instead of the two repository names; the methods index and the routes
    guide's "Written by the walkbike-routes project." read "Written with the
    route model: its source code."
  - The credits page keeps its github.com addresses as link text (they are
    addresses, not names to decode).
- Pattern inventory: every `>bike-safety-ca</a>`, `>walkbike-routes</a>`
  and "Made with" in the map template and the site build; `links.MADE_WITH`
  (Markdown reports and PDFs) is left for a separate change, since it means
  reprinting the PDFs.
- Verification: `make check` | staged tree | 1026 passed | none | bsc-implementer.
  `test_the_credits_call_the_repository_source_code` and
  `test_pages_name_what_the_code_does_not_the_project` each fail on the base.
- Settled decisions (do not re-report): wording above (Geoff approved the
  approach); the walkbike-routes maps' own mentions are being changed in that
  repository.
- Known limitations and out of scope: `links.MADE_WITH`; the walkbike map text.

## Review, round 1 of 3

Loop `map-credit-name-1`. **Round 1 verdict — Accepted.**

No findings. A synthetic site build verified the labels and targets on the About section, Methods index and route maps guide, and the two visible GitHub addresses on Credits. Headless Chrome verified that the live map attribution links to the repository as “source code,” the narrow-map footer retains the labelled address, and the printed map PDF includes that address under “Source code.”

All 278 tests in `tests/test_site.py` and `tests/test_movement_page.py` passed from the snapshot. The map wording reaches existing published maps and map PDFs when those artifacts are regenerated.
