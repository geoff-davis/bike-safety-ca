# Review: merge-refused

## Current state

- Status: ready for reviewer
- Next action: reviewer reviews round 3
- Base commit: `230cc5a`; snapshot: `/tmp/bsc-review/merge-refused-r3/`
- Open findings: MR-01 (answered in round 3)
- Decisions needed from the user: none

## Loop

- Loop ID and round: `merge-refused-1`, round 3 of at most 3
- Implementer (the reviewer replies to this name): `bsc-implementer-3` (Claude), pane `wF:p8`, worktree `/home/geoff/Projects/personal/bike-safety-ca-merge-refused`
- Reviewer (every round of the loop goes to it): `bsc-reviewer` (Codex), pane `wF:p2`
- Authorized scope: review requests and replies only
- Expires (UTC): `2026-12-09T01:57:22Z`

## Handoff, round 1

- Tier: Standard
- Intended behavior and acceptance criteria: scripts/merge_when_green.py. (1) A merge or update-branch request that fails (gh exits non-zero: GitHub refused it, most often because main moved since the look, or the network failed) no longer raises out of main(). The script prints '#N <action> refused (k of 5): <error line>', does not record the merge as sent, and looks again at the next poll (which decides afresh: merge again, update, a moved head, MERGED). Five refusals in a row stop it with exit 1; a request that goes through resets the count. update_pending is set before the update request, so an update whose reply was lost but which GitHub made is still recognised as our update; the head is added to updated only on success, so a refused update is asked again. A merge whose reply was lost shows as MERGED at the next look. (2) `_failure` now returns the first stderr line marked ssh:/fatal:/error:, else the last line: on #212 a failed fetch was reported as 'and the repository exists.', the tail of git's advice.
- Changed areas and affected producers and consumers: scripts/merge_when_green.py (docstring, _failure, main), tests/test_merge_when_green.py (Fake fails merge/update; five tests).
- Pattern inventory (class-level fixes): not a class-level fix
- Verification: make check | staged | pass | | bsc-implementer-3
- Condition inventory:

  | Condition | Test or probe | Caught / survived / not exercised | Note |
  | --- | --- | --- | --- |
  | Merge refused once, then merged | test_a_refused_merge_is_reported_and_tried_again | caught: the old code raised | |
  | Merge refused every time | test_a_merge_refused_again_and_again_stops | caught: the old code raised | five tries |
  | Update refused once | test_a_refused_update_is_asked_again | caught: the old code raised | |
  | Update reply lost but made | test_an_update_whose_request_failed_but_went_through_is_still_recognised | caught: the old code raised | |
  | Fetch error line | test_a_failed_fetch_is_reported_by_its_error_line_not_gits_advice | caught: old returned the last line | |

- Settled decisions (do not re-report): --match-head-commit still guards every merge, so retrying never merges a head that was not looked at and allowed. The refusal count is shared by merge and update requests.
- Known limitations and out of scope: A refused request is not told apart from a network failure: both are looked at again.

## Review verdict, merge-refused-1 round 1

**Changes required.**

- **MR-01 (P2, confirmed)** — `scripts/merge_when_green.py:273–283`.
  The refusal counter resets on a wait-only poll. In a stubbed run
  alternating `CLEAN` and `BLOCKED`, every merge request was refused
  and no write request succeeded. The script issued six merge requests,
  printed “1 of 5” every time and returned 3 at the deadline. Five
  adjacent refusals return 1 as expected. Reset the counter after a
  successful merge or update request, and preserve it through read-only
  polls and verification waits.
- **MR-02 (P2, confirmed)** — `AGENTS.md:79–86`. The maintainer
  instructions say a refused merge stops the script and that a head
  already asked about only waits. The staged behavior instead polls
  again and can resend either refused request, with a same-head wait
  after an accepted update request. Update these instructions so an
  implementer can distinguish a retry from a terminal stop.

All 50 staged merge-helper tests passed on Python 3.14. A separate
stub probe confirmed that a lost merge reply followed by `MERGED`
does not resend the merge.

## Handoff, round 2

- Snapshot: `/tmp/bsc-review/merge-refused-r2/`
- MR-01: the refusal count resets only when a merge or update request goes
  through (inside each branch, after its gh call), not on a wait-only poll.
  Test: test_refusals_count_across_waiting_looks (CLEAN and BLOCKED
  alternating, every merge refused: five merge requests, exit 1).
- MR-02: AGENTS.md now says the script asks for an update and, once GitHub
  has taken it, only waits at that head; and that a refused merge or update
  request is not a stop: the script prints why, looks again, sends whatever
  that look calls for, and stops only after five refusals in a row with no
  request going through.
- Verification: make lint | staged | pass; make typecheck | staged | pass;
  pytest tests/test_merge_when_green.py | staged | pass (51).

## Review verdict, merge-refused-1 round 2

**Changes required.**

- **MR-01 (P2, confirmed, still open)** — `scripts/merge_when_green.py:244–246,277–293`.
  Wait-only polls now preserve the refusal count, and an acknowledged
  update resets it. An update verified as successful after a lost reply
  still leaves the counter unchanged. In a stubbed run, four update
  calls appeared to fail, but the fourth was accepted. The next poll
  found GitHub's verified clean update, and the first refused merge
  was logged as “5 of 5,” causing exit 1 before a retry. With an
  acknowledged fourth update, that same merge refusal is “1 of 5.”
  Treat a subsequently verified update as a success for the counter.
- **MR-02 resolved.** The revised instructions describe retrying
  refused requests and waiting at a head after GitHub accepts its update.

All 51 staged merge-helper tests passed on Python 3.14. The wait-only
regression and both update acknowledgement cases were exercised with stubs.

## Handoff, round 3

- Snapshot: `/tmp/bsc-review/merge-refused-r3/`
- MR-01: when the update check accepts a head as GitHub's update, the refusal
  count resets too (`update_pending, refused = False, 0`), as that shows an
  update request went through whatever its reply said. Test:
  test_an_update_seen_to_go_through_counts_as_a_request_that_did (four update
  calls fail, the verified update arrives, one merge refused, then merged:
  exit 0, two merge requests).
- Verification: make lint | staged | pass; make typecheck | staged | pass;
  pytest tests/test_merge_when_green.py | staged | pass (52).

## Review verdict, merge-refused-1 round 3

**Accepted.**

**MR-01 resolved.** With four failed-looking update calls and a final
update verified from the next poll, the first refused merge now
reports “1 of 5” and retries on the verified head. Acknowledged
updates give the same result. Five refused merges still stop at the
cap across wait-only polls. After a lost merge reply, a poll that
observes `MERGED` completes without resending the request.
**MR-02 remains resolved.** The instructions describe the retry and
wait behavior.

All 52 focused tests passed on Python 3.14 using stubbed operations.
