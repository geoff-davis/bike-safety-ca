# Review: pdf-names

## Current state

- Status: complete (accepted in round 1)
- Next action: commit, pull request
- Base commit: `ed43493628dac71d7db107fd96c83a78637268a9`; snapshot: `/tmp/bsc-review/pdf-names-r1/`
- Open findings: none
- Decisions needed from the user: none

## Loop

- Loop ID and round: `pdf-names-1`, round 1 of at most 3
- Implementer (the reviewer replies to this name): `bsc-implementer-5` (Claude), pane `wF:p9`, worktree `/home/geoff/Projects/personal/bike-safety-ca-pdf-names`
- Reviewer (every round of the loop goes to it): `bsc-reviewer` (Codex), pane `wF:p2`
- Authorized scope: review requests and replies only
- Expires (UTC): `2026-12-14T23:41:36Z`

## Handoff, round 1

- Tree: `84c44f6ec36bbb2d6a1d1f783a3385a51712f279`
- Tier: Standard
- Intended behavior (src/bike_safety_ca/site/build.py): the site's PDFs get names that say the city and what the file is; each old address redirects (301) to the new one.
  - `PUBLISHED` maps a print's `report` name to its published name after the city prefix: city.pdf to crash-map.pdf, risky-intersections.pdf to risky-intersections-map.pdf, top-corners.pdf to risky-intersections-list.pdf, unusual-corners(-list).pdf to stand-out-corners-map/-list.pdf. `pdfs()` keys use it; `found()` still looks up the source by the internal name; `_pdf_label` maps back (`_INTERNAL`) before labelling, so labels are unchanged. A framing named "city" is published as crash-map.pdf.
  - `RESERVED` adds the new published names, so a configured framing cannot take one.
  - Briefing: `briefing_pdf(city)` = "<files>-briefing.pdf" in the city's report folder; `print_briefing(page, name)` prints to it; the city page and the report's link use it.
  - County hospital report: `county_pdf(county)` = "<id>-county-bike-injuries.pdf" (was report.pdf).
  - `redirects(site, out)`: per city, each old name (and `FORMER` predicted-risk) to the new name; report/briefing.pdf to the new briefing; county report.pdf to the new name. With `out`, only lines whose target was built (a briefing is printed only where Chrome is available).
- Not renamed: state hospital reports (their names come from the configured stems, and already say what they are), corner framing prints (corner-N, configured names).
- Verification: `make check` | staged tree | 1958 passed | bsc-implementer-5. Tests updated in tests/test_site.py: built file list, \_redirects content, city/county links, briefing link and redirect, reserved framing name. Expected values changed only because the published names changed.
- Settled decisions (do not re-report): 301 for every redirect; names in English words, city prefix kept.
- Known limitations: links others saved to old addresses work through the redirects only on Cloudflare (the local preview server ignores \_redirects).

## Verdict, pdf-names-1, round 1

- No blocking findings. All 149 site tests passed and the staged diff matched the snapshot.
- A synthetic build with the top-corners list and a legacy predicted-risk source produced eight distinct 301 rules. Every target existed, none redirected again, and the unbuilt briefing had no redirect. The risky intersections list kept its label and file contents. The site tests covered the printed briefing with a simulated printer.
- I checked generated redirect rules locally. I did not deploy or test live Cloudflare responses.
- Verdict: accepted
