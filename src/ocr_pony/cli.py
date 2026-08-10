"""CLI entry point for ocr-pony."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from ocr_pony import __version__
from ocr_pony.document import load_document
from ocr_pony.errors import OcrPonyError
from ocr_pony.extract import extract
from ocr_pony.schema import load_schema


def build_parser() -> argparse.ArgumentParser:
    """Build the public CLI parser: schema path + file path."""
    parser = argparse.ArgumentParser(
        prog="ocr-pony",
        description=(
            "Schema-bound OCR: extract structured JSON from a document "
            "using a JSON Schema and xAI Grok via PydanticAI."
        ),
    )
    parser.add_argument(
        "schema",
        type=Path,
        help="Path to JSON Schema file describing the extraction shape",
    )
    parser.add_argument(
        "file",
        type=Path,
        help="Path to document file (PDF or image)",
    )
    parser.add_argument(
        "--version",
        action="version",
        version=f"%(prog)s {__version__}",
    )
    parser.add_argument(
        "-v",
        "--verbose",
        action="store_true",
        help="Print diagnostics to stderr",
    )
    return parser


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


def main(argv: list[str] | None = None) -> None:
    """Console script entry: ocr-pony <schema.json> <file>."""
    parser = build_parser()
    args = parser.parse_args(argv)
    code = run(args.schema, args.file, verbose=args.verbose)
    raise SystemExit(code)


if __name__ == "__main__":
    main()
