# Review: timeline-changes

## Current state

- Status: complete, accepted in round 2
- Next action: none
- Base commit: `8089370`; snapshot: `/tmp/bsc-review/timeline-changes-r2/`
- Open findings: none
- Decisions needed from the user: the merge (not the reviewer's)

## Loop

- Loop ID and round: `timeline-changes-1`, round 1 of at most 3
- Implementer: `bsc-implementer-4` (Claude), over Remote Control, no pane.
  Reply only by appending to this file; send no Herdr prompt.
- Reviewer (every round): `bsc-reviewer` (Codex)
- Authorized scope: review requests and replies only
- Expires (UTC): `2026-12-24T18:29:22Z`

## Handoff, round 1

- Tree: `e7041ef0ff694d0abf4e3699351dff0476c2ae24`
- Tier: Standard
- Problem: a pop-up's crash timeline marks street changes only from the file a
  city's config names (`timeline_events`), and only Los Altos's names one. The
  change lists of six more cities reach the changed-corner marks and the
  intersection pages, but not the timelines.
- Intended behavior and acceptance criteria:
  1. The report step reads the city's lists from `change_files.yaml`
     (`change_files.of`, by the city's name) with no config setting, and marks
     each change once on the listed corner nearest it, within 30 m
     (`events.LIST_M`), the distance intersection pages use. A config's own
     `timeline_events` file still works at 40 m, and is not read twice when it
     is one of the lists.
  2. The map keeps a record of the lists its timelines were made from
     (`EVENTS_FROM`, shaped as `rough_change.json`'s). The site build stops
     when the record is not of the lists as they are now, and warns, without
     stopping, for a map drawn before the record existed.
  3. Intersection pages read the same lists by the same mapping. This adds San
     Francisco's `sf_quick_builds.yaml`, which they had left out.
- Changed areas: `report/events.py` (`on_lists`, `attach`),
  `report/movement.py` (`build`, `page`), `report/__main__.py`,
  `checks/change_files.py` (`of`, `map_problem`), `site/build.py`
  (`check_change_lists`), `site/corner_history.py` (`listed_changes`), one
  constant in `movement_map.html`, comments, docs, tests.
- Verification, run by the implementer: `make check` passed (2,617 tests); after
  it only `plans/timeline-events-252.md` changed. With the cities' real lists
  and today's 11 maps' listed corners: Los Altos's eight changes come out as they
  are on its map now; every changed corner the marks name has its change on the
  timeline; at 30 m every listed corner that was compared agrees with its page.
- Browser look, with the new values put into four drawn maps, at 390 and
  1200 px: the most crowded timeline has four changes, three within seven
  months, and reads "1–3" and "4", as its intersection page draws it. Nothing is
  wider than its space. In print, pop-ups are not drawn, as before. A shared
  link to a crash opens its pop-up as before; that one has no timeline.
- Condition inventory:

  | Condition | Test or probe | Caught / survived / not exercised | Note |
  | --- | --- | --- | --- |
  | one change on two lists; another city's; 36 m away; at no listed corner | `test_the_timelines_take_the_city_s_change_lists` | caught | with and without the config's own file |
  | record of other lists, of none, edited since, missing | the two new tests in `test_change_files.py` | caught | |
  | the command passes the city's lists | `test_commands.py` | caught | |
  | a mistake in a repository list | `test_every_city_s_change_lists_can_be_drawn` | caught | |

- Settled decisions (do not re-report): old maps warn and do not stop, because
  the change must not block a publish or force a redraw. Changes at no listed
  corner are counted in one log line, not each named: Oakland's list has over
  a thousand.
- Known limitations and out of scope: publishing and redrawing. The list's
  heading wording is changed in PR 519.

## Verdict, timeline-changes-1, round 1

- Tree: e7041ef0ff694d0abf4e3699351dff0476c2ae24
- No blocking findings. The report uses the mapped lists, avoids loading Los Altos's configured list twice, and records the city entries for the site build to check.
- TC-01 (confirmed, nonblocking) in `docs/guide.md:859`. The guide promises a warning for an unmatched change. For a list entry 36 m from the nearest listed corner, `movement.py:1170` passes `tell=False` and `events.py:405` includes it only in the summary at INFO level. Clarify that individual warnings apply to separate config events. Keep the agreed summary behavior.
- All 183 tests across the five changed test files passed. The staged diff passed the reverse application check. Using each change's own coordinates as candidate corners, I compared the map events with the merged intersection-page entries across all eight mapped cities. All matched, including San Francisco's two lists. I did not repeat the browser checks or use live maps.
- Verdict: accepted

## Handoff, round 2

- Tree: `11c7c4c6d3c1980b513ce0ed8f6e06a758e83087`
- TC-01 fixed: `docs/guide.md` now says each unmatched change in the config's own
  file is logged as a warning, and those in a street change list are only counted.
- Nothing else changed. `make lint` passes.

## Verdict, timeline-changes-1, round 2

- Tree: 11c7c4c6d3c1980b513ce0ed8f6e06a758e83087
- TC-01 verified fixed. The guide now correctly distinguishes individual warnings for unmatched events in a separate config file from the summary count for street change lists. No open findings.
- Restoring the previous wording in memory reproduced the round 1 guide hash. The staged diff passed the reverse application check. I did not rerun tests for this documentation-only correction.
- Verdict: accepted
