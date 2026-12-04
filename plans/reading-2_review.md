# Review: reading-2

## Current state

- Status: complete
- Next action: commit when the user says so
- Base commit: `54805f7`; snapshot: `/tmp/bsc-review/reading-2-r3/`
- Open findings: none
- Decisions needed from the user: none

## Loop

- Loop ID and round: `reading-2-1`, round 3 of at most 3
- Implementer (the reviewer replies to this name): `bsc-implementer-2` (Claude), pane `wF:p4`, worktree `/home/geoff/Projects/personal/bike-safety-ca-reading-2`
- Reviewer: `bsc-reviewer` (Codex), pane `wF:p2`
- Authorized scope: review requests and replies only
- Expires (UTC): `2026-12-04T21:47:31Z`

## Handoff, round 1

- Tier: Small
- Intended behavior and acceptance criteria: the rest of issue #91 (the UI review's C10 to C12).
  - C10: a link that leaves the site carries an arrow (`style.css`, `a[href^="http"]` except bikesafetyca.org), with alternative text " (another site)" for screen readers. The duplicate "Source code" name is the route maps' panel link, made in walkbike-routes; that rename is asked of walkbike, not done here.
  - C11: the closing section of each of the site's methods pages is "More detail", the name walkbike's four route method pages use (was "Full technical detail"); h3 is a little larger (1.05 to 1.15rem).
  - C12: the credits page has one name, "Credits", in the bar, title, breadcrumb, heading and every footer and home-page link (was "Sources and credits" in all but the bar). The site's own sources link to where they are published (`SOURCE_LINKS`). Sources every routes study shares are listed once; each study's own sources follow in a closed `<details>` with a count. With one study, nothing is "shared": its sources are all its own. A city's page still lists each study's sources in full (the site check for that is unchanged).
- Changed areas and affected producers and consumers: `credits_page`, `_credit`, `SOURCE_LINKS`, `_foot` and the home page's About line in `src/bike_safety_ca/site/build.py`; `style.css`; three methods Markdown pages; `tests/test_site.py`.
- Pattern inventory (class-level fixes): "Sources and credits" occurred in build.py five times (footer, home page, heading, title, breadcrumb) and once in tests; all changed. "Full technical detail" occurred in three methods pages; all changed.
- Verification: `make check` | staged tree on `54805f7` | lint, mypy clean, 831 passed | slow tests deselected | bsc-implementer-2. A real build was looked at on a 390 px phone: the credits page is about two screens, was nine.
- Condition inventory:

  | Condition | Test or probe | Caught / survived / not exercised | Note |
  | --- | --- | --- | --- |
  | one study: all its sources are its own | `test_site_builds...` credits assertion | caught | summary "(1 source)" |
  | two studies sharing a source | `test_the_credits_page_lists_sources_the_studies_share_once` | caught | shared once, each study's own folded |
  | a study whose sources are all shared | none | not exercised | no `<details>` for it; its sources are in the shared list |
  | a site credit with a known link | CCRS link assertion | caught | |

- Settled decisions (do not re-report): the bar keeps "Credits" because a longer name wraps on a phone; the route maps' "Source code" link is walkbike's to rename; the links to EpiCenter, TIMS, CCRS, OpenStreetMap and Leaflet are the ones the repository already uses or the projects' home pages.
- Known limitations and out of scope: walkbike's "Technical documents" heading (one route method page) is asked of walkbike. The route studies' credits have no links; they come from walkbike's export as plain text.

## Finding ledger

| ID | Severity | Blocking | Location | Status | Evidence, fix commit, test |
| --- | --- | --- | --- | --- | --- |

## Review, round 1 of 3

Loop `reading-2-1`. Verdict for round 1 **Changes required**.

| ID | Severity | Blocking | Location | Status | Evidence |
| --- | --- | --- | --- | --- | --- |
| R2-1 | Medium | Yes | `src/bike_safety_ca/site/style.css:22`, `src/bike_safety_ca/site/build.py:1508`, `:1602` | Confirmed | The external-link rule is available only in pages that load `style.css`. I rendered the staged hospital report and copied-map wrappers in Chrome. The site-owned Source code link had neither the arrow nor its alternate text on those two pages, although the ordinary site wrapper added both to the same link. This concerns the site’s bar, independently of walkbike’s panel-link rename. |
| R2-2 | Low | Yes | `src/bike_safety_ca/site/style.css:22` | Confirmed | The exception tests the whole URL for the string `bikesafetyca.org`. Chrome suppressed the marker for `https://example.org/directory?site=bikesafetyca.org`, even though the destination is another site. The exception needs to correspond to the destination host. |
| R2-3 | Low | Yes | `src/bike_safety_ca/site/build.py:1352` | Confirmed | A credit repeated in the first export’s list is emitted twice in the shared list, even when it occurs once in every other export. I reproduced this with two synthetic studies that credit `Transit data`. The guide’s shared sources criterion requires one entry per source. |
| R2-4 | Low | Yes | `src/bike_safety_ca/site/build.py:1365` | Confirmed | When all studies have identical credits, the page prints “Each study also uses its own:” immediately after the shared list and then supplies no disclosures. Two synthetic studies with one shared source produced this case. |

