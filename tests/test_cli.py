"""CLI surface tests (V4, V7, V8, V9, V10)."""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

import pytest
from click.testing import CliRunner

from ocr_pony.cli import main, run
from ocr_pony.config import ENV_LOG_DIR, ENV_SEND_TO_LOGFIRE, ENV_XAI_API_KEY
from ocr_pony.errors import DocumentError, SchemaError

_MIN_SCHEMA: dict[str, Any] = {
    "type": "object",
    "properties": {
        "name": {"type": "string"},
        "qty": {"type": "integer"},
    },
    "required": ["name", "qty"],
    "additionalProperties": False,
}

_VALID_OUTPUT: dict[str, Any] = {"name": "propane", "qty": 2}


def _trailing_json(stdout: str) -> dict[str, Any]:
    """Parse the trailing schema-valid JSON object from stdout (after progress lines)."""
    # Pretty-printed JSON starts at the last line that is exactly "{"
    # or at the last "{" that begins an object at the start of a line.
    match = re.search(r"(?m)^\{[\s\S]*\}\s*$", stdout)
    if match is None:
        return json.loads(stdout)
    return json.loads(match.group(0))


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
    assert ENV_XAI_API_KEY in out
    assert "Exit codes" in out
    assert "0" in out and "2" in out and "3" in out


def test_help_documents_logfire_local_and_verbose(runner: CliRunner) -> None:
    """V11/V4: --help epilog covers log dir env, no-cloud, verbose progress."""
    result = runner.invoke(main, ["--help"])
    assert result.exit_code == 0
    out = result.output
    assert ENV_LOG_DIR in out
    assert ".logs" in out
    assert "cloud" in out.lower() or ENV_SEND_TO_LOGFIRE in out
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


def test_default_stdout_is_pure_json_only(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    """V7: without --verbose, entire stdout is schema-valid JSON (no progress)."""
    monkeypatch.setenv(ENV_LOG_DIR, str(tmp_path / "logs"))
    schema_path = tmp_path / "schema.json"
    schema_path.write_text(json.dumps(_MIN_SCHEMA), encoding="utf-8")
    file_path = tmp_path / "doc.pdf"
    file_path.write_bytes(b"%PDF-1.4")

    monkeypatch.setattr("ocr_pony.cli.extract", lambda *a, **k: dict(_VALID_OUTPUT))
    assert run(schema_path, file_path, verbose=False) == 0
    out = capsys.readouterr().out
    # entire stdout must parse as JSON — no leading progress lines
    payload = json.loads(out)
    assert payload == _VALID_OUTPUT
    assert "loading schema" not in out
    assert "loading document" not in out
    assert "extract start" not in out
    assert "extract end" not in out


def test_verbose_stdout_has_progress_and_trailing_json(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    """V7/V4: --verbose → progress lines on stdout + trailing schema-valid JSON."""
    monkeypatch.setenv(ENV_LOG_DIR, str(tmp_path / "logs"))
    schema_path = tmp_path / "schema.json"
    schema_path.write_text(json.dumps(_MIN_SCHEMA), encoding="utf-8")
    file_path = tmp_path / "doc.pdf"
    file_path.write_bytes(b"%PDF-1.4")

    monkeypatch.setattr("ocr_pony.cli.extract", lambda *a, **k: dict(_VALID_OUTPUT))
    assert run(schema_path, file_path, verbose=True) == 0
    out = capsys.readouterr().out

    # progress at key stages (T23)
    lower = out.lower()
    assert "loading schema" in lower
    assert "loading document" in lower
    assert "extract start" in lower
    assert "extract end" in lower

    # trailing payload is schema-valid JSON (not the whole stream)
    payload = _trailing_json(out)
    assert payload == _VALID_OUTPUT
    # progress precedes JSON
    json_start = out.rfind("{")
    assert json_start > 0
    assert "loading" in out[:json_start].lower()


def test_verbose_flag_via_cli(
    runner: CliRunner,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """V4: -v/--verbose accepted on Click CLI; progress on stdout path."""
    monkeypatch.setenv(ENV_LOG_DIR, str(tmp_path / "logs"))
    schema_path = tmp_path / "schema.json"
    schema_path.write_text(json.dumps(_MIN_SCHEMA), encoding="utf-8")
    file_path = tmp_path / "doc.pdf"
    file_path.write_bytes(b"%PDF-1.4")
    monkeypatch.setattr("ocr_pony.cli.extract", lambda *a, **k: dict(_VALID_OUTPUT))

    result = runner.invoke(
        main,
        ["--verbose", "--schema", str(schema_path), "--file", str(file_path)],
    )
    assert result.exit_code == 0
    assert "loading schema" in result.output.lower()
    payload = _trailing_json(result.output)
    assert payload == _VALID_OUTPUT
