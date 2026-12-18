# Held-back cities

These cities are set aside to test the ranking and were not used to develop
it. Each was put in `selection/` or `final_test/` by
`bike_safety_ca.checks.assignment`, from a hash of its Census place code.

- `selection/`: a model may be chosen on these.
- `final_test/`: scored once, after the choice is written down. Do not run
  any scoring check on these before then.

They are in subfolders so that commands which read every config in `config/`
(`checks.cities`, `checks.candidates`) do not pick them up. Building a city's
street and crash tables is not scoring it.

- `site/`: the site's build of some of these cities, with their neighbours'
  crashes at the city line (more `ccrs_cities` and an `area_margin_m`). The
  evaluation never reads this folder, so its figures stay as they were; build
  these into `data/processed/<city>_border` so the evaluation's own tables are
  not replaced. `tests/test_config.py` checks that each copy differs from its
  held-back config in those two settings alone.
