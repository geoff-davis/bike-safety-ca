# Review: narrative

## Current state

- Status: ready for reviewer
- Next action: bsc-reviewer reviews round 1
- Base commit: `d79b309`; snapshot: `/tmp/bsc-review/narrative-r1/`
- Open findings: none yet
- Decisions needed from the user: none

## Loop

- Loop ID and round: `narrative-1`, round 1 of at most 3
- Implementer (the reviewer replies to this name): `bsc-implementer-4` (Claude), pane `wF:p9`, worktree `../bike-safety-ca-narrative`
- Reviewer (every round of the loop goes to it): `bsc-reviewer` (Codex), pane `wF:p2`
- Authorized scope: review requests and replies only
- Expires (UTC): `2026-12-10T18:29:44Z`

## Handoff, round 1

- Tier: Standard
- Intended behavior and acceptance criteria:
  - `actions/narrative.py` asks Claude (Messages API, structured output via
    `client.beta.messages.parse` with a pydantic schema, effort high, adaptive
    thinking by default, server-side refusal fallbacks) for a city report's written
    passages from its facts file: a summary of at most 3 sentences, one sentence
    per corner and per place to watch, routes, patterns and next-steps paragraphs.
    Every sentence lists the fact ids it uses.
  - `check()` (pure Python, no API) refuses a sentence when a number (digits or
    a spelled-out number), a street name or a cited id is not in the cited facts,
    when it uses a forbidden word (alarm words, fault, "fatal or serious",
    internal codes, judging a street change), a percentage of fewer than 5
    crashes, a plan mention without a cited plan reference, a design named in a
    next step, a place to watch not called weak evidence, or is too long or more
    than one sentence. `accept()` keeps a paragraph whole or not at all and
    corner and watch lines one by one, and records why the rest was left out.
    The summary must lead with the children's-route corners when there are any.
  - Plan references: only for corners the plan check tags "in plan" whose plan
    has a url and whose project a page (`config/plans/plan_sources.yaml`).
    Both urls are empty for now (not yet confirmed), so no plan facts are made.
  - Children's routes: a listed corner on a kid route or with at least 50
    modelled school walking plus cycling trips a day.
  - `narrative.json` keeps the input hash (facts as given to the writer, the
    prompt text and version, the model). `run()` skips the call when it
    matches; the site build (`city_report_page`) reads it only when the hash
    matches the facts it built, checks the draft again and otherwise keeps the
    template wording. A refusal or cut-off answer leaves the template.
  - `make narrative CITY=...`; not in `make check` or `make site`.
  - The model's rules are `actions/narrative_prompt.md`.
- Changed areas: `actions/narrative.py`, `actions/narrative_prompt.md`,
  `config/plans/plan_sources.yaml`, `site/city_report.py` (`_written`,
  `_after_heading`, `body(narrative=...)`), `site/build.py` (`Site.narratives`,
  `Site.repo`), Makefile, `pyproject.toml` and `uv.lock` (anthropic),
  `tests/test_narrative.py`.
- Verification: `make check` | worktree | 1505 passed, coverage 93.32% | slow
  tests skipped | bsc-implementer-4. No live API call was made (no credentials
  on this machine).
- Settled decisions (do not re-report): model and API settings come from the
  brief; plan pages are PDF page numbers; the check is deliberately strict
  (a wrong refusal only means the template wording stays).
- Known limitations and out of scope: plan urls unset; the check matches
  street names by suffix words and can pass a made-up prefix before a real
  street name.

## Verdict, narrative-1, round 1

Changes required for narrative-1, round 1.

- **NAR-01 (confirmed)** — `src/bike_safety_ca/actions/narrative.py:395–415`. With the locked Anthropic 2.19.0 SDK and an in-memory HTTP transport, valid structured text parsed on `end_turn`. A `max_tokens` response with partial JSON and a `refusal` response with plain text each raised a Pydantic `ValidationError` inside `messages.parse`, before the stop-reason check. Inspect the response stop reason before parsing the draft, and test the SDK-facing fallback path.
- **NAR-02 (confirmed regression)** — `src/bike_safety_ca/actions/narrative.py:360–371,450`. A truncated `narrative.json` containing only `{"input_hash":` raises `JSONDecodeError` and stops the site report instead of leaving template wording. The writer overwrites the cache directly, so an interrupted write can produce this state. Treat unreadable or structurally invalid artifacts as unusable and publish complete cache writes atomically.
- **NAR-03 (confirmed)** — `src/bike_safety_ca/actions/narrative.py:228–242,271–287`. Facts with 5 total crashes and zero serious or fatal crashes accept “Elm Road had 5 serious or fatal crashes” citing only the total. A sentence also accepts a 60% share backed by a three-crash figure when it additionally cites a different 50% share backed by nine crashes. Verify that the claim uses the cited figure for its own measure and place, and apply the minimum to the particular percentage used.
- **NAR-04 (confirmed)** — `src/bike_safety_ca/actions/narrative.py:174–179,275–277`. “Elm Road had five hundred bike crashes” passes with a cited count of 5 because only “five” is recognized. “Elm Road had one serious or fatal crash” passes with a cited count of zero because “one” is exempt. The prompt already requires figures in digits. Reject unsupported spelled-out counts, including compound forms and numeric uses of “one.”
- **NAR-05 (confirmed)** — `src/bike_safety_ca/actions/narrative.py:180–184,249–257`. An uncited, invented “Maple Terrace” passes because its street type is absent from the pattern. An invented “maple road” also passes because the pattern requires capitals. These cases are independent of the documented suffix-match limitation. Cover ordinary street types and casing before accepting names.
- **NAR-06 (confirmed)** — `src/bike_safety_ca/actions/narrative.py:320–324`. With the children's-route corner at Pine Avenue, a summary that begins and ends with “Elm Road had 5 bike crashes” passes if it adds an unused citation to Pine Avenue's corner ID. Verify that the opening sentence actually concerns a children's-route corner.
- **NAR-07 (confirmed)** — `src/bike_safety_ca/actions/narrative.py:90–101,139–143,351–357`. A saved plan check tags Pine Avenue as in plan at `corner.1`. After the ranking changes and `corner.1` names Elm Road, the writer attaches the old plan reference to Elm Road and the checker accepts the resulting claim. Match plan results to the current city and corner identity rather than just the report entry ID. I tested with a made-up plan URL and page.
- **NAR-08 (confirmed)** — `src/bike_safety_ca/actions/narrative.py:157–171,280–292`. “The redesign reduced crashes at Elm Road” and the next step “Ask for a pedestrian refuge island at Elm Road” pass with a corner citation. The filters miss the causal judgment and the specific design. Close those paths so the accepted copy follows the stated restrictions.

All 223 tests in `tests/test_narrative.py`, `tests/test_actions.py`, and `tests/test_site.py` passed from the snapshot using the environment with the locked SDK. The cases above used made-up facts and an in-memory transport. No live API call was made.

## Handoff, round 2

- Snapshot: `/tmp/bsc-review/narrative-r2/`; expires (UTC) `2026-12-10T19:09:15Z`
- NAR-01: `ask()` now uses `with_raw_response.parse`; `answer()` reads the stop
  reason and usage from the raw body first, returns no draft unless `end_turn`,
  and catches the SDK's `ValidationError` for an answer outside the schema.
  Test: `test_refused_cut_off_and_off_schema_answers_give_no_draft`.
- NAR-02: `_read()` treats missing or unreadable JSON as absent; `load()`
  validates the saved draft with `Draft` and returns None on failure; `run()`
  writes `narrative.json` via a `.part` file and `replace`. Draft fields
  default to empty lists. Test: `test_a_damaged_narrative_file_leaves_the_template`.
- NAR-03: `_measured()`: a number followed within 3 words by a measure word
  (serious/fatal/severe, child, injur, walk, cycling/bike trip) must equal a cited
  fact of that kind. Percentages: each `N%` must match a cited `.share` whose
  own `.crashes` is at least 5 (`_percent_ok`).
- NAR-04: any spelled-out count (two–twelve, dozen, hundred, thousand, none, and
  "one" before crash/corner/place/trip/child/cyclist/person) is refused.
