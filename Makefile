.PHONY: sync install uninstall format lint typecheck test check run clean help

UV ?= uv
SCHEMA ?= data/corriganoil-idp-form.json
FILE ?= data/corriganoil-idp-form.pdf

help: ## Show targets
	@grep -E '^[a-zA-Z_.-]+:.*?## ' $(MAKEFILE_LIST) | awk 'BEGIN {FS = ":.*?## "}; {printf "  %-12s %s\n", $$1, $$2}'

.venv: ## Create Python virtualenv if missing
	$(UV) venv

sync: .venv ## Install deps into .venv via UV
	$(UV) sync --all-groups

install: ## Install ocr-pony on PATH via uv tool (editable)
	$(UV) tool install --force --editable --from . ocr-pony

uninstall: ## Remove ocr-pony uv tool install
	$(UV) tool uninstall ocr-pony

format: .venv ## Ruff format src + tests
	$(UV) run ruff format src tests

lint: .venv ## Ruff check + format check
	$(UV) run ruff check src tests
	$(UV) run ruff format --check src tests

typecheck: .venv ## basedpyright strict
	$(UV) run basedpyright src

test: .venv ## Pytest suite
	$(UV) run pytest

check: lint test ## Lint + test

run: .venv ## OCR extract: --schema SCHEMA --file FILE → JSON stdout
	$(UV) run ocr-pony --schema $(SCHEMA) --file $(FILE)

clean: ## Drop caches and build artifacts (keep .venv)
	rm -rf dist build .ruff_cache .mypy_cache .pytest_cache
	find src tests -type d -name __pycache__ -exec rm -rf {} + 2>/dev/null || true
