PY_PATHS := .
COV := music_tools
COVERAGE_MIN := 95

include mk/common.mk
include mk/python.mk

.PHONY: db-dump scenarios serve

qa: scenarios

DUMP_TO ?= backups/practice.sql

db-dump: ## Dump the practice database to DUMP_TO (backups/practice.sql)
	uv run python -m music_tools.db.dump $(DUMP_TO)

serve: ## Serve the practice app on 127.0.0.1 (PORT=8567, BROWSER=no to stay closed)
	uv run python -m music_tools.web

scenarios: ## Check every scenario in openspec/specs has an @openspec test reference, and every reference resolves
	uv run pytest --tb=short --no-header -q tests/test_scenarios.py
