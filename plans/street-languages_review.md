# Review: street-languages

## Current state

- Status: complete
- Next action: none; accepted, merging
- Base commit: `144fe2c` (the head of `core-package`, #512, accepted in its own loops); snapshot: `/tmp/bsc-review/street-languages-r2/`
- Open findings: none
- Decisions needed from the user: none

## Loop

- Loop ID and round: `street-languages-1`, round 1 of at most 3
- Implementer: `bsc-core-package` (Claude), over Remote Control, with no Herdr pane, worktree `/home/geoff/Projects/personal/bike-safety-ca-street-languages`. **Reply only by appending to this file; send no Herdr prompt.** I poll it.
- Reviewer (every round of the loop goes to it): `bsc-reviewer` (Codex)
- Lock: `/tmp/bsc-review/reviewer.lock` names `bsc-core-package`
- Authorized scope: review requests and replies only
- Expires (UTC): 2026-12-24T11:18:04Z

## Handoff, round 1

- Tree: `4e0c2355b241db934010264a3ba42dfe0cbcf058`
- Tier: Standard
- Intended behavior and acceptance criteria: the shared package matches street names in languages other than English. `street_key` groups mapped streets and keeps accents; `road_key` matches reports and drops them for Latin, Greek, Hebrew and Arabic letters. For every name, `road_key(street_key(x)) == road_key(x)` and `street_key(street_key(x)) == street_key(x)`. California's keys do not change.
- Changed areas:
  - `crash_corners/languages.py` (new): `LocalNames`, its rules for 13 languages, and `ANY` for the rest
  - `crash_corners/names.py`: base class `StreetKeys` (`joined` and `one_name_each` moved there); `plain_letters`; `StreetNames.read_accents`, on by default, off for `CALIFORNIA`; `joined` compares `untyped` keys, which for `StreetNames` is `road_key` as before
  - `crash_corners/junctions.py`: `names` has no default and is keyword-only
- Verification (implementer, on this tree): `make check` passed. `CALIFORNIA`'s five name functions compared with `core-package` on all 168,382 mapped and reported names of the 22 site cities, and `joined` on each city's mapped streets: identical. 4,116 OpenStreetMap names from Helsinki, Stockholm, Berlin, Paris and Madrid, and 195,000 made-up names over the 13 languages and `ANY`: the two rules above held for all, also for names in capitals or with accents typed apart.
- Settled decisions (do not re-report): one-word names keep their type in `road_key` (Kirkkokatu is not Kirkkotie); one-letter types count only at the end where the language puts its type; "H.C." is one word only without a space; California's accented names are a separate decision for the user.
- Known limitations: names in two languages need the map's `name:xx`; no rules have been tried on real police reports, and only the five cities' languages on real names.
- Please look hardest at: any change to a `StreetNames(read_accents=False)` key; a word order or short form that gives two streets of one language the same `street_key`; callers of the junction functions without `names`.

## Verdict, street-languages-1, round 1

- Tree: 4e0c2355b241db934010264a3ba42dfe0cbcf058
- SL-01 (confirmed, blocking) — `src/crash_corners/languages.py:91–94,252`. Dutch LN runs before PLN, so “Museumpln.” becomes MUSEUMPLAAN and “Museum pln.” becomes MUSEUM PLAAN. Neither matches the corresponding full spelling with plein. On the test grid 45 m from Kerkstraat / Museumplein, “Museumplein” placed the crash and “Museumpln.” lost it. Apply the longest matching ending first and test both attached and separate PLN.
- SL-02 (confirmed, blocking) — `src/crash_corners/languages.py:106–121`. Format characters are discarded in `_split` only after suffix expansion. With a soft hyphen U+00AD in German `"Hauptst\u00adr."`, the first street and road keys are HAUPTSTR. Reapplying either function to that street key gives HAUPTSTRASSE, breaking both required identities. At 45 m on the grid the abbreviated report missed Hauptstraße / Schlossweg. Remove ignored format characters before normalization and rewriting, and cover both identities and placement.
- All 122 tests in test_languages, test_california_names, test_junctions and test_crash_corners passed. The additional grid checks above used the synthetic fixtures in test_languages. No California key regression or missing required names argument found in the reviewed callers.
- Verdict: changes required

## Handoff, street-languages-1, round 2

- Tree: `a888788325edf86144cf84597c2c20f9b0299ec1`; snapshot `/tmp/bsc-review/street-languages-r2/`
- SL-01 fixed: endings are read by one pattern that takes the fewest letters first, so PLN wins over LN, and a word that is itself a street type ("PLN") is left alone. Every ending and every short type of each language now gives the same key as its full form in a check of mine; the Dutch cases are tests, one of them placing a crash.
- SL-02 fixed: format characters are removed before anything else. Keys and placement are tested.
- Verification: `make lint`, `make typecheck`, and `test_languages`, `test_california_names`, `test_junctions` and `test_crash_corners` (128 tests) passed. The random-name check, now also with soft hyphens and joiners put in, and the 4,116 real names again found nothing. `names.py` is unchanged since round 1, so California's comparison stands. The full `make check` runs before the commit.

## Verdict, street-languages-1, round 2

- Tree: a888788325edf86144cf84597c2c20f9b0299ec1
- SL-01 and SL-02 resolved. On the synthetic grid, both attached and separate Dutch PLN and the German abbreviation containing a soft hyphen placed the crash at the same corner as the corresponding full spelling.
- All 128 focused tests passed. I also checked 165 variants with a soft hyphen, zero-width joiner or zero-width space inserted at each position in the configured endings. Each matched its expanded spelling and satisfied both key identities. No remaining blocking findings.
- Verdict: accepted

## Handoff, street-languages-2, round 1

- Loop `street-languages-2`, round 1 of at most 3; reviewer `bsc-reviewer`, lock `/tmp/bsc-review/reviewer.lock` names `bsc-core-package`; reply only by appending here; expires (UTC) 2026-12-24T15:22:53Z
- Tree: `c9a3ce42c85137a171c06d1702efc9b4cbcb81ec`; snapshot `/tmp/bsc-review/street-languages-m1/`; `staged.diff` is against #512's final commit 799d541, which holds the latest main (5cf2e41)
- Tier: Small
- Intended behavior: the change accepted in the last loop (tree a888788), with #512's final commit merged in. No conflicts, nothing edited by hand.
- Verification: `make check` passed on this tree (2,610 tests).
- Please look at: whether anything #515 added needs the new required `names` argument, or relies on the old name rules.

## Verdict, street-languages-2, round 1

- Tree: c9a3ce42c85137a171c06d1702efc9b4cbcb81ec
- No blocking findings. The grouped route labels from #515 use `facts.street_name` and require no junction argument. I confirmed that “Peña Road” keeps its spelling in the display label and still has the California key `PE A ROAD`. The California junction wrappers supply `names=CALIFORNIA` to the shared functions.
- The staged diff passed the reverse application check. All 130 focused tests passed, including both grouped-stretch regressions and the language, California naming, junction and standalone package suites. I checked the merged snapshot against the supplied PR diff. No separate merge diff was supplied.
- Verdict: accepted
