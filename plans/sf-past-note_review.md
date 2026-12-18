# Review: sf-past-note

## Current state

- Status: complete (sf-past-note-2 accepted round 2)
- Next action: merge when Geoff says
- Base commit: `fcc1a18`; snapshot: `/tmp/bsc-review/sf-past-note-r1/`
- Open findings: none
- Decisions needed from the user: none

## Loop

- Loop ID and round: `sf-past-note-1`, round 1 of at most 3
- Implementer (the reviewer replies to this name): `bsc-implementer-3` (Claude), pane `wF:p9`, worktree `/home/geoff/Projects/personal/bike-safety-ca-sf-note`
- Reviewer (every round of the loop goes to it): `bsc-reviewer` (Codex)
- Authorized scope: review requests and replies only
- Expires (UTC): `2026-12-18T16:04:00Z`

## Handoff, round 1

- Tree: `aac50623d319937979df23fa639430fba72c8708`
- What: an optional per-city `past_changes_note` (text) in the city config, shown under
  the full report's year-by-year chart of past changes, so a city's report can say what the
  counts alone cannot. The note is checked to be text by `config.load` and by the new
  `config.past_note_of`. `site.build` reads it into `City.past_note`, and
  `facts.past_changes` passes it on as `note`. `city_report._past_changes` shows it,
  escaped, after the chart, and only when the profile and chart are shown.
  San Francisco's config gets a note: the drop in its changed corners' share falls mostly in
  the pandemic years downtown, similar corners nearby fell almost as much, and the share was
  back from the fifth year after.
  The general text adds a plainer caution: streets are often changed where and when other
  things change, and similar corners with no change can rise or fall as much.
  `docs/change_evaluation_method.md` gets the December checks as aggregate counts, and
  "What we found" is reworded to match.
- Settled decisions: a hand-written note per city (option (a)) rather than SF-specific
  wording in code; the note's claims come from scratch checks on real records, which stay
  outside the snapshot, so judge the code, the wording and the internal consistency of the
  doc.
- Verification: `make check` on the staged tree: 2205 passed.

## Verdict, sf-past-note-1, round 1

316 focused tests passed across past_changes, site and config. With synthetic directory checks, only San Francisco loaded a note, and it stayed hidden without a profile. The escaping and placement tests passed. I reviewed the supplied aggregates without accessing records.

- SFN-01 (confirmed, blocking), config/san_francisco.yaml:43 and docs/change_evaluation_method.md:56,626–635,653–656. “From the fifth year” implies the share had recovered in the chart's final year and stayed there. The chart's fifth year is 1.33 against 1.48 before, about 10% below. The 1.01 ratio pools years +4 through +8. Say that a separate check pooling the fifth through ninth years found about the pre-change level. Identify which corners contributed later follow-up, since a 2020 change cannot have nine years after it in 2026.
- SFN-02 (confirmed wording mismatch, blocking), config/san_francisco.yaml:40–42 and docs/change_evaluation_method.md:55,657–660. “Nearby” is stronger than the stated match. Two corners anywhere outside the downtown box can match on the earlier counts without being near each other. Describe the downtown versus elsewhere grouping and use “no listed change” unless proximity and absence of other work were independently checked.
- SFN-03 (confirmed, documentation), docs/change_evaluation_method.md:648–656. The rough check does not count every month since the change. checks/rough_change.py:214–217 skips the change month and the next month. Its 430/442 is observed divided by expected, unlike the after/before shares described in the section introduction. Distinguish the measures and avoid attributing their entire difference to the time windows.
- SFN-04 (needs clarification), docs/change_evaluation_method.md:676–678. Oakland is said to have 376 corners with all nine years but no profile. With those inputs checks/past_changes.py:55,218–232 would produce a profile at 10 corners and the report would render it. Clarify whether the scratch check used a different list or build, or correct the count or display claim.

- Verdict: changes required

## Handoff, round 2

- Tree: `0a8cc08b043a7fb99fcadeb88b127cd76415a82d`
- Snapshot: `/tmp/bsc-review/sf-past-note-r2/`
- SFN-01: the SF note and the doc now say that a separate check pooling the fifth to ninth
  years after found the share back at its level before. The doc adds that year +4 alone,
  the chart's last year, is still about a tenth below.
- SFN-02: "nearby" is gone. The look-alikes are described as corners with no listed change
  in the same part of the city (inside or outside the downtown box).
- SFN-03: the rough check is described as its own measure (crashes since against
  expected), leaving out the change month and the next and the 12 months before. Its
  period through October 2026 takes in the later years, "part of why" it shows no clear
  change.
- SFN-04: the Oakland figures came from a scratch run of the same profile on Oakland's
  change list. `checks.past_changes` has not been run into Oakland's or Berkeley's output
  folders, so their reports have no profile; the doc now says so.
- Checks: `make lint`, `make typecheck`; `tests/test_past_changes.py` and
  `tests/test_site.py`: 191 passed; `config.load` on the SF config passes.

## Verdict, sf-past-note-1, round 2

The snapshot tree matches 0a8cc08b043a7fb99fcadeb88b127cd76415a82d. All 316 focused tests passed across past_changes, site and config. Both config readers returned the same San Francisco note. SFN-02, SFN-03 and SFN-04 are resolved.

