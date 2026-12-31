# Route map pop-ups from the crash map

Issue #314. Geoff (2026-12-20): "how about we have the crash dots and stand-out
corners and risky corners dots show a pop-up like what's shown on the crash maps,
with details about the corner and the option to see the crash map?"

Geoff asked earlier (2026-12-18) for one source per city, so the site and the route
maps can never disagree. This plan holds to that: bike-safety-ca decides every mark
and every word, and walkbike-routes only draws and renders them.

## What the route maps do today

Every route study the site shows (14 of them, in 11 cities) is exported with all
three crash layers (`crash_layers: ["forecast", "recorded", "unusual"]` in each
`site.json`), each a checkbox under Layers.

| Layer | Where its data comes from | Its pop-up today |
| --- | --- | --- |
| Risky intersections (`D.crash`) | A filtered copy of bike-safety-ca's `intersection_ranking.geojson`, made on 2026-12-19 (`walkbike-routes-reports/crash_forecast_2026-12-19/`) and named by `crash_forecast` in each study's private config. Every corner in the file is drawn. | "Risky intersections: rank N" (the file's rank), the expected crashes per 10 years and the crashes recorded |
| Stand-out corners (`D.unusual`) | The same file's `unusual` column | "A stand-out corner", the crashes recorded against what a corner like it would usually have |
| Recorded bike crashes (`D.crashes`) | walkbike-routes' own copy of the police records (`recorded_crashes` in the private config), not the crash map's | One row per crash: year, severity, rider age group |

So, yes: risky intersections are drawn on the route maps today. walkbike-routes
does not compute them; it draws bike-safety-ca's ranking file as it was when the
study ran.

None of these pop-ups links to the crash map. Only the "Where routes meet traffic
danger" pop-ups and the side panel's line do, through the `<script id="host-links">`
block the site puts in the map's bar (`CM.place`, `CM.area`, `covers`).

The data also drifts from the crash map:

- The `unusual` column is the ranking's own rule. It does not know the shared list
  (`report/corner_states.py`, `corner_states.json` beside the ranking). So the route
  map has no list numbers and no "Only 2 crashes: too few to be sure" or "One was
  serious." It also has no change notes and no school-route line, and it still draws
  corners that were cleared after a change.
- The risky ranks are the file's, not the city's risky list in the shared list's
  order.
- The crash dots are a different copy of the records, drawn at the crash's own
  point. The crash map draws an intersection's crashes as one circle.

## What the crash map's pop-ups say

`src/bike_safety_ca/report/movement_map.html` builds each pop-up in the browser from
the lists its page holds (`UNUSUAL`, `RANKED`, `CIRCLES`, `CHANGED`, `SITES`, `DATA`,
`KINDS`). The site build renumbers the stand-out list from the shared list
(`build.relist_map`) in the copy it publishes.

- **Stand-out corner** (`unPop`): "More crashes than similar intersections, N of M";
  the streets; a boundary tag; the record sentence. That sentence carries "Only 2
  crashes: too few to be sure. One was serious." and the school-route line where the
  shared list has them. Then, where they apply: a noted change ("✓ ..."), what its
  crashes share, "Also rank N among the risky intersections." and a crash-type
  line. Then a timeline drawing and "See this intersection's crashes".
- **Changed corner, still watching** (`chPop`): that heading, the streets, and the
  dated change note.
- **Risky intersection** (`riskPop`): for a corner on the risky list, "Rank N of the
  model's top 20" (with its rank in the wider area when they differ), the model's
  lines, and the dated change note of a changed corner. For any other circle, "Expected
  at an intersection like this: about X bike crashes per 10 years."
- **An intersection's crashes** (`sitePopup`): "N bike crashes, 2016–2024; K after
  dark"; the count for each severity; the three most common patterns; what the model's
  lists say of the corner.
- **A crash away from an intersection** (`popup`): the street, the date and hour, the
  worst injury and light. Then the parties, fault, cause and diagram notes.

## The split

bike-safety-ca reads the city's crash map as published. From it the site build
writes `crash-map-popups.json` beside it (`<city>/crash-map-popups.json`), once per
city that has route maps. The file holds every mark the crash map draws in those
three layers: where it is, what the route map needs to size and colour it, and its
pop-up in the crash map's own words. The code is `src/bike_safety_ca/site/route_popups.py`.
It ports each pop-up's words from `movement_map.html` line for line. A check
rendered every pop-up of the 11 cities in Chrome from the published crash maps and
compared their words with the file's. They were identical: 11,137 pop-ups.

The route map's `host-links` block gains one key, `crash_map.popups`, the file's
address from the route map (`"../crash-map-popups.json"`). It is written only when
the file exists. A walkbike-routes version that does not know the key ignores it.

walkbike-routes, when the file loads, draws its three crash layers from the file in
place of its own data, and renders the pop-ups as given. Drawing from the file, and
not only taking its pop-ups, is what keeps the two maps from disagreeing. Matching by
place cannot do it: the crash dots are at different points in the two copies of the
records, and the stand-out sets differ (cleared corners, the numbering).

What is left out of the route map's pop-ups, because it only works on the crash
map: the timeline drawing, the tooltips, "See this intersection's crashes", "See these
N crashes" and the zoom link. A crash away from an intersection gives only its first
lines (the street, when, the worst injury), so no record rows go to the route map. The
link opens that crash on the crash map, where the rest of it is.

A crash map with no risky list (one made with `--top 0`) gives no risky marks: its address cannot open its risky view, so no
link could do what it says.

Route maps that reach beyond the city get the city's own corners and crashes, as the
crash map opens (its Area is the city). This follows the 2026-12-19 choice for the
stand-out list, and can be reversed.

## The file

Version 1. Plain text everywhere (walkbike-routes escapes it). Made-up values:

```json
{
  "format": 1,
  "crash_map": "crash-map.html",
  "link_words": "See this on the crash map",
  "years": "2015–2024",
  "per": "per 10 years",
  "severities": ["fatal", "serious injury", "other visible injury",
                 "complaint of pain", "no injury recorded"],
  "standout": [
    {"at": [37.0, -122.0], "kind": "standout", "tier": "very", "x": 2.5,
     "head": "More crashes than similar intersections, 1 of 12",
     "title": "Elm Street / Main Street",
     "tag": "On the boundary with Westfield",
     "lines": ["6 bike crashes recorded in 2015–2024, where a similar intersection would usually have about 1.2 over those years. Very unlikely to be chance alone.",
               "Also rank 2 among the risky intersections."],
     "link": "crash-map.html?view=unusual&corner=37.00000,-122.00000"},
    {"at": [37.01, -122.01], "kind": "standout", "tier": "few", "x": 0.4,
     "head": "More crashes than similar intersections, 12 of 12",
     "title": "Oak Avenue / First Street", "tag": null,
     "lines": ["2 bike crashes recorded in 2015–2024, where a similar intersection would usually have about 0.3 over those years. Only 2 crashes: too few to be sure. One was serious. On school routes used by about 120 students a day (modeled, not counted)."],
     "link": "crash-map.html?view=unusual&corner=37.01000,-122.01000"},
    {"at": [37.04, -122.04], "kind": "changed",
     "head": "Changed corner, still watching", "title": "Birch Lane / Main Street",
     "tag": null, "lines": ["Changed, still watching: Main Street: curb extensions, August 2025."],
     "link": "crash-map.html?corner=37.04000,-122.04000&open=1"}
  ],
  "risky": [
    {"at": [37.02, -122.02], "kind": "risky", "rank": 1, "e": 4.2,
     "head": "Rank 1 of the model's top 20", "title": "Pine Road / Main Street",
     "tag": null,
     "lines": ["A major road meets a connecting street.",
               "Expected at an intersection like this: about 4.2 bike crashes per 10 years."],
     "link": "crash-map.html?view=risk&corner=37.02000,-122.02000"},
    {"at": [37.03, -122.03], "kind": "risky", "rank": null, "e": 0.8,
     "head": null, "title": "Ash Street / First Street", "tag": null,
     "lines": ["Expected at an intersection like this: about 0.8 bike crashes per 10 years."],
     "link": "crash-map.html?view=risk&corner=37.03000,-122.03000"}
  ],
  "crashes": [
    {"at": [37.0, -122.0], "kind": "crashes", "n": 2, "worst": "serious injury",
     "title": "Elm Street / Main Street",
     "lines": ["2 bike crashes, 2016–2021; 1 after dark",
               "complaint of pain: 1; serious injury: 1"],
     "table": [[2, "car turning left"]],
     "more": [{"lead": "More crashes than similar intersections, number 1:",
               "text": "6 bike crashes recorded in 2015–2024, ..."}],
     "link": "crash-map.html?corner=37.00000,-122.00000&open=1"},
    {"at": [37.005, -122.005], "kind": "crashes", "n": 1, "worst": "other visible injury",
     "title": "Main Street",
     "lines": ["Mar 2019, 3 pm (school commute hours)",
               "Worst injury: other visible injury; daylight"],
     "link": "crash-map.html?crash=ab12cd34"}
  ]
}
```

The fields:

- `at`: latitude and longitude, where the crash map draws the mark.
- `head` (may be null), `title`, `tag` (may be null): the pop-up's small first line,
  its bold name and its boundary tag.
- `lines`: in order. A line is a string, or `{"lead", "text"}` for one whose first
  words are bold. `table` (crashes only): `[count, pattern]` rows. `more` (crashes
  only): lines after the table.
- `link`: relative to the file's own address. The words for it are `link_words`.
- To draw a mark:
  - stand-out: `tier` is `very`, `likely` or `few` (too few to be sure), and `x` is
    the extra crashes that size the ring.
  - changed (`kind: "changed"`): no size.
  - risky: `e` is the expected crashes `per` (sizes the circle), and `rank` is its
    place on the city's risky list, or null.
  - crashes: `n` is the crashes at the mark and `worst` is one of `severities` (worst
    first), or null.

Sizes on the 2026-12-19 maps: 70 KB (Los Altos) to 1.6 MB (San Francisco), before the
server compresses it.

## Biking and walking: three files

Agreed with walkbike-routes on 2026-12-30. The site build writes these for every city
with route studies, so no crash map is drawn again for them.

### Files, all beside the crash map (`<city>/`)

| File | What | Read when |
| --- | --- | --- |
| `crash-map-popups.json` | The biking map's pop-ups ("The file" above), unchanged | a box is first ticked in biking |
| `crash-map-popups-walking.json` | The walking map's pop-ups | a box is first ticked in walking |
| `crash-map-lists.json` | The corners on both maps' lists | the route map opens |

### 1. Pop-up files

- Walking has the biking file's keys, names and types: `format` 1, `crash_map`, `link_words`, `years`, `per`, `severities`, `standout`, `risky`, `crashes`.
- Differences: the words say "pedestrian crashes"; `crash_map` and every `link` open `crash-map-walking`, not `crash-map`; the crash kinds are walking kinds.
- `standout[]` has two kinds: `"standout"` (with `tier` "very", "likely" or "few") and `"changed"` (a watched corner, with no `tier` or `x`).
- `risky[]` has every circle the map draws. Only those with a `rank` that is not null are on the list.
- `e` is expected crashes per 10 years, `x` a size only, `at` is [lat, lng].
- `severities` holds the same five in both files, worst first: a route map picks a color by position.
- A missing list is an empty array. A mode with no crash map is left out of `popups_by_mode`.

### 2. host-links, inside `crash_map`

`area`, `place`, `label`, `covers` and `popups` stay. Three keys are added:

```json
"popups_by_mode": {"biking": "../crash-map-popups.json", "walking": "../crash-map-popups-walking.json"},
"covers_by_mode": {"biking": [[s, w], [n, e]], "walking": [[s, w], [n, e]]},
"lists": "../crash-map-lists.json"
```

- Checked: today's route page reads only `area`, `place`, `label`, `covers` and `popups`, so it ignores new keys.
- `covers` stays biking. The two areas differ a little (Oakland: biking to 37.8847 north, walking to 37.8697).
- Years go in the files (`years` in each pop-up file and in each mode of the lists), not in host-links.

### 3. `crash-map-lists.json`

```json
{"format": 1,
 "biking": {"years": "2015–2026",
   "standout": [{"at": [lat, lng], "title": "...", "n": 9, "few": false, "page": "corner/.../"}],
   "risky": [{"at": [lat, lng], "title": "...", "rank": 1, "n": 9, "page": null}]},
 "walking": {the same}}
```

- Same lists, order, names and places as the crash map and the city page. Watched corners are left out.
- `few`: the crash map's own caution, too few crashes to be sure. Same as `tier` "few".
- `page`: null where the corner has no page, which is common (San Francisco biking: 202 of 232 stand-outs). Relative to this file's address after any redirect. In the build it ends `/index.html`; the upload copy shortens it to `corner/<name>/`.
- The page addresses are known during the build, before the route maps get their host-links.
- Both modes are always present. One with no list has empty arrays.
- Risky is a top 20 in both modes in all 11 cities today. Read the length, don't assume 20.
- No city with route studies is missing a list today. (Pleasanton walking and Hayward biking are, but neither has a route study.)

### 4. What `n` is

- All crashes on record at the corner in that mode, in `years`. It is the number in the listed corner's own words on the crash map and, in the corners compared, in the city page's "Why here".
- It can be more than `crashes[].n` in the pop-up file, which counts only crashes inside the city line. They differ for corners on a city line (Homestead Road / Lawrence, Sunnyvale biking: 3 and 0). Never show one as the other.
- Never add biking and walking.

### 5. Matching a corner to a priority place

- 30 m is right: it is the distance our "routes here" lines use (`facts.NEAR_M`).
- Names would be less safe: the two sides name corners separately, and there is no shared id. Use distance, nearest first; for a crossing take only the nearest corner.
- For a street, measure to its line, and say how many corners it passes.
- Between our own files, match by `at` to five decimals.

### 6. Colors and shapes on the crash map

Same in both modes unless said.

| Mark | Look |
| --- | --- |
| Fatal | fill #1a1a1a |
| Serious injury | fill #a3171c |
| Other visible injury | fill #e07b24 |
| Complaint of pain | fill #e9c46a, edge #a07d22 |
| No injury, or not stated | fill #b9b9b9, edge #7c7c7c |
| Stand-out, over crashes | double ring, #54278f, 2 px each, 4 px apart, on white |
| Stand-out, own view | circle, white 1.8 px edge, opacity .95: #54278f for "very", #bcb4dd for "likely" and "few" |
| Risky top 20, over crashes | square frame, #1f4f96, 3 px, on white |
| Risky, own view, biking | circle, pale to dark: rgb 169,208,221 / 111,176,200 / 47,134,165 / 12,90,120 / 8,56,76 |
| Risky, own view, walking | circle, pale to dark: rgb 233,210,180 / 210,164,112 / 176,115,58 / 125,67,4 / 74,38,0 |
| Risky, on the list | the same circle with a #14202b edge, 1.8 px |
| Watched corner | ring, no fill, #5b6670, 2 px, dashes 5 4 |

- "Few" has no color of its own on the crash map: it is said in words. The route map draws it in a lighter purple today.
- The route map's crash dots are teal today, so these colors are a change there.

### 7. Sizes (as is, not compressed)

| City | Biking pop-ups | Walking pop-ups |
| --- | --- | --- |
| San Francisco | 1.7 MB (171 KB compressed) | 2.2 MB |
| Oakland | 0.7 MB (68 KB compressed) | 1.0 MB |

The lists file is 64 KB in San Francisco and 27 KB in Oakland.

## The deep links

The crash map's own address forms, the ones the city pages and corner pages already
use. Each was checked by opening it in Chrome:

- Stand-out corner: `crash-map.html?view=unusual&corner=<lat>,<lon>`. Opens the
  stand-out view with that corner's pop-up open.
- Risky intersection: `crash-map.html?view=risk&corner=<lat>,<lon>`. Opens the risky
  view with its pop-up open.
- Intersection's crashes, and a changed corner the map holds a mark or crashes for:
  `crash-map.html?corner=<lat>,<lon>&open=1`. Opens the recorded crashes with that
  corner's pop-up open.
- Crash away from an intersection: `crash-map.html?crash=<key>`. Opens that crash's
  pop-up.
- Any other place: `crash-map.html#<lat>,<lon>,18`.

`<lat>,<lon>` is written to five places as JavaScript's `toFixed(5)` writes it, the
crash map's key for a corner.

## What walkbike-routes builds

1. Read `crash_map.popups` from the `host-links` block, checked as `CM` checks its
   addresses (http, https, or file for a page on disk). Fetch it relative to the page
   when a crash layer is first shown. Use it only if it parses and has `format` 1.
2. With the file loaded, draw the three crash layers from it, in place of `D.crash`,
   `D.unusual` and `D.crashes`:
   - Stand-out corners from `standout`: a ring sized by `x` over the largest `x` in
     the file, styled by `tier`. `few` should look weaker, as the crash map shows them
     in light purple. A `changed` entry gets a grey dashed ring, as on the crash map.
   - Risky intersections from `risky`: circles sized and shaded by `e`. One with a
     `rank` gets an outline.
   - Recorded bike crashes from `crashes`: a dot sized by `n` and coloured by `worst`,
     mapped by position in `severities` to the map's five severity colours.

   The key's figures come from the file (`per`, `years`, the largest values). The
   layers' names, checkboxes and "not used in this map's routes or lists" notes stay
   as they are.
3. Render each pop-up from the file and from nothing else, every string escaped:
   - `head` as a small muted line, then `title` in bold, then `tag` as a small tag;
   - each of `lines`, then `table` as two columns with counts on the right, then
     `more`;
   - last, `link_words` as a link to `new URL(link, <the file's URL>)`, opened in the
     same tab, on a line of its own with a tap area at least 44 px high.
4. Without the key, if the fetch fails, or for another `format`: today's layers and
   pop-ups, unchanged, with no crash map link. A map opened from disk, or a study
   exported for another site, behaves as now.
5. Document the key and the file in `docs/site-export.md`, under "Links to a crash
   map", and test it with a made-up file.

## On a phone

The crash map shows a pop-up on a phone too, not a bottom sheet, and so does the
route map today. Keep it that way: a Leaflet pop-up, kept above the lists' peek by
the map's own `refit`. A tall one (a stand-out corner with a change note and a
crash-type line) scrolls inside its box. The link is the last line, a full-width tap
target. It opens the crash map in the same tab, so Android's Back returns to the
route map.

