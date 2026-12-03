# Review: site-publish

## Current state

- Status: complete (all three loops accepted in round 1)
- Next action: none; merging the pull request waits for the user
- Base commit: `933fe0c`, merging `549b961`; snapshot: `/tmp/bsc-review/site-publish-merge-r1/`
- Open findings: none
- Decisions needed from the user: none

## Loop

- Loop ID and round: `site-publish-1`, round 1 of at most 3
- Implementer (the reviewer replies to this name): `bsc-implementer` (Claude), pane `wF:p1`, worktree `/home/geoff/Projects/personal/bike-safety-ca-site-publish`
- Reviewer: `bsc-reviewer` (Codex), pane `wF:p2`
- Authorized scope: review requests and replies only
- Expires (UTC): `2026-12-03T15:37:47Z` (sent `2026-12-03T14:37:47Z`)

## Handoff, round 1

- Tier: Small
- Intended behavior and acceptance criteria:
  - Until `site/cities.yaml` says `public: true` (default false; anything but
    a boolean is refused), the site build writes `_headers` at the site root
    holding one Cloudflare Pages rule, `X-Robots-Tag: noindex` for `/*`.
    With `public: true` no `_headers` is written.
  - The build writes `404.html` at the root, through the same `shell` as the
    other pages, with `<base href="/">` first in `<head>` so its links work
    at whatever address the host serves it. It is in the list of pages
    written, so `check` covers its links.
  - `check` resolves a page's links from the site root when the page carries
    that exact `<base>` tag, and does not read the tag's own `href` as a link.
    Every other page is checked as before.
  - `make site` builds; `make preview PROJECT=x` and `make publish PROJECT=x`
    refuse without `PROJECT`, rebuild (so a failing check stops the upload),
    then run `wrangler pages deploy` with the branch named (`preview`, `main`).
- Changed areas and affected producers and consumers:
  `src/bike_safety_ca/site/build.py` (`Site.public`, `load`, `missing_page`,
  `build`, `check`, `main`), `tests/test_site.py`, `Makefile`,
  `site/cities.yaml`, `docs/guide.md`, `plans/site.md`.
- Pattern inventory (class-level fixes): none.
- Verification: `make check` | staged tree on `51d8205` | 770 passed, lint and
  mypy clean | slow tests deselected as usual | bsc-implementer. A real build
  with `--no-thumbnails` into a scratch folder wrote 12 pages, `_headers`
  and `404.html`, and passed the build's checks.
- Condition inventory:

  | Condition | Test or probe | Caught / survived / not exercised | Note |
  | --- | --- | --- | --- |
  | not public: `_headers` written | `test_search_engines_are_kept_out_until_the_site_is_public` | caught | exact file text |
  | public: no `_headers` | same test | caught | |
  | `public` not a boolean | same test | caught | |
  | `404.html` links from the root | `test_the_page_for_a_missing_address_links_from_the_site_s_root` | caught | |
  | `check` on a page with the base tag | every build in the tests (the build fails its check otherwise) | caught | failed before the `check` change |
  | make targets | `make preview` with no PROJECT exits 2; `make -n publish PROJECT=x` read by eye | not exercised by tests | no upload was made |

- Settled decisions (do not re-report):
  - No `robots.txt`: blocking crawling would hide the `noindex` header from
    crawlers. The header alone is the mechanism.
  - Two expected values in `test_the_site_has_a_page_per_city_and_copies_only_named_files`
    changed: the file set gains `_headers` and `404.html`, and the page count
    goes from 7 to 8, because the build now writes those.
  - The site is uploaded from a laptop, never CI; the Cloudflare facts in the
    docs (preview addresses get noindex, no `404.html` means the home page is
    served, `--production-branch`) were read from Cloudflare's documentation on
    2026-12-03.
  - `npx wrangler@4` is a major-version pin, overridable with `WRANGLER=`.
- Known limitations and out of scope: nothing is deployed; no Cloudflare
  account or project exists yet. The marker file `.bike-safety-site` is in the
  built folder as before.

## Finding ledger

| ID | Severity | Blocking | Location | Status | Evidence, fix commit, test |
| --- | --- | --- | --- | --- | --- |

## Reviewer verdict, round 1

- Verdict: **accepted, round 1**.
- Findings: none. The default/private header, boolean validation, public rebuild cleanup, root-based 404 links, and link-check adjustment match the stated acceptance criteria. The Make recipes gate deployment on the rebuild and explicitly select preview/main.
- Validation: snapshot `tests/test_site.py`: **19 passed**. `make preview` without PROJECT refused with exit 2. A publish dry run showed the rebuild followed by the explicitly named main deployment. With the recursive build replaced by `false` and deployment by an echo stub, preview stopped at the failed build and never reached deployment. No upload or real-output access performed.
- Review confined to `/tmp/bsc-review/site-publish-r1/` and this handoff. Hosted Cloudflare behavior was not independently exercised; those documentation checks remain the implementer's reported verification.
- Acceptance does not authorize a commit, push, merge or deployment.

