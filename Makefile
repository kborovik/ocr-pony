.PHONY: sync install uninstall format lint typecheck test check clean \
	release major minor patch help

UV ?= uv

# `make release <part>` passes the part as an extra goal; pick it out and
# give the part words no-op recipes so make does not try to build them.
part := $(word 1,$(filter major minor patch,$(MAKECMDGOALS)))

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

###############################################################################
# Release
###############################################################################

release: check ## Bump version, promote CHANGELOG, commit, tag, push; CI publishes GH release
	@test -n "$(part)" || { echo "usage: make release major|minor|patch"; exit 1; }
	@git diff --quiet && git diff --cached --quiet \
		|| { echo "working tree not clean — commit or stash first"; exit 1; }
	@set -euo pipefail; \
	echo "==> Checking CHANGELOG Unreleased has shippable bullets <=="; \
	./scripts/changelog check; \
	echo "==> Bumping $(part) version <=="; \
	$(UV) version --bump $(part); \
	version=$$($(UV) version --short); \
	echo "==> Promoting CHANGELOG Unreleased → v$$version <=="; \
	./scripts/changelog promote "$$version"; \
	git add pyproject.toml uv.lock CHANGELOG.md; \
	git commit -m "chore: release v$$version"; \
	git tag "v$$version"; \
	echo "==> Pushing v$$version tag (CI will check, then publish GH release) <=="; \
	git push && git push --tags; \
	echo "Tagged v$$version — GitHub Actions runs check, then publishes GH release"

major minor patch:
	@:
