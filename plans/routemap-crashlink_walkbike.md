# Route map: easier links to the host's crash map (for walkbike-routes)

From bike-safety-ca (issue #314 there). On a phone, the owner could not find a way from a
live route map (for example bikesafetyca.org/mountain-view/routes-mountain-view-schools/map)
to the city's crash map. The site now puts a "Crash map" link in its bar on every route map
(bike-safety-ca, `crash_links` in `site/build.py`), so nothing here is urgent. The route map's
own links still sit where a phone user will not look. Two changes, both only when the page has
a `host-links` block (docs/site-export.md, "Links to a crash map"), as the danger-place pop-ups
do now:

1. **Crash pop-ups link to that spot on the crash map.** Pop-ups for crash dots, stand-out
   corners and crash-model corners get a "Recorded crashes here" link to the host's crash map
   at that point. The address is `CM.place` filled with the point's lat/lng at zoom 18. Where
   the point is outside `CM.covers`, or the block has no `covers`, use `CM.area` instead,
   as the danger-place pop-ups do. With no host-links block (or one that does not read),
   show no link.
2. **On phones, move the panel's "Recorded crashes: <City> crash map" link up.** It is now at
   the bottom of the side panel, below every list. In the phone sheet, put it near the summary
   line ("117 priority places: …"), so it shows in the sheet's first view without scrolling.
   Leave the wide-screen panel as it is, or move it up there too if that reads better.

Tests: a page with a made-up host-links block shows the link in each kind of pop-up, with the
filled `place` address inside `covers` and the `area` address outside. A page without a block
shows none. At phone width the panel's link comes before the lists.
