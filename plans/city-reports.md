# City action reports

Approved 2026-12-09 (pilot cities Los Altos and Mountain View). The full plan
is the project's plan document; this is the part the code follows.

A short, printable report for each city: a prioritized list of stand-out
corners, what the school route studies found at them, what their crashes have
in common, and suggested next steps. The data picks and orders the places; a
language model only words them from a fixed facts file, and a check confirms
every figure the text cites.

## Phases

1. **Facts file** (`python -m bike_safety_ca.actions`, done in this change):
   `output/reports/<city>/facts.json`, every figure pre-worded under a stable
   id. Review gate: Geoff looks at both pilot cities' files before phase 2.
2. Narrative from the facts by a language model, with a check that each cited
   figure is in the file.
3. A printable report page per city, built with the site.

## Settled

- Corners are ranked within a city only, never across cities: extra crashes
  (recorded minus typical) plus 1 for each fatal or serious-injury crash
  (lowered from 2 on 2026-12-09, so one serious crash does not outweigh two
  more crashes).
  Corners resting on two crashes or fewer are left out unless one was fatal or
  serious. School-route use breaks ties only. 5 to 10 corners; 3 or more on
  one street become a corridor entry.
- Routes are matched to a corner within 30 m. A school counts when at least 5
  potential trips to it pass.
- A pattern is kept when it is at 3 corners or half the list, whichever is
  fewer.
- Next steps come from a fixed menu of process steps (safety study, corridor
  study, Safe Routes to School, review of severe crashes, of a repeated
  pattern, check against the city's plan); no engineering treatments.
- Corners resting on two crashes or fewer, none severe, are listed apart as
  places to watch (decided 2026-12-09): up to 5, ranked by the potential walking
  and cycling trips through them from the route studies; heavily used when at
  or above the median at the city's stand-out corners. Next steps stay process
  steps. This version is written for city staff and committee members; an
  advocate version comes later. Data downloads are not redistributed yet.
- The printable page was built next (2026-12-09), from the facts alone, by the
  site build with `--reports` for cities switched on in `site/cities.yaml`; the
  language-model narrative follows and is part of the first public version.
- The check against the city's own plan (`actions.plan_check`) is internal and
  not published. The hand-made table of plan projects stays outside the
  repository.
