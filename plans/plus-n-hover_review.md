# Review: plus-n-hover

## Current state

- Status: accepted in round 1
- Next action: implementer: commit, push and open the pull request; no merge, redraw or publish
- Base commit: `fccb58fb9d8a5071d79f7ca3dd980db61261cd58`; snapshot deleted after the verdict
- Open findings: none
- Decisions needed from the user: none

## Loop

- Loop ID and round: `plus-n-hover-1`, round 1 of at most 3
- Implementer (the reviewer replies to this name): `bsc-implementer` (Claude), pane `wF:p9`, worktree `/home/geoff/Projects/personal/bike-safety-ca-plus-n-hover`
- Reviewer (every round of the loop goes to it): `bsc-reviewer` (Codex), pane `wF:p2`
- Authorized scope: review requests and replies only
- Expires (UTC): `2026-12-28T14:05:39Z`

## Handoff, round 1

- Tree: `3cf75761ea52d095a0756d27325427455351027c` (the merge script checks the pushed commit against it)
- Tier: Standard
- Where the change comes from: written in a cloud session and handed over as a patch; this implementer read it, applied it unchanged to the base, ran the checks and browser looks below, and added the rebuilt demo page.
- Intended behavior and acceptance criteria: the user asked for "some kind of mouse over text explaining the +N symbols".
  1. The dashed "+N" box at an intersection (`cornerMarks`, group `m`) says at once, under the mouse or the keyboard's focus, how many crashes it counts, why they are not drawn (`whyNot`: left out for room, cannot be drawn, or both) and what a click does. It uses the page's existing `#tip` box in place of the browser's slow `title`; the mark's picture has `role="img"` and an `aria-label` with the intersection's name.
  2. A click or a tap opens the mark's pop-up as before; the tip goes and stays away until the mouse leaves the mark (`quiet`). It goes when the map moves or a pop-up opens.
  3. On maps with no directions (walking, Oulu) the words "+N more" beside a circle say what they count (`moreSays`), under the mouse or on a tap. The other words beside a circle still take no pointer events.
  4. A term's meaning (`[data-term]`) opens on hover, focus, click and tap as before.
- Changed areas and affected producers and consumers: `report/movement_map.html` (`pin`, `cornerMarks`, the tip's script, one CSS rule), `report/words/fi.json` (two sentences), `docs/guide.md`, `tests/test_corner_marks.py`, `docs/demo/crash_movement_map.html` (rebuilt as `docs/demo/README.md` asks). The template serves every city's bike and walking map.
- Verification:

  | Command | Revision | Result | Skips | Run by |
  | --- | --- | --- | --- | --- |
  | `make check` | the patch on the base, before the demo page was rebuilt (no test reads it) | 3,137 passed | 1 skipped, slow tests deselected | bsc-implementer |

- Seen in Chrome with real mouse, key and touch events, on Oakland's bike and walking maps built into scratch from a copy of the ranking folder; no page errors:
  - 1400 px, a "+10" box at zoom 19: hover shows the tip; a click opens the list and the tip goes and stays away while the mouse is on the mark; it shows again after leaving and returning; zooming out by the wheel leaves none behind; keyboard focus shows it, Enter opens the list with the tip gone. The same hover and click in the Risky and Stand-out views with the recorded crashes on.
  - 390 px, touch: a tap on the box opens the list with no tip; no sideways scroll. A tap on "+N more" shows its tip. A shared link (`?crash=`) to a crash the box counts opens at zoom 18 with its pop-up, at both widths, and no tip.
  - Walking map, 1400 px: hover on "+6 more" shows the tip; a drag that starts on those words moves the map.
  - Print preview: `#tip` is not displayed; page 1 is whole.
- Condition inventory:

  | Condition | Test or probe | Caught / survived / not exercised | Note |
  | --- | --- | --- | --- |
  | `whyNot`: room only, cannot only, both, one crash | tests/test_corner_marks.py | caught | |
  | `moreSays` one / several | tests/test_corner_marks.py | caught | |
  | tip: hover, click, leaving, map moving, keyboard focus, a tap's focus, a term's click | tests/test_corner_marks.py, and the browser | caught | |

  Four existing assertions pinned the old `title`; they now pin the tip, because the words moved there and give the reason (the tests' comments say so).
- Settled decisions (do not re-report): the wording and the use of the existing tip box; the Finnish is not speaker-checked and is listed for checking; `site/methods/crashes.md` is left alone because pull request #575 edits the same line.
- Known limitations and out of scope: not looked at in Firefox or Safari. Demo pictures are not rebuilt: nothing drawn changes. #575 also rebuilds the demo page, so whichever merges second needs main merged in and the demo rebuilt. City maps show the change after a redraw, which is not part of this.

## Verdict, plus-n-hover-1, round 1

- Tree: 3cf75761ea52d095a0756d27325427455351027c
- Findings: None. The dashed box explains each reason and mixed counts, retains the intersection name in its accessible label, and leaves click and tap available for the popup. On maps without directions only the extra count takes pointer events. Existing terms retain their click behavior.
- Verification: The staged diff passed the reverse check. All 92 focused tests passed, covering the mark and group logic, focus and hover events, and language tables. I used the stand-in browser tests and relied on the handoff for real browser checks. I did not independently verify the Finnish translation.
- Verdict: accepted
