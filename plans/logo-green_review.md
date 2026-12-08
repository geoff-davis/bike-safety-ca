# Review: logo-green

## Loop

- Loop `logo-green-1`, round 1 of at most 3; implementer `bsc-implementer-2` (pane `wF:p4`), worktree `../bike-safety-ca-logo-green`; reviewer `bsc-reviewer` (pane `wF:p2`); started `2026-12-08T15:20:09Z`, expires `2026-12-08T16:20:09Z`.
- Base `d6147e9`; snapshot `/tmp/bsc-review/logo-green-r1/`.

## Handoff, round 1

- Intended behavior: Geoff decided (2026-12-08) to keep the current bicycle mark (redesign spec v2, section 18) and asked for its shield to take the redesign's green, `build.ACCENT` #17643a, in place of the old teal #0a6657. The drawing is unchanged.
- Changed: `site/logo.svg` (the shield's fill); `site/favicon.ico` (all three frames, 16, 32 and 48px) and `site/apple-touch-icon.png` recoloured pixel by pixel: each pixel is a blend of the old teal and white (with its alpha in the favicon), so it is re-blended to the new green by the same amount, `a = (255 - R) / (255 - 10)`, alpha kept. Before, the icons held only teal, white, their blends and transparency; after, the same counts in the new green (e.g. touch icon 7990 pixels teal -> green, 23276 white unchanged).
- Settled: `hospital/pdf.py` also uses #0a6657 for two rules in the printed hospital reports; left alone (separate printed reports, not the mark).
- Checked: old and new icons compared side by side at 180, 48, 32 and 16px: same drawing, green shield.
- Verification: `make check` | staged | passed (exit 0) | bsc-implementer-2.

## Review verdict, logo-green-1 round 1

**Accepted.** No blocking findings.

The SVG diff changes only the shield fill, which matches the site's `ACCENT` (#17643a). Chrome rendered the existing bicycle mark at all checked sizes. Independently decoded the 16, 32 and 48 px favicon frames and the 180 px touch icon. The visible pixels use the new green and its blends with white, all three favicon frames retain transparent and partially transparent pixels, and the touch icon has the reported 7,990 solid green and 23,276 white pixels. The implementer reported `make check` passing.
