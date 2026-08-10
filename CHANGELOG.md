# Changelog

## Unreleased

## [v0.2.1] - 2026-08-10

### Changed

- **Cold-path CLI:** `--help`, `--version`, and bare invoke no longer import
  heavy deps (`pydantic_ai`, `logfire`, extract/document/schema/obs). Those
  load only on the OCR run path after flag parse.

### Fixed

- **`__version__`:** read from installed package metadata instead of a
  hardcoded string so `--version` tracks `pyproject.toml`.

## [v0.2.0] - 2026-08-10

### Added

- **Release pipeline:** `make release major|minor|patch` bumps version, promotes
  Keep-a-Changelog Unreleased, commits, tags `v*`, and pushes. CI
  (`release.yml`) builds sdist/wheel and publishes a GitHub Release with notes
  from the promoted CHANGELOG section.

