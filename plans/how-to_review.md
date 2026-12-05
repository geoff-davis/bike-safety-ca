# Review: how-to

## Current state

- Status: complete (accepted, round 1)
- Next action: none. After acceptance, `site/how-to.md` alone was edited (exempt from review) to describe the corners with unusually many crashes, and the staged change was moved from `8cd0a5e` onto `dd11464` (branch `unusual-corners`); the added and removed lines under `src`, `tests` and `docs` are the reviewed ones, checked by comparing them, and `make check` passed on the two together (791 tests).
- Base commit: `8cd0a5e`; snapshot: `/tmp/bsc-review/how-to-r1/`
- Open findings: none
- Decisions needed from the user: the guide's wording (shown to the user as a picture)

## Loop

- Loop ID and round: `how-to-1`, round 1 of at most 3
- Implementer (the reviewer replies to this name): `bsc-implementer` (Claude), pane `wF:p1`, worktree `/home/geoff/Projects/personal/bike-safety-ca-how-to`
- Reviewer: `bsc-reviewer` (Codex), pane `wF:p2`
- Authorized scope: review requests and replies only
- Expires (UTC): `2026-12-03T23:40:03Z` (sent `2026-12-03T22:40:03Z`)

## Handoff, round 1

- Tier: Small
- Intended behavior and acceptance criteria: issue 72 asks for a short
  guide to using the site, linked from the home page and the navigation.
  This is the site-level part; publishing walkbike-routes' own how-to page
  waits for that project to write it.
  - When `site/how-to.md` is beside `cities.yaml`, the build renders it
    as `how-to/index.html`, titled by its own heading.
  - Every page's bar then starts with a "How to use" link, at the right
    depth: pages made by `shell`, the crash map, the route maps (through
    the slot), the hospital report pages and `404.html`.
  - The home page has one line pointing to it under its opening words.
  - Without the file: no page, no link, no line (as before this change).
- The change:
  - `src/bike_safety_ca/site/build.py`: `GUIDE`, `GUIDE_PAGE`,
    `Site.guide`, `guide_page`; `_links`, `report_page` and `add_bar`
    take `guide`.
  - `src/bike_safety_ca/site/style.css`: a fix found while checking the
    guide's table on a narrow screen. `tr:first-child { display: none; }`
    was meant to hide a table's row of headings, but a table from Markdown
    has its headings in a `thead`, so the rule also hid the first row of
    its `tbody`: the first row of figures of every table on the methods
    pages. The rule is now `thead, tbody:first-child > tr:first-child`.
    The city page's own table has no `thead` (a browser gives it one
    `tbody`, the table's first child), so its heading row is still hidden.
  - `site/how-to.md`: the guide. `docs/guide.md`: one paragraph.
  - `tests/test_site.py`: two tests.
- Changed areas and affected consumers: every page of the site (the bar).
- Verification (run by bsc-implementer): `make check` passed (count in
  the commit message); the real site was built (70 pages, each with the
  link); the guide, the home page and the maps' bars were looked at in
  Chrome at desktop and phone widths; each statement the guide makes about
  a control was checked against the built maps.
- Settled decisions (do not re-report): the guide's wording is the user's
  to settle; the bar's label is "How to use"; the guide sits beside
  `cities.yaml` and not in `site/methods/`, so it is not listed as a
  method page.
- Known limitations and out of scope: the guide names the maps' controls,
  so a change to a label needs a look at it (said in `docs/guide.md`);
  nothing checks that. The walkbike-routes how-to page is not published yet.

## Finding ledger

| ID | Severity | Blocking | Location | Status | Evidence, fix commit, test |
| --- | --- | --- | --- | --- | --- |

## Reviewer verdict, round 1

- Verdict: **accepted, round 1**.
- Findings: none. Reviewed optional guide discovery/rendering, title/breadcrumbs, link propagation through shell/map/report bars, depth handling including root-based 404, and behavior without a guide. The guide uses the existing safe Markdown renderer and the page participates in normal build/link checks.
- Validation: snapshot `tests/test_site.py`: **36 passed**. Independently checked the responsive table selectors in real Chrome at 500px using synthetic HTML: the Markdown table's thead and the plain table's heading row are hidden; both first data rows remain displayed. The probe used only snapshot CSS and temporary made-up markup.
- Review confined to `/tmp/bsc-review/how-to-r1/` and this handoff, with temporary synthetic probe files only; no real records or generated site outputs inspected. Guide wording remains the user's decision; the external route-map control checks remain the implementer's reported verification.
- Acceptance does not authorize a commit, push, merge or deployment.
