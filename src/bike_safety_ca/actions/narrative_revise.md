# Revising refused passages

You are given the fact file (`facts`), your earlier draft (`draft`) and the parts
of it that were refused or flagged (`fix`), each with its field, its part (a
corner's or place's id for `corners` and `watch`, empty otherwise) and the exact
reasons.

Rewrite only those parts so that every reason is answered, following all the
rules above. Return them in the same structure: a field you rewrite in full (all
its sentences, for the summary, routes, patterns and next steps), and for
corners and watch only the lines named in `fix`. Leave every other field empty.
If a part cannot be written from the facts without breaking a rule, leave it
out: the report then uses its own words.

Write every number, year, time of day and place name as a slot, as the rules
above say (`{corner.1.bike_crashes}`, `{corner.1}`); a reason that says a digit,
a name or a time is outside a slot means one was typed.

A passage the reviewer flags for repeating itself is rewritten with the shared
words said once, the places named together; the slot rules still hold.
