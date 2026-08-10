# OCR Pony

Schema-bound OCR CLI: give it a **JSON Schema** and a **PDF or image**, get **schema-valid JSON** via multimodal [xAI Grok](https://x.ai/).

The model result is validated against your schema before anything is written or printed. Free-form or unschemaed success output is not allowed.

## Requirements

- Python **3.14+**
- [uv](https://docs.astral.sh/uv/) (recommended)
- An [xAI API key](https://console.x.ai/) (`XAI_API_KEY`)

## Install

From GitHub (recommended):

```bash
uv tool install git+https://github.com/kborovik/ocr-pony
```

From a local clone (editable):

```bash
git clone https://github.com/kborovik/ocr-pony.git
cd ocr-pony
make install
# or: uv tool install --force --editable --from . ocr-pony
```

## Configuration

Set your API key (required for live extraction):

```bash
export XAI_API_KEY=your-key-here
```

Optional: copy `.env.example` to `.env` for local defaults. The app reads these environment variables:

| Variable | Required | Default | Description |
| --- | --- | --- | --- |
| `XAI_API_KEY` | Yes | — | xAI API key for Grok |
| `OCR_PONY_LOG_DIR` | No | `.logs` | Local Logfire spans/logs directory |
| `LOGFIRE_SEND_TO_LOGFIRE` | No | forced `false` | Cloud export is never used |
| `LOGFIRE_TOKEN` | No | — | Not required (local-only observability) |

Observability uses [Logfire](https://pydantic.dev/logfire) **locally only** (no cloud). Spans and logs go under `OCR_PONY_LOG_DIR`.

## Usage

```bash
ocr-pony --schema schema.json --file form.pdf
ocr-pony --schema schema.json --file scan.png
ocr-pony --verbose --schema schema.json --file form.pdf
```

### Options

| Option | Description |
| --- | --- |
| `--schema PATH` | **Required.** JSON Schema describing the extraction shape |
| `--file PATH` | **Required.** Document path (PDF or image) |
| `-v` / `--verbose` | Extra debug detail on stdout (progress is always on) |
| `--version` | Print version and exit |
| `--help` | Help text and exit |

Bare `ocr-pony` (no options) prints help and exits `0`.

### Supported documents

| Extension | Media type |
| --- | --- |
| `.pdf` | PDF |
| `.png`, `.jpg`, `.jpeg`, `.gif`, `.webp`, `.tif`, `.tiff` | Images |

### What happens on success

1. Loads and validates the JSON Schema (`--schema`). Invalid or unreadable schema aborts **before** any model call.
2. Loads the document (`--file`). Missing, empty, unreadable, or unsupported files abort **before** any model call.
3. Runs multimodal Grok 4.5 with structured output bound to your schema.
4. Validates the result against the schema.
5. Writes schema-valid JSON beside the document as `<stem>.json` (overwrite OK).
6. Prints detailed progress on stdout during the run, then trailing schema-valid JSON.

Progress stages always appear on stdout (schema load, document load, extract/model, model-wait heartbeats, token usage / best-effort `cost_usd`, validate, sibling write path). Use `--verbose` only when you want extra debug detail.

Errors go to **stderr** with a non-zero exit code. Failures do **not** write a sibling JSON file.

### Exit codes

| Code | Meaning |
| --- | --- |
| `0` | Success; sibling `<stem>.json` written + progress + trailing JSON on stdout |
| `1` | Other error |
| `2` | Invalid or unreadable JSON Schema (`--schema`) |
| `3` | Missing, unreadable, empty, or unsupported document (`--file`) |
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

## License

No license file is included yet. All rights reserved unless otherwise stated by the author.
