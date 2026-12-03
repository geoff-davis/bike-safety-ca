# Review: site-identity

## Current state

- Status: complete (accepted, rounds 1 and 2)
- Next action: none
- Base commit: `fded082` (round 1: `9eb633b`); snapshot: `/tmp/bsc-review/site-identity-r2/`
- Open findings: none
- Decisions needed from the user: none (the user chose the shield, the mark
  already staged, on 2026-12-03)

## Loop

- Loop ID and round: `site-identity-1`, round 2 of at most 3
- Implementer (the reviewer replies to this name): `bsc-implementer` (Claude), pane `wF:p1`, worktree `/home/geoff/Projects/personal/bike-safety-ca-site-identity`
- Reviewer: `bsc-reviewer` (Codex), pane `wF:p2`
- Authorized scope: review requests and replies only
- Expires (UTC): `2026-12-03T19:04:38Z` (round 2 sent `2026-12-03T18:04:38Z`; a new 60 minutes, as round 1
  closed with its verdict)

## Handoff, round 1

- Tier: Small
- Intended behavior and acceptance criteria:
  - **Contact address.** `site/cities.yaml` sets
    `contact: info@bikesafetyca.org`. When `contact` is an email address,
    the footer of every page `shell` writes ends with "Questions or
    corrections:" and a `mailto:` link to it. Any other text is shown
    escaped, as before; no `contact` shows nothing, as before.
  - **Mark and icons.** The package gains `logo.svg` and two renderings of
    it, `favicon.ico` (16, 32, 48 px) and `apple-touch-icon.png` (180 px).
    The build copies all three to the site's root. Pages `shell` writes
    name `logo.svg` as their icon. Pages the build only copies (maps,
    hospital reports) name no icon, and rely on the browser asking for
    `/favicon.ico`.
  - **Mark in the bar.** `_crumbs` puts the mark before "Home", linked or
    not. The bar is also put into pages with their own styles (`add_bar`,
    `report_page`), so the image's size and position are attributes and an
    inline style, not rules in `style.css`.
- Changed areas and affected consumers: `src/bike_safety_ca/site/build.py`
  (`ICONS`, `EMAIL`, `_crumbs`, `_contact`, `shell`, the copy loop
  at the start of `build`), three new files beside `style.css`,
  `site/cities.yaml`, `tests/test_site.py`, `docs/guide.md`.
- Verification (run by bsc-implementer):
  - `make check`: 773 passed, lint and mypy clean.
  - A build of the real site (not in the snapshot): the home page and a
    crash map were opened in a browser; the mark shows beside "Home" in both
    bars and the footer carries the link. `check` found the image from
    every page that names it.
- Expected values changed in existing tests, and why:
  - The built file set gains `logo.svg`, `favicon.ico` and
    `apple-touch-icon.png`, which the build now copies.
  - Four assertions on the "Home" step now include the mark's `<img>`,
    through the helper `_home`, because every bar now carries it.
- Settled decisions (do not re-report):
  - The mark's drawing is the user's choice and may be replaced; the review
    is of the code around it.
  - `alt=""` on the mark: it sits inside the "Home" link or label, so it is
    decoration.
  - The address is published on purpose, as a plain `mailto:` link.
  - This branch is cut from `main`, not from the open `site-canonical`
    branch; the two touch different parts of the same files.
- Known limitations and out of scope: copied pages get no `<link
  rel="icon">` of their own. `EMAIL` is a loose test for "looks like an
  address", not a validator.

## Finding ledger

| ID | Severity | Blocking | Location | Status | Evidence, fix commit, test |
| --- | --- | --- | --- | --- | --- |

## Reviewer verdict, round 1

- Verdict: **accepted, round 1**.
- Findings: none. Reviewed the contact-link/escaped-text behavior, mark paths at each page depth, shared breadcrumb insertion on reports/maps, and root asset-copy loop. The drawing choice remains with the user as stated.
- Validation: independently parsed the SVG and checked the ICO directory contains 16, 32 and 48 pixel entries with valid payload bounds, and the PNG dimensions are 180 by 180. Focused site-test result recorded below.
- Review confined to `/tmp/bsc-review/site-identity-r1/` and this handoff; no real records or generated site outputs inspected.
- Acceptance does not authorize a commit, push, merge or deployment.

- Focused validation: snapshot `tests/test_site.py`: **22 passed**.

## Handoff, round 2

- Why a second round: round 1 was accepted on base `9eb633b`. Before the
  change was committed, pull request 64 (`site-canonical`, reviewed in its
  own loop) merged into `main`. It and this change both add lines at the
  same two places, so the staged change was moved onto `fded082` and the
  two conflicts were resolved by keeping both sides. Nothing else differs
  from the round 1 snapshot.
- The two places:
  - `src/bike_safety_ca/site/build.py`, the constants after `NO_INDEX`:
    `ADDRESS`, `HEAD`, `HTML`, `CANONICAL` (from 64), then `ICONS`, `EMAIL`
    (this change).
  - `tests/test_site.py`, before
    `test_the_page_for_a_missing_address_links_from_the_site_s_root`: the
    three canonical-link tests (from 64), then
    `test_pages_carry_the_site_s_icon_and_a_link_to_write_to` (this change).
- What to check: that the two features hold together. A page `shell` writes
  now has the canonical link first in its head and the icon link after the
  title; a copied page has the canonical link and, in its bar, the mark.
- Verification (run by bsc-implementer):
  - `make check`: 780 passed (773 in round 1, plus the 7 canonical-link
    cases from 64), lint and mypy clean.
  - A build of the real site (not in the snapshot): all 68 pages other than
    `404.html` have one canonical link; the 16 pages `shell` writes and
    `404.html` name the icon and carry the contact link; the 52 copied or
    report pages show the mark once, in their bar.

## Reviewer verdict, round 2

- Verdict: **accepted, round 2**.
- Findings: none. The resolved snapshot retains the canonical constants/tests alongside the identity constants/tests; the two features compose correctly.
- Validation: snapshot `tests/test_site.py`: **29 passed**. Independently built the synthetic fixture with both URL and contact set: a shell page has one canonical link before its title/icon link and the contact footer; the copied crash map has one canonical and one breadcrumb mark; 404 has the icon/contact and no canonical. All build link checks passed.
- Review confined to `/tmp/bsc-review/site-identity-r2/` and this handoff; no real records or generated site outputs inspected.
- Acceptance does not authorize a commit, push, merge or deployment.
