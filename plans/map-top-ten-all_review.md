# Review: the crash map opens on the top 10

- Loop: map-top-ten-all-1 (round 1 was sent as map-top-ten-1). Limits: 3 rounds, 60 minutes, expires 2026-12-31T04:27:04Z.
- Implementer: `bsc-implementer-3` (pane wF:p9). Reviewer: `bsc-reviewer`.
- Base: `fb55fb7` (origin/main). Branch: `map-top-ten`.

## Round 1

Snapshot: `/tmp/bsc-review/map-top-ten-r1/`

Tree: 20fd82cb02b04d895ed094265a20fcf2f190729e

### What it is for

Risky and Stand-out, for biking and walking and at every width, open on the first 10 corners of their list. One press
draws all of them and opens the list; one press goes back. Geoff asked for this on 2026-12-30.

- The code that did this on phones for the Finnish maps (`calm`, `FEWN`, `few`, `trim`, `reach`) is now every
  map's. The marks around it (`/*?calm*/`) are gone; thinning the recorded crashes on a phone stays `calm` only.
  The two buttons over the map are gone. In their place: a button under the short list, above the long one, and one
  line in the Layers menu (`fewLine`).
- Check marks, dashed rings and diamonds are drawn at the first 10 alone until all are asked for, and their labels say
  how many of how many (`atFirst`, `countOf`). In Risky, a stand-out corner ringed from Layers keeps its check mark.
- The panel, the line over the map, the key and paper say how many of how many (`things`, `shownNote`).
- `all=1` in the address goes to the other map of the pair too (`bwHref`).
- Pages whose words or pictures are of every corner ask for all: the site's "See all N on the map" links
  (`_draw_all`), the printed PDFs of the views, the shared picture, the thumbnail of changed corners.

### Settled

- From the neighborhood view in, every corner is drawn whatever the choice, as before on the Finnish maps.
- The Risky list ends at 20 and the Stand-out list at 50; the button says so where the map has more.
- With 10 corners or fewer there is no button. A report's picture (`REPORT_MARKS`) draws its own places as before.
- Paper draws what the screen does (before, all).
- A deck's pictures of the two views show the top 10, as the links on them open.
- The new Finnish words have not been read by a Finnish speaker.
- In the print of a long list, "and 40 more, on the map" counts to the 50 the list can hold. It was so before.

### Checks

- `make check`: 3738 passed, 1 skipped.
- In Chrome, on trial pages of San Francisco, Oakland and Los Altos, both modes, both views, at 390, 820 and 1280 px:
  10 circles and 10 rows at first, all of them after one press, no sideways scroll, no script error.
- Also at 390 and 1280 px: a shared link to a corner outside the 10 (zoomed out: 11 circles, its pop-up open), a
  shared link to a crash, and the page laid out for print, short and with all.

## Verdict, map-top-ten-1, round 1

- Reviewer: bsc-reviewer
- Tree: 20fd82cb02b04d895ed094265a20fcf2f190729e
- MTT-03 (confirmed, blocking) in `src/bike_safety_ca/report/movement_map.html:806,2295–2303,2488–2500`. Open `?view=risk` or `?view=unusual` without a hash or all=1, zoom to 16 with twelve nearby corners in view, then print. In both views my synthetic Node probe counted 12 circles on screen, 10 in print, and 12 again after printing. The print refit uses the first ten points and caps zoom at 14. At that zoom `few()` becomes true and removes the remaining circles. A neighborhood print can therefore omit the very corner the reader zoomed in to see. Preserve the screen's effective selection across print layout and use it for the framing, marks and labels. Exercise `toPrint()` and `fromPrint()` with a fitBounds stub that honors maxZoom. Merely setting inPrint misses the transition.
- Verified the tree, the image blob and the reverse patch for the text files. The five affected test files passed, including a separate run of 50 focused tests. I used synthetic maps and did not repeat the browser checks.
- Verdict: changes required

## Round 2

Snapshot: `/tmp/bsc-review/map-top-ten-all-r2/`

Tree: 34d75f6f205c935a5dc71fe252330ec59b9ec953

- This record has its own file now. Round 1 was appended by mistake to the older loop's `plans/map-top-ten_review.md`,
  which is back as it was; the request and the verdict are copied above, word for word but for the loop's name.
- MTT-03 fixed: `toPrint` keeps whether the screen drew only the first (`paperFew`), and `few`, the framing
  (`firstOnly`) and so the marks, labels and notes follow it on paper. `fromPrint` puts it back, and `framed` with it.
- Tested with `toPrint` and `fromPrint` in `test_one_press_shows_every_corner_and_its_marks_on_map_list_and_paper`, with a
  `fitBounds` that honors `maxZoom`: from zoom 16, 12 circles on screen, on paper and after; from zoom 14, 10 each time.
- `make check`: 3738 passed, 1 skipped.

## Verdict, map-top-ten-all-1, round 2

- Reviewer: bsc-reviewer
- Tree: 34d75f6f205c935a5dc71fe252330ec59b9ec953
- MTT-03 resolved. In both Risky and Stand-out, a synthetic print refit to zoom 13 preserved all 12 corners from zoom 16 and only the first 10 from zoom 14. Closing print restored the original zoom and count in each case.
- All 50 focused tests passed. Verified the tree, image blob and reverse patch for the text files. I used Node probes and did not repeat browser checks. No open findings.
- Verdict: accepted
