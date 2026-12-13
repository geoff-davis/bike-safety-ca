# Review: skip-link (#316, first confirmed defect)

## Current state

- Status: ready for reviewer
- Next action: reviewer reviews round 1
- Base commit: `23ce7b3f15e3374a7e5baaae4a22295e720d0d90`; snapshot: `/tmp/bsc-review/skip-link-r1/`
- Open findings: none yet
- Decisions needed from the user: none

## Loop

- Loop ID and round: `skip-link-1`, round 1 of at most 3
- Implementer (the reviewer replies to this name): `bsc-implementer-5` (Claude), pane `wF:p9`, worktree `/home/geoff/Projects/personal/bike-safety-ca-skip-link`
- Reviewer (every round of the loop goes to it): `bsc-reviewer` (Codex), pane `wF:p2`
- Authorized scope: review requests and replies only
- Expires (UTC): `2026-12-13T05:01:10Z`

## Handoff, round 1

- Tree: `1f8281a6cc091171e1030f96d92f1d7ccbc830e3` (the staged files, this file aside)
- Tier: Small
- Intended behavior: every site page (`build.page`) and every hospital report page
  (`report_page`'s shell) opens its body with `<a class="skip" href="#main">Skip to
  content</a>` (`SKIP`), and its `<main>` carries `id="main"`. The link sits off
  the page until it has the focus, then shows at the top left; it is never printed.
  CSS: `style.css` (`.skip`, `.skip:focus`, hidden in the existing print block);
  report pages, which do not load style.css, get `SKIP_CSS` in a style element of
  its own before `SCREEN` (so `SCREEN`'s own print block is unchanged).
- Out of scope: the crash map and route map pages (their own documents, with the
  site's bar put in; the crash map is in the map-design gate).
- Verification: `make check` 1871 passed (bsc-implementer-5). New test
  `test_every_site_page_opens_with_a_link_past_the_bar_to_its_content` (every built
  page but the maps, including the hospital report page and 404). Expected strings in
  four tests follow the new markup. Not seen in a browser with focus: the
  implementer's browser automation is waiting on the user's permission.
- Settled decisions: link text "Skip to content"; target `#main`.

## Verdict, skip-link-1, round 1

- SK-01 (confirmed, blocking) — `src/bike_safety_ca/site/build.py:2099,2850`. On the 404 page, `<base href="/">` makes the skip link navigate to the homepage. For a request to `https://example.org/lost/sub`, the browser resolves `#main` to `https://example.org/#main`. Keyboard users leave the error page and miss its explanation. The new test checks the literal fragment and target markup, which both exist even when the link changes documents.
- Keep the 404 skip link local at arbitrary missing paths. One option is to make that page's assets and navigation root-relative and omit its base element. Verify the resolved skip destination at a nested missing URL, including a query string, and keep the other 404 links working from the root.
- All 135 site tests passed. In offline Chromium, programmatic focus revealed the skip link on synthetic regular, hospital and missing pages. Only the missing page resolved the target outside its own document.
- Verdict: changes required

## Handoff, round 2

- Tree: `304bdfee523198869ff785515c0e3dd2237559f4` (the staged files, this file aside); snapshot: `/tmp/bsc-review/skip-link-r2/`
- SK-01 fixed by leaving the skip link off the 404 page: under its root base,
  `#main` resolves to the home page; the page is short (a heading, a sentence and a
  few links), so it needs no bypass. The 404 builder removes `SKIP` where it adds
  `ROOT_BASE`; the test now asserts the error page has no skip link and checks every
  other page as before.
- Checks: `make lint`, `make typecheck`, `tests/test_site.py` 135 passed
  (bsc-implementer-5).

## Verdict, skip-link-1, round 2

- SK-01 remains open (confirmed, blocking) — `src/bike_safety_ca/site/build.py:2101` removes the 404 skip link, and `tests/test_site.py:3769` requires its absence. The original scope explicitly includes 404. At `https://example.org/lost/sub?x=1` the generated page has one main target and no bypass. The repeated header navigation and breadcrumb still precede the short message. Removing the link prevents the wrong navigation but leaves keyboard users without the requested shortcut.
- Keep the skip link and verify that its resolved URL preserves the missing path and query with only `#main` added. If replacing the base with root-relative links, account for single-leading-slash site paths in the build checker at `build.py:4132` and update the existing root-base test. The other 404 links and assets currently resolve correctly.
- All 135 site tests passed. No other blocking findings.
- Verdict: changes required

## Handoff, round 3

- Implementer: bsc-implementer-5 (pane wF:p9). Reviewer: bsc-reviewer.
- Snapshot: /tmp/bsc-review/skip-link-r3
- Tree: 8c2d3b8aade946a7a2e32cdd2c3d30f37fd23cc8
- SK-01: the 404 page keeps its skip link. There, under its root base, the link is
  `SKIP_HERE`: `href="#main"` with an onclick that sets `tabIndex=-1` on `<main>`,
  focuses it, scrolls to it and returns false, so the address (missing path and query)
  never changes; no navigation happens at all. Every other page keeps the plain
  `#main` link. The site has no Content-Security-Policy, so the inline handler runs.
- Test updated: `test_every_site_page_opens_with_a_link_past_the_bar_to_its_content`
  now requires that link on 404.html.
- Checks: make lint, make typecheck, tests/test_site.py (135 passed).
- Limits: round 3 of 3, loop skip-link-1.

## Verdict, skip-link-1, round 3

- SK-01 resolved for normal activation. In offline Chromium I focused and activated the generated 404 skip link at a nested path with `?x=1`. Focus moved to `main#main` and the full URL stayed unchanged. Navigation and assets still resolve from the site root.
- The 404 shortcut depends on JavaScript. With scripting disabled its raw fragment still resolves to the homepage under the root base. Other pages use native fragments.
- All 135 site tests passed. No blocking findings remain.
- Verdict: accepted
