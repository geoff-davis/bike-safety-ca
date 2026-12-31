# Plan: a public site for the maps and reports

Status: first build, 2026-11-30. `python -m bike_safety_ca.site` builds the pages
locally from `site/cities.yaml`; not deployed yet. Since 2026-12-03 `make
preview` and `make publish` upload it (see "The public site" in
`docs/guide.md`), and the build keeps the site out of search results until
`cities.yaml` says `public: true`.

Deployed as a preview, 2026-12-03: the Pages project `bike-safety-ca` exists
(production branch `main`) and the site is at
`preview.bike-safety-ca.pages.dev`, unlinked and served with `noindex`.
Checked on the preview: pages, maps and PDFs load, every response carries
`noindex`, and an unknown address gets the "page not found" page with status
404.

Published to the main address, `bike-safety-ca.pages.dev`, on 2026-12-03
with `make publish`, from `main` at `9eb633b`. It is open to anyone with the
address and still served with `noindex`; `public` stays false. The same
checks passed there.

`bikesafetyca.org` and `www.bikesafetyca.org` were attached to the project
the same day and both serve the site over HTTPS. `www` serves a second copy
and does not redirect to the bare domain.

City reports were live from 2026-12-14 to 2026-12-16. Four publishes
(deployments `4d272b63`, `4178121b`, `cb8b124c` and `eb11a691`, from `main`
at `ed43493` to `c7f7807`) deployed a build made with `--reports`, so each
city with `report: true` had its report, residents' page and briefing PDF at
`<city>/report/`, linked from the city page and listed in the sitemap, all
served with `noindex`. On 2026-12-16 at 21:54 UTC `main` at `99946a6` was
published from `make site` (no `--reports`) as deployment `d4c5bfd9`: the
site deck and the city decks went live, and the reports and the findings decks
(`<city>/report/slides/`) stayed off. About ten minutes later every report
address returned 404. Reports and findings decks stay private: publish only
the `make site` build until that is decided otherwise.

On 2026-12-18 at about 22:30 UTC `main` at `b357130` was published from
`make site` (no `--reports`) as deployment `2182a40d`; the one before it,
`d4c5bfd9`, is the rollback. It carries the four-year watching rule for changed
corners (PRs 435 to 440) in all 22 cities, with San Francisco's paint-only
projects marked. Checked before the upload: no `report/` pages or links,
`public: false`, `X-Robots-Tag: noindex` in `_headers`. Checked live: the home
page, the San Francisco and Berkeley pages and crash maps (watched and noted
corners present), the street-data page's four-year wording, `noindex` sent, and
`/san-francisco/report/` and `/palo-alto/report/slides/` returning 404.

On 2026-12-19 at about 05:25 UTC `main` at `ff51d0d` was published from
`make site` (no `--reports`) as deployment `9e181e24`; the one before it,
`2182a40d`, is the rollback. It carries the shared spread power of 1.4 (PR 445),
the Foothill Expressway / West Edith Avenue change (PR 446), the folders rebuilt
with it in all 22 cities (PR 448) and the kept pages of corners that left their
lists (PR 449): 314 pages, 240 of them corner pages. Checked before the upload:
no `report/` pages, `public: false`, `X-Robots-Tag: noindex` in `_headers`,
and all 196 earlier corner addresses present. Checked live: the home page, the
Los Altos and Berkeley pages, a kept corner page
(`/oakland/corner/west-macarthur-boulevard-west-street/`), `noindex` sent, and
`/san-francisco/report/` and `/palo-alto/report/slides/` returning 404. The 44
new corner addresses are added to `site/published-corners.txt`.

