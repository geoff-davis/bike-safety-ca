# Review: guide-pictures

## Current state

- Status: complete (accepted, round 1)
- Next action: none; committed and pushed at the user's word
- Base commit: `89c108b`; snapshot: `/tmp/bsc-review/guide-pictures-r1/`
- Open findings: none
- Decisions needed from the user: none

## Loop

- Loop ID and round: `guide-pictures-1`, round 1 of at most 3
- Implementer (the reviewer replies to this name): `bsc-implementer` (Claude), pane `wF:p1`, worktree `/home/geoff/Projects/personal/bike-safety-ca-unusual`
- Reviewer: `bsc-reviewer` (Codex), pane `wF:p2`
- Authorized scope: review requests and replies only
- Expires (UTC): `2026-12-04T01:48:14Z`

## Handoff, round 1

- Tier: Standard
- Intended behavior and acceptance criteria:
  - `site/build.py`: a site whose config folder has an `images/` folder
    (`Site.images`, set by `load`) gets its picture files (`PICTURES`:
    `.png`, `.jpg`, `.jpeg`, `.svg`, `.webp`, any depth) copied to the same
    paths under `images/` in the built site; other files in the folder are
    left behind. A page one folder down (the guide, a methods page) names a
    picture `../images/...`. The existing link check (`check`, `LINK` covers
    `src`) already fails the build when a page names a picture that is not
    there; the new test pins that.
  - `site/style.css`: `main p > img` keeps a picture in a Markdown page
    inside the column.
  - `scripts/guide_screenshots.py` (new, not part of the package or the
    tests; needs Chrome): builds the demo city (made-up crashes) in a
    temporary folder with the package's own commands, builds a one-city
    site from it, and photographs the city page and the crash map into
    `site/images/how-to/`. It refuses to photograph a crash map that does
    not say its crashes are made up, and the pictures of the city page carry
    a line saying so. It picks the guide's example corner from the corners
    the page lists as having unusually many crashes: the one where the most
    crashes share a collision pattern.
  - `Makefile`: lint and format cover `scripts`.
  - `site/how-to.md` (exempt, in the snapshot for context): rewritten so
    each part opens with the idea, then a picture, then the steps and what
    the picture shows; controls in bold; short caveats. `docs/guide.md`
    (exempt) describes the pictures folder and the script.
- Changed areas and affected producers and consumers:
  - `build()` is the only producer; nothing else reads `Site.images`. A
    site with no `images/` folder builds as before.
- Pattern inventory (class-level fixes): not a class-level fix.
- Verification:

  | Command | Revision | Result | Skips | Run by |
  | --- | --- | --- | --- | --- |
  | `make check` | staged tree on `89c108b` | 792 passed, coverage 93% | slow tests deselected | implementer |
  | `uv run --locked python scripts/guide_screenshots.py` | same | seven pictures written, each looked at | none | implementer |
  | site built from `site/cities.yaml`, guide page photographed and read | same | seven pictures shown inside the column | thumbnails off | implementer |

- Condition inventory:

  | Condition | Test or probe | Caught / survived / not exercised | Note |
  | --- | --- | --- | --- |
  | A picture under `images/` is copied to the same path | `test_the_pictures_a_page_shows_are_copied_with_the_site` | caught | |
  | A file that is not a picture is left behind | same test | caught | |
  | A page naming a missing picture stops the build | same test | caught | by the existing link check |
  | No `images/` folder: nothing copied, build as before | every other site test | caught | |
  | The script's own code paths | not exercised by tests | | run by hand; needs Chrome |

- Settled decisions (do not re-report):
  - The pictures are of the demo city (real streets, made-up crashes), as
    the walkbike-routes guide's are of its made-up town. No picture is made
    from a real crash record.
  - The script lives in `scripts/`, as walkbike-routes' own does, and is
    outside the type check and the coverage figure.
  - The guide's wording is the user's to settle.
- Known limitations and out of scope:
  - The window height for the picture of the crash map's bars (`BARS`) is a
    fixed number of pixels; a change to the map's bars needs it changed.
  - The route maps' guide is not on the site yet; the guide links to its
    copy on GitHub.

## Finding ledger

| ID | Severity | Blocking | Location | Status | Evidence, fix commit, test |
| --- | --- | --- | --- | --- | --- |

## Reviewer verdict, round 1

- Verdict: **accepted, round 1**.
- Findings: none. Reviewed optional images-folder discovery, recursive picture-only copying with preserved relative paths, link-check integration, Markdown image styling, script command/output paths, synthetic-data safeguards and example selection. The Makefile includes the new script directory in lint/format targets.
- Validation: snapshot `tests/test_site.py`: **38 passed**. Inspected all seven staged screenshots: each carries its made-up-data label, and the example corner's counts/pattern agree with the guide's illustrated explanation. Independent synthetic helper probes verified selection of the strongest repeated pattern among listed corners and temporary screenshot-copy cleanup on both success and browser failure.
- The full demo/Chrome regeneration was not rerun; that remains the implementer's reported verification. Guide wording remains the user's decision.
- Review confined to `/tmp/bsc-review/guide-pictures-r1/` and this handoff, with temporary synthetic helper inputs only. No real crash records or external generated outputs inspected.
- Acceptance does not authorize a commit, push, merge or deployment.
