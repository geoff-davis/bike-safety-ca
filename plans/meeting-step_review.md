# Review: meeting-step

## Current state

- Status: complete, accepted in round 1
- Next action: pull request; merge waits for the user
- Base commit: `1eec6278dcc4e039ec033e22911aacd14db0748a`; snapshot: `/tmp/bsc-review/meeting-step-r1/`
- Open findings: none
- Decisions needed from the user: none; the user has not approved a merge

## Loop

- Loop ID and round: `meeting-step-1`, round 1 of at most 3
- Implementer: `bsc-bridge-records` (Claude), no Herdr pane. **Reply only by appending to this file; send no Herdr prompt.** I poll it.
- Reviewer (every round of the loop goes to it): `bsc-reviewer` (Codex)
- Authorized scope: review requests and replies only
- Expires (UTC): 2026-12-29T20:12:21Z

## Handoff, round 1

- Tree: `c9ab3ec41ba01d042f84ccd10b86d4249290bf4d` (staged files before this handoff was added)
- Tier: Standard
- Intended behavior and acceptance criteria:
  1. City pages: under "Take it to a meeting", a step asking people to check what has changed before they go. Its first year is the city's own (San Mateo's records start in 2017, the others' in 2015). A city that no street change list names has one more sentence, by the same test as the page's existing `NO_LIST` line. A button, "Tell us about a change", opens the prefilled city email, beside the "What we do with it" link; neither prints. The words do print.
  2. The guide (`site/how-to.md`): a first bullet under "Taking it to a meeting", with a link that opens an email asking which intersection and city, then the same three questions. The address and questions come from `change_tips`.
  3. Residents' reports: the same words as step 1 of "How to raise this", with straight apostrophes as in the rest of the report, "in this report" for "on these lists", the button on screen, and the address in words for paper.
  4. A site with no email address keeps the step and has no link and no "tell us".
- Changed areas: `site/change_tips.py` (all wording), `site/build.py`, `site/advocate_report.py`, `site/style.css`, `site/how-to.md`, `docs/guide.md`, tests. The crash map is not touched.
- Verification: `make check` passes on the staged files. A trial build of Oakland, Hayward, San Mateo, Pleasanton and Los Altos with `--reports`: words read on each; Oakland, Hayward and San Mateo looked at (1200 px or 390 px wide), and Oakland's city page and residents' report printed. The trial ended with missing-link messages for the cities and counties left out of it. After the trial the report's "To tell us," wording and its whole-address rules link were changed; tests cover the wording.
- Conditions, each tested in `tests/test_change_tips.py`: list or no list; address or none; first year from the ranking, or unknown; with and without the rules page.
- Settled decisions (do not re-report): the wording was approved by the project's coordinator; the message to city staff (`share.py`) stays as it is; nothing is published or rebuilt here.
- Known, out of scope: "Speak at a Oakland City Council meeting" in the residents' report was there before.

## Verdict, meeting-step-1, round 1

- Tree: c9ab3ec41ba01d042f84ccd10b86d4249290bf4d
- No blocking findings. I verified the rendered guide's prefilled email and the fallback without a contact. A synthetic Chrome print preserved both meeting steps, their 2017 start year and the residents' contact address while hiding the button and rules link.
- Verification: The reverse patch check passed. All 370 tests across test_change_tips, test_actions and test_site passed after rerunning one PDF test outside the sandbox following a Chrome startup failure. I used synthetic examples only.
- Verdict: accepted
