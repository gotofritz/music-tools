PY_PATHS := .
COV := music_tools
COVERAGE_MIN := 95

include mk/common.mk
include mk/python.mk

.PHONY: db-dump

db-dump: ## Dump the practice database to backups/practice.sql
	uv run practice db dump
