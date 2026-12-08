# Review: hospital-style

## Current state

- Status: ready for reviewer
- Next action: bsc-reviewer reviews round 1
- Base commit: `796884f`; snapshot: `/tmp/bsc-review/hospital-style-r1/`
- Open findings: none yet
- Decisions needed from the user: none

## Loop

- Loop ID and round: `hospital-style-1`, round 1 of at most 3
- Implementer (the reviewer replies to this name): `bsc-implementer-2` (Claude), pane `wF:p4`, worktree `/home/geoff/Projects/personal/bike-safety-ca-hospital-style`
- Reviewer (every round of the loop goes to it): `bsc-reviewer` (Codex), pane `wF:p2`
- Authorized scope: review requests and replies only
- Expires (UTC): `2026-12-08T18:08:02Z`

## Handoff, round 1

- Tier: Small
- Intended behavior and acceptance criteria:
  - The printed hospital reports (county and state profiles, e-bike report, and
    any other `pdf.write`/`pdf.page` user) take the redesigned site's look:
    Public Sans with the site's fallback stack, ink `#14202b`, muted `#55636e`,
    rules `#d0d7d4`, the green accent `#17643a` (h1 rule, links) and the pale
    green `#eef3ee` box and blockquote ground. Old teal `#0a6657`, `#eef4f2`
    and Helvetica-first stacks are gone. Table heads lose the uppercase.
  - The PDF embeds Public Sans: `write()` prints a temporary copy of the page
    with an `@font-face` pointing at the package's
    `site/fonts/public-sans-latin.woff2` by `file://` URI.
  - The `.html` kept beside the PDF (the site shows it via `report_page`,
    which adds its own `@font-face` with a relative URL) names no local file.
  - Chart SVGs (`charts.py`) use the site's ink, muted and grid colours and
    name Public Sans first; the series colours are unchanged.
- Changed areas and affected producers and consumers:
  `hospital/pdf.py` (STYLE, new FONT/INK/MUTED/LINE/ACCENT/SOFT/FONT_FILE,
  `write`, new `_font_face`), `hospital/charts.py` (constants only),
  `tests/test_hospital_rates.py`. Consumers of `pdf.STYLE`/`page`/`write`:
  `hospital/report.py`, `ebike.py`, `profile.py`, `sample.py` (replaces
  `CREDIT` in STYLE; the `%(credit)s` substitution still yields the same
  literal), `report/ranking.py` (risky intersections list PDF),
  `site/build.py` `report_page` (REPORT regex takes the first `<style>`;
  the kept page has one, as before).
- Pattern inventory: every old colour and font in `pdf.py` and `charts.py`
  replaced; `grep -rn '0a6657\|566772\|eef4f2\|16222a' src` finds none left in
  these two files.
- Verification:

  | Command | Revision | Result | Run by |
  | --- | --- | --- | --- |
  | `make check` | staged tree on `796884f` | exit 0, 1162 passed, coverage 93.80% | implementer |
  | `python -m bike_safety_ca.hospital.sample --pdf` (made-up data) | staged | PDF fonts are embedded PublicSans; text extracts; kept HTML has no `file:` | implementer |

- Condition inventory: n/a (Small).
- Settled decisions (do not re-report): the site's look is the target; the
  font is embedded from the package file at print time, not inlined into the
  kept page; series colours of the charts stay.
- Known limitations and out of scope: regenerating the real PDFs in
  `output/` happens after this change, outside the review. The crash map PDFs
  are another implementer's.

## Review verdict, hospital-style-1 round 1

**Changes required.**

| ID | Severity | Blocking | Location | Status | Evidence, fix commit, test |
| --- | --- | --- | --- | --- | --- |
| HS-01 | P2 | Yes | `src/bike_safety_ca/hospital/pdf.py:157–160` | Confirmed | Chrome now resolves relative assets from the system temporary directory instead of the report directory. In a synthetic Markdown report with `![Local reference image](reference.png)` and a 16 × 16 PNG beside the kept HTML, `write()` printed the alt text and broken-image icon. Printing that same kept HTML from its report directory, as before, embedded the 16 × 16 image. Preserve the report directory as the base for relative assets in the printed copy. |

The staged writer embedded Public Sans in the native Chrome PDF, kept the synthetic custom source credit and page numbering, and extracted the body, table, and inline SVG text. The retained HTML had one style block and no local font URI. The implementer reported `make check` passing.

## Handoff, round 2

- HS-01 fixed: `write()` puts `<base href="<out as file URI>/">` before the
  font style in the printed copy (`_print_head`), so relative addresses resolve
  from the report directory as before. The kept page is unchanged (no base, no
  local URI).
- Probe: a made-up 16 × 16 PNG beside a synthetic report,
  `![alt](ref.png)`, printed by `write()`: `pdfimages -list` shows 1 image.
- Test: `_print_head(Path("/reports/a b"))` starts with
  `<base href="file:///reports/a%20b/">`.
- `make check`: exit 0, 1162 passed, coverage 93.80%.
- Snapshot: `/tmp/bsc-review/hospital-style-r2/`; base commit `796884f`.

## Review verdict, hospital-style-1 round 2

**Accepted.** HS-01 is resolved.

| ID | Severity | Blocking | Location | Status | Evidence, fix commit, test |
| --- | --- | --- | --- | --- | --- |
| HS-01 | P2 | No | `src/bike_safety_ca/hospital/pdf.py:160–170` | Resolved | Reran the staged writer with a synthetic Markdown report and a 16 × 16 PNG referenced by a relative path in a report directory with spaces. Chrome embedded the actual PNG. The PDF also retained a working internal section link, an external link, and the text from an inline SVG using a fragment reference. |

The Chrome PDF embedded Public Sans and carried the custom source credit and page number on both pages. The retained HTML had one style block, no local URI,. The implementer reported `make check` passing.
