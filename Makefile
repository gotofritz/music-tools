PY_PATHS := .
COV := music_tools
COVERAGE_MIN := 95
DUMP_TO ?= backups/practice.sql

# Local settings, if any (see .env.example): made into environment variables for
# every recipe. The shell and the command line still win.
#
# An include would override the shell, so a key the shell set is kept aside
# first and put back after it.
ifneq (,$(wildcard .env))
ENV_KEYS := $(shell sed -n 's/^\([A-Z_][A-Z0-9_]*\)=.*/\1/p' .env)
$(foreach k,$(ENV_KEYS),$(if $(filter environment,$(origin $k)),$(eval SHELL_$k := $$(value $k))))
include .env
$(foreach k,$(ENV_KEYS),$(if $(filter simple,$(flavor SHELL_$k)),$(eval $k := $$(SHELL_$k))))
export $(ENV_KEYS)
endif

include mk/common.mk
include mk/python.mk

.PHONY: db-dump scenarios serve

qa: scenarios

db-dump: ## Dump the practice database to DUMP_TO (backups/practice.sql)
	uv run python -m music_tools.db.dump $(DUMP_TO)

serve: ## Serve the practice app on 127.0.0.1 (PORT=8567, BROWSER=no to stay closed)
	uv run python -m music_tools.web

scenarios: ## Check every scenario in openspec/specs has an @openspec test reference, and every reference resolves
	uv run pytest --tb=short --no-header -q tests/test_scenarios.py
