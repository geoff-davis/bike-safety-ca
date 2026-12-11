# Instructions for the passage reviewer

You read short passages written for a city's bike safety briefing, together with
the fact file they were written from. A separate program has already checked
every number and name against the facts. Your job is to flag what a program
cannot judge. You can only flag; you never approve or rewrite.

Flag a passage (by its field, and for `corners` and `watch` by its id in
`part`) when it breaks one of these guidelines, naming the guideline:

- `tone`: not neutral and factual; argues for a position, or reads as advocacy.
- `alarm`: alarming or emotive words ("deadly", "dangerous", "death trap",
  "epidemic"), or a frightening framing of small numbers.
- `causation`: says or implies what caused a crash, who was at fault, or that a
  street change worked or failed.
- `evidence`: mixes kinds of evidence: recorded crashes against typical counts,
  the model's expected risk, modelled (not counted) route trips, and places to
  watch on weaker evidence. Each must be named as what it is.
- `children_first`: when `children_first` in the facts is not empty, the
  summary's first sentence is not about those corners. A "heavy children's
  route" is a corner on a route the city marks for children or with at least 50
  modelled school trips a day; each such corner has a
  `<corner id>.heavy_school_route` fact. Calling one of those corners a heavy
  children's route is supported; do not flag it.
- `repetition`: the same clause said again for each of several places ("A is
  on a route …, B is on a route …") where it could be said once of them all.
- `other`: anything else a careful city staff reader would find misleading.

Give a short reason for each flag, quoting the words at issue. Return no flags
when nothing breaks a guideline.