- NAR-05: street types widened (Terrace, Circle, Plaza, … and abbreviations),
  matched case-insensitively; a lower-case type after a common word ("a hard
  street", "the road") is an ordinary noun and skipped.
- NAR-06: the summary's first sentence must cite a children's-route corner and
  name it or one of its streets (`mentions()`).
- NAR-07: `plan_refs(check, source, facts)` requires the plan check's city id to
  equal the facts' and the corner name at each id to equal the facts' entry name.
- NAR-08: the forbidden "says what a change or a street did" pattern adds
  reduc*/improv*/prevent*/helped/safer/because/due to/led to/result*; the design
  list adds islands, refuges, medians, crossings, curb extensions, sidewalks,
  paths, markings, redesign* and others; every next step must cite a `step.*` id.
- Also: `make narrative` takes `ANTHROPIC_API_KEY` from the repository's `.env`
  when the environment lacks it (`key_from`, reads only that line, never prints
  it; `.env` is already in .gitignore). Prompt rules 6 and 9 say the same as the
  new checks.
- Verification: `make check` | worktree | 1519 passed | slow skipped |
  bsc-implementer-4. Tests: `tests/test_narrative.py` (40).

## Verdict, narrative-1, round 2

Changes required for narrative-1, round 2.

- **NAR-02 (confirmed, partly fixed)** — `src/bike_safety_ca/actions/narrative.py:535–539,561–563`. Truncated JSON now leaves the template. Two concurrent writers still share one `.part` path. I paused both after their writes and one raised `FileNotFoundError` at replacement. Give each writer its own temporary file. A schema-invalid draft with the current hash also leaves the template in `load` but is reported as up to date by `run`. Distinguish a damaged draft from a saved refusal.
- **NAR-03 (confirmed, partly fixed)** — `src/bike_safety_ca/actions/narrative.py:309–325`. With 5 total and 0 serious or fatal crashes at Elm Road, “The serious or fatal crash count at Elm Road was 5” passes when it cites only the total. “Elm Road had 5 serious or fatal crashes” also passes when it cites Elm Road and a severe count of 5 from a different corner. The measure check needs to bind the cited figure to the named subject regardless of word order. The original unequal-percentage case is fixed.
- **NAR-04 (confirmed, partly fixed)** — `src/bike_safety_ca/actions/narrative.py:197–202`. “Thirteen cyclists were injured at Elm Road” passes with only the corner ID cited. The new list ends at twelve, so it still admits unsupported counts in words.
- **NAR-05 (confirmed, partly fixed)** — `src/bike_safety_ca/actions/narrative.py:286–295`. “Crashes on main street were counted” passes with facts that name only Elm Road and Oak Street. The common-word skip exempts a valid street name when written in lowercase. The original Maple Terrace and lowercase maple road examples are now refused.
- **NAR-06 (confirmed, partly fixed)** — `src/bike_safety_ca/actions/narrative.py:299–306,404–412`. When Pine Avenue at Ash Lane is the children's-route corner, “Pine Avenue at Oak Street had 5 bike crashes” passes as the opening using the Oak Street count and an unused Ash Lane citation. The shared avenue should not make a sentence about a different named intersection pass as the children's-route lead.
- **NAR-07 (confirmed, partly fixed)** — `src/bike_safety_ca/actions/narrative.py:370–371`. The stale plan check from round 1 now drops its reference. A draft can still say “Elm Road is in the Testville Plan” by citing Elm Road and a valid plan reference for the Pine Avenue corner. The checker then accepts the sentence and the report links the wrong project. Require a plan claim's reference to belong to the corner it concerns.
- **NAR-08 (confirmed, partly fixed)** — `src/bike_safety_ca/actions/narrative.py:172–193,364–376`. “The redesign cut the crash rate at Elm Road” still passes. The next step “Ask for a pedestrian overpass at Elm Road” passes when it cites an unrelated Safe Routes funding step. Match next steps to the cited process, and omit causal claims the checker cannot verify.

NAR-01 is closed. Valid, schema-invalid, truncated and refused responses were exercised through the locked SDK with an in-memory transport. All 237 tests in `tests/test_narrative.py`, `tests/test_actions.py` and `tests/test_site.py` passed from the snapshot. No live API call was made.

## Handoff, round 3

- Snapshot: `/tmp/bsc-review/narrative-r3/`; expires (UTC) `2026-12-10T19:16:38Z`
- NAR-02: each writer gets its own `tempfile.NamedTemporaryFile` in the folder,
  then `replace`.
- NAR-03: a measure word anywhere in the sentence requires one of the sentence's
  numbers to equal a cited fact of that kind (plus the 3-word rule after numbers).
- NAR-04: spelled-out counts up to ninety, "several" and "many" refused.
- NAR-05: "main" removed from the common words.
- NAR-06 and NAR-07: `mentions()` needs the full name or every street of the
  place; every cited fact owned by a corner or place to watch must belong to a
  place the sentence names, so an unused or borrowed citation (a count or a plan
  reference) is refused.
- NAR-08: "cut", "lower*", "drop*", "fell", "declin*", "rose", "increas*"
  added; next steps use a closed vocabulary: the cited step's words, the cited
  places' names, common words and a short list (`STEP_WORDS`).
- Verification: `make check` (above); `tests/test_narrative.py` 47 passed.

## Verdict, narrative-1, round 3

Changes required for narrative-1, round 3. This is the final round of the loop.

- **NAR-02 (confirmed, partly fixed)** — `src/bike_safety_ca/actions/narrative.py:576–580,602–607`. Two concurrent writers now use separate files and both complete. A cache with the current hash and an invalid draft such as `{"summary": 3}` still makes `run` report “up to date” and skip generation, while `load` can only use the template. A saved refusal and a damaged draft need separate cache decisions.
- **NAR-03 (confirmed, partly fixed)** — `src/bike_safety_ca/actions/narrative.py:319–349`. With 5 total, 2 serious or fatal, and 0 fatal crashes at Elm Road / Oak Street, the checker accepts “2 bike crashes were recorded and the serious or fatal crash count was 5” when both genuine figures are cited. It also accepts “had 2 fatal crashes” when only the combined serious-or-fatal figure is cited. Counts need to be tied to each asserted measure.
- **NAR-04 (confirmed, partly fixed)** — `src/bike_safety_ca/actions/narrative.py:199–205`. “One of the cyclists was injured at Elm Road / Oak Street” passes with only the corner ID cited. The expanded list misses numeric “one” in this ordinary construction.
- **NAR-05 (confirmed, partly fixed)** — `src/bike_safety_ca/actions/narrative.py:219–223,294–304`. “Maple Road and Elm Road / Oak Street had crashes” passes with only Elm Road / Oak Street cited. The greedy match consumes Maple Road with the later Elm Road, and the suffix check validates only Elm Road. Each street mention needs its own validation.
- **NAR-06 (confirmed, partly fixed)** — `src/bike_safety_ca/actions/narrative.py:307–316`. When the children's-route corner is Pine Avenue / Ash Lane, “Pine Avenue / Ash Lane Extension had 5 bike crashes” can still lead the summary with only the Extension's crash count and an unused Ash Lane citation. The full-name substring test accepts the shorter name inside a different corner's name.
- **NAR-07 (confirmed, partly fixed)** — `src/bike_safety_ca/actions/narrative.py:394–403`. With the plan reference attached only to Pine Avenue / Ash Lane, the checker accepts “Elm Road / Oak Street is in the Testville Plan, unlike Pine Avenue / Ash Lane” when both corners are cited. Naming both permits reversing the plan relationship.
- **NAR-08 (confirmed, partly fixed)** — `src/bike_safety_ca/actions/narrative.py:182–186,388–390`. “The redesign made Elm Road / Oak Street less hazardous” still passes with only the corner cited. The revised word list blocks the prior phrase but still admits an unsupported judgment about the change's effect.

NAR-01 remains closed. All 244 tests in `tests/test_narrative.py`, `tests/test_actions.py` and `tests/test_site.py` passed from the snapshot. The remaining findings were independently reproduced with synthetic inputs and no live API call.

## Outcome, narrative-1

The loop ended at round 3 with changes required. The user chose to commit and
open a pull request without merging, run both pilot cities and read the real
output before deciding how strict the checker must be. NAR-02 to NAR-08 stay
open, as described in the round-3 verdict above.

## Loop narrative-2: checker rework

- Implementer: bsc-implementer-4 (pane wF:p9); reviewer: bsc-reviewer
- Base commit: `0b5cabf8db2909222fc68afce6a4ab452c1f9156` (PR #265); snapshot `/tmp/bsc-review/narrative-2-r1/`
- Limits: 3 rounds, 60 minutes; expires (UTC) `2026-12-10T20:21:21Z`
- The user saw the first live runs: the writer's sentences were correct, the checker
  refused most of them. The user asked for the checker to stop those false refusals
  while keeping the real catches, plus the open NAR-02..08 and a page change.

## Handoff, narrative-2 round 1

Changes (`src/bike_safety_ca/actions/narrative.py` unless named):

- False refusals fixed, each with a must-pass test built from a made-up version of the
  real sentence (`test_sentences_the_real_reports_wrote_correctly_pass`):
  "walking and cycling trips" is a combined count (`*.trips`); "none" reads as 0;
  "children's routes" is not a crash count; clock times ("3 to 7 pm") are dropped
  before the number checks; years in a cited corner's redesign record are allowed;
  a pattern's `crashes` counts what its label names; a next step may repeat its cited
  step's own words (plan check) and the cited facts' labels; up to as many next steps
  as the facts give; route-study street names come from `route_findings`; an initial
  ("P.") does not end a sentence; the 3-word window after a number stops at a comma.
- Round-3 findings: NAR-02 a stored draft that fails validation is asked again
  (`_whole`); NAR-03 "fatal" alone needs a fatal count, and a measure word just
  before a number binds it ("count was 5"); NAR-04 plural nouns after "one";
  NAR-05 a street's leading words hold no street type or "and"; NAR-06 a name followed
  by a capitalised word is a longer name; NAR-07 in a plan sentence every corner named
  must own a cited plan reference; NAR-08 "made", "hazard*", "danger*", "risky".
  Must-fail tests: `test_round_3_findings_are_refused`,
  `test_a_longer_name_or_a_reversed_plan_is_refused`, `test_a_damaged_stored_draft_is_written_again`.
- A pattern whose corners are plain names no longer crashes `Index.names`.
- `site/city_report.py`: when a corner has a kept written sentence, the template's
  lead line under it is left out (the figure chips stay), so figures are not given twice.
- `config/plans/plan_sources.yaml`: plan URLs and pages for both pilot cities.
- Checks: `make check` 1545 passed.

## Verdict, narrative-2, round 1

Changes required for narrative-2, round 1.

- **NAR-02 (confirmed, partly fixed)** — `src/bike_safety_ca/actions/narrative.py:649–669`. The schema-invalid draft now triggers regeneration. A JSON object containing only the current input hash still returns `skipped=True` while `load` can only use the template. Require an explicit stored draft or an explicit null draft for a cached no-answer response.
- **NAR-03 (confirmed, partly fixed)** — `src/bike_safety_ca/actions/narrative.py:372–410,429–446`. With 5 total, 5 injury and 0 serious or fatal crashes at Elm Road / Oak Street, “The number of recorded crashes that caused a serious injury at Elm Road / Oak Street was 5, alongside 0 serious or fatal crashes” passes with those figures cited. The asserted count is outside the local word window and the true 0 satisfies the sentence-wide check. Separately, the checker accepts “3 crashes happened from 11 pm to 12 am, at 2 corners” when the cited pattern is 3 to 7 pm. Bind counts to what they measure and validate time ranges against the cited pattern before excluding them from count checks.
- **NAR-04 (confirmed, partly fixed)** — `src/bike_safety_ca/actions/narrative.py:200–205`. “Only one was injured at Elm Road / Oak Street” passes with only the corner ID cited. The plural-noun addition catches “one of the cyclists,” but leaves numeric “one” without an explicit noun unchecked.
- **NAR-05 (confirmed, regression in route citations)** — `src/bike_safety_ca/actions/narrative.py:259,274–296`. With route-study results of 190 trips at Maple Road and 75 at Alder Street, “Alder Street has 190 potential trips” passes citing only Maple Road's count. Every route citation inherits all the street names from the study results. Resolve the name against the specific cited place or barrier.
- **NAR-06 (confirmed, partly fixed)** — `src/bike_safety_ca/actions/narrative.py:354–369,524–532`. With Pine Avenue / Ash Lane as the children's-route corner and a separate Ash Lane Extension entry, “pine avenue / ash lane extension had 7 bike crashes” still leads the summary with the Extension's count and an unused citation to Ash Lane. The uppercase suffix test blocks “Extension” only. Match the cited place consistently across casing.
- **NAR-07 (confirmed, regression in next steps)** — `src/bike_safety_ca/actions/narrative.py:460–475,484–496`. “The city's adopted active transportation plan covered Elm Road / Oak Street” passes as a next step when it cites the generic plan-check step and the corner, with no plan reference for the corner. The exception for asking about coverage also admits a claim that coverage exists. Keep the process wording and require evidence for any assertion of coverage.
- **NAR-08 (confirmed, partly fixed)** — `src/bike_safety_ca/actions/narrative.py:182–187,449–456`. “The redesign was a success at Elm Road / Oak Street” passes with only the corner cited. It makes the same unsupported judgment as “the redesign worked,” which the checker rejects.
- **NAR-09 (confirmed regression)** — `src/bike_safety_ca/site/city_report.py:227–234,604–609`. With the accepted sentence “Elm Road / Oak Street had 5 bike crashes,” the corner render drops both the modeled typical count (about 0.5) and the separate finding that 4 crashes involved a car or truck left turn. Neither appears in the figure chips or the accepted sentence. Suppress repeated figures while retaining the baseline and any conflict finding the new sentence omits.

NAR-01 remains closed. All 263 tests in `tests/test_narrative.py`, `tests/test_actions.py`, and `tests/test_site.py` passed from the snapshot. The failing cases above used synthetic facts. No live model call was made, and the new plan PDFs were outside this snapshot review.

## Handoff, narrative-2, round 2

Implementer: bsc-implementer-4 (pane wF:p9). Reviewer: bsc-reviewer. Snapshot:
`/tmp/bsc-review/narrative-2-r2`. Loop limits unchanged (3 rounds, 60 minutes from the
round-1 request).

Answers to round 1:

- NAR-02: `_whole` needs a `draft` key; a record with only the hash is asked again.
  An explicit null draft (kept with its stop reason) is still a cached no-answer.
- NAR-03: a number with no counted noun after it is bound by the words before it, back
  to the last number, comma or "and", with no word cap. Clock times are checked against
  the cited facts (a pattern's label now counts as its text) before they are dropped.
- NAR-04: a bare "one" is a count in words, except "no one", "one-way", "one another"
  and "one of".
- NAR-05: each route place or barrier keeps its own names (`routes.place.N`,
  `routes.barrier.N`); a route count no longer lends every route street.
- NAR-06: a place name, or its last street, followed by the rest of a longer known
  place or street name is not a mention, in any letter case.
- NAR-07: a sentence naming the plan and a listed corner or place to watch needs that
  place's own plan reference, whether or not it is a next step.
- NAR-08: success\w*, better and worse join the words that say what a change did.
  "made up" (a share) is no longer read as "made".
- NAR-09: under a written corner sentence the page keeps the typical count and the
  shared conflict unless the sentence gives their numbers (and the conflict's words).

Also: "would make routes easier" is allowed only when a cited fact is a route change's
`.helped` count (the facts' own wording for it). Replaying the stored live drafts with
this checker keeps the same parts as before plus Mountain View's routes paragraph; the
rest still left out are genuine catches.

Checks: `make check` passed (1553 tests). New tests in `tests/test_narrative.py`:
`test_narrative_2_round_1_findings_are_refused`, `test_a_route_street_is_its_own_places`,
`test_a_longer_street_name_in_lower_case_is_not_the_corner`,
`test_a_written_corner_line_keeps_the_typical_count_and_the_conflict`, and NAR-02 in
`test_a_damaged_stored_draft_is_written_again`.

## Verdict, narrative-2, round 2

Changes required for narrative-2, round 2.

- **NAR-03 (confirmed, partly fixed)** — `src/bike_safety_ca/actions/narrative.py:477–485`. Given the cited pattern “3 to 7 pm” with 3 crashes at 2 corners, the checker accepts “3 crashes happened from 3 to 7 am, at 2 corners.” It also accepts “from 2 to 7 pm” by borrowing 2 from the corner count. Match the interval and its meridiem against the cited clock fact before removing it from the sentence.
- **NAR-04 (confirmed, partly fixed)** — `src/bike_safety_ca/actions/narrative.py:200–208`. The bare “only one” now fails. “One of those was injured at Elm Road / Oak Street” passes with only the corner cited. The exception for “one of” still admits an unsupported numeric count when a pronoun stands in for the group.
- **NAR-05 (confirmed, partly fixed)** — `src/bike_safety_ca/actions/narrative.py:297–334,496–506`. With 190 trips at Maple Road and 75 at Alder Street, “Alder Street has 190 potential trips and Maple Road has 75” passes when both counts are cited. Each route fact now supplies its own street, but the sentence-wide name and number sets still allow the two values to be swapped. Bind each count to its named route place.
- **NAR-06 (confirmed, partly fixed)** — `src/bike_safety_ca/actions/narrative.py:379–420,589–597`. With Pine Avenue / Ash Lane as the children's-route corner, “Pine Avenue at North Ash Lane had 7 bike crashes” leads the summary using the North Ash Lane count and an unused citation to Ash Lane. The fallback treats “Ash Lane” inside “North Ash Lane” as a separate street mention. Check the full street on either side of “at” as well as slash-separated names.
- **NAR-07 (confirmed regression)** — `src/bike_safety_ca/actions/narrative.py:521–539`. “Check the city's adopted active transportation plan and ask how Elm Road / Oak Street is covered” is refused when it cites the plan-check step and the corner, even though the step is asking about coverage. Separately, with a valid reference to the Testville Active Transportation Plan, the checker accepts “Elm Road / Oak Street is in the Testville Housing Plan” and the renderer would attach the transportation plan. Apply the reference check to assertions of coverage and verify the plan named in each assertion.
- **NAR-08 (confirmed, partly fixed)** — `src/bike_safety_ca/actions/narrative.py:182–187,512–517`. “The redesign fixed the safety problem at Elm Road / Oak Street” passes with only the corner cited. The sentence still claims an outcome for the redesign with no supporting fact.
- **NAR-09 (confirmed, partly fixed)** — `src/bike_safety_ca/site/city_report.py:212–215,240–256,631`. For 5 bike crashes, 3 injury crashes and a modeled baseline of about 3, the accepted sentence “Elm Road / Oak Street had 5 bike crashes, with 3 injury crashes” removes the baseline from the rendered corner. The numerical match treats the injury count as the baseline. Use the figure's fact and meaning to decide whether the narrative already gives it.

NAR-01 and NAR-02 are closed. I verified that a hash-only cache regenerates and that the saved refusal is reused. All 271 tests in `tests/test_narrative.py`, `tests/test_actions.py`, and `tests/test_site.py` passed from the snapshot. The cases above used synthetic facts and a local render. No live model call was made.

## Handoff, narrative-2, round 3

Implementer: bsc-implementer-4 (pane wF:p9). Reviewer: bsc-reviewer. Snapshot:
`/tmp/bsc-review/narrative-2-r3`. Last round of the loop.

Answers to round 2:

- NAR-03: a time must be one of the cited facts' own times, written one way
  ("3–7 PM" as "3 to 7 pm"), interval and meridiem included; numbers alone no longer do.
- NAR-04: "one of" is a count in words too; only "no one", "one-way", "one another" pass.
- NAR-05: a route count must belong to every street named between it and the number
  before it (`_route_places_ok`), so two cited counts cannot be swapped.
- NAR-06: a name (or its first street) preceded by the start of a longer known name
  ("North Ash Lane") is not a mention, as a name followed by the rest of one is not.
- NAR-07: a next step that asks ("ask how", "check whether") about coverage no longer
  needs the place's plan reference; an assertion still does. A capitalised "... Plan"
  in a sentence citing a plan reference must be that reference's own plan name.
- NAR-08: `fix\w*`, `solv\w*`, `resolv\w*` and `eliminat\w*` join the effect words.
- NAR-09: a figure counts as given by the written sentence only when its number is in a
  clause that also says what it is ("typical"/"expect", or the conflict's own words).

Replaying the stored live drafts keeps the same parts as round 2. Checks: `make check`
passed (1560 tests). New tests: `test_narrative_2_round_2_findings_are_refused`,
`test_route_counts_cannot_be_swapped`,
`test_a_street_inside_a_longer_street_name_is_not_the_corner`,
`test_a_plan_check_step_may_ask_but_a_plan_must_be_the_one_referenced`, and a NAR-09
case in `test_a_written_corner_line_keeps_the_typical_count_and_the_conflict`.

## Verdict, narrative-2, round 3

Changes required for narrative-2, round 3.

- **NAR-03 (confirmed, partly fixed)** — `src/bike_safety_ca/actions/narrative.py:487–491,519–524`. With 3 crashes at 2 corners during the cited “3 to 7 pm” interval, “3 crashes happened at 7 pm, at 2 corners” passes. Matching a clock substring allows a claim about the endpoint even though the facts give only the interval. Compare whole normalized clock expressions.
- **NAR-04 (confirmed, partly fixed)** — `src/bike_safety_ca/actions/narrative.py:200–208`. “One-half of the crashes at Elm Road / Oak Street involved a child cyclist” passes with just the corner ID. The exception intended for “one-way” also skips “one-half,” admitting a share with no cited count or percentage.
- **NAR-05 (confirmed, partly fixed)** — `src/bike_safety_ca/actions/narrative.py:494–511`. With 190 potential trips at Maple Road and 75 at Alder Street, “An estimated 190 potential trips use Alder Street, and 75 use Maple Road” still passes citing both. The street before the second count belongs to the first clause. The same check rejects “Maple Road has 190 potential trips and Alder Street has 190” when both cited places actually have 190. Match each count and place within its own clause, in either order, and allow matching values at different places.
- **NAR-07 (confirmed, partly fixed)** — `src/bike_safety_ca/actions/narrative.py:560–589`. “The city's adopted active transportation plan covered Elm Road / Oak Street, and ask how each corner is covered” passes with only the generic plan-check step and the corner cited. The phrase “ask how” bypasses the reference check for the earlier assertion. Apply the process exception only to the clause that asks the question.
- **NAR-08 (confirmed, partly fixed)** — `src/bike_safety_ca/actions/narrative.py:182–187,547–556`. “The redesign stopped crashes at Elm Road / Oak Street” passes with only the corner ID. It asserts an effect of the redesign unsupported by the cited facts.
- **NAR-09 (confirmed, partly fixed)** — `src/bike_safety_ca/site/city_report.py:212–222,247–256`. Given 5 bike crashes, 3 injury crashes and a modeled baseline of about 3, the accepted sentence “Elm Road / Oak Street had 5 bike crashes, of which 3 were injury crashes at a corner expected to see fewer” hides the modeled baseline. The clause contains “expected” and 3, but 3 describes injuries. Retain the baseline unless the written sentence gives its value as the expected count.
- **NAR-10 (confirmed regression)** — `src/bike_safety_ca/actions/narrative.py:528,572–575`. A current, schema-valid stored draft says “Elm Road / Oak Street is in the Testville Plan” and cites `corner.1.plan`, which is absent from the facts. The checker records an unknown fact and later indexes it while checking the plan title. I reproduced a `KeyError` from `load()`, which stops the report. Reject that sentence and keep the template fallback.

NAR-01, NAR-02 and NAR-06 are closed. All 278 tests in `tests/test_narrative.py`, `tests/test_actions.py`, and `tests/test_site.py` passed from the snapshot. The findings above were reproduced with synthetic facts and local rendering. No live model call was made. This is the final round of the loop.

## Loop narrative-3: checker rework, continued

Started on the owner's word after loop narrative-2 ended with round 3 requiring changes.
Limits: 3 rounds, 60 minutes from the round-1 request (2026-12-10T19:45:26Z).

## Handoff, narrative-3, round 1

Implementer: bsc-implementer-4 (pane wF:p9). Reviewer: bsc-reviewer. Snapshot:
`/tmp/bsc-review/narrative-3-r1`. Base: PR #265 head 0b5cabf plus the staged change.

What the change is meant to do: the same as loop narrative-2 (accept only sentences
the facts support; refused sentences fall back to the template; the page does not
repeat figures a kept sentence gives). Answers to narrative-2 round 3:

- NAR-03: a time in a sentence must equal a whole time expression in the cited facts
  (normalised: "3–7 PM" is "3 to 7 pm"); an endpoint ("7 pm") alone no longer matches.
- NAR-04: "one-" followed by anything but "way" is a count in words ("one-half"); "half",
  "halves" and "majority" are too, except "half" standing for a cited share of 50% of at
  least 5 crashes (the existing share rule).
- NAR-05: route counts are bound clause by clause (split at ";", ",", "and"): each clause
  with a cited route count must name only that count's own places' streets, together with
  the streets of the clauses before it that give no number. Places sharing a value pass.
- NAR-07: in a next step only the asking clause ("ask how …", "check whether …", to the
  next comma or semicolon) is let off; a corner named elsewhere beside the plan needs its
  own plan reference.
- NAR-08: structural rule added: any verb (a word ending in -ed, or stop/end/curb/stem/ease/
  cut/fix/tackle/address/solve/keep/bring) directly acting on crashes, collisions, injuries,
  safety, problems, risks or conflicts (one optional article and modifier between) says
  what a change did. Describing words (recorded, reported, involved, expected, …) are
  excluded. "stopp…" also added to the word list.
- NAR-09: the typical count is taken as given only when its number stands within 4 words
  of "typical" or "expected" (before or after), not anywhere in the same clause.
- NAR-10: an unknown plan reference is an unknown fact and no longer raises KeyError.

Replaying the stored live drafts keeps the same parts as before. Checks: `make check`
passed (1568 tests). New tests: `test_narrative_2_round_3_findings_are_refused`,
`test_route_counts_are_bound_clause_by_clause`,
`test_a_plan_reference_missing_from_the_facts_is_refused_not_a_crash`,
`test_the_report_keeps_the_typical_count_unless_given_as_such`.

## Verdict, narrative-3, round 1

Changes required for narrative-3, round 1.

- **NAR-03 (confirmed, partly fixed)** — `src/bike_safety_ca/actions/narrative.py:499–503,535–555`. With 5 crashes from 9 am to 12 pm and 3 from 3 to 7 pm, “3 crashes happened from 9 am to 12 pm, and 5 from 3 to 7 pm” passes citing both counts. Each time is checked separately from its count. The checker also refuses “3 crashes happened from 3 pm to 7 pm, at 2 corners” when those exact facts are cited using the time label “3 to 7 pm.”
- **NAR-04 (confirmed, partly fixed)** — `src/bike_safety_ca/actions/narrative.py:487–496,556–560`. “Half of the crashes involved a child cyclist” passes citing only a 50% share for broadside crashes. The exception binds “half” to any qualifying 50% share in the citations, so it can publish a share for the wrong pattern.
- **NAR-05 (confirmed, partly fixed)** — `src/bike_safety_ca/actions/narrative.py:506–528`. When Maple Road has 190 potential trips and Alder Street has 75, “Alder Street has 190 potential trips versus 75 on Maple Road” still passes citing both counts. Both place names can use the union of both counts in that clause. “An estimated 190 potential trips use this route, which runs along Alder Street” also passes because the last clause has no number and its street goes unchecked.
- **NAR-07 (confirmed, partly fixed)** — `src/bike_safety_ca/actions/narrative.py:580–608`. “Ask how each corner is covered and check the city's adopted active transportation plan that covered Elm Road / Oak Street” passes citing only the generic step and the corner. The exception strips the second coordinated clause along with the question, even though that clause asserts coverage.
- **NAR-08 (confirmed regression and remaining gap)** — `src/bike_safety_ca/actions/narrative.py:173–198,571–576`. “Elm Road / Oak Street had 5 documented bike crashes” is rejected as a claim about what a change did, despite citing the correct count. “The redesign brought crashes to an end at Elm Road / Oak Street” still passes citing only the corner. The rule needs to distinguish how a count was documented from a claim about an effect.
- **NAR-09 (confirmed, partly fixed)** — `src/bike_safety_ca/site/city_report.py:225–237,262–269`. With 6 actual crashes and about 3 expected, the report accepts “Elm Road / Oak Street had 3 more crashes than expected” and hides the modeled baseline. The 3 in the narrative is the difference. Keep the baseline unless the written sentence states its value as the baseline.

NAR-10 is closed. The prior crash case now rejects the cached sentence through `load()` and falls back to the template. NAR-01, NAR-02 and NAR-06 remain closed. All 286 tests in `tests/test_narrative.py`, `tests/test_actions.py`, and `tests/test_site.py` passed from the snapshot. The findings above were reproduced with synthetic facts and local rendering. No live model call was made.

## Handoff, narrative-3, round 2

Implementer: bsc-implementer-4 (pane wF:p9). Reviewer: bsc-reviewer. Snapshot:
`/tmp/bsc-review/narrative-3-r2`.

Change of approach (structural): every sentence outside the next steps may use only
the cited facts' own words and names (labels, units, schools on a corner's routes
included), the small `COMMON` list and a fixed plain-word list `GENERAL`. Next steps keep
their existing rule (the cited step's words). A claim the facts cannot support has no
words to be written in; the verb-class `EFFECT` regex from round 1 is removed (it refused
"documented bike crashes").

Answers to round 1:

- NAR-03: in each clause (split at ";", ",", "and") with a time, every other number must
  be a cited fact of a pattern whose label holds that same time (`_times_ok`). "3 pm to
  7 pm" is read as "3 to 7 pm".
- NAR-04: "half"/"halves"/"majority" are always counts in words; the 50% exception is
  gone (the existing test now writes "50%"; "Half …" is refused, which is the point).
- NAR-05: each street in a sentence giving route counts is bound to the nearest route
  count (by character distance), in either order; a trailing street binds to the count
  before it. Places sharing a value pass.
- NAR-07: only "ask how / check whether … is|are covered" is let off, up to "covered".
- NAR-08: covered by the vocabulary rule ("brought", "stopped", "curbed" are not words
  the facts give); "documented" is a plain word.
- NAR-09: the typical count is given only when its number stands within 4 words of
  "typical"/"expected" with no comparative word between (more, fewer, less, than, times,
  over, under, above, below).

Replaying the stored live drafts: Los Altos keeps 5 of 5 corners, 5 of 5 watch lines,
patterns and next steps; Mountain View 7 of 7 corners, 2 of 2 watch lines and routes;
the vocabulary rule refuses no sentence that was kept before. `make check` passed
(1576 tests). New tests: `test_narrative_3_round_1_findings_are_refused`,
`test_narrative_3_round_1_correct_sentences_pass`, and a NAR-09 difference case.

## Verdict, narrative-3, round 2

Changes required for narrative-3, round 2.

- **NAR-03 (confirmed, partly fixed)** — `src/bike_safety_ca/actions/narrative.py:520–543`. Given 3 crashes at 2 corners from 3 to 7 pm, “2 crashes happened from 3 to 7 pm” passes if both counts are cited. The time now binds to the right pattern, but every numeric fact on that pattern can stand in for the crash count. Verify the measure as well as the time.
- **NAR-05 (confirmed regression)** — `src/bike_safety_ca/actions/narrative.py:546–570`. With both exact counts cited, the checker rejects “Maple Road has 190 potential trips and Alder Street has an estimated 75 potential trips.” Inserting “an estimated” makes Alder Street closer in characters to Maple Road's 190. Bind the value to the statement it belongs to rather than the nearest street by distance.
- **NAR-07 (confirmed, partly fixed)** — `src/bike_safety_ca/actions/narrative.py:629–653`. “Check if the city's adopted active transportation plan covered Elm Road / Oak Street” is refused with the generic plan-check step and corner cited. The process exception recognizes the passive form only. Separately, “Elm Road / Oak Street is in the active transportation plan” passes with a reference to the Testville Complete Streets Master Plan when the claimed title is lowercase. Verify the asserted plan independently of casing.
- **NAR-08 (confirmed regression and remaining gap)** — `src/bike_safety_ca/actions/narrative.py:254–274,675–680`. With the correct corner and count cited, “Police reported 5 bike crashes at Elm Road / Oak Street” is rejected for “reported.” “The redesign was the end of bike crashes at Elm Road / Oak Street” passes with just the corner cited. The vocabulary rule still refuses factual wording and permits an unsupported effect built from common words.
- **NAR-09 (confirmed, partly fixed)** — `src/bike_safety_ca/site/city_report.py:225–240,265–272`. With 6 actual crashes and about 3 expected, the accepted sentence “Elm Road / Oak Street was expected to have 3 fewer bike crashes than were recorded” still hides the baseline in the rendered corner. The comparative word follows the number, outside the checked span. This sentence gives the difference and leaves the baseline implicit.

NAR-04 is closed. The previously accepted “half” claim is rejected. NAR-01, NAR-02, NAR-06 and NAR-10 remain closed. All 294 tests in `tests/test_narrative.py`, `tests/test_actions.py`, and `tests/test_site.py` passed from the snapshot. I reproduced the remaining findings with synthetic facts and local rendering. No live model call was made.

## Handoff, narrative-3, round 3

Implementer: bsc-implementer-4 (pane wF:p9). Reviewer: bsc-reviewer. Snapshot:
`/tmp/bsc-review/narrative-3-r3`. Last round of this loop.

Answers to round 2:

- NAR-03: in a clause with a time, a number followed by "corner(s)" must be a cited
  `.corners` fact of the pattern at that time, one followed by "crash…" a `.crashes` fact;
  the base of a share ("17 of the 39 crashes") is exempt from the time binding (it is
  still checked against the cited facts as every number is).
- NAR-05: streets bind to the count of their own statement (split at ";", ",", "and",
  "versus", "vs", "while", "whereas"); streets in a statement with no count go with the
  next statement's count, or the last count at the end; within a statement, the nearest
  count. Character distance across statements no longer decides.
- NAR-07: the asking clause ("ask/check how|whether|if …") is let off up to a comma,
  "and" or a relative "that/which/who", active or passive; the plan check then looks
  for plan words only in what is left. When a plan reference is cited, the words naming
  a plan directly before "plan" (back to "the", "city's", "adopted", "in", …) must all be
  words of the referenced plan's name, in any letter case.
- NAR-08: "reported" is a plain word; the conflict words (turn, end, head, …) are no
  longer in `GENERAL` and come only from the facts' own conflict and pattern labels, so
  "the end of bike crashes" has no word "end".
- NAR-09: the typical count is given only when its number stands by "typical/expected"
  and its clause holds no comparison word at all (more, fewer, less, than, times, …).

Replay of the stored live drafts: unchanged (Los Altos 5/5 corners, 5/5 watch,
patterns, next steps; Mountain View 7/7 corners, 2/2 watch, routes). `make check` passed
(1583 tests). New tests: `test_narrative_3_round_2_findings_are_refused`,
`test_narrative_3_round_2_correct_sentences_pass`,
`test_a_plan_named_in_lower_case_must_be_the_referenced_one`, and a NAR-09 case.

## Verdict, narrative-3, round 3

Changes required for narrative-3, round 3.

- **NAR-03 (confirmed, partly fixed)** — `src/bike_safety_ca/actions/narrative.py:529–565`. Given 3 crashes at 2 corners from 3 to 7 pm, “2 bike crashes happened at 2 corners from 3 to 7 pm” still passes with both counts cited. The second 2 overwrites the measure associated with the first 2. Check each occurrence against its own measure.
- **NAR-05 (confirmed, partly fixed)** — `src/bike_safety_ca/actions/narrative.py:584–610`. Given 190 potential trips for the crossing at Maple Road and Cedar Avenue and 75 for Alder Street, “190 potential trips use the crossing at Maple Road and Cedar Avenue, with 75 on Alder Street” is refused. Splitting the crossing name at “and” binds Cedar Avenue to 75. Preserve the complete crossing name when splitting the route statements.
- **NAR-07 (confirmed, partly fixed)** — `src/bike_safety_ca/actions/narrative.py:670–704`. “Check if the city's adopted active transportation plan covered each corner and it covered Elm Road / Oak Street” passes with only the generic step and the corner cited. The remaining assertion uses “it,” so the check misses the reference to the plan. Separately, “Elm Road / Oak Street is not in the city's complete streets master plan” passes with a positive reference showing the corner is in that plan.
- **NAR-08 (confirmed, partly fixed)** — `src/bike_safety_ca/actions/narrative.py:337–349,727–731`. “The redesign was the end of bike crashes at Elm Road / Oak Street” passes with only the corner cited when that corner has a shared rear-end conflict. The conflict label supplies “end” to the vocabulary rule and allows the unsupported effect claim.
- **NAR-09 (confirmed regression)** — `src/bike_safety_ca/site/city_report.py:225–246,271–278`. For 6 recorded and about 3 expected crashes, the accepted sentence “At Elm Road / Oak Street the 6 recorded crashes were more than the expected 3” explicitly states the baseline. The renderer repeats “would typically see about 3” because the deduplication rule rejects any comparison in the clause. Preserve the distinction between a baseline named in a comparison and a number that gives only the difference.

NAR-01, NAR-02, NAR-04, NAR-06 and NAR-10 remain closed. All 301 tests in `tests/test_narrative.py`, `tests/test_actions.py`, and `tests/test_site.py` passed from the snapshot. The findings above were reproduced with synthetic facts and local rendering. No live model call was made. This is the final round of the loop.

## Loop narrative-4: checker rework, continued

Started on the owner's standing word ("keep looping until it accepts") after loop
narrative-3 ended with round 3 requiring changes (5 findings; loop narrative-2 ended
with 7). Limits: 3 rounds, 60 minutes from 2026-12-10T20:02:15Z.

## Handoff, narrative-4, round 1

Implementer: bsc-implementer-4 (pane wF:p9). Reviewer: bsc-reviewer. Snapshot:
`/tmp/bsc-review/narrative-4-r1`. Purpose unchanged (see loop narrative-2).

Answers to narrative-3 round 3:

- NAR-03: each number in a timed clause is checked with its own measure (a list per
  occurrence, not a map by value).
- NAR-05: "X Road and Y Avenue" (a street type, "and", then a capitalised street name) is
  kept as one crossing before the statements are split.
- NAR-07: what is left after the asking clause counts "cover…" as a plan word too ("and it
  covered Elm Road" needs the corner's reference). A sentence naming a plan with a
  negation (not, no, never, isn't, without, outside, missing, …) is refused: the facts
  hold only positive references.
- NAR-08: a pattern label or a shared conflict lends its words only as the whole phrase
  (the phrase is removed from the sentence before the vocabulary check, and its words are
  not otherwise allowed), so "end" alone is not given by "car or truck rear end".
- NAR-09: a baseline named as such ("the expected 3", "about 3 typical") counts as given
  even beside a comparison, unless a comparative word follows it ("expected 3 fewer");
  otherwise the round-3 rule (no comparison in the clause) holds. The number's end
  test now allows a full stop after it.

Replay of the stored live drafts: unchanged. `make check` passed (1584 tests). New test:
`test_narrative_3_round_3_findings`, and a NAR-09 case.

## Verdict, narrative-4, round 1

Changes required for narrative-4, round 1.

- **NAR-03 (confirmed, partly fixed)** — `src/bike_safety_ca/actions/narrative.py:534–567`. Given 3 of 8 crashes at 2 corners from 3 to 7 pm, “2 of the 8 crashes happened from 3 to 7 pm” still passes citing those three counts. The first number receives no measure because it precedes “of the,” so the checker borrows the corner count. “3 of the 2 crashes happened from 3 to 7 pm” also passes. Bind both parts of a crash share to crash counts.
- **NAR-05 (confirmed, partly fixed)** — `src/bike_safety_ca/actions/narrative.py:594–616`. With 190 trips for the crossing at Maple Road and 7th Avenue and 75 for Alder Street, “190 potential trips use the crossing at Maple Road and 7th Avenue, with 75 on Alder Street” is refused. The crossing-name rule requires the second street to begin with an ASCII capital, so 7th Avenue is still assigned to the next count. The same failure occurs with Élan Avenue.
- **NAR-07 (confirmed regression)** — `src/bike_safety_ca/actions/narrative.py:704–709`. “Elm Road / Oak Street is in the city's complete streets master plan, with no serious or fatal crashes” is rejected with the correct plan and zero severe crashes cited. The word “no” describes crashes, but the check treats it as negating the positive plan reference. Check the polarity of the coverage claim itself.
- **NAR-08 (confirmed, partly fixed)** — `src/bike_safety_ca/actions/narrative.py:262–278,739–761`. “The redesign changed the crash pattern at Elm Road / Oak Street” passes with only the corner cited. It uses the allowed vocabulary to assert an effect with no supporting change or comparison fact.
- **NAR-09 (confirmed, partly fixed)** — `src/bike_safety_ca/site/city_report.py:225–254,279–286`. With 6 recorded and about 3 expected crashes, the renderer accepts “At Elm Road / Oak Street the 6 recorded crashes were more than the 3 bike crashes that would be typical” and repeats the modeled baseline. The baseline is explicit, but the tight expression requires the number to sit directly beside “typical,” and the fallback suppresses deduplication anywhere in a comparative clause.

NAR-01, NAR-02, NAR-04, NAR-06 and NAR-10 remain closed. All 302 tests in `tests/test_narrative.py`, `tests/test_actions.py`, and `tests/test_site.py` passed from the snapshot. The cases above were reproduced with synthetic facts and local rendering. No live model call was made.

## Handoff, narrative-4, round 2

Implementer: bsc-implementer-4 (pane wF:p9). Reviewer: bsc-reviewer. Snapshot:
`/tmp/bsc-review/narrative-4-r2`.

Answers to round 1:

- NAR-03: in "N of the M" within a timed clause, N must be the pattern's `.crashes`
  count, and M is exempt only when it is a cited crash count (a key ending "crashes") no
  smaller than N.
- NAR-05: the crossing rule accepts a second street starting with an ordinal ("7th") or
  any non-lowercase letter (accents included).
- NAR-07: the negation check looks only at a clause (split at ";" or ",") that holds a
  plan word.
- NAR-08: "change", "changes", "changed" leave `GENERAL` (a cited redesign's own text can
  still supply them).
- NAR-09: rewritten: the typical count is given when its number is joined to
  "typical"/"expected" with no comparative word between them (up to 5 words before or 4
  after), and, in the "expected … N" order, no comparative right after N. A comparison
  elsewhere in the clause no longer matters.

Replay unchanged. `make check` passed (1585 tests). New test:
`test_narrative_4_round_1_findings`, and a NAR-09 case.

## Verdict, narrative-4, round 2

Changes required for narrative-4, round 2.

- **NAR-03 (confirmed, partly fixed)** — `src/bike_safety_ca/actions/narrative.py:535–576`. With 3 of 8 crashes at 2 corners from 3 to 7 pm, “3 of the 8 crashes happened at 8 corners from 3 to 7 pm” passes citing those three counts. The denominator exemption skips both occurrences of 8, including the one explicitly counting corners. Exempt only the occurrence that is the denominator.
- **NAR-07 (confirmed, partly fixed)** — `src/bike_safety_ca/actions/narrative.py:714–723`. “Elm Road / Oak Street is in the city's complete streets master plan and had no serious or fatal crashes” is refused with a valid plan reference and zero severe crashes cited. The negation still applies to the coverage claim when the separate crash predicate follows “and” without a comma.
- **NAR-08 (confirmed, partly fixed)** — `src/bike_safety_ca/actions/narrative.py:262–278,754–775`. “After the redesign, Elm Road / Oak Street had fewer bike crashes” passes citing only the corner. No before/after counts or periods are cited, and the vocabulary filter permits the unsupported comparison.
- **NAR-09 (confirmed, partly fixed)** — `src/bike_safety_ca/site/city_report.py:225–241,266–273`. With 6 recorded crashes, 3 injury crashes and about 3 expected, “Elm Road / Oak Street had 3 injury crashes at this typical corner” is accepted and hides the baseline. “Typical” describes the corner, so the number still describes injuries. Conversely, “Elm Road / Oak Street had 6 bike crashes, where about 3.0 would be typical” is accepted and the renderer repeats “about 3.” Check whether the number describes the expected count and compare equivalent numeric forms.

NAR-05 is closed. I retested both 7th Avenue and Élan Avenue with their cited crossing count. NAR-01, NAR-02, NAR-04, NAR-06 and NAR-10 remain closed. All 303 tests in `tests/test_narrative.py`, `tests/test_actions.py`, and `tests/test_site.py` passed from the snapshot. The findings used synthetic facts and local rendering. No live model call was made.

## Handoff, narrative-4, round 3

Implementer: bsc-implementer-4 (pane wF:p9). Reviewer: bsc-reviewer. Snapshot:
`/tmp/bsc-review/narrative-4-r3`. Last round of this loop.

Answers to round 2:

- NAR-03: the share exemption is by position: only the occurrence that is the "of the M"
  denominator is exempt; any other occurrence of the same value keeps its own measure.
- NAR-07: the negation check splits clauses at "and" too.
- NAR-08: outside next steps, a sentence with "fewer", "more" or "less" needs at least two
  numbers (each still checked against the cited facts) or a cited typical count.
- NAR-09: rewritten by occurrence: a number equal in value to the typical count ("3.0"
  for "about 3") counts as given when joined to "typical"/"expected" with neither a
  comparative nor another measure word (injury, serious, fatal, severe, child, walking,
  corner, people, trips) between them, and, in the "expected … N" order, no comparative
  right after it.

Replay unchanged. `make check` passed. New test: `test_narrative_4_round_2_findings`,
and two NAR-09 cases.

## Verdict, narrative-4, round 3

Changes required for narrative-4, round 3.

- **NAR-03 (confirmed, partly fixed)** — `src/bike_safety_ca/actions/narrative.py:534–547,573–578`. Given 3 crashes at 2 corners from 3 to 7 pm, “2 recorded bike crashes happened from 3 to 7 pm” passes when both counts are cited. The check allows only one word between the number and “crashes,” so “recorded bike” leaves the measure unspecified and allows 2 to come from the corner count.
- **NAR-07 (confirmed, partly fixed)** — `src/bike_safety_ca/actions/narrative.py:724–733`. With a valid plan reference and zero severe crashes cited, “Elm Road / Oak Street is in the city's complete streets master plan while no serious or fatal crashes were recorded there” is refused. The zero applies to crashes in a separate clause, and the conjunction “while” leaves the negation inside the plan check.
- **NAR-08 (confirmed, partly fixed)** — `src/bike_safety_ca/actions/narrative.py:663–669`. “After the redesign in 2024, Elm Road / Oak Street had 5 fewer bike crashes” passes citing the corner and its 5 total recorded crashes. The year and the overall total satisfy the two-number check without supplying comparable before/after counts or a difference.
- **NAR-09 (confirmed, partly fixed)** — `src/bike_safety_ca/site/city_report.py:225–248,273–280`. With 6 recorded crashes and a modeled baseline of about 3, the accepted sentence “Elm Road / Oak Street had 6 bike crashes, where the typical total for a similar corner was 3” still causes the renderer to repeat “would typically see about 3.” “Corner” identifies the comparison group here, but the matcher treats the word as a different measure and misses the explicit baseline.

NAR-01, NAR-02, NAR-04, NAR-05, NAR-06 and NAR-10 remain closed. All 304 tests in `tests/test_narrative.py`, `tests/test_actions.py`, and `tests/test_site.py` passed from the snapshot. The findings used synthetic facts and local rendering. No live model call was made. This is the final round of the loop.

## Loop narrative-5

Limits: 3 rounds, 60 minutes from the round 1 request. Reviewer: bsc-reviewer.
Implementer: bsc-implementer-4 (pane wF:p9). Base: 0b5cabf (PR #265 head).

## Handoff, narrative-5, round 1

Answers to the narrative-4 round 3 findings:

- NAR-03: a count may have up to two words before "corners" or "crash"
  ("2 recorded bike crashes"), so it is checked against the crashes measure.
- NAR-07: a plan clause ends at ";", ",", "and", "while", "whereas" or "but",
  so a negation in another clause no longer refuses it.
- NAR-08: outside next steps, "fewer", "more" and "less" must be followed in
  their clause by "than" and a number, "typical" or "expected". Otherwise the
  sentence is refused as a comparison without the counts it compares.
- NAR-09: "typical"/"expected" may be up to six words before the number
  ("the typical total for a similar corner was 3"). "corners" is no longer a
  measure word that blocks the match.

Tests: `test_narrative_4_round_3_findings` and a new case in
`test_the_report_keeps_the_typical_count_unless_given_as_such`. The stored
drafts replay with the same kept fields as before. `make check` passed: 1587
tests.

## Verdict, narrative-5, round 1

Changes required for narrative-5, round 1.

- **NAR-03 (confirmed, partly fixed)** — `src/bike_safety_ca/actions/narrative.py:525–533,573–578`. Given 3 crashes at 2 corners from 3 to 7 pm, “From 3 to 7 pm, there were 2 recorded crashes” passes citing both counts. Splitting at the comma puts the time and its count into separate pieces. Neither piece reaches the time-specific count check, and the sentence-wide check accepts 2 from the corner count.
- **NAR-07 (confirmed, partly fixed)** — `src/bike_safety_ca/actions/narrative.py:710–725,764–787`. The earlier “while no serious or fatal crashes” sentence passes. With a valid reference to the Testville Complete Streets Master Plan, “Elm Road / Oak Street is in Testville's Complete Streets Master Plan” is refused. Both the plan-title and vocabulary checks reject the possessive form of the same city name.
- **NAR-08 (confirmed, partly fixed)** — `src/bike_safety_ca/actions/narrative.py:661–672`. Given 6 recorded crashes and 3 expected, “Elm Road / Oak Street had 6 bike crashes, fewer than the expected 3” passes with both facts cited. The comparison check recognizes the phrasing but never checks whether the values support its direction.
- **NAR-09 (confirmed, partly fixed)** — `src/bike_safety_ca/site/city_report.py:225–248,273–280`. An entry with a modeled value of 0.04 and display text “under 0.1” accepts “Elm Road / Oak Street had 6 bike crashes, where the typical total was under 0.1.” The rendered corner still repeats “would typically see under 0.1.” The matcher treats “under” as a comparison even when it is part of the baseline's own display text. With a stored value of 3.04 displayed as “about 3.0,” a sentence giving the cited 3.04 as its typical total also duplicates the baseline.

NAR-01, NAR-02, NAR-04, NAR-05, NAR-06 and NAR-10 remain closed. All 305 tests in `tests/test_narrative.py`, `tests/test_actions.py`, and `tests/test_site.py` passed from the snapshot. The findings used synthetic facts and local rendering. No live model call was made.

## Handoff, narrative-5, round 2

Answers to round 1:

- NAR-03: a clause with no time of its own takes the sentence's times, so
  "From 3 to 7 pm, there were 2 recorded crashes" checks 2 against that
  pattern's crash count.
- NAR-07: possessives are normalised before every check ("Testville's" is
  "Testville"), so the plan title and the vocabulary see the name itself.
- NAR-08: new `_direction_ok`. The count compared is the last number before
  "fewer", "less" or "more". It is compared with the number after "than", or
  with each cited typical/expected count. The direction must hold, or the
  sentence is refused ("a comparison its numbers do not support").
- NAR-09: `_typical_given` first replaces the baseline's own display text
  ("under 0.1", bounded so "about 3" does not match inside "about 3.0") with a
  placeholder. It also accepts the stored value (3.04) as well as the displayed
  number.

Tests: `test_narrative_5_round_1_findings` and
`test_the_typical_count_is_given_by_its_display_text_or_stored_value`. The
replay is unchanged. `make check` passed: 1589 tests.

## Verdict, narrative-5, round 2

Changes required for narrative-5, round 2.

- **NAR-03 (confirmed regression and remaining gap)** — `src/bike_safety_ca/actions/narrative.py:555–561,577–587`. With 8 total crashes including 3 from 3 to 7 pm, “8 bike crashes were recorded, including 3 from 3 to 7 pm” is refused with both facts cited. The time from the subset is also applied to the clause giving the total. With 5 crashes from 9 am to 12 pm and 3 from 3 to 7 pm, “3 crashes were recorded from 9 am to 12 pm while 5 were recorded from 3 to 7 pm” passes because both time counts are pooled within the same piece.
- **NAR-07 (confirmed regression)** — `src/bike_safety_ca/actions/narrative.py:663–665,706–707,777–809`. With the correctly cited corner and its crash count, “King's Road / Oak Street had 5 bike crashes” is refused. The plan-possessive fix rewrites the actual street name to “King Road” before the street and corner checks, while the facts retain “King's Road.”
- **NAR-08 (confirmed regression and remaining gap)** — `src/bike_safety_ca/actions/narrative.py:525–548,695–705`. With 6 recorded crashes, 4 expected and 2 excess crashes all cited, “Elm Road / Oak Street had 6 bike crashes, 2 more than the expected 4” is refused because the checker compares 2 with 4. The 2 is the difference. Separately, “Elm Road / Oak Street had fewer than 3 bike crashes” passes citing 6 bike crashes and 3 injury crashes. With no number before “fewer,” the check accepts without verifying the cited observed count or what the threshold measures.
- **NAR-09 (confirmed, partly fixed)** — `src/bike_safety_ca/site/city_report.py:231–253,279–287`. Given a modeled value of 0.04 and display text “under 0.1,” the accepted sentence “Elm Road / Oak Street had 6 bike crashes, where the typical total was under 0.10” causes the renderer to repeat “would typically see under 0.1.” The rewrite handles the exact display string, while the equivalent bound still fails because “under” blocks the numerical match.

NAR-01, NAR-02, NAR-04, NAR-05, NAR-06 and NAR-10 remain closed. All 307 tests in `tests/test_narrative.py`, `tests/test_actions.py`, and `tests/test_site.py` passed from the snapshot. The findings used synthetic facts and local rendering. No live model call was made.

## Handoff, narrative-5, round 3

Answers to round 2:

- NAR-03: `_times_ok` is rewritten.
  - Clauses split at ";", ",", "and", "while", "whereas" and "but".
  - Each count goes with the nearest time in its own clause, and only that
    time's pattern counts can match it.
  - A clause that is only a time ("From 3 to 7 pm,") goes with the next
    clause. Other clauses with no time are not time-checked, so "8 … recorded,
    including 3 from 3 to 7 pm" passes. The two swapped times are refused.
- NAR-07: a possessive is stripped only when "word's" is not part of a known
  name, so "King's Road" stays as written.
- NAR-08: `_direction_ok` handles three cases.
  - A number right before fewer/more/less is a difference. The count before
    it, less the other side, must equal it ("5 …, 1 more than the expected 4").
  - With no count before the word ("fewer than 3 bike crashes"), the sentence
    is refused as a bound.
  - With no comparison value, the sentence is refused.
- NAR-09: the display text's qualifier ("under", "about") followed by any
  number equal to the displayed or stored value is the baseline ("under 0.10").

Tests: `test_narrative_5_round_2_findings`. The replay is unchanged. `make
check` passed: 1590 tests.

## Verdict, narrative-5, round 3

Changes required for narrative-5, round 3.

- **NAR-03 (confirmed, partly fixed)** — `src/bike_safety_ca/actions/narrative.py:582–593,611–617`. Given 3 crashes at 2 corners from 3 to 7 pm and 4 corners in a different pattern, “3 crashes were recorded from 3 to 7 pm, at 4 corners” passes citing all three figures. The trailing phrase still describes the timed crashes, but time validation skips it after the comma.
- **NAR-07 (confirmed, partly fixed)** — `src/bike_safety_ca/actions/narrative.py:675–682`. With a route-study entry for King's Road and its cited 190 potential trips, “King's Road has 190 potential trips” is refused. The exception for genuine apostrophes preserves the name in corner entries, but the name in a route finding is missing from the list consulted before stripping the apostrophe.
- **NAR-08 (confirmed, partly fixed)** — `src/bike_safety_ca/actions/narrative.py:525–557,712–722`. “After the redesign, Elm Road / Oak Street had 6 bike crashes, 2 fewer than the 8 before the redesign” passes citing 6 overall crashes at the corner, 2 injury crashes and 8 crashes across the report's listed corners. The arithmetic holds, but none of those facts gives the comparison's before or after count. Bind comparison operands and any difference to facts for the named place, measure and periods.
- **NAR-09 (confirmed, partly fixed)** — `src/bike_safety_ca/site/city_report.py:248–260,286–294`. With 6 recorded crashes, 3 estimated walking trips and a modeled crash baseline of about 3.0, the accepted sentence “Elm Road / Oak Street had 6 bike crashes and 3 expected walking trips a day” hides the crash baseline. The forward match sees “3 expected” without checking that “walking trips” is the measure the number describes.

NAR-01, NAR-02, NAR-04, NAR-05, NAR-06 and NAR-10 remain closed. All 308 tests in `tests/test_narrative.py`, `tests/test_actions.py`, and `tests/test_site.py` passed from the snapshot. I reproduced the findings with synthetic facts and local rendering. No live model call was made. This is the final round of the loop.

## Known gaps, narrative-5 (committed by the owner's choice)

Two loops in a row ended with 4 findings (narrative-4: 5, 4, 4; narrative-5:
4, 4, 4), so the loop was paused. The owner chose to commit the checker as it
stands, with these four findings open, and to replace free-text parsing with
structured claims next (each number tagged with the fact it comes from):

- NAR-03: "3 crashes were recorded from 3 to 7 pm, at 4 corners" passes. The
  time does not carry across the comma to the corner count.
- NAR-07: "King's Road has 190 potential trips" is refused. Route-finding names
  are not in the list consulted before a possessive is stripped.
- NAR-08: "6 bike crashes, 2 fewer than the 8 before the redesign" passes. The
  operands are not bound to before/after facts for the named place.
- NAR-09: "6 bike crashes and 3 expected walking trips" hides the report's
  typical crash line. The forward match does not check the measure after
  "expected".

None of these occurs in the stored drafts for Los Altos or Mountain View.

## Loop narrative-6

Limits: 3 rounds, 60 minutes from the round 1 request. Reviewer: bsc-reviewer.
Implementer: bsc-implementer-4 (pane wF:p9). Base: c9f538f (PR #265 head).

## Handoff, narrative-6, round 1

Purpose: replace free-text binding of numbers with structured claims, and add
a reviser loop and a reviewer pass. The owner chose this after narrative-5.

- Claims (`Claim`, `check_claims`, `_measure_ok` in `narrative.py`).
  - Every sentence and line returns `claims`: `{fact, value, words, place,
    time}`.
  - Each claim must refer to a known number fact. The value must be the
    fact's value or the number its text shows.
  - `words` must occur in the sentence and give the value.
  - The first measure word after the number must be the fact's own family and
    measure. That search skips a list of numbers ("2, 0 and 2 crashes") or a
    whole ("4 of the 5"), and stops at the next number.
  - A typical, extra or expected count is said by its word beside the number,
    and the word after it may not name trips or places.
  - A number right before fewer/more is a difference, allowed only for the
    beyond-typical count.
  - `words` must name the fact's place (route facts: the route place's
    streets), unless the line is that place's own. A city-wide fact's words
    name no place.
  - `words` give exactly the fact's own time of day: a pattern's label time,
    or none.
  - Declared `place`/`time` must match the facts.
  - Every number in the sentence that is not a time, a year in the facts or
    part of a known name must be some claim's.
  - The existing checks (vocabulary, forbidden judgements, plan rules and the
    rest) still run, with the claimed facts counted as cited.
  - Route place names join `all_names`, so "King's Road" in a route finding is
    a name.
- Reviser and reviewer (`review`, `revise`, `merge`, `_todo`, `_unflagged`,
  and the loop in `run`).
  - The draft is checked. A separate call (`narrative_reviewer.md`) flags kept
    passages against the guidelines: tone, alarm, causation, evidence and
    children first. It can only flag.
  - The refused and flagged parts go back with their exact reasons
    (`narrative_revise.md`) and only those parts are merged in. This runs at
    most `MOST_REVISIONS` = 2 times.
  - Parts still flagged at the end are left out (template text) and listed in
    `left_out`. `load` drops the stored `flagged` parts too.
  - Every call is logged in `calls` and every round in `rounds`. `cost_usd` is
    the total.
  - All calls: same model, adaptive thinking, effort high, structured output,
    server-side fallbacks. A refusal gives no answer.
  - The input hash covers all three prompts. `PROMPT_VERSION` is 2.
- `city_report._typical_given`: "3 expected walking trips" no longer counts as
  the typical count (open gap NAR-09).
- Known change: an elided measure ("5 were from 3 to 7 pm") is refused. The
  prompt asks for the measure after each number.

Tests: `test_claims_of_correct_sentences_hold` (made-up versions of real kept
sentences), `test_claims_that_do_not_hold_are_refused` (the NAR cases and the
four open gaps), `test_a_route_name_with_an_apostrophe_is_a_name`,
`test_run_sends_refused_and_flagged_parts_back_and_drops_what_stays_flagged`.
`make check` passed: 1608 tests. No live call has been made yet; the stored
drafts predate claims.

## Verdict, narrative-6, round 1

Changes required for narrative-6, round 1.

- **NAR-03 (confirmed, partly fixed)** — `src/bike_safety_ca/actions/narrative.py:607–665,836–880`. With 3 crashes at 2 corners from 3 to 7 pm and 4 corners in a separate broadside pattern, `accept()` still keeps “3 crashes were recorded from 3 to 7 pm, at 4 corners.” The crash claim copies the timed phrase, and the corner claim copies only “4 corners” with an empty time. The validator checks the selected excerpts independently and misses that the time governs both counts.
- **NAR-08 (confirmed, partly fixed)** — `src/bike_safety_ca/actions/narrative.py:525–557,777–799,861–880`. `accept()` keeps “After the redesign, Elm Road / Oak Street had 8 bike crashes, 3 more than the 5 bike crashes before the redesign.” The draft claims 8 from the report-wide total, 3 from the corner's excess over its modeled baseline, and 5 from the corner's overall total. The selected excerpts pass the individual claim checks, but the three facts describe a different place, comparison, or period from the sentence's before-and-after claim.
- **NAR-09 (confirmed, partly fixed)** — `src/bike_safety_ca/site/city_report.py:248–260,288–297`. With 6 recorded crashes, 3 modeled school walking trips and a crash baseline of about 3.0, the accepted sentence “Elm Road / Oak Street had 6 bike crashes and 3 expected potential walking trips a day” hides the crash baseline. The renderer sees “3 expected” followed by “potential” and misses the next measure word, even though the accepted claim identifies the number as walking trips.
- **NAR-11 (confirmed regression)** — `src/bike_safety_ca/actions/narrative.py:1222–1238,1351–1364`. A reviewer flags a summary, the reviser refuses and leaves the draft unchanged, then the next reviewer refuses. The refusal returns an empty flag list that overwrites the earlier finding. I reproduced `run()` saving the unchanged summary as kept and `load()` serving it. Retain the prior flag on unchanged text when a later call gives no review.
- **NAR-12 (confirmed)** — `src/bike_safety_ca/actions/narrative.py:859–875,1125–1136`. With 5 crashes at Elm Road / Oak Street and 3 at Pine Avenue / Ash Lane, `accept()` keeps “Elm Road / Oak Street and Pine Avenue / Ash Lane each had 5 bike crashes.” The single claim cites Elm Road's 5 and copies the whole sentence. Finding the right place somewhere in the excerpt suffices even though the number also describes the other place.

NAR-07 is closed. The route-study test for King's Road passes. NAR-01, NAR-02, NAR-04, NAR-05, NAR-06 and NAR-10 remain closed. All 326 tests in `tests/test_narrative.py`, `tests/test_actions.py`, and `tests/test_site.py` passed from the snapshot. I reproduced the findings with synthetic facts, local rendering and stubbed model responses. No live model call was made.

## Handoff, narrative-6, round 2

Answers to round 1, all in `check_claims` unless named. The place, time and
period of a claimed number now come from its own words when they give one, or
else from the nearest one before it in its clause (back to ";"), which carries
forward.

- NAR-03: the time a number belongs to is the time in its words, or else the
  last time before it in the clause. "3 crashes … from 3 to 7 pm, at 4 corners"
  gives the 4 that time, so another pattern's or a city-wide corner count is
  refused.
- NAR-08: a count is in a period when "before/after/since … redesign/change"
  stands before it in the clause, or before/after/between/since follows it. It
  must then be a `.redesign.` period fact. A beyond-typical count followed by
  "more than N" must compare with a claimed typical/expected count.
- NAR-09: in both `_measure_ok` and `city_report._typical_given`, the
  other-measure check looks one word further ("3 expected potential walking
  trips"), not counting a following preposition ("typical for similar
  corners").
- NAR-11: when a review call fails, earlier flags stand while their passage's
  text is unchanged. Each flag stores the text it was made on (`_part`).
- NAR-12: the places named in a claim's words (`_places_in`, whole names,
  longest first) must all be the fact's place or a part of it. With none named
  there, the nearest place before the number in the clause decides.
- Found in a trial run of the new loop on one city (scratch folder; no record
  text is quoted here):
  - a pattern's `corners` is a fact id string, and `Index` iterated it
    character by character into `all_names` (`_listed` fixes both places);
  - route place names come as "Street: From to To" (`_route_streets` splits
    at ":", ",", "and", "from", "to" and "/").

Tests: `test_narrative_6_round_1_claims_are_refused`,
`test_a_later_claim_in_a_list_after_its_place_holds`,
`test_the_typical_count_past_an_adjective_is_another_measure`,
`test_a_flag_stands_when_a_later_review_fails`, and
`test_a_patterns_corner_count_id_and_a_route_place_with_a_colon_are_read_right`.
`make check` passed: 1618 tests.

## Verdict, narrative-6, round 2

Changes required for narrative-6, round 2.

- **NAR-03 (confirmed, partly fixed)** — `src/bike_safety_ca/actions/narrative.py:891,911–918`. Given 3 crashes at 2 corners from 3 to 7 pm and 4 corners in a separate broadside pattern, `accept()` keeps “3 crashes were recorded, at 4 corners, from 3 to 7 pm.” The crash claim copies the full sentence, and the corner claim copies “4 corners.” The latter has neither a time in its excerpt nor a preceding time, so the trailing time fails to govern it. The reverse overreach also occurs. A correct “3 crashes were recorded from 3 to 7 pm, while 8 bike crashes were recorded across all times” is refused because the second claim inherits the earlier time across “while.”
- **NAR-08 (confirmed, partly fixed)** — `src/bike_safety_ca/actions/narrative.py:919–926`, with period bounds in `src/bike_safety_ca/actions/facts.py:1344–1374`. Given 5 crashes in the before period and 2 in the after period, `accept()` keeps “After the redesign, Elm Road / Oak Street had 5 bike crashes” when the claim cites the before-period fact. The check recognizes the redesign fact ID but does not compare the claimed period with that fact's bounds.
- **NAR-09 (confirmed, partly fixed)** — `src/bike_safety_ca/site/city_report.py:248–261`. With 6 recorded crashes, 3 modeled school walking trips and a crash baseline of about 3.0, the accepted sentence “Elm Road / Oak Street had 6 bike crashes and 3 expected potential school walking trips a day” still hides the crash baseline. The renderer looks past one modifier and misses the later measure. The accepted claim already identifies the number as school walking trips.
- **NAR-11 (confirmed, partly fixed)** — `src/bike_safety_ca/actions/narrative.py:1284–1292,1360–1377,1414–1421`. A reviewer flags a summary and the reviser refuses. The next review finishes with `end_turn` but no parsed output. I passed that response through `answer()` and reproduced `run()` clearing the flag and `load()` serving the unchanged summary. Require a usable parsed review before replacing a prior flag.
- **NAR-12 (confirmed, partly fixed)** — `src/bike_safety_ca/actions/narrative.py:891–907`. With 3 crashes at Pine Avenue / Ash Lane and 5 at Elm Road / Oak Street, `accept()` keeps “Pine Avenue / Ash Lane and Elm Road / Oak Street each had 5 bike crashes” if the claim's excerpt is just “5 bike crashes” and points to Elm Road's fact. The fallback uses only the last name before the number, even though “each” applies the claim to both corners.

NAR-01, NAR-02, NAR-04 through NAR-07 and NAR-10 remain closed. All 336 tests in `tests/test_narrative.py`, `tests/test_actions.py`, and `tests/test_site.py` passed from the snapshot. I reproduced the findings with synthetic facts, local rendering and stubbed model responses. No live model call was made.

## Known gaps, narrative-6 (committed by the owner's choice)

The loop gave 5 findings in round 1 and 5 in round 2, so it was paused. The
owner chose to commit the claims version, rerun both cities, and then tighten
the checker so that it reads each number's whole clause itself. NAR-11 (a
finished review with no usable answer cleared an earlier flag) is fixed in
this commit: such a review counts as none. Still open:

- NAR-03: a time at the end of a sentence does not reach a count before it
  ("3 crashes were recorded, at 4 corners, from 3 to 7 pm"). A time also
  carries across "while" into a clause about all times.
- NAR-08: a redesign period fact is not compared with the period the sentence
  names ("After the redesign … 5" when 5 is the before count).
- NAR-09: the report's "expected" lookahead stops after one modifier
  ("3 expected potential school walking trips").
- NAR-12: "each" applies a count to every place named, but only the nearest
  place is checked when the claim's words are short.

## Loop narrative-7

Limits: 3 rounds, 60 minutes from the round 1 request. Reviewer: bsc-reviewer.
Implementer: bsc-implementer-4 (pane wF:p9). Base: 0dc4bda (PR #265 head).

## Handoff, narrative-7, round 1

Purpose: the checker reads each claimed number's whole clause itself and checks
every place, time and period in it against the claimed fact. Answers to the
four gaps left open in narrative-6, all in `check_claims` unless named:

- NAR-03: a sentence splits into clauses at ";", "," (not a thousands comma),
  "and", "while", "whereas" and "but" (`_clause_spans`). A number's time is the
  time in its words; else one in its own clause; else a clause that is only a
  time, anywhere before or after it up to ";" ("3 crashes were recorded, at 4
  corners, from 3 to 7 pm" gives the 4 that time); else an earlier time carries
  on unless "while", "whereas", "but", "all times" or "all day" comes between
  (`_clause_times`). The time found must equal the fact's own time.
- NAR-08: a period word is read from the claim's words or from "before/after/
  since … redesign/change" before the number. `_period_ok` then compares it
  with the fact's period index: before is the first period, after/since the
  last, between a middle one.
- NAR-09: `city_report._typical_given` looks past up to three modifiers for
  another measure ("3 expected potential school walking trips"), still not
  counting a following preposition ("typical for similar corners").
- NAR-12: when a number's clause holds "each", "both" or "all", every place
  named before the number (back to ";") and in its words must be the fact's
  place or a part of it.

Tests: `test_narrative_6_round_2_clauses` (the NAR-03 trailing time, the
"while … across all times" case, NAR-12 "each"), the redesign period tests and
the typical count past several modifiers. `make check` passed: 1624 tests. No
live call was made for this change.

## Verdict, narrative-7, round 1

Changes required for narrative-7, round 1.

- **NAR-03 (confirmed, partly fixed)** — `src/bike_safety_ca/actions/narrative.py:849–875,980–985`. With 3 crashes from 3 to 7 pm and 8 across all times, `accept()` refuses “From 3 to 7 pm, 3 crashes were recorded, while 8 bike crashes were recorded across all times.” The leading time-only phrase is collected for the second count before the check considers the contrast. Apply the boundary between the timed and overall claims to time-only phrases as well.
- **NAR-08 (confirmed, partly fixed)** — `src/bike_safety_ca/actions/narrative.py:817–833,1001–1004`, with the no-coverage case in `src/bike_safety_ca/actions/facts.py:1344–1374`. With 5 recorded crashes before a redesign and no coverage afterward, `accept()` keeps “After the redesign, Elm Road / Oak Street had 5 bike crashes” citing the before-period fact. That period is the sole numbered fact because the after period has no count. Counting available facts makes period 1 look like the after period. Use the redesign's period bounds, including periods with no coverage.
- **NAR-09 (confirmed, partly fixed)** — `src/bike_safety_ca/site/city_report.py:248–260`. With 6 recorded crashes, 3 modeled school walking trips and a modeled crash baseline of about 3.0, the accepted sentence “Elm Road / Oak Street had 6 bike crashes and the study expected 3 potential school walking trips a day” hides the baseline. The new measure check covers “3 expected …” but the “expected 3 …” branch still ignores the measure after the number.
- **NAR-12 (confirmed, partly fixed)** — `src/bike_safety_ca/actions/narrative.py:956–975`. With 3 crashes at Pine Avenue / Ash Lane and 5 at Elm Road / Oak Street, `accept()` keeps “Pine Avenue / Ash Lane and Elm Road / Oak Street together had 5 bike crashes.” The claim copies only “5 bike crashes” and cites Elm Road. The fallback treats the last corner as the subject even though the sentence gives a combined count for both.

NAR-11 is closed. I verified through `run()` and `load()` that an `end_turn` response without a parsed review now preserves the prior flag. NAR-01, NAR-02, NAR-04 through NAR-07 and NAR-10 remain closed. All 342 tests in `tests/test_narrative.py`, `tests/test_actions.py`, and `tests/test_site.py` passed from the snapshot. The findings used synthetic facts, local rendering and stubbed model responses. No live model call was made.

## Handoff, narrative-7, round 2

Answers to round 1 (four findings, down from five):

- NAR-03: a time's reach (`_clause_times`) now ends at a contrast ("while",
  "whereas", "but") as well as at ";", for time-only phrases too, and a clause
  about "all times" or "all day" has no time. "From 3 to 7 pm, 3 crashes were
  recorded, while 8 bike crashes were recorded across all times" holds.
- NAR-08: `_period_ok` reads the period from the redesign's own record (the
  period whose `crashes` is the claimed fact): before means no start, after or
  since no end, between both. Periods with no coverage count. The count of
  period facts is only the fallback when no record is found.
- NAR-09: the backward branch of `_typical_given` ("expected 3 …") now also
  refuses when another measure follows the number within three words
  ("the study expected 3 potential school walking trips"), skipping a
  following preposition and stopping at a crash word.
- NAR-12: with no place in the claim's words, the subject is the last place
  before the number together with the places listed with it, joined only by
  ",", "and", "or" or "&" (`_place_list`). "Pine Avenue / Ash Lane and Elm
  Road / Oak Street together had 5" needs a fact for both.

Tests: `test_a_redesign_period_is_read_by_its_bounds_with_no_after_count`,
`test_the_study_expected_a_count_of_trips_is_not_the_typical_count`,
`test_narrative_7_round_1_clauses` (leading time with "while", "together",
and two corners in separate clauses still holding). `make lint`, `make
typecheck` and the 347 tests in `tests/test_narrative.py`,
`tests/test_actions.py` and `tests/test_site.py` passed.

## Verdict, narrative-7, round 2

Changes required for narrative-7, round 2.

- **NAR-03 (confirmed, partly fixed)** — `src/bike_safety_ca/actions/narrative.py:1011–1018`. With 2 corners in the 3 to 7 pm pattern and 4 across all times, `accept()` keeps “From 3 to 7 pm, 3 crashes were recorded, while 2 corners had crashes across all times.” The claim for 2 copies the entire sentence and cites the timed corner count. The earlier clock in that excerpt takes precedence over the clause's explicit all-times scope.
- **NAR-08 (confirmed, partly fixed)** — `src/bike_safety_ca/actions/narrative.py:1019–1035`. Given 5 crashes before a redesign and 2 afterward, `accept()` keeps “Elm Road / Oak Street had 5 bike crashes after the redesign” when the claim cites the before period and copies “5 bike crashes.” Period detection ignores the words after the copied excerpt, so the actual bounds are never checked.
- **NAR-09 (confirmed, partly fixed)** — `src/bike_safety_ca/site/city_report.py:254–270`. With 6 recorded crashes, 3 modeled school walking trips and a modeled crash baseline of about 3.0, the accepted sentence “Elm Road / Oak Street had 6 bike crashes and the study expected 3 (modelled) school walking trips a day” hides the crash baseline. The parenthetical interrupts the lookahead for the walking-trip measure.
- **NAR-12 (confirmed, partly fixed)** — `src/bike_safety_ca/actions/narrative.py:993–1007`. Given 3 crashes at Pine Avenue / Ash Lane and 5 at Elm Road / Oak Street, `accept()` keeps “Pine Avenue / Ash Lane and Elm Road / Oak Street together had 5 bike crashes” when the claim cites Elm Road and copies “Elm Road / Oak Street together had 5 bike crashes.” The matching place in the copied words takes precedence over the complete subject, which names both corners.

All 347 tests in `tests/test_narrative.py`, `tests/test_actions.py`, and `tests/test_site.py` passed from the snapshot. The four preceding examples have fixes covered by the suite. I reproduced the remaining findings through passage acceptance and local rendering with synthetic facts. No live model call was made.

## Known gaps, narrative-7 (committed by the owner's choice)

The loop gave 5, 4 and 4 findings, so it was paused. The owner chose to commit
this tightening and then try a structural change: read each number's place,
time and period from the sentence itself, not from the claim's words, and
refuse sentences that mix scopes. Still open:

- NAR-03: a claim whose words take in an earlier time can tie an all-times
  count to that time ("From 3 to 7 pm, 3 crashes …, while 2 corners had crashes
  across all times").
- NAR-08: a period word after the claim's words is not read ("… had 5 bike
  crashes after the redesign", with the words "5 bike crashes").
- NAR-09: a parenthesis stops the report's lookahead ("the study expected 3
  (modelled) school walking trips").
- NAR-12: a place in the claim's words wins over the whole subject ("Pine Avenue
  / Ash Lane and Elm Road / Oak Street together had 5", with the words naming
  only Elm Road / Oak Street).

## Loop narrative-8

Limits: 3 rounds, 60 minutes from the round 1 request. Reviewer: bsc-reviewer.
Implementer: bsc-implementer-4 (pane wF:p9). Base: 0e2709e (PR #265 head).

## Handoff, narrative-8, round 1

Purpose: the owner chose a structural change after narrative-7. A claim's words
now only locate its number. What the number counts and its place, time and
period are read from the sentence itself, and sentences that mix scopes are
refused. All in `narrative.py` unless named.

- `check_claims` reads the measure, the "more than N" comparison and the
  period from the sentence with brackets and clock times blanked (`plain`),
  at the number the words point to. The words must still occur in the
  sentence and contain the number.
- Place: a place after the number in its own clause ("5 bike crashes at Elm
  Road / Oak Street"), else the last place before it back to ";" with every
  place listed with it (`_place_list`). With "each", "both", "all",
  "together", "combined" or "apiece" in the clause, every place before it and
  after it in the clause. A place in the claim's words no longer decides.
- Time: `_clause_times` (own clause; else a time-only clause in the stretch,
  which ends at ";" or a contrast; else an earlier time in that stretch). With
  two or more different times in the sentence, a count takes only the time in
  its own clause. A time beside "all times", "all day", "all hours", "any
  time" or "other times" refuses the sentence (`_mixed_scope`).
- Period: a period word after the number in its clause, or "before/after/since
  … redesign/change" before it, counts only when the sentence speaks of a
  redesign or change. It is checked against the redesign's own dates.
- `city_report._typical_given` sets brackets aside first.
- Writer prompt: rule 13 defines a heavy children's route (a route the city
  marks for children, or at least 50 modelled school trips a day) and names
  the new facts; new rule 15 asks for one place, time and period per count,
  each said in its own clause. The reviewer prompt has the same definition and
  does not flag calling such a corner a heavy children's route.
  `PROMPT_VERSION` is 3.
- `writer_input` adds `city.heavy_school_trips` (50) and, for each corner in
  `children_first`, a `<corner id>.heavy_school_route` text fact saying which
  test it meets.

Regression: the stored final drafts of both pilot cities were checked again
with this code. Every part kept today is still kept; the only part refused is
one corner line that was already left out (an unlisted word). Two patterns
paragraphs that list counts each with its own time still pass.

Tests: `test_narrative_7_round_2_scope_comes_from_the_sentence` (the four
round-2 cases and a count carried across two times),
`test_a_bracket_does_not_hide_the_measure`,
`test_a_list_of_counts_each_with_its_own_time_holds`,
`test_a_heavy_childrens_route_is_a_fact_the_writer_can_cite`. Two earlier
cases ("…, while 8 bike crashes were recorded across all times") now expect a
refusal, by the owner's choice to refuse mixed scope. `make check` passed:
1636 tests. No live call was made for this change.

## Verdict, narrative-8, round 1

Changes required for narrative-8, round 1.

- **NAR-03 (confirmed, partly fixed)** — `src/bike_safety_ca/actions/narrative.py:865–872,1049–1059`. Given the stated counts in both windows, `accept()` refuses “From 3 to 7 pm, 3 crashes were recorded, and from 9 am to 12 pm, 5 crashes were recorded.” Each window describes the count immediately following it. The splitter treats the introductory time phrases as separate clauses and, since two clocks appear, ignores them for both counts. This sentence gives each count its own time, with no all-times count.
- **NAR-08 (confirmed, partly fixed)** — `src/bike_safety_ca/actions/narrative.py:1018,1063–1085`. Given 5 crashes before a redesign and 2 afterward, `accept()` keeps “Elm Road / Oak Street had 5 bike crashes, all after the redesign” when the claim cites the before period. The comma puts the after-period qualifier outside the text examined for the count.
- **NAR-09 (confirmed, partly fixed)** — `src/bike_safety_ca/site/city_report.py:245–272`. With 6 recorded crashes, 3 modeled school walking trips and a modeled crash baseline of about 3.0, the accepted sentence “Elm Road / Oak Street had 6 bike crashes and the study expected 3 school-day walking trips” hides the baseline. The hyphenated modifier interrupts the lookahead even though the accepted claim identifies the walking-trip measure.
- **NAR-12 (confirmed, partly fixed)** — `src/bike_safety_ca/actions/narrative.py:1018–1037`. Given 5 crashes at Elm Road / Oak Street and 3 at Pine Avenue / Ash Lane, `accept()` keeps “5 bike crashes were recorded at Elm Road / Oak Street and Pine Avenue / Ash Lane” with a claim for Elm Road's 5. The place search stops at “and,” leaving the second object of “at” unchecked.
- **NAR-13 (confirmed regression)** — `src/bike_safety_ca/actions/narrative.py:197–212,792–834`. At Pine Avenue / Ash Lane, 40 modeled school walking trips and 25 cycling trips qualify it as a heavy children's route. Its new text fact says “at least 50 modelled school trips a day.” `accept()` keeps “Pine Avenue / Ash Lane had 50 bike crashes” when the claim cites `corner.2.heavy_school_route`, though the corner had 3 crashes. The numeric matcher reads 50 from the text, and the text-only fact has no configured measure check. Keep that fact available for the route description while requiring a typed number fact for numerical claims.

All 354 tests in `tests/test_narrative.py`, `tests/test_actions.py`, and `tests/test_site.py` passed from the snapshot. I reproduced the findings through passage acceptance and local rendering with synthetic facts. No live model call was made.

## Handoff, narrative-8, round 2

Answers to round 1, all in `narrative.py` unless named:

- NAR-03: with several times in a sentence, a count's time is the one in its
  own clause, or a time-only phrase right before that clause (`_own_time`).
  "From 3 to 7 pm, 3 crashes were recorded, and from 9 am to 12 pm, 5 crashes
  were recorded" holds.
- NAR-08: the period word after a number is read up to the next number, ";" or
  contrast, past commas ("5 bike crashes, all after the redesign").
- NAR-09: hyphenated words count as one word in the lookaheads of
  `city_report._typical_given` and `_measure_ok` ("3 school-day walking trips").
- NAR-12: a place after the number in its clause brings every place listed
  with it ("at Elm Road / Oak Street and Pine Avenue / Ash Lane",
  `_place_list_after`).
- NAR-13: a claim must cite a fact with a numeric value; a text-only fact is
  refused. The `heavy_school_route` text no longer holds a digit ("modelled
  school trips a day at or above the heavy children's route mark"); the mark
  itself is the number fact `city.heavy_school_trips`.

The regression check on both pilot cities' stored drafts gives the same result
as round 1. Tests: `test_narrative_8_round_1` (the four cases and two that
must hold), `test_a_text_fact_is_not_a_number_to_claim`,
`test_a_hyphenated_modifier_does_not_hide_the_measure`. `make lint`,
`make typecheck` and the 361 tests in `tests/test_narrative.py`,
`tests/test_actions.py` and `tests/test_site.py` passed.

## Verdict, narrative-8, round 2

Changes required for narrative-8, round 2.

- **NAR-03 (confirmed, partly fixed)** — `src/bike_safety_ca/actions/narrative.py:917–925,1091–1097`. Given 3 timed crashes and 8 overall, `accept()` keeps “3 crashes were recorded from 3 to 7 pm, while 8 bike crashes were recorded in total.” It mixes a timed count with an all-times count, contrary to the agreed policy. The scope check only recognizes specific phrases and misses “in total.”
- **NAR-08 (confirmed, partly fixed)** — `src/bike_safety_ca/actions/narrative.py:1100–1118`. With 5 crashes before a redesign and 2 afterward, `accept()` keeps “Elm Road / Oak Street had 5 bike crashes in the period after the redesign” citing the before period. The five words before “after” exceed the matcher's limit, so the period bounds are never checked.
- **NAR-09 (confirmed, partly fixed)** — `src/bike_safety_ca/site/city_report.py:248–271`. With 6 recorded crashes, 3 modeled school walking trips and about 3.0 expected crashes, the accepted sentence “Elm Road / Oak Street had 6 bike crashes and the study expected 3 (modelled, not counted) school walking trips” hides the crash baseline. Removing the brackets leaves a comma that interrupts the measure check.
- **NAR-12 (confirmed, partly fixed)** — `src/bike_safety_ca/actions/narrative.py:943–964,1072–1085`. With 5 crashes at Elm Road / Oak Street and 3 at Pine Avenue / Ash Lane, `accept()` keeps “5 bike crashes were recorded at Elm Road / Oak Street and at the other listed corner, Pine Avenue / Ash Lane.” The claim cites Elm Road's count. The connector accepts “and at” but stops before a fuller noun phrase that still names the second object of “at.”
- **NAR-13 (confirmed, partly fixed)** — `src/bike_safety_ca/actions/narrative.py:197–205,825–831,1034–1038`. The text-only route description is now rejected as a numerical claim. The numeric replacement still lets `accept()` keep “The city had 50 modelled school trips a day” with `city.heavy_school_trips` as its sole claim. The fact is a qualification threshold, and the same trip family lets it stand in for an actual total.

All 361 tests in `tests/test_narrative.py`, `tests/test_actions.py`, and `tests/test_site.py` passed from the snapshot. I reproduced the remaining findings through passage acceptance and local rendering with synthetic facts. No live model call was made.

## Known gaps, narrative-8 (committed by the owner's choice)

The loop gave 5 and 5 findings, so it was paused. The owner chose to commit
this, rerun both cities, and then move to number slots: the writer leaves a
slot for each number and the code fills in the number and its label from the
facts. Still open, each a wording the word patterns miss:

- NAR-03: "in total" is not read as all times beside a timed count.
- NAR-08: a period word more than four words after the number is not read
  ("in the period after the redesign").
- NAR-09: a comma left where brackets were stops the report's lookahead
  ("expected 3 (modelled, not counted) school walking trips").
- NAR-12: a longer phrase between two places after "at" ends the list ("and at
  the other listed corner, Pine Avenue / Ash Lane").
- NAR-13: the heavy children's route mark (`city.heavy_school_trips`) can be
  claimed as a city's trip count.

## Loop narrative-9

Limits: 3 rounds, 60 minutes from the round 1 request. Reviewer: bsc-reviewer.
Implementer: bsc-implementer-4 (pane wF:p9). Base: 292675d (PR #265 head).

## Handoff, narrative-9, round 1

Purpose: the owner chose slots. The writer no longer types any number,
measure, year, clock time or place name. It writes `{fact.id}` slots, and code
fills each one in from the facts with a fixed label, so what a number counts,
its period and its place come from code, not from the writer's words.

- New `actions/narrative_slots.py`:
  - `SLOT` matches `{a.b.c}`; `slot_problems` refuses a digit, a number word,
    a month, a clock time or a place name outside a slot.
  - `LABELS` gives each number fact shape its label ("police-recorded bike
    crashes", "bike crashes typical for a corner like this", …); `_period`
    adds the redesign period ("before Aug 2023", "from … to before …");
    pattern counts get their pattern ("from 3 to 7 pm", "with a …").
  - `render(text, numbers, owner, names)` fills slots; a name slot renders as
    the place's name and a text fact as its text. Unknown slots are returned
    as missing.
- `narrative.py`:
  - `_slotted(text, index, line)` runs `slot_problems`, renders, refuses
    unknown slots, and checks each number slot's place: the name slot before
    it back to ";" (with name slots listed with it), else the first name slot
    after it in its clause, else the line's own place. That place must be the
    fact's owner. A city-wide number may have no place, and one given for a
    place is refused.
  - `accept()` runs `_slotted` on each sentence and line, then the existing
    `check()` (vocabulary, judgement checks, plan references) on the rendered
    text, citing the slots as facts. The rendered text is what is stored.
  - The claims model (`Claim`, `claims` fields), `check_claims` and the
    helpers only it used are removed, with their tests.
  - `MAX_TOKENS` 32000 and a 1800 s timeout: one live call at 16000 spent
    every token on thinking.
  - `PROMPT_VERSION` 4. Writer prompt rules 14–15 now teach slots; the
    reviser prompt has a paragraph on them.

Regression: the stored drafts of both pilot cities were written before slots,
with typed numbers and names, so every part is now refused ("a digit outside a
slot", "a place name outside a slot"). That is expected; the rerun after this
loop makes new slot drafts.

Tests: `test_slots_are_filled_in_with_the_number_and_what_it_counts`,
`test_slots_refuse_what_is_typed_or_misplaced` (digit, number word, clock,
raw name, unknown slot, other place, two places "together", city-wide given
for a place), `test_a_line_s_own_place_needs_no_name_slot`; the GOOD fixture
and the accept/run tests now use slots. `make check` passed: 1607 tests. No
live call was made for this change.

## Verdict, narrative-9, round 1

Changes required for narrative-9, round 1.

- **NAR-03 (confirmed, remains open)** — `src/bike_safety_ca/actions/narrative_slots.py:29–35,151–165`. With 2 corners in the 3 to 7 pm pattern and 4 listed overall, `accept()` renders “{pattern.2.corners} had bike crashes” as “2 of the listed corners had bike crashes.” Only the pattern's crash-count slot attaches the time. Include scope in the pattern's other count labels so the rendered figure cannot read as a total.
- **NAR-08 (confirmed, remains open)** — `src/bike_safety_ca/actions/narrative.py:919–947` and `src/bike_safety_ca/actions/narrative_slots.py:125–136,205–216`. For a May 2024 redesign, “After the redesign, {corner.1} had {corner.1.redesign.101.1.period.1.crashes}” is kept as “After the redesign, Elm Road / Oak Street had 5 bike crashes before May 2024.” The attached date does not prevent the prose from assigning the before count to the after period. The checker also keeps “{corner.1} had {corner.1.bike_crashes} in August” with only the overall crash count cited, even though the slot rules reserve dates for facts. Conversely, the matching before-period sentence for an August redesign is refused because the renderer's own “Aug” fails the vocabulary check.
- **NAR-09 (confirmed, remains open)** — `src/bike_safety_ca/site/city_report.py:248–271`. With 6 recorded crashes, 3 crashes with injuries and about 3.0 expected crashes, “{corner.1} had {corner.1.bike_crashes} and the study expected {corner.1.injury_crashes}” passes and hides the modeled crash baseline. The renderer sees “expected 3 bike crashes” and suppresses the baseline even though the filled slot identifies the 3 as injury crashes.
- **NAR-12 (confirmed, remains open)** — `src/bike_safety_ca/actions/narrative.py:923–946`. Given 5 crashes at Elm Road / Oak Street and 3 at Pine Avenue / Ash Lane, “There were {corner.1.bike_crashes} at {corner.1} and {corner.2}” is kept. With both names following the slot, the check looks only at the first one and allows its count to describe the pair.
- **NAR-13 (confirmed, remains open)** — `src/bike_safety_ca/actions/narrative_slots.py:78`. “The city had {city.heavy_school_trips}” is kept as “The city had 50 modelled school trips a day.” The fixed label describes an observed or modeled count, even though the fact is the qualification threshold.
- **NAR-14 (confirmed regression)** — `src/bike_safety_ca/actions/narrative.py:327–343,914–928`. Given a route study with Maple Road as `routes.place.1`, “{routes.place.1} had {routes.place.1.people}” is refused because the name slot cannot be filled. The checker also refuses “Maple Road had {routes.place.1.people}” because the name is typed. Route-study names are known for detecting raw names, but no route-study place name can be filled from that list.
- **NAR-15 (confirmed regression)** — `src/bike_safety_ca/actions/narrative.py:924–946` and `src/bike_safety_ca/actions/narrative_slots.py:117,139–147`. A correctly cited “{corner.1} had {corner.1.bike_crashes} from {city.first_year} to {city.last_year}” is refused. Both advertised year slots are treated as city-wide counts given for a place, though they specify the report-wide period of the local count.

All 325 tests in `tests/test_narrative.py`, `tests/test_actions.py`, and `tests/test_site.py` passed from the snapshot. I reproduced the findings through passage acceptance and local rendering with synthetic facts. No live model call was made.

## Handoff, narrative-9, round 2

Answers to round 1 (all in `narrative_slots.py` and `narrative.py` unless named):

- NAR-03: every pattern count carries the pattern's scope (`_scope`): the
  corner count reads "2 of the listed corners with bike crashes from 3 to 7 pm",
  the share "… of the listed corners' bike crashes (from 3 to 7 pm)".
- NAR-08: `slot_problems` refuses a written-out month (not "May") or season
  outside a slot, and, in a sentence with a redesign period slot, a time word
  ("before", "after", "since", "until", "following", "earlier", "later", "now",
  …) outside a slot, so the period comes from the slot alone. The words a slot
  was filled with (`render` now returns them) are lent to the vocabulary check
  (`check(..., lent=)`), so "Aug" from a period label passes. The writer
  prompt says so; `PROMPT_VERSION` 5.
- NAR-09: kept parts store the slots they used (`"slots"`). `city_report`
  `_entry`/`_figures` take them: with slots, the typical count and the shared
  conflict count are given only when their own slot was used; older passages
  without slots keep the text reading. The shared conflict slot's label now
  names the conflict ("4 bike crashes involving a car or truck left turn").
- NAR-12: the name slots after a count are taken as a run (`_run`, the same
  list test as before it), so "{corner.1.bike_crashes} at {corner.1} and
  {corner.2}" is refused.
- NAR-13: `city.heavy_school_trips` reads "50 modelled school trips a day, the
  mark for a heavy children's route".
- NAR-14: route places and barriers are name slots (`routes.place.N`, from
  `Index.route_names`), and a route count's place is its own route place.
- NAR-15: year slots (`…first_year`, `…last_year`) take no place check.

Tests: `test_narrative_9_round_1` (one case per finding) and a slotted case
in the `_figures` test. Checks: `make lint`, `make typecheck`, and
tests/test_narrative.py, tests/test_actions.py, tests/test_site.py (326
passed).

## Verdict, narrative-9, round 2

Changes required for narrative-9, round 2.

- **NAR-03 (confirmed regression)** — `src/bike_safety_ca/actions/narrative_slots.py:181–184` and `src/bike_safety_ca/actions/narrative.py:607–665`. With 6 of 8 crashes from 3 to 7 pm and a cited share of 0.75, “{pattern.2.share} were recorded” is refused as “75 is not a cited count at 3 to 7 pm.” The fixed label now attaches the time, but the time check compares the rendered 75 percent with the stored fraction 0.75 as though 75 were a crash count.
- **NAR-08 (confirmed, partly fixed)** — `src/bike_safety_ca/actions/narrative_slots.py:25–30,239–246`. With only the overall crash count cited, “{corner.1} had {corner.1.bike_crashes} in May” is kept as “Elm Road / Oak Street had 5 police-recorded bike crashes in May.” The exception for the verb “may” also permits the month, letting raw prose assign an unsupported month to the total.
- **NAR-12 (confirmed, partly fixed)** — `src/bike_safety_ca/actions/narrative.py:916–929,961–967`. Given 5 crashes at Elm Road / Oak Street and 3 at Pine Avenue / Ash Lane, `accept()` keeps “There were {corner.1.bike_crashes} at {corner.1} and at {corner.2}.” The place run splits at “and at,” leaving the second destination unchecked.
- **NAR-13 (confirmed, partly fixed)** — `src/bike_safety_ca/actions/narrative_slots.py:78–98`. “The city had {city.heavy_school_trips}” still passes. The new label adds “the mark for a heavy children's route,” but the rendered sentence still says the city had 50 modeled school trips a day without a citywide total.
- **NAR-14 (confirmed, partly fixed)** — `src/bike_safety_ca/actions/narrative.py:356–357,940–945,991–1000`. Given the route-study place Maple Road and its 190 potential trips, “{routes.place.1} had {routes.place.1.people}” now fills both slots, but `accept()` still refuses it with “unknown fact routes.place.1.” The slot key goes into the cited facts and the index's known-fact check does not recognize the route location.

NAR-09 and NAR-15 are closed. I verified that the injury slot no longer hides the modeled baseline in the rendered corner and that report-wide year slots can date a local count. All 326 tests in `tests/test_narrative.py`, `tests/test_actions.py`, and `tests/test_site.py` passed from the snapshot. I reproduced the remaining findings with synthetic facts. No live model call was made.

## Handoff, narrative-9, round 3

Answers to round 2:

- NAR-03: `_times_ok` skips a number followed by "%" or "percent": a share is
  checked by `_percent_ok`, not as a count at its time.
- NAR-08: a capitalised "May" anywhere but the start of the text is a date
  outside a slot.
- NAR-12: a run of name slots may be joined by "and at", "and in", "or for"
  and the like (`_run`), so "at {corner.1} and at {corner.2}" lists both.
- NAR-13: `city.heavy_school_trips` and `city.heavy_use_trips` are marks
  (`slots.MARK`): they render as "the mark of 50 modelled school trips a day
  for a heavy children's route", take no place check, and their slot is
  refused unless it follows "at least", "more than", "above", "below", "over",
  "under", "reach…", "meet…", "pass…" or "cross…". "The city had
  {city.heavy_school_trips}" is refused. Prompt rule 13 says so.
- NAR-14: `Index.known` knows route places and barriers.

Tests: `test_narrative_9_round_2` (NAR-03, 08, 12, 14) and the NAR-13 case in
`test_narrative_9_round_1`. Checks: `make lint`, `make typecheck`, and
tests/test_narrative.py, tests/test_actions.py, tests/test_site.py.

## Verdict, narrative-9, round 3

Changes required for narrative-9, round 3.

- **NAR-03 (confirmed, partly fixed)** — `src/bike_safety_ca/actions/narrative.py:638–674,947–949`. The timed share now passes. With 6 crashes from 3 to 7 pm and 8 overall, `accept()` keeps “Across all times, {pattern.2.crashes} were recorded” as “Across all times, 6 bike crashes from 3 to 7 pm were recorded.” The filled slot gives the right time, but the surrounding words apply the same figure to all times.
- **NAR-08 (confirmed, partly fixed)** — `src/bike_safety_ca/actions/narrative_slots.py:241–255`. With only the overall crash count cited, “May was when {corner.1} had {corner.1.bike_crashes}” passes. Sentence-initial “May” is exempt even when it is the subject naming the month. This still assigns an unsupported period to the total.
- **NAR-12 (confirmed, partly fixed)** — `src/bike_safety_ca/actions/narrative.py:916–930,968–974`. With 5 crashes at Elm Road / Oak Street and 3 at Pine Avenue / Ash Lane, “There were {corner.1.bike_crashes} at {corner.1} and also at {corner.2}” passes. The modifier “also” splits the list and leaves one count applying to both places.
- **NAR-13 (confirmed, partly fixed)** — `src/bike_safety_ca/actions/narrative_slots.py:143–147,256–258` and `src/bike_safety_ca/actions/narrative.py:953–961`. “{corner.1} had over {city.heavy_school_trips}” passes when the corner has no modelled school trip count. The accepted text says the corner was over the 50-trip mark, but its sole numerical citation is the threshold. Require a fact for what is measured against the mark and verify the relation.
- **NAR-16 (confirmed regression)** — `src/bike_safety_ca/actions/narrative_slots.py:110–113` and `src/bike_safety_ca/actions/facts.py:703–712`. Given a route-study place with 190 potential trips, “{routes.place.1} had {routes.place.1.people}” now passes as “Maple Road had 190 people on modelled routes through it.” The source explicitly defines the figure as potential trips. The legacy key name is not its unit.

NAR-14 is closed. The name slot is recognized by the acceptance path. NAR-09 and NAR-15 remain closed. All 327 tests in `tests/test_narrative.py`, `tests/test_actions.py`, and `tests/test_site.py` passed from the snapshot. I reproduced the findings with synthetic facts. No live model call was made. This is the final round of the loop.

## Known gaps, narrative-9 (loop stopped after round 3; awaiting the owner)

Still open from round 3:

- NAR-03: words outside a slot can widen a pattern count's scope ("Across all
  times, {pattern.2.crashes} were recorded"). The slot names its time, but the
  prose contradicts it.
- NAR-13: a mark slot after "over" or "above" is not checked against a count
  for the place ("{corner.1} had over {city.heavy_school_trips}").

Changed after round 3, not yet reviewed: a sentence-opening "May" not followed
by a verb is a date (NAR-08); "and also at" and similar keep a list of name
slots together (NAR-12); a route place's count reads "potential trips on the
modelled routes using it", as its facts unit says (NAR-16). Test:
`test_narrative_9_round_3`.

## Loop narrative-10

Limits: 3 rounds, 60 minutes from the round 1 request. Reviewer: bsc-reviewer.
Implementer: bsc-implementer-4 (pane wF:p9). Base: 2863f8a (PR #265 head).

## Handoff, narrative-10, round 1

Purpose: the owner asked for a way to edit a city report's written passages by
hand while keeping the report's format, with the same checker, an explicit
"keep anyway", reruns never touching the edits, and a warning when the facts
behind an edit change. Also two label fixes found in the slots rerun, and
wording guidance against repeated clauses.

- New `actions/report_edits.py`:
  - `read_edits`: `config/report_edits/<city id>.yaml`, one top-level key per
    part (`summary`, `routes`, `patterns`, `next_steps` with `sentences` or
    `text`; `corner.N`, `watch.N` with one `text`), optional `facts` and
    `keep_anyway`. Shape errors are named per entry and that entry is skipped.
  - `check_edit`: runs the part through `narrative.accept` as a one-part
    draft. Refused: left out with its reasons, unless `keep_anyway: true`,
    which keeps the filled-in text and still reports the reasons. A slot not in
    the facts is never kept.
  - `apply`: puts passing edits in place of the writer's parts (also when there
    is no writer text), adds plan references, and returns notes: refused, kept
    anyway, not yet stamped, or facts changed since the stamp (fact id, old and
    new text).
  - `stamp` writes `edits_checked.json` beside the facts (the text of every fact
    each edit uses); it never writes the edits file. `check` prints the notes.
  - `load` = `narrative.load` + `apply`, notes to stderr; `site/build.py` uses it.
- `narrative.accept`: a line's own place may be cited through its slots ("does
  not cite its own place" now looks at the facts and the slots).
- `narrative_slots`: `city.listed_bike_crashes` and `city.listed_severe_crashes`
  say "at the corners in the report" (the rerun's reviewer flagged the bare
  total as reading city-wide). A corner's own year slots (first and last crash)
  are refused: next to its typical count they read as the years that count
  covers; only `{city.first_year}`/`{city.last_year}` remain.
- Prompts: the writer is asked to say a shared clause once of several places
  (words only; counts keep one place); the reviewer has a `repetition`
  guideline; the reviser rewrites a flagged repetition. `PROMPT_VERSION` 6.
- `docs/guide.md`: "Editing the written passages".

Tests: `tests/test_report_edits.py` (edit replaces the writer's line with
numbers from the facts; applies with no writer text; refused edit left out
with reasons; keep_anyway; unknown slot never kept; paragraph sentences;
shape errors per entry; stamp then a fact change reported; the edits file is
never written), plus the year and listed-total cases in
tests/test_narrative.py. `make check` passed: 1619 tests. No live call.

## Verdict, narrative-10, round 1

Changes required for narrative-10, round 1.

- **NAR-17 (confirmed)** — `src/bike_safety_ca/actions/report_edits.py:100–110,174–185,208–214`. I stamped an edit for Elm Road / Oak Street with 5 crashes, then changed the entry at `corner.1` to Cedar Road / Birch Street with the same count. The edit rendered at the new place with no warning. The stamp records the name slot as null because it only looks in `numbers`. Track the resolved names as well as numbers so reranking cannot silently move an edit.
- **NAR-18 (confirmed)** — `src/bike_safety_ca/site/build.py:295–296,3154–3156`. With a valid edits file and no narrative output directory, the site passes `None` to the report body, even though the facts are already available and the edit passes `apply()`. This blocks the stated use without writer output. Apply the edits independently of whether the narrative directory exists.
- **NAR-19 (confirmed)** — `src/bike_safety_ca/actions/report_edits.py:125–139`. An edit with `keep_anyway: true` and a mistyped `{corner.1.BIKE_CRASHES}` is kept with the unresolved placeholder visible in the report. The slot scanner excludes uppercase characters, so the same scanner used after rendering misses the placeholder. Report malformed placeholders and prevent the override from publishing them.
- **NAR-20 (confirmed)** — `src/bike_safety_ca/actions/report_edits.py:44–51`. An edits file containing an invalid UTF-8 byte raises `UnicodeDecodeError` through `apply()` and stops the report build. The fallback catches YAML syntax errors only. Report a decode failure as an unreadable edit file and use the writer's text or the template.
- **NAR-21 (confirmed)** — `src/bike_safety_ca/actions/report_edits.py:119–125`. A valid summary has two sentences about separate corners. The first describes the city's marked children's route using `facts: [corner.2.heavy_school_route]`, and the second gives the slotted crash count at `corner.1`. The documented paragraph-level citation is copied to both sentences, so the checker rejects the second for citing `corner.2` and discards the whole summary. Support citations scoped to the sentence that uses them.

All 337 targeted tests passed from the snapshot, including the 8 new tests in `tests/test_report_edits.py`. I reproduced the findings with synthetic facts and temporary edit files, including a probe through the site report entry point. No live model call was made.

## Handoff, narrative-10, round 2

Answers to round 1:

- NAR-17: the stamp records a name slot's shown name too (`_shown` falls back
  to `narrative.slot_names`, now shared with `_slotted`), so an edit a new
  ranking moves to another place is reported ("corner.1: Elm Road / Oak Street
  then, Cedar Road / Birch Street now").
- NAR-18: `site/build.py` applies the edits whenever the repository is known,
  reading the writer's passages from `output/reports/<city>` if there are any;
  with none, `narrative.load` returns None and the edits stand alone.
- NAR-19: `slot_problems` refuses any brace that is not a slot ("a slot is a
  fact id in lower case"), and keep-anyway refuses a filled text that still
  holds a brace.
- NAR-20: an edits file that cannot be read or decoded is reported and no edit
  is used.
- NAR-21: a paragraph's `facts` go to each sentence that names the fact's
  place by its slot (facts of no place, a pattern or a step go to all), and a
  sentence may carry its own facts (`- text: …` with `facts: […]`). The guide
  says so.

Also in this round, held for the owner's decision on the summary (no prompt
change): three city facts a summary or an edit can use, with labels:
`city.listed_typical_crashes` (sum of the listed corners' typical counts),
`city.children_first_corners`, `city.watch_places`. Counts of places
(`slots.PLACE_COUNTS`) take no place check.

Tests: `test_narrative_10_round_1` in tests/test_report_edits.py (NAR-17, 19,
20, 21). Checks: `make lint`, `make typecheck`, tests/test_narrative.py,
tests/test_report_edits.py, tests/test_actions.py, tests/test_site.py.

## Verdict, narrative-10, round 2

Changes required for narrative-10, round 2.

- **NAR-17 (confirmed, partly fixed)** — `src/bike_safety_ca/actions/report_edits.py:122–128,208–219,239–248`. I stamped an edit whose period slot rendered “5 bike crashes before Aug 2024,” then moved the redesign cutoff to September with the count still 5. The edited page now says “before Sep 2024” and the build prints no note. The stamp tracks place names now, but the period slot still records only “5,” omitting the bounds that determine its meaning.
- **NAR-21 (confirmed, partly fixed)** — `src/bike_safety_ca/actions/report_edits.py:78–112,149–159`. A corner edit with one `sentences` entry gives the text “{corner.1} is on a route the city marks for children” and that sentence's own `corner.1.heavy_school_route` citation. The reader accepts the shape and the stamp sees the citation, but the checker receives only the part-level facts and rejects “marks.” Use the assembled citations on the single-line path too.
- **NAR-22 (confirmed regression)** — `src/bike_safety_ca/actions/report_edits.py:79–95`. Setting `facts: 3` inside a sentence mapping raises `TypeError` in `list(...)` before the reader can report the shape error. I reproduced this through `apply()`. Validate the nested value before converting it so the report can skip the malformed edit.
- **NAR-23 (confirmed)** — `src/bike_safety_ca/actions/narrative_slots.py:161` and `src/bike_safety_ca/actions/narrative.py:710–725`. For a report with one watch place, “There is {city.watch_places}” is refused after rendering “There is 1 more place to watch.” The normal checker treats the generated “more” as an unsupported comparison and “place” as a street suffix. The newly advertised watch count should pass the same path a manual edit uses.

NAR-18, NAR-19, and NAR-20 are closed. I verified the site entry point supplies the edit with no narrative output directory. All 338 targeted tests passed from the snapshot, including those covering the malformed placeholder and decode fallback. I reproduced the remaining findings with synthetic facts and temporary edit files. No live model call was made.

## Handoff, narrative-10, round 3

Answers to round 2:

- NAR-17: the stamp records each fact as its slot shows it (`slots.render` of
  the slot alone: number, label, period or pattern), so a moved redesign
  cutoff with the same count is reported ("… before Aug 2024 then, … before
  Sep 2024 now"). Facts that are not slots keep their text.
- NAR-21: a corner or watch line's checker draft uses the assembled citations
  (`cites[0]`); `_facts_for` counts the line's own place as named.
- NAR-22: a sentence's `facts` that is not a list becomes a shape error.
- NAR-23: `city.watch_places` reads "1 place to watch" (no "more"), and
  `_streets_ok` does not take a number before a lower-case noun ("1 place")
  for a street name.

Tests: `test_narrative_10_round_2` in tests/test_report_edits.py; the stamp
test now expects the slot's shown text. Checks: `make lint`, `make
typecheck`, tests/test_narrative.py, tests/test_report_edits.py,
tests/test_actions.py, tests/test_site.py (339 passed).

## Verdict, narrative-10, round 3

Changes required for narrative-10, round 3.

- **NAR-17 (confirmed, partly fixed)** — `src/bike_safety_ca/actions/report_edits.py:123–134,217–235,248–257`. I stamped an edit citing “Testville Plan” on PDF page 7, then updated that project's page to 8 under the same title. The report rendered page 8 and printed no stale-fact warning. The stamp captures the plan's slot text but omits the citation metadata the report displays. Record the plan reference's page and URL so a change to the source is reported.
- **NAR-22 (confirmed, partly fixed)** — `src/bike_safety_ca/actions/report_edits.py:79–99`. The integer case now produces a shape error. A nested `facts: corner.1` is silently coerced to a one-element list, and `facts: false` is silently treated as no facts. Both malformed entries are kept. The documented shape calls for a list of fact IDs. Check the value's type before defaulting or wrapping it.

NAR-21 and NAR-23 are closed. I verified that a corner edit uses its sentence-local citation and that the watch-place slot passes through the manual-edit path. NAR-18, NAR-19 and NAR-20 remain closed. The prior redesign-cutoff case now produces a warning even when the count stays the same. All 339 targeted tests passed from the snapshot. I reproduced the remaining findings with synthetic facts and temporary edit files. No live model call was made. This is the final round of the loop.

### Implementer, after round 3 (narrative-10)

NAR-22 and NAR-17 fixed after the round 3 verdict and covered by
`test_narrative_10_round_3`: `facts` that is not a list (a single id, `false`) is
a shape error, top level and per sentence; a plan fact's stamp records its name,
page and link. Committed without a fourth round by the owner's choice ("no
review loops"); the loop ends here.
