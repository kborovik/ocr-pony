"""CLI surface tests (V4, V8, V9)."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from ocr_pony.cli import build_parser, main, run
from ocr_pony.errors import DocumentError, SchemaError


def test_help_exits_zero(capsys: pytest.CaptureFixture[str]) -> None:
    parser = build_parser()
    with pytest.raises(SystemExit) as exc_info:
        parser.parse_args(["--help"])
    assert exc_info.value.code == 0
    # argparse help goes to stdout
    out = capsys.readouterr().out
    assert "schema" in out.lower() or "usage" in out.lower()


def test_main_help(capsys: pytest.CaptureFixture[str]) -> None:
    with pytest.raises(SystemExit) as exc_info:
        main(["--help"])
    assert exc_info.value.code == 0
    out = capsys.readouterr().out
    assert "ocr-pony" in out


def test_two_positional_args_required() -> None:
    parser = build_parser()
    with pytest.raises(SystemExit) as exc_info:
        parser.parse_args([])
    assert exc_info.value.code == 2


def test_run_invalid_schema_before_model(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    schema = tmp_path / "bad.json"
    schema.write_text("{", encoding="utf-8")
    doc = tmp_path / "doc.pdf"
    doc.write_bytes(b"%PDF-1.4")
    code = run(schema, doc)
    assert code == 2
    err = capsys.readouterr().err
    assert "JSON" in err or "schema" in err.lower()


def test_run_missing_file_before_model(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    schema = tmp_path / "ok.json"
    schema.write_text(
        json.dumps({"type": "object", "properties": {"x": {"type": "string"}}}),
        encoding="utf-8",
    )
    missing = tmp_path / "gone.pdf"
    code = run(schema, missing)
    assert code == 3
    err = capsys.readouterr().err
    assert "not found" in err.lower() or "document" in err.lower()


def test_main_missing_file_exit(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    schema = tmp_path / "ok.json"
    schema.write_text(json.dumps({"type": "object"}), encoding="utf-8")
    with pytest.raises(SystemExit) as exc_info:
        main([str(schema), str(tmp_path / "no.pdf")])
    assert exc_info.value.code == 3
    assert capsys.readouterr().err


def test_schema_error_exit_code() -> None:
    err = SchemaError("boom")
    assert err.exit_code == 2
    assert err.message == "boom"


def test_document_error_exit_code() -> None:
    err = DocumentError("boom")
    assert err.exit_code == 3