## Re-export or rebuild

- bike-safety-ca: a site rebuild only. The file is made at build time from the
  published crash map, so it follows every later crash map rebuild by itself.
- walkbike-routes: the map's code is inside each exported page (`<script
  id="map-code">`). The 14 studies need re-rendering and re-exporting with the new
  version, from their existing runs, as on 2026-12-19, with no routing re-run. Then a
  `site/cities.yaml` pointer change in this repository. Their private crash configs
  need no change. The study's own crash layers stay in the export as the fallback.

## Acceptance checks (Android phone, Chrome)

On the preview after both sides are merged, the studies re-exported and the site
rebuilt:

1. Berkeley, Walking and cycling routes, the map. Under Layers turn on Stand-out
   corners and tap the largest ring. The pop-up has the corner's number, its record,
   any change note, "Also rank ..." and "See this on the crash map". Open the crash
   map's stand-out view and tap the same corner: the same words and number.
2. Tap a ring the crash map lists last in light purple. Its pop-up says "Only 2
   crashes: too few to be sure." (and "One was serious." where the crash map says it).
3. Tap "See this on the crash map": the crash map opens on that corner with its pop-up
   open. Back returns to the route map.
4. Risky intersections: the rank 1 corner says "Rank 1 of the model's top 20". An
   unranked circle says "Expected at an intersection like this: about ... bike crashes
   per 10 years."
5. Recorded bike crashes: tap an intersection's dot. It gives the count, years and
   severities that the crash map's circle there gives, with no row per crash. Its link
   opens the crash map with that intersection's pop-up open.
6. A changed corner still being watched says "Changed corner, still watching" and the
   dated note.
7. Count the stand-out rings: the crash map's stand-out list (Berkeley: 37) plus the
   changed corners still being watched (Berkeley: 4).
8. Each pop-up sits above the lists at the foot of the screen. A long one scrolls, and
   the link is easy to tap.

## Decisions to confirm

- Route maps that reach beyond the city show the city's own corners and crashes (as
  above). This can be reversed.
- A crash away from an intersection shows its first three lines only, not its parties.
- walkbike-routes keeps its own crash layers as the fallback rather than dropping them
  from exports.
