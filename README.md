# OCR Pony

Schema-bound OCR CLI: give it a **JSON Schema** and a **PDF or image**, get **schema-valid JSON** on stdout via multimodal [xAI Grok](https://x.ai/) (through [PydanticAI](https://ai.pydantic.dev/)).

Free-form or unschemaed success output is not allowed — the model result is validated against your schema before it is printed.

## Requirements

- Python **3.14+**
- [uv](https://docs.astral.sh/uv/) (recommended for install and dev)
- An [xAI API key](https://console.x.ai/) (`XAI_API_KEY`)

## Install

```bash
# Clone and enter the repo
git clone https://github.com/kborovik/ocr-pony.git
cd ocr-pony

# Install as a uv tool (puts `ocr-pony` on your PATH)
make install
# or: uv tool install --force --editable --from . ocr-pony
```

For a local venv without a global tool install:

```bash
make sync
uv run ocr-pony --help
```

## Configuration

Copy the example env file and set your API key:

```bash
cp .env.example .env
# Edit .env — at minimum set XAI_API_KEY
export XAI_API_KEY=your-key-here
```

| Variable | Required | Default | Description |
| --- | --- | --- | --- |
| `XAI_API_KEY` | Yes (live runs) | — | xAI API key for Grok |
| `OCR_PONY_LOG_DIR` | No | `.logs` | Local Logfire spans/logs directory |
| `LOGFIRE_SEND_TO_LOGFIRE` | No | forced `false` | Cloud export is never used |
| `LOGFIRE_TOKEN` | No | — | Not required (local-only observability) |

Observability uses [Logfire](https://pydantic.dev/logfire) **locally only** (no cloud). Spans and logs go under `OCR_PONY_LOG_DIR`.

## Usage

```bash
ocr-pony --schema schema.json --file form.pdf
ocr-pony --schema schema.json --file scan.png > out.json
ocr-pony --verbose --schema schema.json --file form.pdf
```

### Options

| Option | Description |
| --- | --- |
| `--schema PATH` | **Required.** JSON Schema describing the extraction shape |
| `--file PATH` | **Required.** Document path (PDF or image) |
| `-v` / `--verbose` | Progress log lines on stdout, then trailing schema-valid JSON |
| `--version` | Print version and exit |
| `--help` | Help text and exit |

Bare `ocr-pony` (no options) prints help and exits `0`.

### Behavior

1. Loads and validates the JSON Schema (`--schema`). Invalid or unreadable schema aborts **before** any model call.
2. Loads the document (`--file`). Missing or unreadable files abort **before** any model call.
3. Runs multimodal Grok 4.5 via PydanticAI with structured output bound to your schema.
4. Validates the result against the schema and prints JSON to **stdout**.

**Default success:** detailed progress on stdout (including model-wait heartbeats and
token usage / best-effort `cost_usd`), then trailing schema-valid JSON; also writes
sibling `<stem>.json` beside `--file`.  
**`--verbose`:** extra debug detail on stdout (in addition to progress).

Errors go to **stderr** with a non-zero exit code.

### Exit codes

| Code | Meaning |
| --- | --- |
| `0` | Success; schema-valid JSON on stdout |
| `1` | Other error |
| `2` | Invalid or unreadable JSON Schema (`--schema`) |
| `3` | Missing or unreadable document (`--file`) |
| `4` | Missing config (e.g. `XAI_API_KEY`) |
| `5` | Extraction or model failure |

### Example schema

Any draft JSON Schema that describes an object works. Minimal sketch:

```json
{
  "$schema": "https://json-schema.org/draft/2020-12/schema",
  "type": "object",
  "required": ["name", "total"],
  "properties": {
    "name": { "type": "string", "description": "Customer or form name" },
    "total": { "type": "number", "description": "Total amount on the form" }
  },
  "additionalProperties": false
}
```

Field `description` values help the model fill fields correctly.

## Development

```bash
make sync        # create .venv and install all deps (incl. dev)
make check       # typecheck + lint + test
make format      # ruff format
make lint        # ruff check + format --check
make typecheck   # basedpyright
make test        # pytest
make clean       # caches and build artifacts
make uninstall   # remove the uv tool install
```

Stack: Click CLI, PydanticAI + xAI Grok, Logfire (local), Ruff, basedpyright, pytest. See `SPEC.md` for product invariants and task history.

## License

No license file is included yet. All rights reserved unless otherwise stated by the author.