## Second loop: `site-publish-2`, round 1 of at most 3

- Implementer (the reviewer replies to this name): `bsc-implementer` (Claude), pane `wF:p1`, worktree `/home/geoff/Projects/personal/bike-safety-ca-site-publish`
- Reviewer: `bsc-reviewer` (Codex), pane `wF:p2`
- Expires (UTC): `2026-12-03T16:21:32Z` (sent `2026-12-03T15:21:32Z`)
- Base commit: `1a92a1c` (the first loop's change, committed and pushed at the
  user's request); snapshot: `/tmp/bsc-review/site-publish-ignore-r1/`

### Handoff

- Tier: Small
- Intended behavior and acceptance criteria: `.gitignore` gains `.wrangler/`,
  the cache folder `wrangler pages deploy` leaves in the directory it is run
  from, so `make preview` and `make publish` leave the checkout clean.
- Changed areas: `.gitignore` (the only file needing review). `docs/guide.md`
  and `plans/site.md` also change (exempt): the project is created with
  `--force`, and the first preview upload is recorded.
- Verification: after a real `wrangler pages deploy` from the main checkout,
  `git status` showed `?? .wrangler/` and nothing else; with the new line,
  `git check-ignore .wrangler/` in the worktree names the rule. No Python
  changed, so `make check` was not rerun.
- Settled decisions (do not re-report): the user chose classic Pages over
  Workers and asked for the project and the preview upload; both were done.
- Known limitations and out of scope: the marker file `.bike-safety-site` is
  served by the host (it holds one line naming the build command).

### Reviewer verdict: second loop `site-publish-2`, round 1

- Verdict: **accepted, round 1 of site-publish-2**.
- Findings: none. The `.wrangler/` directory rule matches the stated cache-ignore purpose.
- Validation: used the snapshot's `.gitignore` in a temporary synthetic Git repository; `git check-ignore` confirmed root and nested `.wrangler` cache files are ignored, while `.wrangler.toml` remains visible. No Python tests needed for this ignore-only change.
- Review scope was `.gitignore`; exempt documentation was not substantively reviewed. No real records or generated site outputs inspected.
- Acceptance does not authorize a commit, push, merge or deployment.

## Third loop: `site-publish-3`, round 1 of at most 3

- Implementer (the reviewer replies to this name): `bsc-implementer` (Claude), pane `wF:p1`, worktree `/home/geoff/Projects/personal/bike-safety-ca-site-publish`
- Reviewer: `bsc-reviewer` (Codex), pane `wF:p2`
- Expires (UTC): `2026-12-03T16:37:10Z` (sent `2026-12-03T15:37:10Z`)
- Base: branch head `933fe0c`, with `origin/main` at `549b961` (#59 and #60)
  merged in and not yet committed. Snapshot:
  `/tmp/bsc-review/site-publish-merge-r1/`. `staged.diff` is the staged tree
  against `origin/main`, so it shows this branch's whole change as it will
  land; `branch-side.diff` is the two conflicted files against the branch
  head `933fe0c`, so it shows what main brings into them.

### Handoff

- Tier: Small
- Intended behavior and acceptance criteria: the merge keeps both sides.
  - `Site` has both `public` (this branch) and `methods` (#60), and `load`
    passes both.
  - `build` writes the methods pages (#60), then `404.html` and, when not
    public, `_headers` (this branch).
  - In `test_the_site_has_a_page_per_city_and_copies_only_named_files` the
    page count is 9: main's 8 (the methods index joined the seven) plus
    `404.html`. Both sides had written 8 for different reasons.
- Changed areas: the three conflict hunks in `src/bike_safety_ca/site/build.py`
  and `tests/test_site.py`. Everything else merged without conflict.
- Verification: `make check` on the merged tree: 772 passed, lint and mypy
  clean. The "page not found" page goes through `shell`, which since #60
  links the methods index; the build's link check covers that link in every
  test build.
- Settled decisions (do not re-report): as in the first two loops.
- Known limitations and out of scope: no upload was made from the merged tree.

### Reviewer verdict: third loop `site-publish-3`, round 1

- Verdict: **accepted, round 1 of site-publish-3**.
- Findings: none. Reviewed both `staged.diff` against main and `branch-side.diff` against the branch head. The resolved tree retains both `public` and `methods` in `Site` and `load`, builds the methods index/pages alongside 404 and conditional headers, and correctly expects nine fixture pages. No conflict markers remain in the two resolved files.
- Validation: merged snapshot `tests/test_site.py`: **21 passed**, including methods rendering/links, private/public headers and 404 handling. The build's link checks also cover the 404 page's Methods link.
- Review confined to `/tmp/bsc-review/site-publish-merge-r1/` and this handoff. No real records or generated site outputs inspected; no upload performed.
- Acceptance does not authorize a commit, push, merge or deployment.
