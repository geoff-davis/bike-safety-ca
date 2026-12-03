# Review: site-icons

## Current state

- Status: complete (accepted, round 1)
- Next action: commit when the user asks
- Base commit: `990512a`; snapshot: `/tmp/bsc-review/site-icons-r1/`
- Open findings: none
- Decisions needed from the user: none

## Loop

- Loop ID and round: `site-icons-1`, round 1 of at most 3
- Implementer (the reviewer replies to this name): `bsc-implementer` (Claude), pane `wF:p1`, worktree `/home/geoff/Projects/personal/bike-safety-ca-site-icons`
- Reviewer: `bsc-reviewer` (Codex), pane `wF:p2`
- Authorized scope: review requests and replies only
- Expires (UTC): `2026-12-03T19:27:34Z` (sent `2026-12-03T18:27:34Z`)

## Handoff, round 1

- Tier: Small
- Intended behavior and acceptance criteria: each of the four kinds of
  content gets a small inline SVG picture, keyed by the id of its section
  on a city page (`hospital`, `crashes`, `model`, `routes`).
  - City page: the picture is inside each jump button in `nav.actions`
    and at the start of each of the four section headings.
  - Home page: inside each city's badges, and before (not inside) the two
    kinds of hospital link, so those links' words are unchanged.
  - The pictures are decoration beside their own names: `aria-hidden`,
    drawn in `currentColor`, coloured by `svg.ic` in `style.css`.
  - The hospital picture is a solid cross in the site's green, at the
    user's request (the first drawing read as a plus sign), and is never
    red.
- Changed areas and affected consumers: `src/bike_safety_ca/site/build.py`
  (`ICONS_BY_SECTION`, `_icon`, `city_page`, `home_page`),
  `src/bike_safety_ca/site/style.css` (three rules), `tests/test_site.py`,
  `docs/guide.md`.
- Verification (run by bsc-implementer):
  - `make check`: 781 passed, lint and mypy clean.
  - A build of the real site (not in the snapshot): the home page and a
    city page were opened in a browser and looked at.
- Expected values changed in existing tests, and why: two assertions that
  quote a heading and a badge in full now include the picture, which the
  build puts inside them.
- Settled decisions (do not re-report):
  - The drawings were shown to the user as a sketch and approved, with the
    cross made solid. City cards with map pictures, also in the sketch,
    are deliberately not built.
  - The pictures are inline SVG, not files, so pages need no extra request
    and the pictures take the page's colours.
  - Only pages `shell` writes get them; the copied maps and reports do
    not.
- Known limitations and out of scope: no pictures yet for PDFs, schools or
  methods.

## Finding ledger

| ID | Severity | Blocking | Location | Status | Evidence, fix commit, test |
| --- | --- | --- | --- | --- | --- |

## Reviewer verdict, round 1

- Verdict: **accepted, round 1**.
- Findings: none. The icons appear in the stated city buttons/headings and home badges/hospital-link positions, preserve the link text/targets, and are hidden from assistive technology. The hospital cross takes the green accent; badge-hover styling keeps the other icons visible on the green background.
- Validation: snapshot `tests/test_site.py`: **30 passed**. Independently parsed all four generated SVGs and checked their decorative/currentColor attributes; inspected the relevant CSS rules.
- Review confined to `/tmp/bsc-review/site-icons-r1/` and this handoff; no real records or generated site outputs inspected. The drawings remain as approved by the user.
- Acceptance does not authorize a commit, push, merge or deployment.
