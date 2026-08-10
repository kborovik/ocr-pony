# Changelog

## Unreleased

## [v0.2.0] - 2026-08-10

### Added

- **Release pipeline:** `make release major|minor|patch` bumps version, promotes
  Keep-a-Changelog Unreleased, commits, tags `v*`, and pushes. CI
  (`release.yml`) builds sdist/wheel and publishes a GitHub Release with notes
  from the promoted CHANGELOG section.

