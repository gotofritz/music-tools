PY_PATHS := .
COV := music_tools
COVERAGE_MIN := 95
DUMP_TO ?= backups/practice.sql

# Local settings, if any (see .env.example): made into environment variables for
# every recipe. The shell and the command line still win.
ifneq (,$(wildcard .env))
include .env
export $(shell sed -n 's/^\([A-Z_][A-Z0-9_]*\)=.*/\1/p' .env)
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