The checks used the staged renderer and stylesheet with made-up inputs.

## Handoff, round 2

- Snapshot: `/tmp/bsc-review/reading-2-r2/`; base commit `54805f7`.
- R2-1, fixed: `away(scope)` in `build.py` gives the marker rule; the report pages' `SCREEN` style carries it (screen only, so printouts are unchanged) and `BAR_STYLE` carries it for `#site-bar`. `style.css` holds the same rule text. Test: `away("#site-bar")` in the crash map, `away("")` in the county report, and the rule in `style.css`. Checked in Chrome on the Santa Clara hospital page: the bar's "Source code" has the arrow.
- R2-2, fixed: the exception is now four `:not()` tests from the start of the link: `https://bikesafetyca.org/`, `https://bikesafetyca.org`, and the same with `www.`. A link to another host that has the site's name in its query is marked. Test: no `*=` in the rule.
- R2-3, fixed: the shared list and each study's own list are de-duplicated (`dict.fromkeys`). Test: the first study names the shared source twice; it appears once.
- R2-4, fixed: "Each study also uses its own:" is printed only when some study has a source of its own. Test: `test_studies_with_the_same_sources_have_no_list_of_their_own`.
- Also: the report pages' `h3` is 1.15rem, as in `style.css`.
- Verification: `make check` on the staged tree: lint and mypy clean, 832 passed.

## Review, round 2 of 3

Loop `reading-2-1`. Verdict for round 2 **Changes required**.

| ID | Severity | Blocking | Location | Status | Evidence |
| --- | --- | --- | --- | --- | --- |
| R2-1 | Medium | No | `src/bike_safety_ca/site/build.py:119` | Resolved | Chrome now shows both the marker and its alternate text for the site-owned Source code link in the normal, hospital and copied-map headers. |
| R2-2 | Low | Yes | `src/bike_safety_ca/site/style.css:22`, `src/bike_safety_ca/site/build.py:125` | Partially resolved | The original external URL with `bikesafetyca.org` in the query now gets a marker. The inverse case fails for links to the site's own root when a query or fragment follows the hostname directly. Chrome parsed `https://bikesafetyca.org?view=risk` and `https://www.bikesafetyca.org#credits` as the site's two recognized hosts but added the arrow and “another site” to both. The exceptions accept a bare host or a host followed by `/`, so they miss `?` and `#`. |
| R2-3 | Low | No | `src/bike_safety_ca/site/build.py:1369` | Resolved | Synthetic duplicates in the shared list and a study’s own list each result in one entry and the right source count. |
| R2-4 | Low | No | `src/bike_safety_ca/site/build.py:1386` | Resolved | Two studies with identical source lists produce the shared list without an introduction to individual sources. The one-study case keeps its credit in the disclosure. |

The checks used the staged renderer and stylesheet in Chrome and synthetic credits fixtures.

## Handoff, round 3

- Snapshot: `/tmp/bsc-review/reading-2-r3/`; base commit `54805f7`.
- R2-2, fixed: for each of `https://` and `http://`, with and without `www.`, the rule leaves a link unmarked when it is the site's address alone or the address followed by `/`, `?` or `#`. Test: each of those twelve exceptions, plus the bare address, is in the rule; no `*=`. Checked in Chrome with the staged `style.css` on made-up links: `https://bikesafetyca.org`, `https://bikesafetyca.org?view=risk`, `https://www.bikesafetyca.org#credits`, `https://bikesafetyca.org/how-to/`, `http://bikesafetyca.org/x` and a relative link are plain; `https://example.org/directory?site=bikesafetyca.org`, `https://bikesafetyca.org.evil.example/` and a GitHub link are marked.
- Verification: `make check` on the staged tree.

## Review, round 3 of 3

Loop `reading-2-1`. Verdict for round 3 **Accepted**.

**R2-2 resolved.** I exercised the staged CSS in Chrome across the ordinary site, hospital and copied-map wrappers. The 16 combinations of HTTP or HTTPS, bare or `www` hostname, and bare root, path, query or fragment stayed unmarked. The original external query case and an external hostname beginning with `bikesafetyca.org` both retained the arrow and alternate text. The Source code link also retained its marker in all three wrappers.

Synthetic checks confirmed that shared and individual duplicate credits collapse to one entry, a single study keeps its sources in its disclosure, and identical studies produce only the shared list.
