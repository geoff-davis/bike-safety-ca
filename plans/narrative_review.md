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
