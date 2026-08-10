.PHONY: sync install uninstall format lint typecheck test check clean help

UV ?= uv

help:
	@grep -E '^[a-zA-Z_.-]+:.*?## ' $(MAKEFILE_LIST) | awk 'BEGIN {FS = ":.*?## "}; {printf "  %-12s %s\n", $$1, $$2}'

.venv:
	$(UV) venv

sync: .venv ## Install deps
	$(UV) sync --all-groups

install: ## Install tool on PATH
	$(UV) tool install --force --editable --from . ocr-pony

uninstall: ## Uninstall tool
	$(UV) tool uninstall ocr-pony

format: .venv
	$(UV) run ruff format src tests

lint: .venv
	$(UV) run ruff check src tests
	$(UV) run ruff format --check src tests

typecheck: .venv
	$(UV) run basedpyright src

test: .venv
	$(UV) run pytest

check: typecheck lint test ## Run typecheck + lint + test

clean: ## Clean caches/build
	rm -rf dist build .ruff_cache .mypy_cache .pytest_cache
	find src tests -type d -name __pycache__ -exec rm -rf {} + 2>/dev/null || true
