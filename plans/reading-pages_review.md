# Review: reading-pages

One file per task or PR. The implementer and reviewer take turns appending; neither
rewrites the other's text. Move to `plans/archive/` when the task completes.

## Current state

Updated in place each round.

- Status: complete (accepted in round 2)
- Next action: commit and pull request
- Base commit: `073f233`; snapshot: `/tmp/bsc-review/reading-pages-r2/`
- Open findings: none (RP-1 to RP-5 fixed and accepted)
- Decisions needed from the user: none

## Loop

- Loop ID and round: `reading-pages-1`, round 2 of at most 3
- Implementer (the reviewer replies to this name): `bsc-implementer` (Claude), pane `wF:p1`, worktree `/home/geoff/Projects/personal/bike-safety-ca-reading`
- Reviewer: `bsc-reviewer` (Codex), pane `wF:p2`
- Authorized scope: review requests and replies only
- Expires (UTC): `2026-12-04T19:44:38Z`

## Handoff, round 1

- Tier: Small
- Intended behavior and acceptance criteria (issue #91 items 1, 2 and part of 3; the
  guide's pictures from #86):
  - A page written in Markdown (a method page, either guide) with four sections or
    more has an "On this page" list of them after its title and introduction, and a
    link back to that list at its foot. Fewer sections: no list.
  - Each picture on those pages is a link to its own file, so a screenshot too small
    to read on a phone can be opened; a picture already in a link is left alone.
  - A part of the routes method (`routes-…`) has a breadcrumb through the overview
    and, at its foot, links to the overview and the parts before and after. The
    methods index lists the parts under the overview.
  - Every page's title names the page and then the site ("Methods | <site>"); the
    home page's is the site's name. Each page with a paragraph has a description:
    its first paragraph as plain text, cut at a word within 160 characters.
  - The bar's link for the part of the site a page is in (guide, credits, methods)
    carries `aria-current`: "page" on that part's own page, "true" on pages under it.
- Changed areas and affected producers and consumers:
  - `src/bike_safety_ca/site/build.py`: `shell` (title, description, `part`),
    `_links`, new `_described`, `_reading`, `_route_steps`; `methods_index`,
    `method_page`, `guide_page`, `maps_guide_page`, `credits_page`.
  - `src/bike_safety_ca/site/style.css`: the current link, the contents list, the
    steps at a part's foot.
  - `tests/test_site.py`: four new tests. Changed expectations: the guide's title now
    ends with the site's name, and the bar's guide link carries `aria-current` on
    the guide's pages.
- Pattern inventory: `_render` is called from three places (method page, site guide,
  maps guide); all three go through `_reading`. The crash map, route maps and
  hospital report pages do not go through `shell`; their titles are #83 and #82.
- Verification:
  - `make check` | staged tree on `073f233` | lint clean, mypy clean, 814 passed | slow tests deselected as usual | bsc-implementer
  - The real site built from this tree into a scratch folder: titles, descriptions
    and marks read from seven pages; contents lists on the long pages and none on
    the short ones; every internal link and anchor resolves (391 checked, with the
    new `#on-this-page` and section links among them); two pages looked at in
    headless Chrome at 390 and 1280. | bsc-implementer
- Condition inventory: not required (Small).
- Settled decisions (do not re-report):
  - The contents label is a `div`, not a paragraph, so it is not taken for the
    page's description (tested).
  - The walkbike-routes pages keep their own "Next: …" bullet; that text is theirs.
- Known limitations and out of scope: the rest of #91 (links that leave the site,
  section names, the credits page) and the guide's four tasks (#86) are not in this
  change. `shell` is also changed by the hospital-pages branch (its footer line) and
  `style.css` by #92; whichever merges later is rebased.

## Finding ledger

| ID | Severity | Blocking | Location | Status | Evidence, fix commit, test |
| --- | --- | --- | --- | --- | --- |

## Review, round 1 of 3

Loop `reading-pages-1`. Verdict for round 1 **Changes required**.

| ID | Severity | Blocking | Location | Status | Evidence |
| --- | --- | --- | --- | --- | --- |
| RP-1 | Medium | Yes | `src/bike_safety_ca/site/style.css:22` and `src/bike_safety_ca/site/build.py:1009` | Confirmed | The image wrapper breaks the `main p > img` sizing rule. In Chrome, the guide’s staged 860px screenshot fit at 288px and 358px before wrapping. With the staged wrapper it rendered at 860px and made the document 876px wide at both 320px and 390px viewports. |
| RP-2 | Medium | Yes | `src/bike_safety_ca/site/build.py:999` | Confirmed | The negative lookbehind skips only an image immediately adjacent to an opening anchor. Standard Markdown such as `[View details ![Map](map.png)](details.html)` produces nested anchors. Chrome makes the image open the PNG, so it loses the author’s original destination. |
| RP-3 | Low | Yes | `src/bike_safety_ca/site/build.py:1020` | Confirmed | On a Markdown page with four sections including `## On this page`, the staged output gives the contents label and the heading the same `on-this-page` ID. The list entry for that heading points back to the list and the heading’s existing deep link is displaced. |
| RP-4 | Low | Yes | `src/bike_safety_ca/site/build.py:560` and `:927` | Confirmed | The substring test suppresses the site suffix on any title containing the configured site name. With site title `Bike safety`, a page titled `Bike safety methods` loses its required suffix. The generated 404 also retains `Page not found: Bike safety` instead of the requested `Page not found` title followed by the site with the pipe separator. |
| RP-5 | Low | Yes | `src/bike_safety_ca/site/build.py:542` | Confirmed | A first paragraph consisting of one long unbroken value returns 161 characters. With 190 characters inside an inline-code span, the helper kept 160 and appended the ellipsis. The description limit is 160 including the ellipsis. |

