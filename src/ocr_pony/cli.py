"""CLI entry point for ocr-pony.

Cold paths (``--help`` / ``--version`` / bare) must not import heavy deps
(``pydantic_ai``, ``logfire``, or extract/document/schema/obs). Those load
only on the OCR run path after flags parse (V4).
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import click

from ocr_pony import __version__
from ocr_pony.config import (
    DEFAULT_LOG_DIR,
    ENV_LOG_DIR,
    ENV_LOGFIRE_TOKEN,
    ENV_SEND_TO_LOGFIRE,
    ENV_XAI_API_KEY,
)
from ocr_pony.errors import OcrPonyError

_HELP_EPILOG = f"""\
\b
Examples:
  ocr-pony --schema schema.json --file form.pdf
  ocr-pony --schema schema.json --file scan.png
  ocr-pony --verbose --schema schema.json --file form.pdf

\b
Environment:
  {ENV_XAI_API_KEY}          Required for live model calls (xAI Grok).
  {ENV_LOG_DIR}     Local Logfire spans/logs directory (default: {DEFAULT_LOG_DIR}).
  {ENV_SEND_TO_LOGFIRE}  Forced false; Logfire cloud is never used.
  {ENV_LOGFIRE_TOKEN}        Not required (local-only observability).

\b
Output:
  Success always writes schema-valid JSON beside --file as <stem>.json
  (overwrite OK) and prints detailed progress on stdout during execution,
  then trailing schema-valid JSON. Errors print to stderr and do not write
  a sibling JSON file.

\b
Observability:
  Spans and logs export to {ENV_LOG_DIR} only (no Logfire cloud).
  Detailed progress stages always print on stdout (schema load, document
  load, extract/model, model wait heartbeats, token usage/cost, validate,
  sibling write path).
  --verbose: extra debug detail on stdout (in addition to progress).

\b
Exit codes:
  0  Success; sibling <stem>.json written + progress + trailing JSON on stdout
  2  Invalid or unreadable JSON Schema (--schema)
  3  Missing or unreadable document (--file)
  4  Missing config (e.g. {ENV_XAI_API_KEY})
  5  Extraction or model failure
  1  Other error
"""


def sibling_json_path(file_path: Path) -> Path:
    """Return ``<stem>.json`` beside the document (V7, I.cmd)."""
    return file_path.with_suffix(".json")


def run(schema_path: Path, file_path: Path, *, verbose: bool = False) -> int:
    """Execute extraction; write sibling JSON + stdout JSON. Return exit code.

    Heavy imports (logfire, extract, document, schema, obs) happen here only —
    not at module import — so cold CLI paths stay light (V4).
    """
    # V4: defer heavy deps to OCR run path (after flag parse).
    import logfire

    from ocr_pony.document import load_document
    from ocr_pony.extract import extract
    from ocr_pony.obs import (
        configure_observability,
        instrument_observability,
        shutdown_observability,
    )
    from ocr_pony.schema import load_schema

    configure_observability(verbose=verbose)
    instrument_observability()
    try:
        with logfire.span(
            "ocr-pony.run",
            schema_path=str(schema_path),
            file_path=str(file_path),
        ):
            # V7: detailed progress always on stdout (not gated by --verbose).
            logfire.info("loading schema {path}", path=str(schema_path))
            schema = load_schema(schema_path)
            logfire.info("loading document {path}", path=str(file_path))
            data, media_type = load_document(file_path)
            logfire.info(
                "document load media_type={media_type} bytes={nbytes}",
                media_type=media_type,
                nbytes=len(data),
            )
            logfire.info(
                "extract start media_type={media_type} bytes={nbytes}",
                media_type=media_type,
                nbytes=len(data),
            )
            result = extract(schema, data, media_type)
            logfire.info("extract end fields={nfields}", nfields=len(result))
            logfire.info("validate ok fields={nfields}", nfields=len(result))
            # V7: write schema-valid JSON sibling of --file (overwrite OK).
            # Sibling write only after successful extract — failures leave no new file.
            out_path = sibling_json_path(file_path)
            out_path.write_text(
                json.dumps(result, indent=2, ensure_ascii=False) + "\n",
                encoding="utf-8",
            )
            logfire.info("wrote sibling JSON {path}", path=str(out_path))
    except OcrPonyError as exc:
        print(exc.message, file=sys.stderr)
        return exc.exit_code
    finally:
        shutdown_observability()

    # V7: trailing schema-valid JSON on stdout (after progress lines).
    json.dump(result, sys.stdout, indent=2, ensure_ascii=False)
    sys.stdout.write("\n")
    return 0


@click.command(
    name="ocr-pony",
    epilog=_HELP_EPILOG,
)
@click.option(
    "--schema",
    "schema_path",
    type=click.Path(path_type=Path),
    default=None,
    metavar="PATH",
    help="Required. Path to JSON Schema file describing the extraction shape.",
)
@click.option(
    "--file",
    "file_path",
    type=click.Path(path_type=Path),
    default=None,
    metavar="PATH",
    help="Required. Path to document file (PDF or image).",
)
@click.version_option(version=__version__, prog_name="ocr-pony")
@click.option(
    "-v",
    "--verbose",
    is_flag=True,
    default=False,
    help="Extra debug detail on stdout (detailed progress is always on).",
)
@click.pass_context
def main(
    ctx: click.Context,
    schema_path: Path | None,
    file_path: Path | None,
    verbose: bool,
) -> None:
    """Schema-bound OCR extract via JSON Schema + xAI Grok (PydanticAI).

    Purpose: given a JSON Schema and a PDF/image document, write
    schema-valid JSON beside the document (<stem>.json) and emit
    detailed progress plus trailing schema-valid JSON on stdout via
    multimodal Grok 4.5 (PydanticAI). Free-form or unschemaed success
    output is forbidden.

    Required options: --schema PATH, --file PATH.
    Bare invoke (no options) prints this help and exits 0.
    """  # V4: bare invoke → help exit 0 (Click 8.4 no_args_is_help exits 2).
    if schema_path is None and file_path is None:
        click.echo(ctx.get_help())
        ctx.exit(0)

    if schema_path is None or file_path is None:
        pairs = (("--schema", schema_path), ("--file", file_path))
        missing = [name for name, val in pairs if val is None]
        raise click.UsageError(f"Missing required option(s): {', '.join(missing)}")

    code = run(schema_path, file_path, verbose=verbose)
    ctx.exit(code)


if __name__ == "__main__":
    main()
