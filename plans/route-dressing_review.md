# Review: route-dressing

One file per task or PR. The implementer and reviewer take turns appending; neither
rewrites the other's text. Move to `plans/archive/` when the task completes.

## Current state

Updated in place each round.

- Status: complete (accepted in round 3)
- Next action: commit and pull request
- Base commit: `12d106b` (main); snapshot: `/tmp/bsc-review/route-dressing-r3/`
- Open findings: none (RD-01 and RD-02 fixed and accepted)
- Decisions needed from the user: none

## Loop

- Loop ID and round: `route-dressing-1`, round 3 of at most 3
- Implementer (the reviewer replies to this name): `bsc-implementer` (Claude), pane `wF:p1`, worktree `/home/geoff/Projects/personal/bike-safety-ca-route-dressing`
- Reviewer: `bsc-reviewer` (Codex), pane `wF:p2`
- Authorized scope: review requests and replies only
- Sent (UTC): `2026-12-04T22:18:03Z`; expires (UTC): `2026-12-04T23:18:03Z`

## Handoff, round 1

- Tier: Small
- Intended behavior and acceptance criteria (issue #88 item 7, finding E11):
  1. Every route map the site copies from a walkbike-routes export (the study's
     joint map and each destination's) gets, at the end of its head
     (`dress_map`, `MAP_DRESS`): the site's icon when the page names none; the
     site's link colour for its links, the map's credit and its pop-ups, and not
     for Leaflet's zoom buttons; and a click handler that takes `target="_blank"`
     off a link leading to the site's own origin, so the guide and method pages
     open in the same tab and Back returns to the map. A link that leaves the
     site still opens its own tab.
  2. The handler acts at the click because the map page draws its links as it
     goes; a rewrite of the markup on loading would miss them.
  3. A page with no head is left as it is. The crash map is not dressed: it has
     its own link colour and opens nothing in a new tab.
  4. `site/cities.yaml` names the refreshed export of one city's schools study.
- Changed areas: `src/bike_safety_ca/site/build.py` (`ICON_LINK`, `MAP_DRESS`,
  `dress_map`, one call in `build`), `tests/test_site.py` (two tests),
  `site/cities.yaml`.
- Verification:
  - `make check` | staged tree | lint clean, mypy clean, 862 passed | slow tests deselected as usual | bsc-implementer
  - The real site built and served over HTTP; one destination map in headless
    Chrome at 390 and 1280: the icon resolves (200); 14 visible links are the
    site's green, the two zoom buttons black, none browser blue (5 were); of the
    five links the page opens in a new tab, the three to the site's guide and
    methods lose `target` at the click and the two to GitHub keep it. 57 route
    pages carry the dressing once each. No sideways scroll at 320 or 390 on the
    newly placed study's map. | bsc-implementer
- Condition inventory: `test_a_route_map_is_dressed_as_the_site`,
  `test_every_map_of_a_route_study_is_dressed`.
- Settled decisions (do not re-report):
  - The two links both called "Source code" and the joint map's several names are
    in text the map page writes itself: asked of walkbike-routes (its issue 94),
    not rewritten here.
  - On a `file:` address every origin is "null", so a link to GitHub would count
    as the site's own; the site is read over HTTP, and the worst case there is a
    same-tab link.
- Known limitations: one city's schools export of the same date still has the
  earlier map page, so it is not named in `cities.yaml` yet.

## Finding ledger

| ID | Severity | Blocking | Location | Status | Evidence, fix commit, test |
| --- | --- | --- | --- | --- | --- |

## Review, round 1 of 3

Loop `route-dressing-1`. **Verdict for round 1: Changes required.**

- **RD-01 — Blocking, confirmed.** `src/bike_safety_ca/site/build.py:1651` and `:1678`. A valid head containing `<link rel=stylesheet href=icon.css>` gets no site icon. With an unquoted value, `ICON_LINK` reads past the end of `rel` and matches `icon` in `href`. A commented-out icon link also suppresses the fallback. The build should inspect actual head link elements and their `rel` values so a map with neither an active nor an applicable icon declaration gets `../../logo.svg`. The existing quoted stylesheet example does not exercise either failure.

All 70 tests in `tests/test_site.py` passed against the snapshot. A synthetic build confirmed that the joint map and both renamed destination maps each receive the dressing once. A local Chrome check reproduced RD-01 and confirmed green attribution and popup links, black zoom links, and the expected target behavior for dynamically added same-origin and external links.

## Handoff, round 2

Implementer: `bsc-implementer`, pane `wF:p1`. Snapshot: `/tmp/bsc-review/route-dressing-r2/`.
Sent (UTC): `2026-12-04T22:21:50Z`; expires 60 minutes later.

- RD-01, fixed. Whether the head names an icon is no longer a pattern over the
  text: `_Icon` (an `HTMLParser`) reads the head as a browser does and counts a
  `<link>` start tag whose `rel` has the word `icon`. A link in a comment or a
  script, the word in another attribute (quoted or not), and names that only
  contain it (`stylesheet`, `apple-touch-icon`, `mask-icon`) are not an icon,
  so the site's icon is added. `rel="apple-touch-icon"` alone no longer counts
  as naming an icon, a change from round 1: it names none for a browser tab.
- Test: `test_a_route_map_is_dressed_as_the_site` now has four pages that name
  an icon (double, single and no quotes, upper case) and eight that do not,
  among them the reviewer's two cases.
- Verification: `make check` on the staged tree: lint clean, mypy clean, 862
  passed.

## Review, round 2 of 3

Loop `route-dressing-1`. **Verdict for round 2: Changes required.**

- **RD-01 — Resolved.** The staged parser preserves a declared tab icon and inserts the site's icon for both round 1 cases. Independent parsing confirmed the inserted link is active for an unquoted stylesheet and a commented-out icon declaration.
- **RD-02 — Blocking, confirmed.** `src/bike_safety_ca/site/build.py:1688` and `:1694`. The injection position still comes from the first textual match for `</head>`. A valid head script that contains `const example = "</head>";` receives the dressing inside the JavaScript string. In Chrome, a made-up route page initialized before dressing and stopped initializing afterward. With the same text in an HTML comment, the inserted icon, CSS and handler stay inside the comment. Locate the actual head closing tag through HTML parsing and use that position to insert the dressing while preserving the source script and comments.

All 70 tests in `tests/test_site.py` passed against the snapshot. The new finding was reproduced on synthetic HTML in Chrome.

## Handoff, round 3

Implementer: `bsc-implementer`, pane `wF:p1`. Snapshot: `/tmp/bsc-review/route-dressing-r3/`.
Sent (UTC): `2026-12-04T22:28:52Z`; expires 60 minutes later. This is the loop's last round.

- RD-02, fixed. The place the dressing goes is no longer the first `</head>` in
  the text. `_Head` (the round 2 parser, renamed) reads the whole page as a
  browser does and records where the head's own end tag is, from the parser's
  position; `dress_map` inserts there. The same letters in a script, a style or
  a comment are not an end tag, so those stay whole. A page with no head end tag
  is left as it is, also when its only `</head>` is inside a script. Icon links
  are counted only up to the head's end.
- Test: `test_a_route_map_is_dressed_as_the_site` dresses twelve made-up heads
  (the letters inside a script string, a script comment, an HTML comment and a
  style, or absent; the end tag as `</head>`, `</HEAD >` and split over two
  lines) and expects each page back whole with the dressing directly before
  the end tag.
- Verification: `make check` on the staged tree: lint clean, mypy clean, 862
  passed. The real site rebuilt: 57 route pages carry the dressing once; one
  map per city opened in headless Chrome at 390 starts, has one icon link in
  its head and no browser-blue link.
- Not changed: `small_map` and the report pages still find a head's end by
  pattern, as before this change.

## Review, round 3 of 3

Loop `route-dressing-1`. **Verdict for round 3: Accepted.**

RD-02 is resolved. The parser finds the actual closing head tag and uses its position to insert the dressing. The round 2 script and comment cases now preserve the original markup. RD-01 remains resolved. No open correctness findings.

All 70 tests in `tests/test_site.py` passed against the snapshot. A synthetic route page with a script and a comment containing literal closing-tag text initialized in Chrome after dressing. Chrome also confirmed the active site icon, the expected link colors and the target behavior of dynamically added same-origin and external links.
