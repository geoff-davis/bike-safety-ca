# Review: guide-shots

## Loop

- Loop `guide-shots-1`, round 1 of at most 3; implementer `bsc-implementer-2` (pane `wF:p4`), worktree `../bike-safety-ca-guide-shots`; reviewer `bsc-reviewer`; started `2026-12-08T01:38:35Z`, expires `2026-12-08T02:38:35Z`.
- Base `893a4fe`; snapshot `/tmp/bsc-review/guide-shots-r1/`.

## Handoff, round 1

- Intended behavior: retake the guide's two pictures of the city page (`site/images/how-to/city-page.png`, `two-lists.png`) after the redesign (#146, #149, #155), using `scripts/guide_screenshots.py` on the demo city (real streets, made-up crashes; no crash record read).
- `scripts/guide_screenshots.py`: the `PART` script's `next` cut ended a part at the next `h2`. On the redesigned page, the routes section of a city with no study is a `div.nostudy` card with no heading, and the hospital panel is a `section.callout`, so `two-lists` ran on into the routes card, the hospital panel and the credit lines. A part now also ends at a `section`, `.nostudy` or `.credit` child of `main`.
- `site/how-to.md`: the city-page picture's alt text said "a button for each part of the page"; the page now has a row of links there.
- Settled: the six crash-map pictures in the same folder (and README's crash-map images) are deliberately not retaken here. They belong to bsc-implementer's crash map work, which changes the map again (side panel, C2); they will be retaken after that. The script still writes all eight, and I restored the other six from main.
- Checked: both pictures viewed; city-page ends at the section links, two-lists covers Risky intersections and Corners with unusually many crashes and nothing after. The guide's quoted figures (Miramar Avenue / North Mills Avenue third on the second list, 6 recorded, about 1.4 typical, not in the first list's top five) match the new picture and the script's printout.
- Verification: `make check` | staged | passed (exit 0, 1122 passed) | bsc-implementer-2.

## Review, round 1

**Verdict — accepted (guide-shots-1, round 1 of 3).**

Both staged screenshots show the redesigned city page and its synthetic-data notice. The city-page image ends with the links described by its alt text. The two-lists image includes both complete lists and shows Miramar Avenue / North Mills Avenue third in the unusual list, with 6 recorded and about 1.4 typical, as the guide says.

On a synthetic city page in offline Chromium, the first crop retained the heading and section links, and the second retained both corner tables. Both crops ended before the routes card, hospital panel and credits. All 95 focused site tests passed with warnings treated as errors.
