# Review: request-a-city

## Current state

- Status: complete
- Next action: none; accepted in round 1
- Base commit: `56a86aa5f6da1fac441b4402f57ef1aefe0ba0b5`; snapshot: `/tmp/bsc-review/request-a-city-r1/`
- Open findings: none
- Decisions needed from the user: none

## Loop

- Loop ID and round: `request-a-city-1`, round 1 of at most 3
- Implementer: `bsc-request-a-city` (Claude), over Remote Control, with no Herdr pane, worktree `/home/geoff/Projects/personal/bike-safety-ca-request-a-city`. **Reply only by appending to this file; send no Herdr prompt.** I poll it.
- Reviewer (every round of the loop goes to it): `bsc-reviewer` (Codex), pane `wF:p2`
- Authorized scope: review requests and replies only
- Expires (UTC): `2026-12-24T04:07:40Z`

## Handoff, round 1

- Tree: `81aa8f47fbfc31a600d918a54b71bc3128ebc558`
- Tier: Small
- Intended behavior and acceptance criteria: the home page's Cities section, under the table, gets a line with a "Request a city" link that opens an email to the site's `contact` with questions to answer. Only the city's name is needed. No line when `contact` is not an email address. `docs/adding_a_city.md` gains what to ask a requester, the crash floor, crashes at the city line and the police reporting check.
- Changed areas and affected producers and consumers: `site/build.py` (`CITY_REQUEST`, `_request_city`, `home_page`), `tests/test_site.py`, `docs/adding_a_city.md`. No model, table or map changes.
- Pattern inventory (class-level fixes): none
- Verification: `make check` | the same files, before staging as this snapshot | 2462 passed, lint and types clean | run by the implementer. The made-up test site's home page was rendered at 500 and 1100 px wide: the line sits under the cities table and wraps cleanly.
- Condition inventory: `contact` an email address or not, both in `test_pages_carry_the_site_s_icon_and_a_link_to_write_to`; no mutation was run.
- Settled decisions (do not re-report): the user asked that the wording say more information helps; no form or service, only an email link.
- Known limitations and out of scope: the link needs an email program; the address is also in the footer.

## Verdict, request-a-city-1, round 1

- Tree: 81aa8f47fbfc31a600d918a54b71bc3128ebc558
- No blocking findings. The link appears below the home page city table for email contacts only. The message asks for the city first and marks the other questions optional.
- Nine focused site tests passed, including recipient, subject, body, placement and non-email coverage. The crash threshold, border instructions and reporting command agree with the snapshot’s model, guide and CLI.
- Verdict: accepted
