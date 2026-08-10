"""CLI entry point for ocr-pony."""

from __future__ import annotations

import json
import sys
from pathlib import Path

import click

from ocr_pony import __version__
from ocr_pony.document import load_document
from ocr_pony.errors import OcrPonyError
from ocr_pony.extract import extract
from ocr_pony.schema import load_schema


def run(schema_path: Path, file_path: Path, *, verbose: bool = False) -> int:
    """Execute extraction; write JSON to stdout. Return process exit code."""
    try:
        schema = load_schema(schema_path)
        data, media_type = load_document(file_path)
        if verbose:
            print(
                f"schema={schema_path} file={file_path} media_type={media_type} bytes={len(data)}",
                file=sys.stderr,
            )
        result = extract(schema, data, media_type)
    except OcrPonyError as exc:
        print(exc.message, file=sys.stderr)
        return exc.exit_code

    json.dump(result, sys.stdout, indent=2, ensure_ascii=False)
    sys.stdout.write("\n")
    return 0


@click.command(name="ocr-pony")
@click.option(
    "--schema",
    "schema_path",
    type=click.Path(path_type=Path),
    default=None,
    help="Path to JSON Schema file describing the extraction shape",
)
@click.option(
    "--file",
    "file_path",
    type=click.Path(path_type=Path),
    default=None,
    help="Path to document file (PDF or image)",
)
@click.version_option(version=__version__, prog_name="ocr-pony")
@click.option(
    "-v",
    "--verbose",
    is_flag=True,
    default=False,
    help="Print diagnostics to stderr",
)
@click.pass_context
def main(
    ctx: click.Context,
    schema_path: Path | None,
    file_path: Path | None,
    verbose: bool,
) -> None:
    """Schema-bound OCR extract via JSON Schema + xAI Grok (PydanticAI)."""
    # V4: bare invoke → help exit 0 (Click 8.4 no_args_is_help exits 2).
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
