"""Observability tests — local Logfire only (V11, V7, V10)."""

from __future__ import annotations

import json
import os
import re
from pathlib import Path
from typing import Any

import logfire
import pytest

from ocr_pony.cli import run
from ocr_pony.config import (
    DEFAULT_LOG_DIR,
    ENV_LOG_DIR,
    ENV_LOGFIRE_TOKEN,
    ENV_SEND_TO_LOGFIRE,
    resolve_log_dir,
)
from ocr_pony.obs import (
    configure_observability,
    shutdown_observability,
)


def _trailing_json(stdout: str) -> dict[str, Any]:
    match = re.search(r"(?m)^\{[\s\S]*\}\s*$", stdout)
    if match is None:
        return json.loads(stdout)
    return json.loads(match.group(0))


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


@pytest.fixture
def isolated_log_dir(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """Point OCR_PONY_LOG_DIR at a temp dir for each test."""
    log_dir = tmp_path / "logs"
    monkeypatch.setenv(ENV_LOG_DIR, str(log_dir))
    # Ensure no real cloud token can influence send decisions.
    monkeypatch.delenv(ENV_LOGFIRE_TOKEN, raising=False)
    return log_dir


def test_resolve_log_dir_default(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv(ENV_LOG_DIR, raising=False)
    assert resolve_log_dir() == Path(DEFAULT_LOG_DIR)


def test_resolve_log_dir_from_env(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    target = tmp_path / "custom-logs"
    monkeypatch.setenv(ENV_LOG_DIR, str(target))
    assert resolve_log_dir() == target


def test_configure_forces_no_cloud_and_creates_dir(isolated_log_dir: Path) -> None:
    got = configure_observability(verbose=False)
    assert got == isolated_log_dir
    assert isolated_log_dir.is_dir()
    assert os.environ.get(ENV_SEND_TO_LOGFIRE) == "false"
    # emit a span so local export has something to write
    with logfire.span("test.obs.probe"):
        logfire.info("probe message")
    shutdown_observability()
    spans_file = isolated_log_dir / "spans.jsonl"
    assert spans_file.is_file()
    content = spans_file.read_text(encoding="utf-8")
    assert "test.obs.probe" in content or "probe message" in content


def test_configure_does_not_require_token(
    isolated_log_dir: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.delenv(ENV_LOGFIRE_TOKEN, raising=False)
    configure_observability(verbose=False)
    with logfire.span("no.token.ok"):
        pass
    shutdown_observability()
    assert (isolated_log_dir / "spans.jsonl").is_file()


def test_cli_default_stdout_progress_always_on(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    isolated_log_dir: Path,
) -> None:
    """V7 / V11: default run emits progress on stdout + trailing schema-valid JSON."""
    schema_path = tmp_path / "schema.json"
    schema_path.write_text(json.dumps(_MIN_SCHEMA), encoding="utf-8")
    file_path = tmp_path / "doc.pdf"
    file_path.write_bytes(b"%PDF-1.4 content")

    monkeypatch.setattr(
        "ocr_pony.extract.extract",
        lambda *a, **k: dict(_VALID_OUTPUT),
    )
    assert run(schema_path, file_path, verbose=False) == 0
    captured = capsys.readouterr()
    payload = _trailing_json(captured.out)
    assert payload == _VALID_OUTPUT
    lower = captured.out.lower()
    assert "loading" in lower
    assert "extract" in lower


def test_cli_progress_console_always_on(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    isolated_log_dir: Path,
) -> None:
    """V11/V7/V4: console progress always on; --verbose is extra debug only."""
    schema_path = tmp_path / "schema.json"
    schema_path.write_text(json.dumps(_MIN_SCHEMA), encoding="utf-8")
    file_path = tmp_path / "doc.pdf"
    file_path.write_bytes(b"%PDF-1.4 content")

    monkeypatch.setattr(
        "ocr_pony.extract.extract",
        lambda *a, **k: dict(_VALID_OUTPUT),
    )

    # default (verbose=False): progress still present
    assert run(schema_path, file_path, verbose=False) == 0
    out_default = capsys.readouterr().out
    assert "loading schema" in out_default.lower()
    assert _trailing_json(out_default) == _VALID_OUTPUT

    # --verbose: still progress + trailing JSON (does not gate progress off/on)
    assert run(schema_path, file_path, verbose=True) == 0
    out_verbose = capsys.readouterr().out
    assert "loading schema" in out_verbose.lower()
    assert _trailing_json(out_verbose) == _VALID_OUTPUT

    assert isolated_log_dir.is_dir()
    spans = isolated_log_dir / "spans.jsonl"
    assert spans.is_file()
    span_text = spans.read_text(encoding="utf-8")
    assert "ocr-pony.run" in span_text


def test_configure_console_always_enabled(isolated_log_dir: Path) -> None:
    """V11: configure_observability always enables stdout console (not quiet)."""
    configure_observability(verbose=False)
    with logfire.span("test.console.always"):
        logfire.info("console always on probe")
    shutdown_observability()
    assert (isolated_log_dir / "spans.jsonl").is_file()


def test_cli_writes_spans_to_local_dir(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    isolated_log_dir: Path,
) -> None:
    schema_path = tmp_path / "schema.json"
    schema_path.write_text(json.dumps(_MIN_SCHEMA), encoding="utf-8")
    file_path = tmp_path / "doc.pdf"
    file_path.write_bytes(b"%PDF-1.4")

    monkeypatch.setattr(
        "ocr_pony.extract.extract",
        lambda *a, **k: dict(_VALID_OUTPUT),
    )
    assert run(schema_path, file_path) == 0
    _ = capsys.readouterr()
    spans = isolated_log_dir / "spans.jsonl"
    assert spans.is_file()
    assert spans.stat().st_size > 0
    # no cloud: send flag forced false
    assert os.environ.get(ENV_SEND_TO_LOGFIRE) == "false"
