# Review: site-canonical

## Current state

- Status: complete (accepted, round 1)
- Next action: commit when the user asks
- Base commit: `9eb633b`; snapshot: `/tmp/bsc-review/site-canonical-r1/`
- Open findings: none
- Decisions needed from the user: none

## Loop

- Loop ID and round: `site-canonical-1`, round 1 of at most 3
- Implementer (the reviewer replies to this name): `bsc-implementer` (Claude), pane `wF:p1`, worktree `/home/geoff/Projects/personal/bike-safety-ca-site-canonical`
- Reviewer: `bsc-reviewer` (Codex), pane `wF:p2`
- Authorized scope: review requests and replies only
- Expires (UTC): `2026-12-03T18:31:44Z` (sent `2026-12-03T17:31:44Z`)

## Handoff, round 1

- Tier: Small
- Intended behavior and acceptance criteria: the site is now served at more
  than one name (its own domain, the `www` name, and the project's
  `pages.dev` address), all with the same files. With `url:` set in
  `site/cities.yaml`, the build puts one
  `<link rel="canonical" href="...">` in the head of every HTML page it
  writes or copies, naming that page's address under `url`, so that search
  engines list one copy once the site may be indexed. Without `url` the
  build writes no such link, as before.
  - The address is the one Cloudflare Pages serves with status 200:
    `index.html` is `/`, `a/index.html` is `/a/`, and `a/b.html` is
    `/a/b` (Pages redirects the `.html` and `index.html` forms there).
  - The link is put straight after the first `<head>` tag, or after the
    first `<html>` tag on a page with no `<head>` tag (the hospital
    report pages `pdf.page` writes, which begin
    `<!doctype html><html lang="en"><meta charset="utf-8"><style>`). There
    an HTML parser still places it in the head.
  - `404.html` gets none: it is served at any address.
  - A page that already has a canonical link stops the build, as does a page
    with neither tag.
  - `url` must be `https://` and a host name, with no path and no closing
    `/`; anything else is refused when the config is loaded.
- Changed areas and affected consumers: `src/bike_safety_ca/site/build.py`
  (`Site.url`, `load`, `address`, `add_addresses`, one call at the end
  of `build` before `check`), `site/cities.yaml`
  (`url: https://bikesafetyca.org`), `tests/test_site.py`,
  `docs/guide.md` ("One address for each page").
- Verification (run by bsc-implementer):
  - `make check`: 779 passed, lint and mypy clean.
  - A build of the real site with this code (not in the snapshot): 68 pages
    each have exactly one canonical link, placed before any `<body>`,
    `<style>` or `<script>`; `404.html` has none.
  - Each of those 68 addresses was fetched from the published site and
    answered 200 directly, with no redirect.
- Settled decisions (do not re-report):
  - The link is added to the copied walkbike-routes maps and reports too,
    since they are pages of the site.
  - `check` skips links with a scheme, so the new absolute link is not
    checked as a file; the test checks its value.
  - The thumbnails are taken before the links are added; they do not change.
  - `public` and `url` are independent: the link is written while the
    site is still `noindex`.
- Known limitations and out of scope: redirecting `www` to the bare domain
  is a Cloudflare setting, not part of this change. The first `<head`
  match is taken as the page's head; a page with the text `<head>` in a
  comment before its real head is not handled.

## Finding ledger

| ID | Severity | Blocking | Location | Status | Evidence, fix commit, test |
| --- | --- | --- | --- | --- | --- |

## Reviewer verdict, round 1

- Verdict: **accepted, round 1**.
- Findings: none. Reviewed config handling, canonical path construction, insertion into explicit and implicit heads, copied-page coverage, duplicate rejection, and the root 404 exclusion. The final build pass includes copied maps and reports and runs before link checks.
- Validation: snapshot `tests/test_site.py`: **28 passed**. Independent synthetic probes confirmed insertion after an attributed uppercase HEAD tag and refusal when neither HEAD nor HTML exists.
- Review confined to `/tmp/bsc-review/site-canonical-r1/` and this handoff. No real records or generated site outputs inspected; live HTTP status checks remain the implementer's reported verification.
- Acceptance does not authorize a commit, push, merge or deployment.
