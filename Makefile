PY_PATHS := .
COV := beemo
COVERAGE_MIN := 95
DUMP_TO ?= backups/practice.sql
# MUSIC_TOOLS_BEAT_THIS is the old name of BEEMO_BEAT_THIS, still read.
BEAT_THIS_DIR ?= $(or $(BEEMO_BEAT_THIS),$(MUSIC_TOOLS_BEAT_THIS),$(HOME)/.local/share/beemo/beat-this)
BEAT_THIS_REV := v1.1.0

include mk/common.mk
include mk/python.mk

.PHONY: beat-this db-dump e2e scenarios serve

qa: scenarios

db-dump: ## Dump the practice database to DUMP_TO (backups/practice.sql)
	uv run python -m beemo.db.dump $(DUMP_TO)

serve: ## Serve the practice app on 127.0.0.1 (PORT=8567, BROWSER=no to stay closed)
	uv run python -m beemo.web

e2e: ## Run the browser tests in tests/e2e (Chromium via Playwright; BEEMO_E2E_CHROMIUM to use your own)
	uv run pytest --tb=short -m e2e tests/e2e $(ARGS)

scenarios: ## Check every scenario in openspec/specs has an @openspec test reference, and every reference resolves
	uv run pytest --tb=short --no-header -q tests/test_scenarios.py

beat-this: ## Build beat-this and fetch its model into BEEMO_BEAT_THIS (~/.local/share/beemo/beat-this), for detect bars; needs Rust
	@command -v cargo >/dev/null || { echo "beat-this needs Rust: install it from https://rustup.rs"; exit 1; }
	@uv run python -m beemo.paths
	@if [ -d "$(BEAT_THIS_DIR)/.git" ]; then \
		git -C "$(BEAT_THIS_DIR)" fetch -q --depth 1 origin tag $(BEAT_THIS_REV) && \
		git -C "$(BEAT_THIS_DIR)" checkout -q $(BEAT_THIS_REV); \
	else \
		git clone -q --depth 1 --branch $(BEAT_THIS_REV) https://github.com/danigb/beat-this-rs.git "$(BEAT_THIS_DIR)"; \
	fi
	cd "$(BEAT_THIS_DIR)" && cargo build --release
	cd "$(BEAT_THIS_DIR)" && { [ -f models/beat_this.onnx ] || ./scripts/download-models.sh; }
	@echo "beat-this $(BEAT_THIS_REV) is in $(BEAT_THIS_DIR)"
