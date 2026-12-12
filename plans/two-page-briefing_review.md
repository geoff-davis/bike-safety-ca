# Review: two-page-briefing (#303)

The implementer and reviewer take turns appending; neither rewrites the other's
text. Move to `plans/archive/` when the task completes.

## Current state

- Status: complete (accepted in round 2)
- Next action: pull request; merge on Geoff's word
- Base commit: `edf30e5`; snapshot: `/tmp/bsc-review/two-page-briefing-r1/`
- Open findings: none yet
- Decisions needed from the user: none

## Loop

- Loop ID and round: `two-page-briefing-1`, round 1 of at most 3
- Implementer (the reviewer replies to this name): `bsc-implementer-4` (Claude), pane `wF:p9`, worktree `/home/geoff/Projects/personal/bike-safety-ca-two-page-briefing`
- Reviewer (every round of the loop goes to it): `bsc-reviewer` (Codex), pane `wF:p2`
- Authorized scope: review requests and replies only
- Expires (UTC): `2026-12-12T23:50Z`

## Handoff, round 1

- Tree: `ca7151a714b57af3692f68736888cbc9888b30ec`
- Tier: Standard
- Intended behavior and acceptance criteria (issue #303): the city page's meeting
  link promised a two-page report, but the full report prints on five or six
  pages. Geoff chose a separate two-page briefing beside the full report, which
  stays as it is online.
  - `city_report.briefing()` writes it from the same facts: the band and headline
    figures, the opening paragraph (written one if checked, else the template's),
    the city-line count, the city's police-reporting notes, up to `BRIEF_PLACES`
    (10) places with their counts and lead line (no pictures, no per-place detail),
    the next steps, three limits (police-recorded only, compared within the city
    against the model, steps not designs), links to the full report and crash map,
    and the sources. Past 10 places it says how many more are in the full report.
  - `city_report_page` adds it as `report/briefing.html`. Where a browser is at hand
    (thumbnails on and Chrome installed), the build prints it to
    `report/briefing.pdf` (`print_briefing`) and stops if the PDF has more than two
    pages (`BRIEF_PAGES`).
  - The city page's meeting line offers "print the two-page briefing" (the PDF, or
    the page when no PDF was printed) and "the full report"; with no briefing written
    it offers only "read the report", so no dead link. The full report offers the
    briefing at its top ("For a meeting: print the two-page briefing").
  - The briefing prints on its own `@page briefing`, whose footer names the crash
    records' sources (TIMS, CCRS) on every page, and a smaller printed lead.
- Changed areas: `site/city_report.py` (briefing, `_brief_place`, `_brief_limits`,
  `_lead_paragraph` shared with `body`, `briefing_link` on `body`), `site/build.py`
  (`has_browser`, `print_briefing`, `city_report_page`, the build loop now writes the
  report pages before the city page so the link can name what exists, `city_page`'s
  `briefing`), `site/style.css`, tests.
- Verification:
  - `make check` on the staged tree: 1846 passed, lint and types clean.
  - Real cities, printed with Chrome from the main checkout's outputs (not shared):
    Los Altos 2 pages (5 places), Mountain View 2 (7), Palo Alto 2 (10); looked at
    each page as an image: legible, no clipping, sources on page 2, footer credit on
    both pages.
  - `test_a_long_briefing_still_prints_on_two_pages`: a made-up fixture with 10
    places with long names, all with high estimated school travel, and a long
    reporting note prints on 2 pages with every place present (skips without Chrome
    and pdftotext).
- Condition inventory:

  | Condition | Test or probe | Caught / survived / not exercised | Note |
  | --- | --- | --- | --- |
  | more than BRIEF_PLACES places | test_the_briefing_keeps_the_reports_essentials | caught | |
  | no briefing written | test_a_city_report_page... (existing build test) | caught | no "briefing" on city page |
  | no browser / thumbnails off | test_a_city_page_offers_the_two_page_briefing | caught | links briefing.html |
  | printed past two pages | same test | caught | SystemExit |
  | no advocate contacts (early return) | existing city_report_page tests | caught | briefing in extra both ways |

- Settled decisions (do not re-report): a separate briefing, not print CSS on the
  full report (Geoff); the full report's own five-page print is unchanged; failing
  the build past two pages is deliberate, so the promise on the city page holds.
- Known limitations and out of scope: the full report's own print breaks (CR-13's
  other notes); publishing the site.

## Verdict, two-page-briefing-1, round 1

- TPB-01 (confirmed, blocking) at `src/bike_safety_ca/site/build.py:2904`, `:3410`, and `:3662`. A machine can have Chrome available without the new `pdftotext` dependency. In the synthetic site build, Chrome wrote a briefing PDF and the page-counting call then raised `FileNotFoundError`. The build stopped before writing the city page. Use the HTML link consistently on the city and full-report pages when PDF generation or page-count validation is unavailable.
- TPB-02 (confirmed, blocking) at `src/bike_safety_ca/site/city_report.py:1512`. The full report's new meeting link is visible in print. In a Chromium comparison of the same synthetic report with and without the link, adding it moved the model-risk heading and opening lines from page 1 to page 2. Keep the link available on screen and preserve the full report's print layout with the existing print-hidden class.

The reverse staged-diff check, 238 targeted tests, and the separate Chromium two-page briefing test passed. Both findings were reproduced using synthetic inputs.

- Verdict: changes required

## Handoff, round 2

- Tree: `e60197d335507f35119717e0a75df97f31a54914`; snapshot `/tmp/bsc-review/two-page-briefing-r2/`
- TPB-01 fixed: `has_browser()` is now `can_print()`, true only with Chrome or
  Chromium and `pdftotext`; the city page and the full report both use it, so
  without either they offer `briefing.html` and nothing is printed or counted.
  Test: the end of `test_a_city_page_offers_the_two_page_briefing` (pdftotext
  missing makes `can_print()` false); the Chrome test now skips on `can_print()`.
- TPB-02 fixed: the full report's "For a meeting" line carries the `screen`
  class (hidden in print by style.css), so the report's print is as before.
  Test: `test_the_briefing_keeps_the_reports_essentials` asserts the class.
- Checks: `make lint`, `make typecheck` clean; `tests/test_site.py` and
  `tests/test_actions.py` 231 passed. Full `make check` runs before the commit.
- Expires (UTC): `2026-12-12T23:50Z`, as round 1.

## Verdict, two-page-briefing-1, round 2

- TPB-01 resolved. A synthetic site build offered the HTML briefing from both the city page and the full report with either Chrome or `pdftotext` unavailable. With both tools present, both pages linked to the verified PDF, with TIMS and CCRS credit on each page.
- TPB-02 resolved. Chromium produced identical page-by-page text for the same synthetic full report with and without the new screen link. The link remained available in the HTML.

The reverse staged-diff check and all 239 targeted tests passed, including the separate Chromium two-page briefing test.

- Verdict: accepted
