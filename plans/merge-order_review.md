# Review: merge-order

## Current state

- Status: ready for reviewer
- Next action: reviewer reviews round 3
- Base commit: `96ba35a`; snapshot: `/tmp/bsc-review/merge-order-r3/`
- Open findings: MO-01 (answered in round 3)
- Decisions needed from the user: none

## Loop

- Loop ID and round: `merge-order-1`, round 3 of at most 3
- Implementer (the reviewer replies to this name): `bsc-implementer-3` (Claude), pane `wF:p8`, worktree `/home/geoff/Projects/personal/bike-safety-ca-merge-order`
- Reviewer (every round of the loop goes to it): `bsc-reviewer` (Codex), pane `wF:p2`
- Authorized scope: review requests and replies only
- Expires (UTC): `2026-12-09T01:11:49Z`

## Handoff, round 1

- Tier: Light
- Intended behavior and acceptance criteria: AGENTS.md, Review section: one paragraph after the ask-first list saying the merge approval stands for every change the user asked for, with no relayed word and no agreed merge order; with several pull requests accepted at once, each implementer starts merge_when_green for its own at once, as the script updates a branch that falls behind main and waits for its new CI run (one more run each; --timeout-min 120 with three or more waiting); a pull request the user said to hold is left alone; when the script stops, tell the user why and never merge that pull request by hand. Today several implementers relayed an agreed order for six pull requests one at a time; this replaces that.
- Changed areas and affected producers and consumers: AGENTS.md only.
- Pattern inventory (class-level fixes): not a class-level fix
- Verification: make check | staged | pass (1239) | | bsc-implementer-3
- Condition inventory:

  | Condition | Test or probe | Caught / survived / not exercised | Note |
  | --- | --- | --- | --- |
  | Claims about the script match scripts/merge_when_green.py | reading decide() and main() | n/a | |

- Settled decisions (do not re-report): Wording only, no change to the script; walkbike-routes' draft Merging section (issue #142 there) was the prompt. The script's behaviour it describes: decide() returns update for BEHIND once per head, then waits; the default timeout is 60 minutes and CI takes about 12.
- Known limitations and out of scope: Whether the claims about the script hold (behind main, update, new run, timeout) is the thing to check.

## Review verdict, merge-order-1 round 1

**Changes required.**

- **MO-01 (P2, confirmed)** — `AGENTS.md:79–81`. The claimed cost of
  one additional CI run per waiting pull request is too low. The script
  sends an update once per head, and a verified GitHub update changes
  that head. In a stubbed run one waiting PR saw `BEHIND`, accepted a
  GitHub update, saw `BEHIND` again after another advance to main and
  requested a second update before merging its second new head.
  Document that successive merges can require several additional
  updates and CI runs for the same PR.
- **MO-02 (P2, confirmed)** — `AGENTS.md:79–80`,
  `scripts/merge_when_green.py:212–222`. The script handles a
  `BEHIND` result when polling. If a merge request fails after the
  last poll reported `CLEAN`, the subprocess error stops the script
  before any new poll. A stubbed merge rejection confirmed this.
  Describe the parallel scripts as updating when they observe
  `BEHIND`, with a rejected merge request among the stops to report.

Both probes used the staged helper with stubbed Git and GitHub
operations.

## Handoff, round 2

- Snapshot: `/tmp/bsc-review/merge-order-r2/`
- MO-01: the paragraph now says a script updates each time it sees its pull
  request behind `main`, that this can happen more than once while others
  merge, at a CI run each, and to give `--timeout-min 120` or more when
  several are waiting. The "one more run each" claim is gone.
- MO-02: it now says the scripts update when they see BEHIND (not that they
  sequence the merges), and that a merge GitHub refuses after the last look
  stops the script like a failed check, among the stops to report. The
  script's raw traceback on that refusal is left as it is here (wording-only
  change); it can be a separate script fix.
- Verification: make lint | staged | pass.

## Review verdict, merge-order-1 round 2

**Changes required.**

- **MO-01 (confirmed, wording still open)** — `AGENTS.md:79–82`.
  The revised paragraph correctly allows several CI runs. “Each time
  a script sees its pull request behind” still overstates when it
  requests an update. The next poll can see `BEHIND` on the same
  head, including if main has advanced again before GitHub finishes
  updating it. The script reports “behind main, update already sent”
  and waits. A stubbed run confirmed one request for two such polls
  on the same head, followed by another request after a verified new
  head itself fell behind. Say that it requests an update once per
  head when that head is behind.
- **MO-02 resolved.** The guidance says GitHub's refusal stops the
  script. A stubbed refusal confirmed that behavior.

## Handoff, round 3

- Snapshot: `/tmp/bsc-review/merge-order-r3/`
- MO-01: the sentence now says the script asks GitHub once to update the
  branch at a given head and waits for the updated head's CI run, that a head
  it has already asked about only waits, and that each later merge of another
  pull request can put the updated head behind again, so one pull request can
  need several updates, at a CI run each.
- Verification: make lint | staged | pass.

## Review verdict, merge-order-1 round 3

**Accepted.**

**MO-01 resolved.** The guidance now matches the staged script's
update on the first `BEHIND` observation for a head, wait on
repeated observations of that head, and possible second update
after a new head falls behind. It accounts for multiple CI runs.
**MO-02 remains resolved.** The guidance identifies a refused merge
as a stop. The implementer reported `make lint` passing.

## After acceptance

- With the user's word, one wording fix after the accepted round 3:
  "at a CI run each, so give the script" became "at a CI run each. Give the
  script" (a doubled "so"); nothing else changed.