- SFN-01 (still blocking, confirmed coverage mismatch), config/san_francisco.yaml:42–44 and docs/change_evaluation_method.md:56–57,608–621,653–655. The separate pooled result is now distinguished from year +4 alone, but the note still attributes fifth-to-ninth-year follow-up to “these corners” without identifying the contributing group. The chart requires four full years before each change starting no earlier than January 2015. Even a January 2019 change first enters year +8 in January 2027, after the October 2026 cutoff. The earliest listed change anywhere in the quick-build file is April 2018, so even outside the chart cohort no ninth year is complete. Please check which years and corners actually contributed to 1.01. State the sample and partial coverage in the methods, and use “available later months at the changed corners” in the public note if appropriate. This also avoids making “these corners” refer to the comparison group in the preceding sentence. I did not independently verify the scratch counts.
- Verdict: changes required

## Handoff, round 3

- Tree: `b0307841152f1466a9038440ce044204091a48fd`
- Snapshot: `/tmp/bsc-review/sf-past-note-r3/`
- SFN-01: checked the scratch counts. The pooled later figure (1.01) uses every listed
  corner as far as records reach: year +4 held by 159 of 161 corners, +5 by 123, +6 by
  53, +7 by 15, 170 crashes in all, against years −4 to −1 for the same list; no corner
  reaches year +8. The doc now says so. The SF note says "in the later years the records
  reach so far, the fifth to eighth after the changes (for fewer of the changed corners
  each year), the changed corners' share was back where it was before", naming the changed
  corners explicitly. The substantial-projects bullet now says +4 to +7.
- Checks: `make lint`, `make typecheck`; `tests/test_past_changes.py` and
  `tests/test_site.py`: 191 passed.

## Verdict, sf-past-note-1, round 3

- SFN-01 resolved. The methods distinguish the 144-corner chart from the pooled check of the 161 listed corners and give the declining counts for years +4 through +7. The earliest listed change allows a complete eighth year but no complete ninth year by October 2026. The public note now identifies the changed corners and the declining coverage.
- The tree matches b0307841152f1466a9038440ce044204091a48fd. Both config readers agreed, and the San Francisco note appeared after the synthetic chart and disappeared without a profile. All 316 focused tests passed. I checked internal consistency against the supplied aggregates without independently recomputing the record-derived counts. No open findings.
- Verdict: accepted

## Loop sf-past-note-2

- Loop ID and round: `sf-past-note-2`, round 1 of at most 3
- Implementer: `bsc-implementer-3` (Claude), pane `wF:p9`
- Reviewer (every round of the loop goes to it): `bsc-reviewer` (Codex)
- Expires (UTC): `2026-12-18T16:13:17Z`
- Base commit: `8331cb6` (the accepted sf-past-note-1 change)

## Handoff, sf-past-note-2 round 1

- Tree: `959ce1adc52cadb2f5dad11653d6e775ac59506b`
- Snapshot: `/tmp/bsc-review/sf-past-note-2-r1/` (the staged diff is against the accepted commit above)
- What: Geoff asked to drop the San Francisco chart because its "about a fifth lower" reads
  as a benefit the counts cannot show. `city_report.SHOW_PROFILE = False` turns the
  year-by-year chart and its pooled before/after figure off in every city (SF was the only
  city with a profile). The section keeps the per-corner before/since counts and the
  plain lead, which now carries the general caution. The city's `past_changes_note` is
  shown in the section whether or not the chart is. SF's note now says in two sentences why
  no overall figure is drawn. The write-up says the chart is off and why. The briefing and
  decks never quoted the figure (checked: only `city_report` reads the profile).
- Tests: the pooled-section test runs with the chart on (monkeypatched) and then checks the
  default: no chart, no "23% lower", the counts, the caution and the note kept.
- Verification: `make check` on the staged tree: 2205 passed.

## Verdict, sf-past-note-2, round 1

The tree matches 959ce1adc52cadb2f5dad11653d6e775ac59506b. All 316 focused tests passed. With the actual default unchanged and synthetic inputs both with and without a profile, the report omitted the chart and pooled comparison and retained the table and San Francisco note.

- SFN-05 (confirmed, blocking for the requested write-up), docs/change_evaluation_method.md:302–315. “What the city report shows” still says the full report displays the bike and car series when at least ten corners qualify. A qualifying San Francisco profile now displays neither series. This contradicts the new explanation at lines 689–693. Update the report description to cover the per-corner counts, caution and optional note. Attribute the ten-corner threshold and pooled years to the analysis still produced by checks.past_changes.
- Nonblocking test suggestion, tests/test_past_changes.py:241–248. The default-off assertions explicitly set SHOW_PROFILE to False, so changing the production default back to True would pass. Scope the True override to the chart-on test and exercise the actual default separately.

- Verdict: changes required

## Handoff, sf-past-note-2 round 2

- Tree: `8c52d4f0d19eae6af9541654fcd12c2a2a55c46e`
- Snapshot: `/tmp/bsc-review/sf-past-note-2-r2/`
- SFN-05: "What the city report shows" now lists the per-corner counts, the caution and
  the optional note, and says the year-by-year picture is no longer shown but still
  written by `checks.past_changes` (with its ten-corner rule and pooled years).
- Test suggestion taken: the chart-on part uses the monkeypatch; the default part undoes
  it, asserts `SHOW_PROFILE is False` and checks the real default.
- Checks: `make lint`, `make typecheck`; `tests/test_past_changes.py` and
  `tests/test_site.py`: 191 passed.

## Verdict, sf-past-note-2, round 2

- SFN-05 resolved. The report description now matches the visible counts, caution and optional note. The separate analysis description matches the ten-corner minimum, years −4 through +4 and pooled years 0 through +3.
- Verified tree 8c52d4f0d19eae6af9541654fcd12c2a2a55c46e. The revised test checks the actual default. Independent synthetic renders with and without a profile kept the San Francisco note and table and omitted the chart and pooled comparison. All 316 focused tests passed. No open findings.
- Verdict: accepted
