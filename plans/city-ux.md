# City page layout

Decided 2026-12-01 (Geoff: "go with your recommendation"), from Claude's and
Codex's independent reviews (`plans/city-ux_review.md`).

1. Top: title, one-line purpose, "Crash data YYYY–YYYY · built <month>",
   buttons that jump to the page's sections (Geoff asked for section
   links): Recorded crashes (primary), Model-ranked intersections, Walking
   and cycling routes, Hospital injuries; each section has its own links. No "Highest predicted risk" in the summary.
2. Recorded crashes: one count sentence, map preview (limited height), link.
3. Model-ranked intersections (renamed): "places worth a closer look, not
   verdicts"; top 3 as name + short line; full 5-row table in a "Why these
   intersections?" disclosure; link to the risk view.
4. Walking and cycling routes: a card per study, map link first, then
   collapsed "Walking priorities (n)" / "Cycling priorities (n)" (never
   combined), entries as place + reasons; sources collapsed.
5. Hospital injuries: "county residents, not a city total"; two links.
6. Printable PDFs in a collapsed disclosure; corner PDFs named by place,
   no "Ranked corner N".
7. Single column on narrow screens; focus styles.
Also: rebuild the four cities' outputs (stale tile label in previews).
Added (Geoff): a preview image of each routes map; the crash-map preview
uses the config's `city` framing (centre, zoom) when given.