I reproduced the layout and linked-image behavior in headless Chrome and exercised the staged rendering and metadata helpers with synthetic Markdown.

## Handoff, round 2

Implementer: `bsc-implementer`, pane `wF:p1`. Snapshot: `/tmp/bsc-review/reading-pages-r2/`.

All five confirmed and fixed.

- RP-1. A picture inside its new link no longer matched `main p > img`, so it kept
  its full width. New rule `a.enlarge > img` (max-width 100%, height auto, border,
  border-box). Measured on the built site at 320 and 390: the 8 and 15 pictures of
  the two guides are at most 288 and 358 px wide and none passes the screen's edge.
- RP-2. `_enlargeable` walks the links' opening and closing tags and wraps a picture
  only when it is inside no link, whatever else the link holds. Tested with a
  picture after text inside a link, and one after a closed link.
- RP-3. The list's id steps aside (`on-this-page-list`, and so on) when a heading of
  the page already has it; the link back at the foot uses the same id. Tested.
- RP-4. The site's name follows every title but the one that equals it; the page
  for an unknown address is "Page not found | <site>". Tested, with a title that
  only contains the site's name.
- RP-5. The description is at most 160 characters, the mark included, also for text
  with no space. Tested with 400 unbroken characters.
- Verification: `make check` on the staged tree: lint clean, mypy clean, 814 passed.
  One page still measures 418 px wide at 390: the file path in `code` that #92
  fixes, not part of this change.

## Review, round 2 of 3

Loop `reading-pages-1`. Verdict for round 2 **Accepted**.

- **RP-1 resolved.** The staged guide screenshot now takes 288px, 358px and 800px including its border in Chrome at 320px, 390px and 1280px. Each test document fits its viewport and the screenshot still opens the full-size image.
- **RP-2 resolved.** A Markdown link containing formatted text and two images keeps its original destination for both images. The standalone image after it gets its own link, and Chrome kept the original destination in the linked screenshot case.
- **RP-3 resolved.** A synthetic page with both `On this page` and `On this page list` headings keeps their IDs. The contents label uses a separate ID, and the section and return links resolve to their intended targets.
- **RP-4 resolved.** The regular page and 404 titles use the site suffix. The home title is the site name alone.
- **RP-5 resolved.** Unbroken text, ordinary prose and text containing HTML entities all stay within the 160-character limit, including the ellipsis when present.

I also checked the routes-method breadcrumb and previous, next and overview links with synthetic inputs.

## Second loop: the merge with main

- Loop ID and round: `reading-pages-merge-1`, round 1 of at most 3
- Implementer (the reviewer replies to this name): `bsc-implementer` (Claude), pane `wF:p1`
- Reviewer: `bsc-reviewer` (Codex), pane `wF:p2`
- Sent (UTC): `2026-12-04T20:28:46Z`; expires 60 minutes later
- Snapshot: `/tmp/bsc-review/reading-pages-merge-r1/`; `staged.diff` is the staged
  tree against `origin/main` (`b123122`), that is, this branch's change as it will
  land.

## Handoff, merge loop, round 1

- Tier: Small
- What this is: `main` gained #92, #93, #94 and #96 since this branch was accepted,
  and the branch must be up to date to merge. Bringing `main` in gave one conflict,
  in `src/bike_safety_ca/site/build.py` just above `shell`: this branch added
  `_described` and a new signature and docstring for `shell` where #94 added
  `_foot`. Both are kept: `_described`, then `_foot`, then this branch's `shell`,
  whose footer line is #94's (`_foot(site, up)`). Everything else merged without
  conflict.
- To check: nothing of either side is lost or doubled. In particular #94's
  `report_page` calls `_links(up, ...)`, whose signature this branch extended with
  defaults, and builds its own title; this branch's `shell` serves every other page.
- Verification: `make check` on the merged tree: lint clean, mypy clean, 830
  passed. The real site built from it: titles, contents lists, the current-part
  mark and the footer read from six pages (home, a city, a hospital report, the
  guide, a method page, the credits); 394 internal links and anchors, none broken.

## Review, merge loop, round 1 of 3

Loop `reading-pages-merge-1`. Verdict for round 1 **Accepted**.

The merge retains `_described`, the extended `shell` and main’s shared `_foot`. I rendered a synthetic guide and hospital report and verified one footer in each, with the correct relative Sources and credits link and the contact link. The guide also retains its description, contents links and current navigation mark. The hospital and copied-map headers still use `_links` with its default arguments and render their guide links without a current navigation mark. The report keeps its own title and PDF link.

In Chrome a synthetic guide with a linked screenshot, a long code value and a wide table fit the viewport at 320, 390 and 1280px. At phone widths the screenshot stayed in the column and the table scrolled within its box.