On 2026-12-19 at about 15:50 UTC `main` at `d19d3b1` was published with
`make publish` (`make site`, no `--reports`) as deployment `82d0027e`; the one
before it, `9e181e24`, is the rollback. It carries cleared corners off the lists
and the map lists named on kept pages (PR 451), one shared corner-state list per
city (PR 452), route maps drawn from the 2026-12-19 exports (PR 453), the city
page's folds, "Changed, still watching" section and Map # column (PR 454), and
the folders rebuilt with all of it in the 22 cities (PR 457): 314 pages, 240 of
them corner pages. Checked before the upload: no `report/`, `slides/`,
briefing or residents' pages, `public: false`, `X-Robots-Tag: noindex` in
`_headers`, all 240 earlier corner addresses present and no kept page with the
old "neither list" sentence. Checked live: the home page; the Los Altos,
Oakland and Berkeley pages (folds, watched section, Map # column); the kept
Foothill Expressway / West Edith Avenue page ("still #6 of the 20 risky
intersections"); the Merritt Court / North Gordon Way page; `noindex` sent; and
`/san-francisco/report/` and `/palo-alto/report/slides/` returning 404. No new
corner addresses, so `site/published-corners.txt` is unchanged.

On 2026-12-19 at about 17:57 UTC `main` at `6355218` was published with
`make publish` (`make site`, no `--reports`) as deployment `48da63ea`; the one
before it, `82d0027e`, is the rollback. It carries one stand-out order numbered
1..N with no gap (PR 459: strong corners, then 2-crash corners on school routes
used by 50 or more students a day, then the other 2-crash corners; the column is
"Rank" again) and the folders rebuilt with it in the 22 cities (PR 460): 314
pages, 240 of them corner pages. 22 corners change number, in Berkeley (2),
Cupertino (7), Los Altos (5) and Oakland (8). Reports keep serious crashes first
in their places to watch (Geoff's choice). Checked before the upload: no
`report/`, `slides/`, briefing or residents' pages, `X-Robots-Tag: noindex` in
`_headers`, all 240 earlier corner addresses present, every city's stand-out
rows 1..N with no gap, each crash map's numbers matching its city table, and
corner-page numbers and "still #N" lines matching. Checked live: the home,
Los Altos, Oakland and Cupertino pages; Los Altos rows 1 to 10 and its crash map
numbers in the new order; the Harwalt Drive / Oak Avenue page (#3), the Foothill
Expressway / West Edith Avenue page ("still #6 of the 20 risky intersections")
and the Merritt Court / North Gordon Way page; `noindex` sent; and
`/san-francisco/report/` and `/palo-alto/report/slides/` returning 404. No new
corner addresses, so `site/published-corners.txt` is unchanged.

On 2026-12-19 at about 19:34 UTC `main` at `aefedce` was published with
`make publish` (`make site`, no `--reports`) as deployment `dfd75d1c`; the one
before it, `48da63ea`, is the rollback. It carries the report-map template
(PR 462: a city report's picture numbers only the report's own places) in the 22
cities' crash maps, rebuilt with it (PR 464), and the publish log of PR 461.
Nothing a visitor sees changes: against the build published before it, every
HTML page is byte-identical except the 22 crash maps, whose only change is the
template code gated on `window.REPORT_MARKS`, which no site page sets, so the
site maps' data, numbers, change ticks and crash marks are the same; the PDFs
that differ have identical text. Checked before the upload: 314 pages, no
`report/`, `slides/`, briefing or residents' pages, `X-Robots-Tag: noindex` in
`_headers`, all 240 earlier corner addresses present. Checked live: the home,
Los Altos and Oakland pages; Los Altos rows 1 to 10 and its crash map numbers;
the Foothill Expressway / West Edith Avenue page ("still #6 of the 20 risky
intersections"); a Los Altos school route map; `noindex` sent; and
`/san-francisco/report/` and `/palo-alto/report/slides/` returning 404. No new
corner addresses, so `site/published-corners.txt` is unchanged.

On 2026-12-19 at about 23:30 UTC `main` at `38aaee1` was published with
`make publish` (`make site`, no `--reports`) as deployment `28f43ba3`; the one
before it, `dfd75d1c`, is the rollback. It carries the city page's stand-out
corners as their own section with the finding first and headed "Streets to
study" and crash-kind parts (PR 466), and street rankings for the other 12
cities (PR 467): 314 pages, 240 of them corner pages. Against the build before
it, only the 22 city pages, the 12 cities' crash maps (street data added) and
`style.css` differ; corner pages are unchanged and the PDFs that differ have
identical text. Checked before the upload: no `report/`, `slides/`, briefing or
residents' pages, `X-Robots-Tag: noindex` in `_headers`, all 240 earlier corner
addresses present, a "Streets to study" heading with three streets and a
stand-out entry in the list of sections on all 22 city pages, the stand-out rows
unchanged, and the crash-kind heading in the six cities that have one. Checked
live: the home, Los Altos, Berkeley, Fremont and Hayward pages; the Fremont
crash map's streets data; the Foothill Expressway / West Edith Avenue page
("still #6 of the 20 risky intersections"); `noindex` sent; and
`/san-francisco/report/` and `/palo-alto/report/slides/` returning 404. No new
corner addresses, so `site/published-corners.txt` is unchanged.

On 2026-12-21 at about 17:15 UTC `main` at `65f3c44` was published with
`make publish` (`make site`, no `--reports`) as deployment `f24f718e`; the one
before it, `28f43ba3`, is the rollback. It carries the route maps' crash
pop-ups (#314): the 14 route studies re-exported after walkbike-routes PR 207
(PR 478), each city's `crash-map-popups.json` (PR 477), and the "Crash map"
button in every route map's top bar (PR 476), with the report wording passes
(PRs 474, 475) on main but no report pages built. 314 pages, 240 of them corner
pages. Against a build of `38aaee1`: the 11 pop-up files added; all 230
route-study pages, the 22 crash maps (the top bar's styles) and `style.css`
changed; PDFs with only the print date changed; `search.json` in another order
only; city and corner pages unchanged. Checked before the upload: no
`report/`, `slides/`, briefing or residents' pages, `X-Robots-Tag: noindex`
in `_headers`, all 240 earlier corner addresses present, and the build the same
as the one checked at phone width for PR 478 apart from two deck images and
the order in `search.json`. Checked live: the Mountain View schools route map
has the Crash map button, draws its crash layers from the pop-up file, and a
stand-out, a risky and a crash-dot pop-up each link to the same pop-up on the
crash map; `noindex` sent; `/san-francisco/report/`,
`/palo-alto/report/slides/` and two Mountain View report pages return 404. No
new corner addresses, so `site/published-corners.txt` is unchanged.

On 2026-12-21 at about 18:55 UTC `main` at `ae22917` was published with
`make publish` (`make site`, no `--reports`) as deployment `f6fd87e1`; the one
before it, `f24f718e`, is the rollback. It takes the "Crash map" button out of
a phone's bar on the route maps (PR 480; the "<City> crash map" menu entry and
the menu's z-index stay) and carries the publish log of PR 479. 314 pages, 240
of them corner pages. Against the build of `f24f718e`: the 230 route-study
pages and the 22 crash maps (the bar's style) changed, `search.json` in another
order only and two deck images; nothing added or removed. Checked before the
upload: no `report/`, `slides/`, briefing or residents' pages,
`X-Robots-Tag: noindex` in `_headers`, all 240 earlier corner addresses
present. Checked live at 360 and 390 px on the Mountain View and Oakland
school route maps: no button, titles whole, the menu open in full with the
city's crash map first, and a stand-out pop-up's link opening that corner's
pop-up on the crash map; `noindex` sent; `/san-francisco/report/`,
`/palo-alto/report/slides/` and a Mountain View briefing return 404. No new
corner addresses, so `site/published-corners.txt` is unchanged.

On 2026-12-22 at about 14:52 UTC `main` at `d62a49b` was published as
deployment `7c683f71`; the one before it, `f6fd87e1`, is the rollback. It was
built with the command of `make site` (no `--reports`) from a clean worktree at
that commit, with `--root` at the main checkout, and uploaded with the
`wrangler` command of `make publish`. It carries the rankings and maps of all 22
cities made with road size in the model (PRs 486, 484), the crash map pop-ups'
links to the route studies through a corner (PR 483), the stand-out finding's
tested figure (PR 485) and the site review fixes (PR 482). 327 pages, 253 of
them corner pages: 13 added, none removed. Checked before the upload: no
`report/`, `slides/`, briefing or residents' pages, `X-Robots-Tag: noindex` in
`_headers`, all 240 earlier corner addresses present, "about 2.7 times" on all 22
city pages and "about 2.6 times" on none. Checked live: all 253 corner pages (a
new Concord one returned 404 just after the upload and 200 on a second look);
the Oakland pop-up file the same as the build; the home, Los Altos, Mountain
View crash map and risky-intersections methods pages, the same as the build
apart from Cloudflare's email hiding and analytics;
`noindex` sent; and `/san-francisco/report/`, `/los-altos/report/` and
`/palo-alto/report/slides/` returning 404. The 13 new addresses are added to
`site/published-corners.txt`.

On 2026-12-22 at about 15:48 UTC `main` at `23319c4` was published as
deployment `7a7e25c0`, built and uploaded the same way; the one before it,
`7c683f71`, is the rollback. It carries the new sentence above each city's
stand-out table (PR 489) and the publish log of PR 488. 327 pages, 253 of them
corner pages, none added or removed. Against the build of `7c683f71`: the 21
city pages that have a stand-out table, four deck images and `search.json`.
Checked before the upload: the new sentence on those 21 pages, the old one
nowhere, no `report/`, `slides/`, briefing or residents' pages, and `noindex` in
`_headers`. Checked live: the new sentence on all 21 pages (Berkeley and
Cupertino served the earlier page for a minute or so); the home, Los Altos,
Mountain View crash map and risky-intersections methods pages the same as the
build apart from Cloudflare's email hiding and analytics; `noindex` sent; and
the three report addresses above returning 404. No new corner addresses, so
`site/published-corners.txt` is unchanged.

Published again on 2026-12-22 at 16:21 UTC, from main `183a484` (PR 490):
deployment `d065271e`; the one before it, `7a7e25c0`, is the rollback. It names
the stand-out table's evidence column, ends the row labels on a phone in a colon
and explains "Also a risky intersection". 327 pages and 253 corner pages, none
added: the 21 city pages with a stand-out table, `style.css`, `search.json` and
three deck images changed. Checked on the live site.

Published on 2026-12-22 at 21:35 UTC, from main `7ef2fb5`: deployment
`fe1c4f3c`; the one before it, `d065271e`, is the rollback. It carries the
plainer wording on the pages, crash maps and route maps (PRs 491, 495 and 497,
and walkbike-routes PR 209), the new front and city pages (PR 492), street links
for names with a compass word (PR 493) and the city report changes (PRs 494 and
496), which are not part of the public build. 327 pages, 253 of them corner
pages, none added or removed. Checked before the upload: no `report/`, `slides/`
or briefing pages, every address in `site/published-corners.txt` present (it is
unchanged), and `noindex` in `_headers`. Checked live: all 313 folder pages, four
crash maps, the Los Altos route maps, `style.css` and `city.js` the same as the
build apart from Cloudflare's email hiding and analytics (some served the earlier
version, and `city.js` a 404, for the first few minutes); `noindex` sent; and the
three report addresses above returning 404.

Published on 2026-12-23 at 03:33 UTC, from main `51ee226`: deployment
`7a9b759f`; the one before it, `fe1c4f3c`, is the rollback. It corrects the share
of crashes with a rider 18 or under in four slide decks (PR 499): "About 4 in 10"
for Los Altos, Pleasanton and Menlo Park, "About 3 in 10" for Fairfield. 327
pages, 253 of them corner pages, none added or removed. No other page's text
changed; a few map pictures and the order of some streets in `search.json`
differ, as they do between two builds of the same code. The checks before the
upload and on the live site were those of the entry above, with the four decks'
new figures (some served the earlier page for the first few minutes).
`site/published-corners.txt` is unchanged.

Published again on 2026-12-23 at about 15:35 UTC, from main `f4dc024`:
deployment `f729ae54`; the one before it, `7a9b759f`, is the rollback. It carries
ten new how-to pictures with the text matched to them (PR 501), the city menu
under the front page's search (PR 502) and the hospital reports reprinted with
the plainer wording (PR 503). The route maps are still those of the earlier
studies. 327 pages, 253 of them corner pages, none added or removed. The checks
before the upload were those of the entries above. Checked live: all 313 folder
pages, `style.css`, `search.json`, the scripts, the how-to pictures and the nine
county PDFs the same as the build apart from Cloudflare's email hiding and
analytics; `noindex` sent; and three report addresses returning 404.
`site/published-corners.txt` is unchanged.

Published a third time on 2026-12-23 at about 21:45 UTC, from main `79bca07`:
deployment `9b83329f`; the one before it, `f729ae54`, is the rollback. It carries
the front page's second city menu, which fills the four tasks, and "Use my
location" (PR 505), with two new files, `pick.js` and `city-lines.json`. The route
maps are still those of the earlier studies. 327 pages, 253 of them corner pages,
none added or removed. The checks before the upload were those of the entries
above, and every link a city gives the four tasks leads to a page and a part of
it. Checked live: all 313 folder pages, the scripts, `style.css`, `search.json`,
`city-lines.json` and the how-to pictures the same as the build apart from
Cloudflare's email hiding and analytics; both menus and the location button in a
browser at 390 and 1280 px, with no request holding the location; the Share
button on a phone; `noindex` sent; and three report addresses returning 404.
`site/published-corners.txt` is unchanged.

Published on 2026-12-24 at about 05:41 UTC, from main `01e88cc`: deployment
`7eea3001`; the one before it, `9b83329f`, is the rollback. It puts back the
street-change records that the rebuild of 2026-12-21 lost in five cities, live
without them since `7c683f71` on 2026-12-22 (PR 510). Stand-outs listed: San
Francisco 263 to 247, Oakland 59 to 53, Berkeley 44 to 39, Palo Alto 22 to 20,
Cupertino 12 as before. Of the 29 that left the lists, 9 are now under "Changed,
still watching" (Oakland 4, Berkeley 3, Palo Alto 2). The dated notes are back,
and the site build now stops on a folder made without its city's lists. It also
carries the front page's "Request a city" line (PR 508). The route maps are still
those of the earlier studies. 327 pages, 253 of them corner pages, none added or
removed. The site was built before the merge from a commit with the same content
as `01e88cc` (compared by git tree) and uploaded with the `wrangler` command of
`make publish`. Checked before the upload: no report, briefing or findings files;
`noindex` in `_headers`; every published corner address present; the text of all
313 folder pages against the live site, with only the changes above; and none of
the 29 places in any of the 23 decks. Checked live: those pages, the five cities'
crash maps, `style.css`, `search.json` and the scripts the same as the build apart
from Cloudflare's email hiding and analytics; the PDFs of the five cities and Los
Altos the same byte for byte; the San Francisco and Berkeley maps and the front
page in a browser; `noindex` sent; and three report addresses returning 404.
`site/published-corners.txt` is unchanged.

Published on 2026-12-24 at about 14:04 UTC, from main `2317885`: deployment
`69c7d9ed`; the one before it, `7eea3001`, is the rollback. Cloudflare labels it
`51ee226`, the commit the main checkout was on; the content is `2317885`. It
carries the 14 new route studies and 11 cities' redrawn crash maps (PR 515) with
the street change records of PR 507: San Francisco lists 234 stand-outs instead
of 247 (13 now under "Changed, still watching") and Palo Alto 19 instead of 20.
No ranking table changed. 328 pages: one added, the intersection page of Fell
Street at Masonic Avenue, now in `site/published-corners.txt`. The build was made
before the merge from the same content (compared by git tree) and uploaded with
the `wrangler` command of `make publish`. Checked before the upload: no report,
briefing or findings files; `noindex` in `_headers`; every published corner
address present; and every page's text against the live site. Checked live: the
text of all 314 folder pages the same as the build apart from Cloudflare's email
hiding; `style.css`, `search.json` and five cities' PDFs the same byte for byte;
city, crash map and route pages in a browser at phone and desktop widths;
`noindex` sent; and five report addresses returning 404. For about a minute after
the upload the new page returned 404 and a few PDFs were the old ones.

Published on 2026-12-24 at 15:56 UTC, from main `79789f5`: deployment
`ef2f6dbf`; the one before it, `69c7d9ed`, is the rollback. City pages and the
crash maps' pop-ups now say how many students use each route priority ("Up to
about N students a school day"), for school studies only, with a note on what the
number is (PR 516). Also in this main: the same wording in the private reports,
which are not on the site (PR 517), and two changes that alter no page (PRs 512
and 514). No ranking and no listed intersection changed. 328 pages, none added or
removed; 30 files differ from the build before: 10 city pages, 11 crash maps,
`style.css`, `search.json` (only the order of street names in four cities) and 7
map pictures (faint drawing noise). Uploaded with the `wrangler` command of `make
publish` from the build already checked. Checked before the upload: no report,
briefing or findings files; `noindex` in `_headers`; and every published corner
address present. Checked live: 344 pages load and send `noindex`; 332 of them
match the build and 12 differ only where Cloudflare hides email addresses (3 of
the 12 were read, and the route map pages were not compared); `style.css`,
`search.json` and `city.js` the same byte for byte; Mountain View, San Francisco
and Los Altos in a browser at phone width; and three report addresses returning
404. `site/published-corners.txt` is unchanged by this publish.

Published on 2026-12-24 at 19:16 UTC, from main `4825735`: deployment
`f2329cdc`; the one before it, `ef2f6dbf`, is the rollback. All 22 cities' maps
were redrawn (PR 522). 53 of the 509 stand-out intersections, in 14 cities, now
say that crashes are high along the whole street (PR 520). The crash maps'
timelines mark 108 listed street changes in 8 cities, where only Los Altos's 8
were marked before (PR 521), and seven San Francisco intersection pages gained a
list of changes. The lists say the changes are known "from public records and
local knowledge" (PR 519). Rankings, listed intersections and their order are as
before. One figure moved, from the correction to riders' ages in PR 511: Santa
Clara counts 89 crashes involving a cyclist 18 or under, was 88. 328 pages, none
added or removed. Uploaded with the `wrangler` command of `make publish` from the
build checked for PR 522; a second build, from the merged main and without map
pictures, had the same text outside the pictures and the deck slides that show
them. Checked before the upload: no report, briefing or findings files; `noindex`
in `_headers`; and all 253 published corner addresses present. Checked live: all
919 files load, send `noindex` and match the build, apart from Cloudflare's email
hiding and analytics; the street notes on two Fremont pages; the San Francisco
and Oakland maps in a browser at 390 and 1200 px, with 32 and 31 changes on their
timelines; and six report addresses returning 404. `site/published-corners.txt`
is unchanged by this publish.

Published on 2026-12-25 at 20:09 UTC, from main `b753fd1`: deployment
`abb3b18c`; the one before it, `f2329cdc`, is the rollback. All 22 cities' maps
were redrawn (PR 534). Zoomed out and part way in, the crash map now draws one dot
for each intersection, with its count where the number fits (PR 531), sized by how
crowded the city's crashes are and by the zoom (PR 533): small in San Francisco,
full size sooner in Los Altos. Also in this main: PRs 525 to 530, which changed the
map's code for other places. The 16,618 crashes, the rankings, the lists and their
order are as before. 328 pages, none added or removed. Against the build before, the
22 crash maps, their pictures and PDFs differ, as do two deck
pictures; the text of 20 city pages differs only in the PDF sizes they state, and
`search.json` only in the order of two pairs of street names. The PDFs' text differs
only in the print date, a reworded line of the key and where lines break. Uploaded
with the `wrangler` command of `make publish` from the build already checked, whose
content is the merged main's (compared by git tree). Checked before the upload: no
report, briefing or findings files; `noindex` in `_headers`; and all 254 published
corner addresses present. Checked live: 918 files load, send `noindex` and match the
build, apart from Cloudflare's email hiding, its analytics and white space; the San
Francisco, Berkeley and Los Altos maps in a browser at 390 and 1200 px, at six zooms;
and six report and briefing addresses returning 404. `site/published-corners.txt` is
unchanged by this publish.

Published on 2026-12-25 at 20:57 UTC, from main `1510586`: deployment
`1a8b3c5e`; the one before it, `abb3b18c`, is the rollback. All 22 cities' maps
were redrawn again (PR 537). The Risky and Stand-out views now size their circles by
how crowded they are and by the zoom, and number fewer of them while they are small:
the first 10, then 20, then all in the list (PR 536). A city with 20 or fewer
stand-out corners keeps those at full size. The Crashes view, the 16,618 crashes, the
rankings, the lists and their order are as before. 328 pages, none added or removed,
no page address changed. Against the build before, the 22 crash maps, 40 small pictures
taken from them and the PDFs differ; the text of the Napa and
San Rafael pages differs only in the PDF sizes they state, and `search.json` only in
its order. The PDFs' text differs only in the map's numbers and labels. Uploaded with
the `wrangler` command of `make publish` from the build already checked, whose content
is the merged main's (compared by git tree). Checked before the upload: no report,
briefing or findings files; `noindex` in `_headers`; and all 254 published corner
addresses present. Checked live: 918 files load, send `noindex` and match the build,
apart from Cloudflare's email hiding, its analytics and white space; the San Francisco,
Berkeley, Los Altos and Oakland maps in a browser at 390 and 1200 px, in both views at
five zooms, with the sizes, the numbers and the key as meant; and six report and
briefing addresses returning 404. `site/published-corners.txt` is unchanged by this
publish.

Published on 2026-12-25 at 22:21 UTC, from main `e171031`: deployment `9ef2f9c7`;
the one before it, `1a8b3c5e`, is the rollback. The guide's crash map pictures were
taken again, with the pop-up back in the picture of one corner, and its text now
says how the circles grow and when numbers show (PR 540). Also in this main, with no
change to the public pages: the reports' stand-out map sized like the site's (PR
539) and `make redraw` (PR 541). No map was redrawn: the 22 crash maps and their
PDFs are the same files as before. 328 pages, none added or removed. Against the
build before, 18 files differ: the guide page and six of its pictures; ten small map
pictures, by under 0.1% of their dots; and `search.json`, only in the order of four
pairs of street names. Uploaded with the `wrangler` command of `make publish` from
the build already checked, whose content is the merged main's (compared by git
tree). Checked before the upload: no report, briefing or findings files, with the
new `site/publishable.py` check passing; `noindex` in `_headers`; and all 254
published corner addresses present. Checked live: 918 files load, send `noindex` and
match the build, apart from Cloudflare's email hiding, its analytics and white
space; the guide with all its pictures at 390 and 1200 px; the San Francisco,
Berkeley, Los Altos and Oakland maps at both widths; and nine report, briefing and
slides addresses returning 404. `site/published-corners.txt` is unchanged by this
publish.

Published on 2026-12-26 at 00:40 UTC, from main `e468d6b`: deployment `26fc7cb9`;
the one before it, `9ef2f9c7`, is the rollback. Two changes together. The crash
maps' Streets view is drawn in teal, darker where more of a street's bike crashes
are (PR 543), and all 22 maps and their PDFs were redrawn for it. The 14 route map
studies are the exports of 2026-12-25 (PR 544), which draw traffic danger in
crimson for priority and pink for watch, and the guide's two route map pictures were
retaken. The 22 maps' 16,618 crashes, rankings and lists are unchanged. The street
tables of Fremont, Richmond and Santa Clara were refreshed first, in new folders:
one street in each has one recorded crash fewer, since marked a duplicate (Paseo
Padre Parkway 63, Macdonald Avenue 21, Monroe Street 39), and some expected figures
move slightly, with the same five streets in the same order. The private reports of
these three cities still have the figures from before. In the route exports the
trips, lists and page names are identical; the one new figure in their data is a
`count` on each traffic danger place. 328 pages, none added or removed. Checked
before the upload: no report, briefing or findings files (`site/publishable.py`),
`noindex` in `_headers`, and all 254 published corner addresses present. Checked
live: 918 files load, send `noindex` and match the build, apart from Cloudflare's
email hiding, its analytics and white space; the Streets view in San Francisco,
Oakland, Berkeley, Los Altos, Fremont, Richmond and Santa Clara at 390 and 1200 px
and seven zooms, with no name over another or a control; the route maps of Berkeley
High, Oakland Technical High, Civic Center BART and downtown Los Altos at both
widths, with and without traffic danger; and nine report, briefing and slides
addresses returning 404. `site/published-corners.txt` is unchanged by this publish.

Published on 2026-12-26 at 17:10 UTC, from main `35d72fc`: deployment `15b39c3f`;
the one before it, `26fc7cb9`, is the rollback. The 14 route map studies are the
exports of 2026-12-26 (PR 547): a Biking / Walking / Driving switch comes first, the
title says which is showing, and an address can start with the mode. The guide's text
and its two route map pictures match. The 11 cities with route maps moved to folders
of the same date, because each city's corner list names its route study; their crash
maps are unchanged. The same 921 files as before. Checked before the upload: no
report, briefing or findings files (`site/publishable.py`) and `noindex` in `_headers`.
Checked live: 919 files load, send `noindex` and match the build, apart from
Cloudflare's email hiding, its analytics and white space; all 14 studies at 390 px in
Biking and in Walking, from the address and with the switch; `#walking` and an older
link without the word on Oakland's study at 390 and 1200 px; a crash map pop-up's link
to the route map and the link back; and 154 report, briefing, slides and findings deck
addresses returning 404. `site/published-corners.txt` is unchanged by this publish.

Published on 2026-12-28 at 03:47 UTC, from main `60c87f2`: deployment `a7a0a46b`;
the one before it, `15b39c3f`, is the rollback. Walking goes live in all 22 cities
together (PRs 551 to 570): a walking crash map beside each biking map with a Biking /
Walking switch, walking lists and totals on the city and front pages, "Why here" and
"Worth looking at" lines, and corner pages that cover both ways of travelling, with
what the city's plan proposes there and a link to send an update. The 22 cities' maps,
biking and walking, were redrawn on 2026-12-27 (folders `_2026-12-27`), and the
guide's pictures and the shared-link picture were retaken. Plan lines leave out items
that are not the city's own open projects (`config/plans/plan_corrections.yaml`).
1,098 pages. 495 corner pages are new, all for walking, which makes 749; the new
addresses are in `site/published-corners.txt`. Built again from the merged main and
checked before the upload: no report, briefing or findings files
(`site/publishable.py`); `noindex` in `_headers`; all 254 corner addresses published
before and all 579 addresses of the live sitemap present; and no broken link among
21,630 between pages. Uploaded once, with the `wrangler` command of `make publish`.
Checked live: 1,457 files load, send `noindex` and match the build, apart from
Cloudflare's email hiding, its analytics and white space; the front page, two city
pages, three corner pages, the guide and the methods page at 390 and 1280 px, with no
picture missing and nothing past the edge; Oakland's biking and walking maps and San
Francisco's walking map at both widths, and the switch both ways on Oakland's, which
keeps the place; and 154 report, briefing, slides and deck addresses returning 404.
Known flaw: on 20 corner pages a space is missing before "On a state highway" or "On a
county expressway".

Published on 2026-12-29 at 04:24 UTC, from main `5936f16`: deployment `600c9133`;
the one before it, `a7a0a46b`, is the rollback. The 22 cities' maps, biking and
walking, were redrawn on 2026-12-28 (folders `_2026-12-28c`): crash diagrams draw what
repeats at an intersection, streets are matched to the police report more often, a turn
carries on past the crash as a thin dashed line, and a pedestrian who was not in the
road stands at the street's edge (PRs 574 to 577, 581 and 585). The tour decks cover
walking and biking, with a corner sketch that explains its dashed line (573, 579, 582
and 587). City-line corners name the city across the line (583, 584), and the space
missing before "On a state highway" is back (571). 1,098 pages, 749 of them corners;
`site/published-corners.txt` is unchanged by this publish. Built from the merged main
and checked before the upload: no report, briefing or findings files
(`site/publishable.py`); `noindex` in `_headers`; all 1,097 addresses of the live
sitemap present; and no broken link among 20,667 between pages. Uploaded once, with the
`wrangler` command of `make publish`. Checked live: 1,519 files load, send `noindex`
and match the build, apart from Cloudflare's email hiding and white space; the front
page, the general deck and those of Oakland, Palo Alto, Los Altos and San Francisco,
two corner pages, the guide and the route map guide at 390 and 1280 px, with no picture
missing and nothing past the edge; San Francisco's biking and walking maps, Los Altos's
biking map and Oakland's walking map at both widths; and 154 report, briefing, slides
and findings addresses returning 404. Known gaps: 3 corner pages and 26 places on city
pages say "On the city boundary" with no name, as no other city is within 30 m.

Published on 2026-12-29 at 14:49 UTC, from main `4b3f0e9`: deployment `eb20e0e2`;
the one before it, `600c9133`, is the rollback. City pages have a new section order:
the figures, the slide tour and a short row of links, the intersection lists, the crash
maps with a button each for biking and walking, streets to study, routes, changed
corners, hospital figures and "Take it to a meeting"; long lists and the
missing-reports chart fold. The front page's dots count bike and pedestrian crashes
together, and a walking example stands beside the biking one (PR 590). The maps are the
same (folders `_2026-12-28c`). 1,098 pages, 749 of them corners;
`site/published-corners.txt` is unchanged by this publish. Built from the merged main
and checked before the upload: no report, briefing or findings files
(`site/publishable.py`) and no links to them; `noindex` in `_headers`; all 749 corner
addresses published before and all 1,097 addresses of the live sitemap present; no
broken link among 20,644 between pages; and the front page, Los Altos, San Francisco
and Alameda at 390 and 1280 px, with Alameda's "one police agency stopped reporting"
link opening its folded chart. Uploaded once, with the `wrangler` command of `make
publish`. Checked live: 1,107 page, script, style and text files load, send `noindex` and match
the build, apart from what Cloudflare adds or hides (email addresses, its script); the same four pages at both widths; and 110 report,
briefing, residents' and slides addresses returning 404. Seconds after the upload one
load of Los Altos still gave the old page; every later one gave the new.

Published on 2026-12-30 at 00:46 UTC, from main `3ba1c0b`: deployment `823379e6`;
the one before it, `eb20e0e2`, is the rollback. On both crash maps the filters wait
behind one button (PR 598), and the years choose the crashes drawn in the Risky,
Stand-out and Streets views (PR 597). A parked car's opened door reads "Opening a door
into traffic". City pages have "Patterns across the city", what is more common in the
city's crashes than in a typical city here (PR 600), and corner pages can name the
violation police recorded most (PR 599). "Before a meeting" has a step to check what has
changed (PR 596). The biking maps have the wording of PR 592, and scripts and styles
carry their contents in their names (PR 594). All 22 biking and 22 walking maps were
remade (folders `_2026-12-29b`, PRs 595 and 602); between the old and new data only
the door wording differs. PR 601 is not in it. 1,098 pages, 749 of them corners;
`site/published-corners.txt` is unchanged by this publish. Built from the merged main
and checked before the upload: no report, briefing or findings files
(`site/publishable.py`); `noindex` in `_headers`; all 749 corner addresses published
before and all 1,097 addresses of the live sitemap present; no broken link among 30,086
inside the site; a share picture for every page; and the front page, Oakland, San
Rafael, Los Altos, both of Oakland's crash maps, a route map, a corner and a methods
page at 412 and 1280 px, with Alameda, Redwood City and Santa Clara at 1280.
Uploaded once, with the `wrangler` command of `make publish`. Checked live: all 1,098
pages and 429 other files match the build, apart from what Cloudflare adds or hides
(email addresses, its scripts); 139 old and short addresses lead to a page; the filter
button, the years and the biking and walking switch work; and 154 report, briefing,
residents', slides and findings addresses return 404. Known gap: on a phone, the count
under the years in the Risky, Stand-out and Streets views includes crashes just beyond
the city line, so it is higher than the Recorded crashes view's; a fix is on its way.

Published on 2026-12-30 at 03:07 UTC, from main `69fa076`: deployment `5406ea72`;
the one before it, `823379e6`, is the rollback. On phones the count under the years in
the Risky, Stand-out and Streets views now counts the city's crashes, as the Recorded
crashes view does, and names the city, which closes the gap noted above. The key starts
closed up to 1,000 px wide, and the key and the scale bar stand above the credits
(PR 605). Corner pages, decks and city pages say where an intersection has a traffic
signal and suggest what fits one (PR 601). The street data page lists what a city can
do, most useful first (PR 603). All 22 biking and 22 walking maps were remade (folders
`_2026-12-29c`, PR 606): every crash, ranking and list is the same as before, and so is
the text of the 109 PDFs. 1,098 pages, 749 of them corners; `site/published-corners.txt`
is unchanged by this publish. Built from the files of the merged main and checked before
the upload: no report, briefing or findings files (`site/publishable.py`); `noindex` in
`_headers`; all 749 corner addresses published before and all 1,097 addresses of the
live sitemap present; no broken link among 30,086 inside the site; the pages of the last
publish at 412 and 1280 px, with the street data page and three corners with a signal;
the phone count equal in every view on both maps of six cities; and the key at 768, 820,
1024 and 1280 px, in reach and clear of the credits. Uploaded once, with the `wrangler`
command of `make publish`. Checked live: all 1,098 pages and 431 other files match the
build, apart from what Cloudflare adds or hides (email addresses, its scripts); the same
counts, key sizes and pages; the filter button, the years and the biking and walking
switch; 139 old and short addresses lead to a page; and 154 report, briefing,
residents', slides and findings addresses return 404.

Published on 2026-12-30 at 07:26 UTC, from main `83a21b6`: deployment `4b57ed43`;
the one before it, `5406ea72`, is the rollback. City pages open with "What could help":
the changes to streets that the city's crash patterns point to, the action first
(PR 608). The rest of the page leads with walking or biking, whichever has more of the
worst crashes, and says less twice (PR 609). Tour decks have a "What could help" slide
and one intersection up close (PR 610). Actions on turning drivers and car doors link to
a source (PR 611, whose other changes are to the private reports). The maps are the same
as in the last publish. 1,098 pages, 749 of them corners; `site/published-corners.txt` is
unchanged. Built from the files of the merged main and checked before the upload: no
report, briefing or findings files (`site/publishable.py`); `noindex` in `_headers`; all
749 corner addresses published before and all 1,097 addresses of the live sitemap
present; no broken link among 30,495 inside the site; "What could help" and the tour card
on all 22 city pages, and the slide in the Mountain View, Oakland and overall decks.
Uploaded once, with the `wrangler` command of `make publish`. Checked live: the 1,097
pages of the sitemap and 429 other files match the build, apart from what Cloudflare adds
or hides (email addresses, its scripts); 139 old and short addresses lead to a page; and
154 report, briefing, residents', slides and findings addresses return 404.

Published on 2026-12-30 at 16:51 UTC, from main `1c515b4`: deployment `7d7aac0f`;
the one before it, `4b57ed43`, is the rollback. Los Altos has 16 more street changes
from the city council's packets (PR 616), and its maps are redrawn with them (PR 617):
Los Altos Avenue / Margarita Court leaves the biking stand-outs, now seven, for
"Changed, still watching", and the five below it move up one. The first
intersection a tour deck names is one it shows (PR 614). PRs 612 and 615, also on main,
change only the private reports. 1,098 pages, 749 of them corners;
`site/published-corners.txt` is unchanged. Built with the command of `make site` (no
`--reports`) from a clean worktree at that commit, with `--root` at the main checkout,
and checked before the upload: no report, briefing or findings files
(`site/publishable.py`); `noindex` in `_headers`; all 749 corner addresses published
before and all 1,097 addresses of the live sitemap present. Set beside the live site,
16 pages differed in more than the style sheet's name: 12 of Los Altos, and the home,
region, Cupertino and overall deck pages. Uploaded once, with the `upload` and
`wrangler` commands of `make publish`. Checked live: the 1,097 pages of the sitemap and
429 other files match the build, apart from what Cloudflare adds or hides (email
addresses, its scripts); 139 old and short addresses lead to a page; and 154 report,
briefing, residents', slides and findings addresses return 404.

Published on 2026-12-30 at 18:37 UTC, from main `a2c9b05`: deployment `caa01be8`;
the one before it, `7d7aac0f`, is the rollback. The biking maps' key shows a picture and
its meaning for each mark on a crash diagram, in place of one gray sentence, and the
walking maps' key says what "+2 more" counts (PR 619). "How to use this site" explains
the dashed "+4" box and points to the key. Both maps are remade for all 22 cities with that key (PR 621): the crashes, the
rankings and the lists are the same as before. 1,098 pages, 749 of them corners;
`site/published-corners.txt` is unchanged. Built from the files of the merged main and
checked before the upload: no report, briefing or findings files (`site/publishable.py`);
`noindex` in `_headers`; all 749 corner addresses published before and all 1,097
addresses of the live sitemap present; the new key, open on Oakland's biking and walking
maps at 412, 820 and 1280 px, with nothing cut off; and the phone count equal in every
view on both maps of six cities. The Finnish key was not looked at in a browser: no city
on the site uses it, and the tests cover its words. Uploaded once, with the `wrangler`
command of `make publish`. Checked live: all 1,098 pages and 429 other files match the
build, apart from what Cloudflare adds or hides (email addresses, its scripts); the same
counts and keys; 139 old and short addresses lead to a page; and 154 report, briefing,
residents', slides and findings addresses return 404.

Published on 2026-12-30 at 21:30 UTC, from main `adfa0f9`: deployment `e35ab695`;
the one before it, `caa01be8`, is the rollback. The city pages list risky intersections
and streets to study for walking, as they do for biking (PR 623); give next steps on the
lists of intersections and the route priorities (PR 624); name the places behind each line
of "What could help" (PR 625); and say each caution once, with the links at the top in
groups (PR 626). "Improve the street data" has a new section, "How to ask about police
reports" (PR 624). PR 620, which came in too, changes the private reports, which
are not on the site. No map was remade. 1,098 pages, 749 of them corners, at the same
addresses as before: `site/published-corners.txt` is unchanged. Against the build
published before, the 22 city pages, that how-to page, the style sheet and the search
index changed, 21 pictures were added (the walking risky lists; Pleasanton has too few
pedestrian crashes to rank), and 13 pictures of maps differ by a few pixels. Checked
before the upload: no report, briefing or findings files (`site/publishable.py`);
`noindex` in `_headers`; every address published before present; no broken link on the
changed pages; and six city pages at 1200 and 390 px, with no sideways scroll. Uploaded
once, with the `wrangler` command of `make publish`. Checked live: all 1,546 files match
the upload, apart from what Cloudflare adds or hides (email addresses, its scripts), each
sent with `noindex`; Oakland's two crash maps, deck and one intersection page open with no
errors; 139 old and short addresses lead to a page; and 154 report, briefing, residents',
slides and findings addresses return 404.

Published on 2026-12-31 at 01:58 UTC, from main `e75f96f`: deployment `a904808d`;
the one before it, `e35ab695`, is the rollback. Both crash maps of all 22 cities were
drawn again, into the folders dated 2026-12-30c, and the 14 route studies' maps come from
their folders dated 2026-12-30 (PR 636). On the crash maps: links from the pop-ups to the
intersections' own pages, and ranks as "#3 of 20" (PR 627); "Worth looking at" on the
cards, shorter lists and the background map under Layers (PR 629); the Recorded crashes
panel, which opens with the city's totals and lists the intersections with the most
crashes in view (PR 630); a header that holds still from view to view (PR 632); and
pop-ups that step clear of the key (PR 634). The city pages and the guide say "Priority
places", as the route maps now do (PR 633). The crashes, ranks, lists and student counts
are the same in every city; `corner_states.json` differs in the 11 cities with route
studies, in the route folders' names alone. 1,098 pages at the same addresses as before:
`site/published-corners.txt` is unchanged. Checked before the upload: no report, briefing
or findings files (`site/publishable.py`); `noindex` in `_headers`; no broken link; all
1,498 links from the pop-ups to a page; 384 "Worth looking at" lines the same on the map
as on the city page; the panel's totals the same as the city page's on all 44 maps; the
header and key at 412, 820 and 1280 px in three cities; and printed pages. Uploaded once,
with the `wrangler` command of `make publish`. Checked live: all 1,546 files match the
upload, apart from what Cloudflare adds or hides (email addresses, its scripts), each sent
with `noindex`, nine of them only once its cache had caught up; 139 old and short addresses
lead to a page; and 176 report, briefing, residents', slides and findings addresses return
404.

Published on 2026-12-31 at 03:40 UTC, from main `06319cd`: deployment `1dbf2650`;
the one before it, `a904808d`, is the rollback. The nine county hospital pages and the
California page cover people hurt walking beside people hurt biking, with police figures
by city, and leave out more detail to protect hidden counts (PRs 631 and 637). The home
page and "Find bicycle injury figures" say so. The city decks' hospital slide names the
years its rates are for, 2023–2024 (PR 641), and 17 decks no longer give the most any age
group's share with a motor vehicle can be, as most county reports no longer print it by
age. "Improve the street data" links each license to its official page (PR 635). No map
was remade. 1,098 pages at the same addresses as before: `site/published-corners.txt` is
unchanged, and all 749 intersection pages are the same files. Checked before the upload:
no report, briefing or findings files (`site/publishable.py`); `noindex` in `_headers`; no
broken link; the ten hospital pages and PDFs the same, in text, as the previews Geoff saw;
the ten reports written again with the merged code, which refuses one that gives a hidden
count away; no figure in a PDF that its page lacks; and 2023–2024 on all 23 decks. Two
builds were not used: the first had the title's years on the decks, and the second, made
while the tests ran, lacked the drawings of 31 Berkeley intersections, which `build.log`
gives as warnings. Uploaded once, with the `wrangler` command of `make publish`. Checked
live: all 1,546 files match the upload, apart from what Cloudflare adds or hides (email
addresses, its scripts), each sent with `noindex`; the hospital pages, home, Los Altos,
Oakland's deck and the methods page at 1280 and 390 px, with no sideways scroll and no
script error; every old link into a hospital page still lands; 139 old and short addresses
lead to a page; and 176 report, briefing, residents', slides and findings addresses return
404.

Published on 2026-12-31 at 06:34 UTC, from main `6e2f345`: deployment `33fd6762`;
the one before it, `1dbf2650`, is the rollback, and the only older version still at
Cloudflare. Both crash maps of all 22 cities were made again, into the folders dated
2026-12-30d, and the 14 route studies' maps come from their folders dated 2026-12-30b
(PR 644). Risky and Stand-out open on the top 10, on the map and in the list, with a button
for all of them (PR 642). The route maps open on the top 3 streets and top 3 crossings, and
their crash layers follow Biking and Walking (PR 639, with walkbike-routes PRs 234 and 235).
The city pages list each study's top crossings and top streets apart (PR 640). The guide's
two route map pictures are retaken. The crashes, ranks, lists and data files are the same in
every city; `corner_states.json` differs in the 11 cities with route studies, in the route
folders' names alone. 1,098 pages at the same addresses as before. The 22 new files are
`crash-map-popups-walking.json` and `crash-map-lists.json`, which the route maps read, in
those 11 cities. Checked before the upload: no report, briefing or findings files (`site/publishable.py`); `noindex` in
`_headers`; no broken link; the 25 hospital files the same as the live ones; the city pages'
places the same as the route maps' in all 14 studies, walking and biking; the crash layers in
Mountain View, Oakland and San Francisco against the crash maps, in both modes at 390, 820
and 1280 px; all 32 links from "Also a stand-out intersection"; and the top 10, its button,
shared links and print. Uploaded once, with the `wrangler` command of `make publish`. Checked
live: all 1,568 files match the upload, apart from what Cloudflare adds or hides (email
addresses, its scripts), each sent with `noindex`, three of them only once its cache had
caught up; 11 pages at three sizes, with no sideways scroll and no script error; 139 old and
short addresses lead to a page; and 176 report, briefing, residents', slides and findings
addresses return 404.

Published on 2026-12-31 at 16:33 UTC, from main `7108295`: deployment `a2f9deb1`; the one
before it, `33fd6762`, is the rollback. No map was made again. The city pages and the home page say walking and biking where they point to
the injury figures by county, and say whom those figures count; the decks' slide on ages says
its rate is for bike injuries (PR 646). The main how-to guide matches the city pages and
crash maps as they are now, with nine of its pictures retaken from the demo city (PR 647).
The guide to the route maps changed in walkbike-routes (its PR 237), but that is not on the
site yet: the build reads the copy in the newest route export. 1,098 pages at the same
addresses as before, all 749 published corner pages among them; none is new, so
`site/published-corners.txt` is unchanged. Checked before the upload: no report, briefing or
findings files (`site/publishable.py`); `noindex` in `_headers`; no broken link; and,
against the build before, only the wording of those two changes, the guide's pictures, and
21 small map pictures that were drawn again differ, with the maps, county pages and PDFs the
same. Uploaded once, with the `wrangler` command of `make publish`, from a build of the same
files as that main. Checked live: all 1,568 files match the upload, apart from what
Cloudflare adds or hides (email addresses, its scripts), each sent with `noindex`; ten pages
at 390 and 1280 px, with no sideways scroll, missing picture or script error; the old link
to the guide's injury section still lands on it; 139 old and short addresses lead to a page;
and 176 report, briefing, residents', slides and findings addresses return 404.

Published on 2026-12-31 at 20:12 UTC, from main `5c3907e`, as Safer Corners in a new Pages project,
`safer-corners`: deployment `60052a2d`, the project's first, at `safer-corners.pages.dev`. Its own
domain and the forwarding of old links were not set up then, and the old project,
`bike-safety-ca`, was left as it was at `a2f9deb1`. Places are under `ca/` and the name, logo and
addresses are new (PR 649); the how-to pictures show them (PR 651); and there is an Experimental
page, with walking and biking maps of Toronto and Melbourne (PRs 650, 652 and 653). No other map was
made again. 1,103 pages. All 749 published corner pages are among them, now under `ca/`; none is new,
so `site/published-corners.txt` is unchanged. Checked before the upload: no report, briefing or
findings files (`site/publishable.py`); `noindex` in `_headers`; no old name or address in a page; no
broken link; and every address in the old site's map, every published corner page and 139 old file
names, forwarded, reach a page. Uploaded with the `wrangler` command of `make publish`, from the same
folder as the preview `258ede02` that Geoff had looked at: every file was already there. Checked
online: 60 files picked at random match the upload; 19 pages and the four new maps at 390 and 1280 px,
with no sideways scroll, missing picture or script error; 60 old addresses, forwarded, open; `/ca/`
goes to the home page; and two report and findings addresses return 404.

Published again on 2026-12-31 at 20:35 UTC, from main `bdb86b6`: deployment `1a3afdc1`; the one before
it, `60052a2d`, is the rollback, and the preview `49fae3b1` is the same files. The home page has a card
for the experimental maps in place of a line that was easy to miss (PR 654). Against the build before,
only the home page, the style sheet, 22 small map pictures drawn again and the order of two street
names in the search file differ. 1,103 pages at the same addresses, so `site/published-corners.txt` is
unchanged. The checks before the upload were the same as for the first, and main's own had passed.
Checked online: six pages and the four experimental maps at 390 and 1280 px, with no sideways scroll,
missing picture or script error; 60 files picked at random match the upload; 60 old addresses,
forwarded, open; and two report and findings addresses return 404.

Between the two, at about 20:31 UTC, Geoff connected `safercorners.org` to the project in the
Cloudflare dashboard, with the redirect rule for `www` and `us` (302). The second publish was checked
there too. The rules that forward bikesafetyca.org were not on yet.

## Goal

One public place where city staff, Safe Routes to School teams and advocates
can see, for each city we have tested:

- where people on bikes are being hurt (the crash map),
- where the risk model expects trouble (the predicted-risk map and top
  corners),
- how children get to school, and to places like downtown Los Altos, and
  where those routes meet traffic (from walkbike-routes),
- how the county compares on emergency department visits and hospital
  admissions for bicycle injuries (the EpiCenter reports).

## When

Launch once these are settled:

1. The risk model is final enough to show without a "draft" label.
2. The hospital figures (ED visits and admissions) are final.
3. walkbike-routes is either out of draft or its section on the site carries
   a clear "draft" label (see the open questions at the end).

The site plumbing can be built before then and deployed privately (see
"Private preview").

## Hosting

Cloudflare Pages, uploaded directly from a laptop with
`npx wrangler pages deploy site/ --project-name <name>`. Chosen over Firebase
(which hosts geoffdavis.net) because:

- no bandwidth limit or bill if a map is shared widely (Firebase's free plan
  stops serving after about 360 MB a day);
- Cloudflare Access can password-protect the site, or a part of it, for up to
  50 people free, for showing drafts to a city before they are public;
- built-in analytics without cookies.

Limits to keep in mind: 25 MB per file and 20,000 files per site. Today's
largest map is 8.4 MB (San Francisco). A citywide Los Angeles map could come
near the limit; showing Los Angeles by Community Plan Area keeps each file
small.

The site cannot be built in CI, because the crash records in `data/` are not
committed. Every build and deploy runs locally.

Domain: `bikesafetyca.org`, registered at Porkbun on 2026-12-03, with its
nameservers pointed at Cloudflare (the registration stays at Porkbun). Pages
serves a bare domain only when the domain is a zone on the same Cloudflare
account; a `www` subdomain alone could have used a CNAME with the DNS left at
Porkbun. Both `bikesafetyca.org` and `www.bikesafetyca.org` are added under
the project's Custom domains, which creates their proxied CNAME records to
`bike-safety-ca.pages.dev`. No records are added by hand. The first idea, a
subdomain of geoffdavis.net, was dropped.

The site is open, not behind a login, from its first publication; `public:
false` keeps it out of search results until launch.

## Where the code lives

Decided 2026-11-30: in this repository, `site/cities.yaml` for the settings
and `src/bike_safety_ca/site/` for the build, not a separate repository; it
can move out once walkbike-routes covers more cities. The original proposal
was a new repository holding:

- `cities.yaml`: the cities to publish, each with its county, the
  bike-safety-ca output folder, the walkbike-routes output folders, and
  headline numbers or a pointer to where they are read from;
- page templates (Jinja) and one stylesheet;
- `build.py`: reads `cities.yaml`, copies the current outputs from
  `../bike-safety-ca/output/...` and `../walkbike-routes/output/...` into
  `site/`, renders the pages, and checks the result (below);
- `make site`, `make preview` (deploy to a preview URL) and `make publish`.

`site/` is not committed. The repository holds templates and settings only,
so the rules on record data are simple to keep: no crash, party or victim
records, no EpiCenter tables beyond what the published reports already show.

Neither project needs to know about the site. Each only needs to write its
outputs to paths the build can find. One change is needed for that, below.

## Stable paths

Output folders today are dated (`output/los_altos_2026-11-22/`). The site
uses fixed paths instead, so links sent to city staff keep working:

```text
/                              home
/methods/                      how the maps and model work
/credits/                      sources and licences
/<city>/                       city page
/<city>/crash-map.html
/<city>/predicted-risk.html    if the risk view is a separate file
/<city>/routes.html            all schools and other destinations on one map
/<city>/<name>.pdf             print versions
/county/<county>/              hospital report as HTML, with its PDF
```

`cities.yaml` names which dated folder feeds each city, so updating a city
is a one-line change and a rebuild. Each page states the data period and the
date it was built ("crashes 2015–2024, updated November 2026").

## Pages

### Home

- One paragraph: what this is, who it is for, and that it comes from public
  records.
- The cities, as a simple list grouped by county to start (a clickable
  California map can come later). Each city has one or two headline lines,
  for example the number of cyclist injury crashes in the last five years and
  the top-ranked corner.
- Links to Methods and Credits.

### City page

- The crash map and the predicted-risk view, opened in a new page (they are
  large). A small static image of each as the link, so the city page itself
  stays light.
- The top corners list, with a sentence on what "top" means.
- Routes to school and to other destinations, from walkbike-routes: one map
  for the city with every destination on it, and its "fix first" list.
- PDF downloads.
- "Hospital visits in <county>" with a one-line figure and a link to the
  county page.
- Credits for everything on the page.

### County page

The hospital report (today `hospital_<county>.md` and `.pdf`) turned into
HTML, with its charts. Only counties with at least one published city at
first; the statewide e-bike report can have its own page.

### Methods

Written for city staff, not statisticians: what the crash map shows and
leaves out (police reports miss most falls), what the risk model predicts,
how far to trust it, and what walkbike-routes models. Drawn from
`docs/guide.md` and the walkbike-routes README, and linked to them.

## Credits and obligations

- TIMS and CCRS credit lines on every page with crash-derived figures (the
  maps already carry them).
- CDPH/EpiCenter credit on every hospital figure, and **tell CDPH of the
  publication** (<EpiCenter@cdph.ca.gov>) when the hospital pages go live, as
  the EpiCenter user agreement asks.
- OpenStreetMap and Census Bureau credits where their data is used.
- A short "about" line: who made this, how to report a mistake.

## Checks in `build.py`

Before a deploy, the build fails if:

- any file is over 25 MB;
- a page links to a file that is not in `site/`;
- a page with crash-derived figures lacks the TIMS and CCRS credits, or a
  hospital page lacks the CDPH credit;
- a file under `site/` is not one the build put there (no stray tables or
  logs from `output/`). The build copies by an allow-list of file types and
  names, never whole folders.

## Private preview

Until launch, deploy to the Pages project behind Cloudflare Access (an email
list), or use only preview URLs, which are not linked anywhere. Useful for
showing a city its page before it is public.

As Cloudflare's documentation reads in December 2026:

- "Enable access policy" in the project's settings protects the preview
  addresses only, not `<name>.pages.dev` or a custom domain. Protecting
  those takes an Access application of its own; the steps are under "Known
  issues" in the Pages documentation.
- Every preview address is served with `X-Robots-Tag: noindex`. The main
  address is not, which is why the build adds its own `_headers` until
  `public: true`.
- With no `404.html`, an unknown address returns the home page. The build
  writes one.

## Changes needed in the two projects

- **bike-safety-ca:** nothing required at first; the build reads today's
  dated folders. Later, possibly a small JSON summary per city (headline
  numbers, data period) so the build does not parse markdown.
- **walkbike-routes:** a Los Altos run with schools and downtown in one map
  (`los_altos_schools.yaml` and `los_altos_downtown.yaml` exist as separate
  configs). Its `manifest.json` may already give the build what it needs.

## Later

- Crashes and predicted risk along the school routes, in one view: which
  streets carry many children's trips and score high risk. A modelling task,
  not part of the first site.
- A clickable state map on the home page.
- Per-school route maps if people ask for them (about 5 MB each).

## Open questions for Geoff

1. Site name and subdomain.
2. Which cities go in the first release. Candidates: the cities with
   configs where the model has been checked (Los Altos, Palo Alto, San
   Francisco, ...).
3. Show walkbike-routes as "draft" at launch, or wait for it?
4. Which other destinations besides schools, per city (downtown Los Altos is
   one)?
5. Should hospital pages cover every California county, or only the counties
   of published cities?
6. A separate repository for the site, as proposed, or a `site/` folder in
   bike-safety-ca?

## Decisions, 2026-11-30

- First release: Bay Area cities. Starting with Los Altos, Mountain View,
  Palo Alto and San Francisco; others as their outputs are rebuilt.
- No cross-city comparison numbers on the home page (riding levels and
  police reporting differ by city); each city page shows its own counts.
- walkbike-routes export format agreed (owned and documented there):
  `output/<study>/site/site.json` (version 1) plus `map.html`, a `publish:
  true` flag per study, `priority` entries with `where`, `why`, `people`,
  `mode`, credits per layer, crash layers left out, several studies per
  city. The site copies only the files `site.json` names.
- City of Los Altos layers may be published with credits: no licence is
  stated, and County of Santa Clara v. Superior Court (2009) holds that
  public-record GIS data cannot be restricted by copyright or licence.
  VTA's terms for its bikeways data were checked on 2026-12-03: the ArcGIS
  item "Santa Clara County Bikeways 2023" (owner SCVTA.GIS, public) gives
  its licence as "Credit to VTA." and states no other condition. VTA's
  data portal (data.vta.org) could not be read by an automated fetch, so
  any terms shown only there are unchecked; vta.org has no terms-of-use
  page and carries a general "all rights reserved" notice that does not
  mention the data. The routes maps credit VTA by name.
- Crash maps for the site: `map_margin_m` keeps a pooled city's map to the
  city (#43), and streets are written compactly (#44).
- Still to do: shared code and CSS split out of the maps (data and code in
  separate script blocks first, in both projects); deployment; the county
  report rebuilt with its charts (its EpiCenter tables are not on disk now).
