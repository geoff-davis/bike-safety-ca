# County profile

Status: started 2026-12-01 (Geoff approved the plan). Branch `county-profile`,
worktree `../bike-safety-ca-county-profile`.

## Goal

The Santa Clara County page on the public site reads like the state profile:
a chart per section with a short takeaway under each, tables in an appendix,
no "What the full version would add" section. Takeaways go into the state
profile too.

## Design

1. Download (`hospital/epicenter.py`): a county-profile mode that runs the
   profile's queries (`STATEWIDE_QUERIES` over `STATEWIDE_YEARS`, and
   `TREND_QUERIES` over `YEARS`) with the county filter, saved under the
   same file names (`ed_state_*`, `hosp_state_*`) in their own folder, e.g.
   `data/raw/epicenter/santa_clara_profile`. The names stay so `profile.py`
   reads them unchanged. Geoff clicks the EpiCenter agreement; the
   downloader never does.
2. Profile (`hospital/profile.py`): a place option (title "Santa Clara
   County" instead of California, residents for that county from the PEP
   folder). Small counts: EpiCenter withholds small cells; `profile.py`
   already marks suppressed figures. Where a chart is too thin, merge age
   groups rather than show gaps (decide after seeing the real tables).
3. Takeaways: a "what this shows" paragraph under each chart, computed from
   the figures (not hand-written), in both state and county profiles.
4. Site: `site/cities.yaml` county `hospital:` points at the county profile;
   the older county report (`hospital/report.py`, with its "full version"
   section) is no longer used by the site.

## Steps

- [x] downloader mode + tests (`--profile`; `plan(..., profile=True)`)
- [x] profile place option + tests (`--county`; `_residents` filter; title,
  source line and file name `hospital_profile_<county>.md`)
- [x] takeaways: already there (each section opens with computed `key_points`); the county profile inherits them
- [x] review (Codex): accepted round 2 (CPROF-001 fixed); commit waits for Geoff
- [x] Geoff ran the download (2026-12-01); county profile built; site
      points at it. County changes (joined ages, clear-extreme takeaways,
      admitted chart dropped): branch `county-page`, review accepted round 3.
