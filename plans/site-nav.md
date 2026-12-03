# Site navigation: breadcrumbs

Agreed with Geoff 2026-12-02.

- Header on every page: breadcrumbs on the left, "Credits · Source code"
  on the right (label "Source code": "Source" would read as the data
  sources). Left off printouts. "Cities" and "Statewide injuries" leave the
  header.
  - Home: **Home**
  - City: Home › Los Altos
  - Crash map: Home › Los Altos › Crash map
  - Routes: Home › Los Altos › Routes to all schools (› Almond Elementary)
  - County/state reports: Home › Santa Clara County injuries
- Crash map (`report/movement_map.html`, ours): a slim breadcrumb bar the
  map makes room for; filled by the site build when it copies the map.
- City page study card: "Routes to all schools" (combined map) first, then
  an expandable "Individual schools (n)" list of the single-school maps.
- Route maps are walkbike's: asked them (2026-12-02) to export each
  destination's map into site/ listed in site.json `files.destinations`
  (id → file), and to leave an empty `<div id="site-bar">` the site fills.
  Wait for their folders and final key names before the routes part.

## Done on our side (2026-12-02)

- Breadcrumb header on home, city, credits, county and state pages; the bar
  at the top of the copied crash map (added after its preview is taken).
- Injury pages take the site's screen type and single header rule; their
  printouts keep the report's own.
- City page section buttons all alike (Crash map no longer looks selected).
- Study cards read `files.destinations` (the proposed format) and link
  "Routes to all schools" plus an expandable "Routes to each of the
  schools (n)" list; the build copies those maps. Walkbike's #65 confirmed
  that format and added the slot. The bar fills `<div id="site-bar"></div>`
  on every route map (left alone on an export without it) and is inserted
  after `<body>` on the crash map.

## Risk wording: per 10 years (Geoff, 2026-12-02)

- The model's estimate is shown as bike crashes expected per 10 years at a
  corner like this (estimate × 10 / calendar years, a part year counted
  whole), beside the count recorded in the ranking's years; called a rate
  for comparing corners, not a forecast, with the tested claim: the order
  beat past crash counts alone on later years. Not a forecast because the
  level was tested and ran about 40% high (forecasting_model.md 4.5).
- Applied in the crash map (key, legend, popups), the top-corners list and
  PDF, the city page and the guide. The ranking CSV column is unchanged.
- Also fixed: the printed top-corners list had the hospital (EpiCenter)
  credit in its page footer; it now credits TIMS, CCRS and OpenStreetMap.
