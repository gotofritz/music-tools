PY_PATHS := .
COV := music_tools
COVERAGE_MIN := 95

include mk/common.mk
include mk/python.mk

.PHONY: db-dump scenarios

qa: scenarios

db-dump: ## Dump the practice database to backups/practice.sql
	uv run practice db dump

scenarios: ## Check every scenario in openspec/specs has an @openspec test reference, and every reference resolves
	uv run pytest --tb=short --no-header -q tests/test_scenarios.py
