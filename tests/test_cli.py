"""CLI surface tests (V4, V8, V9)."""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from click.testing import CliRunner

from ocr_pony.cli import main, run
from ocr_pony.errors import DocumentError, SchemaError


@pytest.fixture
def runner() -> CliRunner:
    return CliRunner()


def test_bare_invoke_shows_help_exit_zero(runner: CliRunner) -> None:
    result = runner.invoke(main, [])
    assert result.exit_code == 0
    out = result.output.lower()
    assert "usage" in out or "schema" in out
    assert "--schema" in result.output
    assert "--file" in result.output


def test_help_flag_exits_zero(runner: CliRunner) -> None:
    result = runner.invoke(main, ["--help"])
    assert result.exit_code == 0
    assert "ocr-pony" in result.output
    assert "--schema" in result.output
    assert "--file" in result.output


def test_help_is_agent_oriented(runner: CliRunner) -> None:
    """V4: --help covers purpose, required opts, examples, env, exit codes."""
    result = runner.invoke(main, ["--help"])
    assert result.exit_code == 0
    out = result.output
    assert "Purpose" in out or "schema-bound" in out.lower() or "OCR" in out
    assert "--schema" in out
    assert "--file" in out
    assert "ocr-pony --schema" in out
    assert "XAI_API_KEY" in out
    assert "Exit codes" in out
    assert "0" in out and "2" in out and "3" in out


def test_help_documents_logfire_local_and_verbose(runner: CliRunner) -> None:
    """V11/V4: --help epilog covers OCR_PONY_LOG_DIR, no-cloud, verbose progress."""
    result = runner.invoke(main, ["--help"])
    assert result.exit_code == 0
    out = result.output
    assert "OCR_PONY_LOG_DIR" in out
    assert ".logs" in out
    assert "cloud" in out.lower() or "LOGFIRE_SEND_TO_LOGFIRE" in out
    assert "verbose" in out.lower()
    assert "progress" in out.lower() or "stdout" in out.lower()


def test_missing_required_flags_exit_nonzero(runner: CliRunner) -> None:
    result = runner.invoke(main, ["--schema", "s.json"])
    assert result.exit_code != 0
    result = runner.invoke(main, ["--file", "f.pdf"])
    assert result.exit_code != 0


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


def test_run_missing_file_before_model(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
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


def test_main_missing_file_via_opts(runner: CliRunner, tmp_path: Path) -> None:
    schema = tmp_path / "ok.json"
    schema.write_text(json.dumps({"type": "object"}), encoding="utf-8")
    result = runner.invoke(
        main,
        ["--schema", str(schema), "--file", str(tmp_path / "no.pdf")],
    )
    assert result.exit_code == 3
    assert result.output or result.stderr


def test_main_invalid_schema_via_opts(runner: CliRunner, tmp_path: Path) -> None:
    schema = tmp_path / "bad.json"
    schema.write_text("{", encoding="utf-8")
    doc = tmp_path / "doc.pdf"
    doc.write_bytes(b"%PDF-1.4")
    result = runner.invoke(
        main,
        ["--schema", str(schema), "--file", str(doc)],
    )
    assert result.exit_code == 2
    combined = (result.output + (result.stderr or "")).lower()
    assert "json" in combined or "schema" in combined


def test_schema_error_exit_code() -> None:
    err = SchemaError("boom")
    assert err.exit_code == 2
    assert err.message == "boom"


def test_document_error_exit_code() -> None:
    err = DocumentError("boom")
    assert err.exit_code == 3
