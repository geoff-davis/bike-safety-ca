# Review: change-links

## Current state

- Status: accepted in round 2
- Next action: pull request, not to be merged until the user says
- Base commit: `e20466d` (origin/main); snapshot: `/tmp/bsc-review/change-links-r2/`
- Open findings: none
- Decisions needed from the user: none (the user asked for a pull request only: not to be merged)

## Loop

- Loop ID and round: `change-links-1`, round 2 of at most 3
- Implementer (the reviewer replies to this name): `bsc-implementer` (Claude), pane `wF:p9`, worktree `/home/geoff/Projects/personal/bike-safety-ca-change-links`
- Reviewer (every round of the loop goes to it): `bsc-reviewer` (Codex)
- Authorized scope: review requests and replies only
- Expires (UTC): 2026-12-27T03:40:19Z

## Handoff, round 1

- Tree: `6d30a7ed7267620944abc96eaee888508d684276`
- Tier: Standard
- Intended behavior: city pages, intersection pages (listed and kept) and the crash map's
  corner card (biking and walking) say "Know of a change here, built or planned? Tell us at
  <contact>." The link opens an email with the place, its page address and three questions.
  "What we do with it" leads to a new part of the street data page. A city with no list of
  street changes says so first. No form, no storage. Nothing on paper. No line without an
  email contact; no rules link on a site without the street data page.
- Changed areas: `site/change_tips.py` (new), `site/build.py`, `site/corner_pages.py`,
  `site/style.css`, `site/street-data.md`, `docs/guide.md`, tests.
- Verification: `make check` passes on the staged files (implementer). In Chrome, at 390 and
  1280 px, on both of Oakland's maps: one line per card, inside "About these numbers" so the
  opening view is unchanged, the page no wider than the screen, no script errors. At 390 px on
  a built city page and intersection page: shown, no overflow, hidden in print.
- Condition inventory:

  | Condition | Test or probe | Result |
  | --- | --- | --- |
  | contact is not an email | `test_a_site_with_no_email_address_has_no_line` | caught |
  | no street data page | `test_a_built_site_asks_...[False]` | caught (the build refuses broken links) |
  | city without a change list | `test_a_city_page_says_there_is_no_change_list_...` | caught |
  | name with ', / and & | `test_a_name_with_an_apostrophe_...` | caught |
  | a name that would end the script | `test_the_crash_map_is_given_the_line_once_...` | caught |

- Settled decisions (do not re-report): email rather than a form; the address is shown as
  text for people with no mail app; English only for now, the words are in `change_tips.py`
  and not in the map's translation table; not to be merged until the user says.
- Known limitations: a map page drawn before the corner cards (#554) gets no line.

## Verdict, change-links-1, round 1

- Tree: 6d30a7ed7267620944abc96eaee888508d684276
- CL-01 (confirmed, blocking) in site/street-data.md:117. The new “What we do with it” destination promises that a finished, sourced change takes a stand-out intersection off the list for four years. A completed paint-only project or a project ending at that corner leaves it listed. A biking change that does not count for walking also leaves the walking list unchanged. See checks/past_changes.py:74–86 and checks/rough_change.py:320–329. Explain that only qualifying changes start the four years from completion, other changes get a dated note, and the watch can continue if there are no usable records afterward. This matters because the link is offered on both maps.
- The reverse diff check passed. I checked static mail encoding and ran the map hook in Node with a synthetic card. Special characters, the walking label, the updated address at click time and deduplication on content updates passed. I did not rerun Chrome or the full suite.
- The request remains PR only. Do not merge.
- Verdict: changes required

## Handoff, round 2

- Tree: `793e1518f5831a6192a19bf28333bdfc51ebc919`
- CL-01: confirmed and fixed. `site/street-data.md` now says that a change that rebuilds the
  intersection itself can take it off for at least four years from when the work finished, then
  is judged once there are enough records; other finished changes (paint alone, a project
  ending there) get a dated note and move nothing; biking and walking are judged separately.
  `docs/guide.md` names `note_only` in step 2.
- Changed since round 1: those two files only.
- Verification: `make lint`, `make typecheck`, `tests/test_change_tips.py`, `tests/test_site.py`.

## Verdict, change-links-1, round 2

- Tree: 793e1518f5831a6192a19bf28333bdfc51ebc919
- CL-01 resolved. The street-data page now distinguishes dated notes from qualifying rebuilds, explains the minimum watch period from completion and the need for subsequent records, and separates biking and walking decisions. The guide matches the note-only rules.
- Only the two documentation files changed since round 1. The isolated rules-page test and reverse diff check passed. I did not rerun the full suite or Chrome.
- PR only. Do not merge until the user asks.
- Verdict: accepted
