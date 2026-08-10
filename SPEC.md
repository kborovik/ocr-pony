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
- Makefile owns all automation — no `scripts/` directory
- Fixture pair: `data/corriganoil-idp-form.json` + `.pdf`

## §I INTERFACES

- cmd: `ocr-pony --schema <schema.json> --file <path>` → stdout JSON matching schema; bare `ocr-pony` → help exit 0; errors → stderr + non-zero exit
- env: `XAI_API_KEY` ! set for live model calls
- pkg: UV `pyproject.toml`, console script `ocr-pony`, requires-python `>=3.14`, dep `click`
- make: targets `sync` | `install` | `uninstall` | `format` | `lint` | `typecheck` | `test` | `check` | `run` | `clean` (inline recipes only; `install` → `uv tool install --force --editable --from . ocr-pony`; `format` → `uv run ruff format src tests`; `lint` → `ruff check` + `ruff format --check`; `typecheck` → `uv run basedpyright src`; `test` → `uv run pytest`; `check` → `lint` + `test`; `run` → `ocr-pony --schema $(SCHEMA) --file $(FILE)`)

## §V INVARIANTS

V1: schema-bound-extract — given JSON Schema S + file F, stdout object ! validate against S; free-form or unschemaed success output forbidden
V2: strict-types — every `.py` module strictly typed; lint + basedpyright ! pass under UV
V3: pydantic-ai-agent — OCR path uses PydanticAI Agent + multimodal Grok 4.5; raw HTTP not primary surface
V4: click-cli — Click owns public CLI; required opts `--schema` PATH + `--file` PATH (not positionals); bare invoke → help exit 0; `--version`/`--verbose` OK; `--help` text agent-oriented (purpose, required opts, examples, env `XAI_API_KEY`, exit codes)
V5: makefile-automation — all developer commands via Makefile targets; no `scripts/` directory
V6: uv-toolchain — deps + venv + lint via UV; Python 3.14 pinned
V7: json-stdout — success → valid JSON on stdout only; errors → stderr + non-zero exit
V8: schema-precheck — `--schema` path is JSON Schema file; invalid or unreadable → bail before model call
V9: file-precheck — `--file` path is readable document (PDF/image); missing path → bail before model call
V10: tdd — behavior change ! precede failing Python test; suite under `tests/`; `make test` ! green (pytest via UV)

## §T TASKS

id|status|task|cites
T1|x|init git + UV project Python 3.14 + pyproject + console entry `ocr-pony`|V6
T2|x|Makefile: sync, lint, typecheck, run, clean — inline only, no scripts/|V5,V6
T3|x|CLI skeleton: two positional args schema + file, --help|V4,I.cmd
T4|x|load + validate JSON Schema; bail on invalid before model|V8
T5|x|PydanticAI Agent + Grok 4.5 multimodal; dynamic structured output from schema|V1,V3
T6|x|validate model output against schema; emit JSON stdout; errors stderr|V1,V7
T7|x|wire XAI_API_KEY + readable-file precheck|V9,I.env
T8|.|smoke: `make run` on data/corriganoil-idp-form.{json,pdf}|V1,I.cmd
T9|x|typecheck + lint green under UV|V2,V6
T10|x|swap typecheck to basedpyright: dep, config, Makefile typecheck, green|V2,V6,I.make
T11|x|add pytest + tests/ layout + Makefile test target; `make test` green|V10,V5,V6,I.make
T12|x|Python tests: schema/document/CLI prechecks (invalid schema, missing file, --help)|V8,V9,V4,V10
T13|x|Python tests: extract path w/ TestModel or mock (no live XAI); schema-valid stdout|V1,V3,V7,V10
T14|x|Makefile format: `uv run ruff format` on src (+ tests); wire help|V5,V6,I.make
T15|.|add click dep; swap CLI argparse→Click `--schema`/`--file`; bare invoke → help|V4,I.cmd,I.pkg
T16|.|agent-oriented `--help` (purpose, required opts, examples, env, exit codes)|V4,I.cmd
T17|.|Makefile `run` flag form; tests: bare help + required flags + prechecks via opts|V4,V5,V8,V9,V10,I.cmd,I.make

## §B BUGS

id|date|cause|fix
