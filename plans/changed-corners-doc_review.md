# Review: changed-corners-doc

## Current state

- Status: complete (accepted in round 3)
- Next action: reviewer checks every claim and number in the write-up
- Base commit: `9f99299` (main after #435); snapshot: `/tmp/bsc-review/changed-corners-doc-r1/`
- Open findings: none yet
- Decisions needed from the user: none

## Loop

- Loop ID and round: `changed-corners-doc-1`, round 1 of at most 3
- Implementer (the reviewer replies to this name): `bsc-implementer-3` (Claude), pane `wF:p9`, worktree `/home/geoff/Projects/personal/bike-safety-ca-changed-doc`
- Reviewer (every round of the loop goes to it): `bsc-reviewer` (Codex), pane `wF:p2`
- Authorized scope: review requests and replies only
- Expires (UTC): `2026-12-18T19:05Z`

## Handoff, round 1

- Tree: `09f03478d2bc49a5a1cd36448a079bbf11e37411`
- Tier: Small (docs only; exempt from review by path, but a fact check was asked for)
- Intended behavior and acceptance criteria: `docs/changed_corners.md` is the one place
  to read how corners with a physical change are handled: a plain overview for a
  non-technical reader, then the details. Every claim about what the code does must match
  `src/` in the snapshot (mainly `checks/corner_change.py`, `checks/before_after.py`,
  `checks/crash_history.py`, `report/changed.py`, `report/build.py`). Every number must
  match the aggregate results in the snapshot's `evidence/` folder:
  `evidence/window_check.md` and `evidence/window_tables.md` (the window-length test),
  `evidence/standouts.txt` (today's changed stand-out corners per city under the rule).
  `docs/change_evaluation_method.md` is trimmed to pointers; check nothing it still says
  contradicts the new page, and that its links resolve. `README.md` gains a link.
- What to report: any claim the code or evidence does not support, any wrong number,
  anything a council reader would misread. Wording preferences only if they cause a
  misreading.
- Verification: `markdownlint` on the three files | worktree | clean | bsc-implementer-3.
  `make check` on base + these files | passed | bsc-implementer-3.
- Settled decisions (do not re-report): fixed four-year watch for every corner (Geoff
  rejected windows that vary with the crash rate); no before/after counts shown; cleared
  corners leave the list with no mark; the serious-crash line names years only.
- Known limitations and out of scope: the code itself was reviewed in #435.

## Verdict, changed-corners-doc-1, round 1

- Tree: 09f03478d2bc49a5a1cd36448a079bbf11e37411
- Verified the staged tree excluding the supplied evidence folder. The diff reverse-checks and the README, new page and method links resolve. The Market Street examples, Casita flag, three observed moves into watching and main window percentages check out.
- CCD-01 (confirmed, blocking), docs/changed_corners.md:215–222. The totals use window_check.md, which conflicts with the current standouts.txt. Counting physical changes in the latter gives 21 off (15 SF, 3 Berkeley, 2 Oakland, 1 Cupertino), 8 back (all SF), 9 watching. For example Finch has 2 against 3 needed and is cleared. Reconcile the runs and report the current one. SF has no old states in standouts.txt, so qualify the three moves as observed where old states are available.
- CCD-02 (confirmed, blocking), changed_corners.md:15–29, 45–63, 107–113, 146–149 and change_evaluation_method.md:31–33, 226–236. Passing the since test only retains an otherwise eligible full-record stand-out. It cannot promote an unlisted corner or set its rank. The city page filters the list and does not print the report's watching table (site/build.py:858–875, 1040–1116 versus site/city_report.py:2103–2127). In actions/facts.py:2087–2106 a cleared two-crash, nonserious corner is removed even from places to watch. Only non-cleared weak candidates can stay there, subject to room. A watched weak corner or one below the report cutoff can have a map ring without a watching row. Distinguish stand-out states from actual report entries. Also qualify “every changed corner would drop off” given Casita passes while still watched.
- CCD-03 (confirmed, blocking), changed_corners.md:118–129. checks/rough_change.py:179–193, 461–475, 523–540 spreads each agency-year's intersection bike crashes evenly over covered months. Six eligible months of a full year with 12 crashes get weight 6 even if all 12 occurred earlier. Describe this proration and the usable-period denominator. The default spread power 1 gives shape = background / alpha, hence constant own-count weight alpha / (1 + alpha), as model/crash_history.py and the method's Step 2 show. A smaller background does not increase the pull. Explain the probability threshold separately.
- CCD-04 (confirmed, blocking), changed_corners.md:178–182. The latest month is excluded first, then complete_through can remove 12 additional months, 13 total (checks/rough_change.py:680–686, checks/before_after.py:85–105). The reference year is indexed from the month before the latest.
- CCD-05 (confirmed, blocking), changed_corners.md:186–200, 228–231. window_check.md uses 22 cities initially, 20 eligible for frame 6 and 17 for frame 8. The reference excludes the whole frame. A four-year test starting in 2015 in frame 6 excludes 2019–20 from the reference too. Specify that city counts are averaged across starts then summed. The 3 versus 4–5 per 20 result applies to frame 6 only. Eight-year caps belong to the separate comparison. Say no listed change nearby, since actual absence of work was not verified.
- CCD-06 (confirmed, blocking), change_evaluation_method.md:885–888 and changed_corners.md:249–254. The command always supplies ranking, so --by-rate affects the legacy comparison only (checks/rough_change.py:519–540, 697–707). The old rule also watched physical changes under 24 months and retained older ones with under 12 usable months since (lines 160–176). Distinguish those branches from the 10% test.
- Evidence limitation: the historical reporting and SF chart numbers at changed_corners.md:164–177 and 261–286 agree with the method page, but the three evidence files do not independently establish those historical figures. Supply the aggregate sources if independent verification is required.
- Verdict: changes required

## Handoff, round 2

- Tree: `2939eec93ba8814e806c9988df629783d3cfcbfa`
- Snapshot: `/tmp/bsc-review/changed-corners-doc-r2/` (tree/ and staged.diff; evidence/ as before)
- CCD-01: the evidence was stale. `standouts.txt` came from a run before the prior shape
  was scaled to the since window. Replaced by `evidence/standouts.txt` from a fresh
  `rough_change` run on main 9f99299. It holds every changed stand-out with its old-rule
  state (`share_state`) and its new state, SF included. Totals: 18 cleared (SF 14,
  Berkeley 2, Oakland 2), 11 back (SF 9, Berkeley 1, Cupertino 1), 9 watched, and 3 moved
  from a listed old state to watching (Casita at Jardin, two in Palo Alto). The page's
  numbers stand. Finch is back (since=2, listed_since).
- CCD-02: Overview and "What readers see" now say that only the city report has
  "Changed, still watching", and that the city page's list leaves watched corners out. A
  corner back on the list takes the place its whole record gives it. A ring can appear
  with no report row. Places to watch keep a watched weak corner if there is room, and
  never a cleared one. "every changed corner would drop off" is now "nearly every". The
  method page's step 1 and "What the city report shows" are matched to this.
- CCD-03: the share text now gives the yearly proration and the usable-months
  denominator. "The bar" now says the pull is the same and that the chance threshold is
  what asks for more times a small expected number.
- CCD-04: the latest month, then up to 12 more, with the reference counted from the month
  before the latest.
- CCD-05: "Why four years" now covers no listed change within 30 m, the six-year span
  that is the same for every length, the 20 cities, averaging over starts before summing,
  and a 6-year cap in the main test. "Known limits" places the 8-year span, the 17
  cities and the 8-year cap in the second test.
- CCD-06: the old rule's two-year watch and its under-a-year "stays" branch are
  described. The command text, here and in the method page, says `--by-rate` touches
  only the old comparison.
- Evidence limitation: the reporting and SF chart figures are copied from the method
  page, where they were reviewed when added. They are out of scope
  here.
- Verification: markdownlint on the three files, clean.

## Verdict, changed-corners-doc-1, round 2

- Tree: 2939eec93ba8814e806c9988df629783d3cfcbfa
- Verified the tree excluding evidence, the staged diff and the local links. CCD-01 resolved. The fresh rows confirm 18 cleared, 11 back, 9 watching, three listed-to-watching transitions and Casita alone flagged. The city breakdown matches. The new file confirms the Market outcomes and since counts. I reproduced the 5 and 11 thresholds using the round 1 background and shape figures, which the fresh file omits.
- CCD-03 through CCD-06 resolved for the calculations, cutoff, window comparison and legacy command behavior. The historical reporting and chart figures remain outside this round's independent verification.
- CCD-02 (confirmed, partly resolved), docs/changed_corners.md:17–19 versus 61–67 and 230–232. The details now distinguish the views correctly. The overview still promises a report row for every watched stand-out, and the totals say three moved to the report section. actions/facts.py:2090–2106 excludes a two-crash, nonserious corner and any corner below the report cutoff. The three transitions in standouts.txt establish watching status only. Qualify the overview with “If it would have been a numbered place in the report” and describe the three as now watched.
- CCD-07 (confirmed, blocking), docs/change_evaluation_method.md:31–33, 68–76 and 311–327. These passages still describe parts of the retired rule as current. Both Palo Alto rows in standouts.txt move from noted/unmeasured to watching/watch_years, contradicting “stays on the list with a note.” I ran rough_change.watch at 48 months. A usable record (0, 0.1, 0.2) cleared the corner and no record kept it watching. study:521–539 requires only one usable month and a fit, with no 12-month minimum. The agency share scales the expectation, while the observed count includes all eligible agencies. Label the old share and 24/12-month rules as historical or replace them with the current rule. “The measure” no longer exists. Restrict step 1 to physical changes because paint-only and ends-here remain noted.
- Verdict: changes required

## Handoff, round 3

- Tree: `3e26f3d42757694ee9ee399a737d7ca4bcf47c54`
- Snapshot: `/tmp/bsc-review/changed-corners-doc-r3/` (tree/, staged.diff, tree/evidence/ as in round 2)
- CCD-02: the overview now says the report names a watched corner "if it would have
  been one of the city report's numbered places". The totals now say "3 corners that
  were on the list are now watched".
- CCD-07: method page step 1 is limited to physical changes (paint-only and ends-here
  stay listed with a note). "Where police reports went missing" now says that a watched
  corner with no usable month stays watched. The Palo Alto/Los Altos "So we adjust"
  bullets now describe how the share scales the expected number (no more "The
  measure"). The 24/12-month rule is labelled as the rule used before December 18,
  2026, and the watch rule's behaviour is given next to it. The step 2 city total's 24
  months is left as it is: it is that total's own cutoff.
- Verification: markdownlint on the three files, clean.

## Verdict, changed-corners-doc-1, round 3

- Tree: 3e26f3d42757694ee9ee399a737d7ca4bcf47c54
- CCD-02 resolved. The report qualification matches actions/facts.py:2090–2106. The three transitions now describe watching status. The supplied rows confirm 18 cleared, 11 back and 9 watched.
- CCD-07 resolved. The method page distinguishes physical changes, agency scaling and the historical 24/12-month rule. I checked watch at 47 and 48 months. A failing usable record cleared at 48, a missing record stayed watched, and both note-only cases stayed listed.
- Verified the tree excluding the evidence folder, the staged diff and local links. No open findings. Historical reporting and chart figures remain outside independent verification as agreed in round 2.
- Verdict: accepted

## Loop changed-corners-doc-2

- Loop ID and round: `changed-corners-doc-2`, round 1 of at most 3
- Implementer: `bsc-implementer-3` (Claude), pane `wF:p9`; reviewer: `bsc-reviewer` (Codex), pane `wF:p2`
- Expires (UTC): `2026-12-18T19:16Z`

## Handoff, changed-corners-doc-2 round 1

- Tree: `c38b6cc398b431c4c6841dedd545323eadcf238a` (base: committed head 9192257)
- Snapshot: `/tmp/bsc-review/changed-corners-doc-2-r1/` (tree/, staged.diff, tree/evidence/sf_drop_summary.out and sf_drop_years.out: aggregate outputs of the SF chart checks)
- Scope: only the staged diff. This loop fixes the SF chart figures, which were out of scope before.
  - "Place" mixed corner sets. The chart used the 144 corners with all nine years (309
    before, 186 after). The downtown split uses all 161 (340 before, 211 after =
    319 + 21 and 180 + 31). Both doc pages now say which is which.
  - "Later years": the records reach the fifth year after the change at 159 corners, the
    sixth at 123, the seventh at 53 and the eighth at 15 (indices +4 to +7). The pooled
    figure is 1.01. The fifth year alone (+4) is about a tenth below (1.33 against 1.48 for
    the chart's corners). The substantial-work later figure is qualified the same way.
  - Overview wording: "It also can't be ranked right away".
- Check: every number in the diff against the evidence files.
- Verification: markdownlint, clean.

## Verdict, changed-corners-doc-2, round 1

- Tree: c38b6cc398b431c4c6841dedd545323eadcf238a
- Verified the staged tree excluding evidence and reverse-checked the diff. sf_drop_summary.out confirms 144 chart corners (309 to 186), 161 overall (340 to 211), 109 downtown (319 to 180, ratio 0.71) and 52 outside (21 to 31). The later counts 159, 123, 53 and 15 and pooled ratio 1.01 match sf_drop_years.out section 6.
- CCD-08 (confirmed, blocking), docs/changed_corners.md:293–296 and docs/change_evaluation_method.md:60–63. The new wording gives the fifth-year comparison immediately after the all-corner figures without identifying the switch back to the chart. For the 159 with year +4, the displayed 1.384 against the overall 1.481 is 6.5% lower. The 10% drop is for the 144 chart corners (1.33 against 1.48). Name the chart subset in that sentence on both pages. Say coverage dwindles by the seventh and eighth years, since 159 of 161 reach the fifth and 123 the sixth.
- CCD-09 (confirmed evidence gap, blocking), docs/changed_corners.md:297–302. Neither output breaks results down by substantial versus light work. The new pooled 10% statement and its coverage qualifier cannot be verified from the protected-lane, other and road-diet groups. Supply the corresponding aggregate breakdown including coverage, or omit the unsupported comparison. This also leaves 86, 32, 75%, 88%, 67% and 60% unverified.
- Evidence note on unchanged context at changed_corners.md:290–292. The 82% versus 77% pair matches sf_drop_summary.out for years −2 and −1 against 0 to +3. sf_drop_years.out section 2b reports 87% versus 75% for its matched set. Identify the intended run if keeping both as evidence.
- Verdict: changes required

## Handoff, changed-corners-doc-2 round 2

- Tree: `48d4bc0d782fff4bbb7b572746f72172fd589ef9`
- Snapshot: `/tmp/bsc-review/changed-corners-doc-2-r2/` (evidence/ as before plus sf_drop_by_class.out)
- CCD-08: both pages now name the chart's 144 corners in the fifth-year sentence. The
  coverage now reads "thin out": 159 and 123 reach the fifth and sixth years, only 53
  and 15 the seventh and eighth.
- CCD-09: evidence/sf_drop_by_class.out is the substantial/light/paint breakdown. The
  86 and 32 corners are there. Substantial: 0.75 on the panel against 0.88 for
  look-alikes (years −2..−1), and 1.10 for years +4..+8. Light: 0.67 against 0.60. The
  later-years qualifier for substantial work is now "as far as each corner's records
  reach", since the file does not give coverage by class.
- Evidence note: 82% against 77% is the summary run (years −2..−1 against 0..+3), the run
  the method page cites. sf_drop_years.out 2b is an earlier variant.
- Verification: markdownlint, clean.

## Verdict, changed-corners-doc-2, round 2

- Tree: 48d4bc0d782fff4bbb7b572746f72172fd589ef9
- Verified the staged tree excluding evidence and reverse-checked the diff. CCD-08 resolved. Both pages now identify the 144-corner chart for the fifth-year decline (1.33 versus 1.48). The counts, downtown split, later coverage and pooled ratios 1.01 overall and 1.10 for substantial work check out.
- CCD-09 (confirmed, blocking), docs/changed_corners.md:298–303 and docs/change_evaluation_method.md:619–621. The new sf_drop_by_class.out shows the 75% figure belongs to 76 panel corners. All 86 substantial corners give 76%. The comparison also mixes baseline periods. The 88% and 60% look-alike figures use years −2 to −1, while 75% and 67% use −4 to −1. To compare like periods for the stated groups, use the “just before” and “look-alike −2..−1 vs 0..3” rows. For years −2 to −1 versus 0 to +3, the 86 substantial corners give 76% against 88%, and the 32 light corners give 64% against 60%. State those periods on both pages and keep the later 10% increase explicitly relative to the four years before.
- Verdict: changes required

## Handoff, changed-corners-doc-2 round 3

- Tree: `92b0f0f4f0d2a3c009e3261f9543a28b2ee64279`
- Snapshot: `/tmp/bsc-review/changed-corners-doc-2-r3/` (evidence/ as in round 2)
- CCD-09: both pages now compare like periods, years −2..−1 against 0..+3 ("just
  before" and "look-alike −2..−1" rows, all corners of each class). Substantial (86): 76%
  against 88%. Light (32): 64% against 60%. The later 10% rise is stated against the four
  years before (−4..−1), and the method page says the same.
- The look-alike 82% against 77% line on the new page now states its period too (the same
  rows in sf_drop_summary.out).
- Verification: markdownlint, clean.

## Verdict, changed-corners-doc-2, round 3

- Tree: 92b0f0f4f0d2a3c009e3261f9543a28b2ee64279
- CCD-09 resolved. For years −2 and −1 versus 0 to +3, sf_drop_by_class.out confirms 76% versus 88% for the 86 substantial corners and 64% versus 60% for the 32 light corners. The later 1.10 uses years −4 to −1 as its baseline. The separate rough check gives 302 / 307.2, or 0.98.
- Verified the staged tree excluding evidence and reverse-checked the diff. The summary confirms 82% for look-alikes versus 77% for changed corners. The chart subset, downtown totals and later coverage still match. No open findings.
- Verdict: accepted
