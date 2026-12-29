.PHONY: help format format-all lint typecheck test test-all check hooks demo walkthrough city city-check narrative site redraw preview publish
.DEFAULT_GOAL := help
help: ## list these targets
	@awk -F ':.*## ' '/^[a-z-]+:.*## / {printf "make %-12s %s\n", $$1, $$2}' $(MAKEFILE_LIST)
# Scoped on purpose: only the files you name are rewritten.
format: ## fix and format the given files: make format FILES="src/a.py tests/test_a.py"
	@test -n "$(FILES)" || { echo 'usage: make format FILES="path ..."  (whole tree: make format-all)'; exit 2; }
	uv run --locked ruff check --fix $(FILES)
	uv run --locked ruff format $(FILES)
format-all: ## maintenance: fix and format the whole tree (commit it on its own)
	uv run --locked ruff check --fix src tests notebooks scripts
	uv run --locked ruff format src tests notebooks scripts
lint: ## lint, check formatting and check the notebook
	uv run --locked ruff check src tests notebooks scripts
	uv run --locked ruff format --check src tests notebooks scripts
	uv run --locked marimo check --strict notebooks/walkthrough.py
typecheck: ## run mypy
	uv run --locked mypy
# A pass records the files tested (scripts/tested_tree.py), so the pre-push hook
# skips the tests when those same files are pushed. CI runs every test anyway.
TESTED_TREE = uv run --locked python scripts/tested_tree.py
test: ## run the tests with coverage, without the slow ones
	$(TESTED_TREE) run uv run --locked pytest -q -n 4 --cov
test-all: ## run every test, the slow ones too (as CI does)
	$(TESTED_TREE) run uv run --locked pytest -q -n 4 --cov -m ''
# Separate recursive calls keep this order under make -j: a failed cheap check
# stops before the tests start.
check: ## all local quality gates
	$(MAKE) lint
	$(MAKE) typecheck
	$(MAKE) test
hooks: ## install the git hooks
	uv run --locked pre-commit install
demo: ## run the hold-out check on a synthetic city (no crash data needed)
	uv run --locked python -m bike_safety_ca.checks.holdout --synthetic
walkthrough: ## open the walkthrough notebook on the demo city (real streets, made-up crashes)
	uv run --locked marimo edit notebooks/walkthrough.py
# A city for the site (docs/adding_a_city.md): its ranking, its report and PDFs,
# then the figures the site's files need. Run in the main checkout, where data/
# and output/ are. PROCESSED defaults to data/processed/<the config's name>.
PROCESSED ?= data/processed/$(basename $(notdir $(CONFIG)))
# The Census place outlines the model names a neighbouring city from: the city's own
# download folder where it has one (docs/adding_a_city.md), else the shared one.
BOUNDARIES ?= $(firstword $(wildcard data/raw/$(basename $(notdir $(CONFIG)))/boundaries) data/raw/boundaries)
CITY_USAGE = usage: make $@ CONFIG=config/<city>.yaml OUT=output/<city>_<date> [PROCESSED=data/processed/<city>] [BOUNDARIES=data/raw/<city>/boundaries] [ROUTES="<export>/site ..."]
CITY_CHECK = uv run --locked python -m bike_safety_ca.site.new_city --config $(CONFIG) --processed $(PROCESSED) --out $(OUT) $(if $(strip $(ROUTES)),--routes $(ROUTES))
CITY_TABLES = --config $(CONFIG) --crashes $(PROCESSED)/crashes --processed $(PROCESSED)
city: ## rank, report and check a city: make city CONFIG=config/x.yaml OUT=output/x_<date>
	@test -n "$(CONFIG)" -a -n "$(OUT)" || { echo '$(CITY_USAGE)'; exit 2; }
	uv run --locked python -m bike_safety_ca.model $(CITY_TABLES) --boundaries $(BOUNDARIES) --out $(OUT)/ranking
	uv run --locked python -m bike_safety_ca.report $(CITY_TABLES) --out $(OUT) --ranking $(OUT)/ranking/intersection_ranking.csv --pdf
	$(CITY_CHECK)
city-check: ## the figures for a city's site files, without refitting (same arguments)
	@test -n "$(CONFIG)" -a -n "$(OUT)" || { echo '$(CITY_USAGE)'; exit 2; }
	$(CITY_CHECK)

# The public site. It is built here, never in CI: the crash records it is made
# from are not in the repository. PROJECT is the Cloudflare Pages project, made
# once with: npx wrangler pages project create <name> --production-branch main
# The branch is always named: left out, wrangler takes the git branch checked
# out, and anything but the project's production branch is a preview. What is
# uploaded is a copy whose links skip Cloudflare's redirects (site/upload.py).
SITE := output/site
UPLOAD := $(SITE)_upload
WRANGLER ?= npx wrangler@4
narrative: ## draft a city report's written passages with Claude: make narrative CITY=los-altos
	uv run --locked python -m bike_safety_ca.actions.narrative $(CITY) --root .

site: ## build the public site into output/site and check it (needs the real outputs)
	uv run --locked python -m bike_safety_ca.site --config site/cities.yaml --out $(SITE)
# Every city's maps, the site and the reports again, with the code as it is now
# (docs/guide.md, "Redrawing every city"). ROOT is the main checkout, where data/ and
# output/ are. It commits and uploads nothing.
ROOT ?= .
redraw: ## redraw every city and compare: make redraw [DATE=2027-01-05b] [CITIES="oakland"] [STEPS="maps compare"] [ALLOW="oakland:STUDY"]
	uv run --locked python -m bike_safety_ca.site.redraw $(STEPS) --root $(ROOT) $(if $(DATE),--date $(DATE)) $(if $(CITIES),--cities $(CITIES)) $(if $(ALLOW),--allow $(foreach a,$(ALLOW),'$(a)'))
preview: ## build the site and upload it to a preview address: make preview PROJECT=name
	@test -n "$(PROJECT)" || { echo 'usage: make preview PROJECT=<Cloudflare Pages project>'; exit 2; }
	$(MAKE) site
	uv run --locked python -m bike_safety_ca.site.publishable $(SITE)
	uv run --locked python -m bike_safety_ca.site.upload $(SITE) $(UPLOAD)
	$(WRANGLER) pages deploy $(UPLOAD) --project-name $(PROJECT) --branch preview --commit-dirty=true
publish: ## build the site and put it at the project's main address: make publish PROJECT=name
	@test -n "$(PROJECT)" || { echo 'usage: make publish PROJECT=<Cloudflare Pages project>'; exit 2; }
	$(MAKE) site
	uv run --locked python -m bike_safety_ca.site.publishable $(SITE)
	uv run --locked python -m bike_safety_ca.site.upload $(SITE) $(UPLOAD)
	$(WRANGLER) pages deploy $(UPLOAD) --project-name $(PROJECT) --branch main --commit-dirty=true
