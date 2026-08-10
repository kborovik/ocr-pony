# ocr-pony

## §G GOAL

CLI `ocr-pony`: schema-bound OCR extract — JSON Schema + document file → schema-valid JSON via PydanticAI + xAI Grok 4.5.

## §C CONSTRAINTS

- Python 3.14, strictly typed
- PydanticAI agent framework (https://pydantic.dev/docs/ai/overview/)
- xAI Grok 4.5 multimodal as OCR engine
- Click for CLI surface (not argparse)
- UV for venv, deps, lint
- code format via `uv run ruff format`
- basedpyright for type checking (not pyright)
- Test-Driven Development (TDD); Python tests required (pytest)
- Makefile owns all automation; only release helper allowed under `scripts/` (`scripts/changelog`)
- Logfire (https://pydantic.dev/logfire) for observability
- local-folder export only; Logfire cloud off by default

## §I INTERFACES

- cmd: `ocr-pony --schema <schema.json> --file <path>` → write schema-valid JSON sibling of path (`<stem>.json`) + detailed progress on stdout during execution + trailing schema-valid JSON; `--verbose` ? extra debug detail; bare `ocr-pony` → help exit 0; errors → stderr + non-zero exit (no sibling write on failure); `--help` epilog documents `OCR_PONY_LOG_DIR`, no-cloud Logfire, always detailed progress-on-stdout, default sibling JSON write; cold paths `--help`/`--version`/bare ! import heavy deps (`pydantic_ai`, `logfire`, extract/document/schema/obs); heavy load only on OCR run path after flag parse
- env: `XAI_API_KEY` ! set for live model calls; `OCR_PONY_LOG_DIR` ? local log/span dir (default `.logs`); `LOGFIRE_SEND_TO_LOGFIRE` forced false; `LOGFIRE_TOKEN` not required — all keys owned by `ocr_pony.config`
- mod: `ocr_pony.config` — sole settings surface (env names, defaults, `DEFAULT_MODEL`); consumers import; no scattered `os.environ` keys outside config
- files: `.env.example` documents every settings key w/ comments; `.env` stays gitignored
- pkg: UV `pyproject.toml`, console script `ocr-pony`, requires-python `>=3.14`, deps `click` + `logfire`; human release notes = root `CHANGELOG.md` (Keep-a-Changelog: `## Unreleased` + versioned `## [vX.Y.Z] - date`); GitHub Actions `release.yml` on tag `v*` after check: `uv build` sdist+wheel + GH release create w/ artifacts + notes from CHANGELOG version section
- make: targets `sync` | `install` | `uninstall` | `format` | `lint` | `typecheck` | `test` | `check` | `clean` | `release` (inline recipes; sole non-Makefile helper = `scripts/changelog`; `install` → `uv tool install --force --editable --from . ocr-pony`; `format` → `uv run ruff format src tests`; `lint` → `ruff check` + `ruff format --check`; `typecheck` → `uv run basedpyright src`; `test` → `uv run pytest`; `check` → `typecheck` + `lint` + `test`; `release major|minor|patch` → check + clean tree + changelog check + `uv version --bump` + promote Unreleased + commit/tag/push)

## §V INVARIANTS

V1: schema-bound-extract — given JSON Schema S + file F, stdout object ! validate against S; free-form or unschemaed success output forbidden
V2: strict-types — every `.py` module strictly typed; lint + basedpyright ! pass under UV
V3: pydantic-ai-agent — OCR path uses PydanticAI Agent + multimodal Grok 4.5; raw HTTP not primary surface
V4: click-cli — Click owns public CLI; required opts `--schema` PATH + `--file` PATH (not positionals); bare invoke → help exit 0; `--version`/`--verbose` OK; always detailed progress on stdout during execution; `--verbose` ? extra debug detail; `--help` text agent-oriented (purpose, required opts, examples, env `XAI_API_KEY` + `OCR_PONY_LOG_DIR`, always detailed progress, exit codes, no-cloud Logfire, default write result JSON beside `--file`); cold paths `--help`/`--version`/bare ! import heavy deps (`pydantic_ai`, `logfire`, extract/document/schema/obs modules); heavy import only after flags parse on OCR run path
V5: makefile-automation — all developer commands via Makefile targets; sole `scripts/` exception = `scripts/changelog` for release promote/check/notes
V6: uv-toolchain — deps + venv + lint via UV; Python 3.14 pinned
V7: json-stdout — success → write schema-valid JSON sibling of `--file` (`<path.stem>.json`, overwrite OK) AND emit detailed progress lines on stdout during execution then trailing schema-valid JSON; progress ! include stages schema load, document load (bytes/media), extract/model call, model wait heartbeats during long model call (elapsed Ns), model usage (input/output/total tokens + best-effort cost_usd), validate, sibling write path; trailing payload ! schema-valid JSON; errors → stderr + non-zero exit (no sibling write on failure)
V8: schema-precheck — `--schema` path is JSON Schema file; invalid or unreadable → bail before model call
V9: file-precheck — `--file` path is readable document (PDF/image); missing path → bail before model call
V10: tdd — behavior change ! precede failing Python test; suite under `tests/`; `make test` ! green (pytest via UV)
V11: logfire-local-obs — instrument w/ Logfire SDK; `send_to_logfire=False` (no Logfire cloud); spans/logs → local dir only (`OCR_PONY_LOG_DIR`, default `.logs`); `LOGFIRE_TOKEN` not required; progress/console on stdout always (detailed stages; not quiet-by-default); `logfire.instrument_pydantic_ai()` + spans/logs on CLI + extract paths; `.logs/` gitignored
V12: settings-central — env names, defaults, `DEFAULT_MODEL` live only in `ocr_pony.config`; other modules import; no duplicate settings constants or env-key strings outside config; `.env.example` documents every key
V13: release-pipeline — `make release major|minor|patch` sole path; empty Unreleased hard-fails; bump via `uv version --bump`; promote CHANGELOG Unreleased → `## [vX.Y.Z] - date`; commit + tag `v*` + push; `release.yml` publishes GH release notes from CHANGELOG (no PyPI)

## §T TASKS

id|status|task|cites
T1|x|init git + UV project Python 3.14 + pyproject + console entry `ocr-pony`|V6
T2|x|Makefile: sync, lint, typecheck, run, clean — inline only, no scripts/|V5,V6
T36|x|`make release major|minor|patch`: clean tree, changelog check, uv bump, promote Unreleased, commit/tag/push; scripts/changelog + release.yml|V5,V13,I.make,I.pkg
T3|x|CLI skeleton: two positional args schema + file, --help|V4,I.cmd
T4|x|load + validate JSON Schema; bail on invalid before model|V8
T5|x|PydanticAI Agent + Grok 4.5 multimodal; dynamic structured output from schema|V1,V3
T6|x|validate model output against schema; emit JSON stdout; errors stderr|V1,V7
T7|x|wire XAI_API_KEY + readable-file precheck|V9,I.env
T9|x|typecheck + lint green under UV|V2,V6
T10|x|swap typecheck to basedpyright: dep, config, Makefile typecheck, green|V2,V6,I.make
T11|x|add pytest + tests/ layout + Makefile test target; `make test` green|V10,V5,V6,I.make
T12|x|Python tests: schema/document/CLI prechecks (invalid schema, missing file, --help)|V8,V9,V4,V10
T13|x|Python tests: extract path w/ TestModel or mock (no live XAI); schema-valid stdout|V1,V3,V7,V10
T14|x|Makefile format: `uv run ruff format` on src (+ tests); wire help|V5,V6,I.make
T15|x|add click dep; swap CLI argparse→Click `--schema`/`--file`; bare invoke → help|V4,I.cmd,I.pkg
T16|x|agent-oriented `--help` (purpose, required opts, examples, env, exit codes)|V4,I.cmd
T17|x|Makefile `run` flag form; tests: bare help + required flags + prechecks via opts|V4,V5,V8,V9,V10,I.cmd,I.make
T18|x|add `logfire` dep via UV; pin in `pyproject.toml`|V11,I.pkg
T19|x|configure logfire local-only: `send_to_logfire=False`, export spans/logs to `OCR_PONY_LOG_DIR` (default `.logs`), create dir; progress/console stdout only under `--verbose`|V11,V7,I.env
T20|x|instrument `pydantic_ai` + CLI/extract spans; `force_flush` on process exit|V11,V3
T21|x|tests: local dir receives logs/spans; no cloud send; default stdout pure JSON; `--verbose` allows progress lines|V11,V7,V10
T22|x|`--help` epilog: log dir env + no-cloud + verbose progress-on-stdout; gitignore `.logs/`|V11,V4,I.cmd
T23|x|emit progress log messages at key stages (schema load, document load, extract start/end) on stdout when `--verbose`|V7,V4,V11
T24|x|tests: default stdout pure JSON only; `--verbose` stdout has progress lines + trailing schema-valid JSON|V7,V10,V4
T25|x|init `src/ocr_pony/config.py`: env names, defaults, DEFAULT_MODEL, resolve log dir + require API key|V12,I.env,I.mod
T26|x|sweep extract/obs/cli (+ tests): import settings from config; drop local env/const duplicates|V12,V2,V10
T27|x|add `.env.example` all keys + comments; `.env` remains gitignored|V12,I.files
T28|x|tests: config defaults/env override; consumers use config; `.env.example` covers documented keys|V12,V10
T29|x|default success: write schema-valid JSON sibling of `--file` (`<stem>.json`); keep trailing stdout JSON|V7,I.cmd
T30|x|tests: success writes sibling JSON matching trailing stdout JSON; failure leaves no new sibling; progress always present|V7,V10
T31|x|`--help`/epilog: document default sibling write path + always detailed progress|V4,V7,I.cmd
T32|x|always emit detailed progress on stdout (schema, doc bytes/media, extract/model, validate, sibling write); trailing JSON|V7,V4,V11
T33|x|tests: default stdout has detailed progress + trailing schema-valid JSON; retire pure-JSON-only default asserts|V7,V10,V4
T34|x|obs/cli: progress console always on (not gated by `--verbose`); `--verbose` ? extra debug only|V11,V7,V4
T35|x|model wait heartbeats during extract (fill silent wait gap) + log token usage/cost_usd after model return|V7,V11,V3
T37|x|red test: `--help`/`--version`/bare leave `pydantic_ai` + `logfire` unloaded|V4,V10
T38|x|cli: defer import extract/document/schema/obs/logfire to OCR run path only|V4,V11,V3
T39|.|green: cold-path asserts + existing help/version suite|V4,V10

## §B BUGS

id|date|cause|fix
