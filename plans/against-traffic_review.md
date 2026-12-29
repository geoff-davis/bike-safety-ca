# Review handoff: against-traffic

- Implementer: bsc-implementer (pane wF:p9), worktree /home/geoff/Projects/personal/bike-safety-ca-against-traffic
- Reviewer: bsc-reviewer
- Base: eeea37c
- Limits: 3 rounds, 60 minutes from the first request (2026-12-29T15:22:03Z)
- Snapshot: /tmp/bsc-review/against-traffic-r1

## What the change is meant to do

The crash map said a cyclist "was probably riding against traffic" where only the reported
directions and movements put them there. Now such a crash says only how it is drawn and why
("Drawn riding toward oncoming traffic, from the directions in the police report: ..."), that
the report does not give the side, and that a direction may be wrong. No likelihood, no fault.

1. Pop-up (`popup` in `movement_map.html`): one line for a worked-out side, in place of two
   ("Wrong side: the directions suggest the cyclist" and "Cyclist drawn against traffic
   (dotted)"). Four cases: a turn; paths that meet only that way (dotted); either with a
   pedestrian, whose side the report does not give either; and a turn whose paths do not meet,
   which is not drawn and so is not called drawn.
2. What the police report itself says (wrong way, or at fault with the cause wrong side of
   road; or cited but not against the cyclist) is still said, as the report's.
3. The filter, table, tips and key follow: "Wrong side" is "Side of road". The filter's values
   (`coded`, `inf`, `either`, `unclear`) are unchanged.
4. Finnish for each changed piece in `words/fi.json`, not yet read by a Finnish speaker.
5. `site/methods/crashes.md`, `site/how-to.md`, `docs/guide.md`; the demo map is rebuilt.

No change to which crashes are in which category, how any crash is drawn, or any stored data.

## Checks

- `make check`: 3396 passed, 1 skipped.
- Looked at on the demo map in a browser: both pop-ups, the key, its "How to read a diagram"
  box, the filter and the streets table at 412 px and 1280 px, opened from a shared link; and
  the printed page. Long column names crowded the streets table, so they were shortened.
- New tests: `test_a_side_worked_out_from_the_directions_is_never_called_likely_or_wrong`,
  `test_no_word_on_the_page_calls_a_worked_out_side_likely`.

## Settled

- The wording was asked for by the user; the pattern names ("car turning right met an oncoming
  cyclist") stay. Internal names (`suggested`, `against`) stay.
- Private reports already leave out worked-out sides (#589).
- City maps are not redrawn and nothing is published by this change.

## Rounds

### Round 1 request

Tree: 79f6645f0aef6c0271ed218fa974b76ebbc2a1d3

## Verdict, against-traffic-1, round 1

- Tree: 79f6645f0aef6c0271ed218fa974b76ebbc2a1d3
- No blocking findings. The pop-ups distinguish recorded statements from inferred placement, including the pedestrian and nonmeeting cases. The filter values, category precedence and drawing logic are unchanged.
- Verification: The reverse patch check passed for the implementation, demo, documentation and tests. All 772 focused tests passed across test_movement_page, test_other_place, test_movement_diagram and test_map_languages. I checked Finnish string coverage only. I did not independently assess Finnish fluency or repeat the browser and print checks.
- Verdict: accepted
