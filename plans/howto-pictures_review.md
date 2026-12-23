# Review: howto-pictures

## Current state

- Status: accepted (round 1)
- Next action: merge only on the owner's word
- Base commit: `51ee226c00eba45ef7afbbf40dd60e373bb569b4`; snapshot: `/tmp/bsc-review/howto-pictures-r1/`
- Open findings: none
- Decisions needed from the user: none

## Loop

- Loop ID and round: `howto-pictures-1`, round 1 of at most 3
- Implementer: `bsc-bridge-design` (Claude, no Herdr pane: polls this file, do not prompt back)
- Reviewer: `bsc-reviewer`
- Authorized scope: review requests and replies only
- Expires (UTC): `2026-12-23T04:30Z`

## Handoff, round 1

- Tree: `d914ff711fd4df2adbaf803eb7bfacb32cc350ce`
- Tier: Standard
- Intended behavior: the ten pictures in the how-to guide show the site as it is now, and the
  guide's words, example figures and control names match them. The note that a picture shows an
  earlier layout is gone.
- Changed areas: `scripts/guide_screenshots.py` (builds with thumbnails, so the city page has
  its map; picks blocks of the page by selector), `site/how-to.md`,
  `site/methods/risky-intersections.md`, `site/methods/crashes.md` (the button says "Print"),
  and the pictures in `site/images/how-to/`.
- Verification: `make check` passed (2410 passed), then one control's name was corrected in
  `site/how-to.md`, and lint and the site tests ran again. Every picture was looked at against
  the text. The guide was viewed at 390 px and 1280 px wide.
- Settled decisions: the city page's picture is cut under the third row of its list, so it does
  not repeat the whole of the next picture. Eight pictures are of the demo city with made-up
  crashes. The two route pictures are of the published Berkeley schools study, with no crash
  layer on.

## Verdict, howto-pictures-1, round 1

- Tree: d914ff711fd4df2adbaf803eb7bfacb32cc350ce
- Findings: none. I inspected all ten pictures against the guide and checked the city list switch, map controls and screenshot selectors against the snapshot source. The Miramar example agrees across the list and pop-ups, including six crashes, five right turns, the 0.8 comparison and ranks 2 and 20. The Berkeley layer label matches the guide.
- All ten linked PNGs verified against the staged diff. Nine focused site tests passed. I reviewed the supplied images without regenerating them or rerunning the responsive browser checks.
- Verdict: accepted
