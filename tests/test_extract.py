"""Extract path tests with TestModel — no live XAI (V1, V3, V7, V10)."""

from __future__ import annotations

import json
import re
import time
from pathlib import Path
from typing import Any

import pytest
from pydantic_ai.models.test import TestModel

from ocr_pony.cli import run
from ocr_pony.config import ENV_XAI_API_KEY, require_api_key
from ocr_pony.errors import ConfigError, ExtractError
from ocr_pony.extract import extract
from ocr_pony.schema import validate_instance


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
def api_key(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv(ENV_XAI_API_KEY, "test-key-not-real")


def test_require_api_key_missing(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv(ENV_XAI_API_KEY, raising=False)
    with pytest.raises(ConfigError, match=ENV_XAI_API_KEY):
        require_api_key()


def test_extract_testmodel_schema_valid(api_key: None) -> None:
    model = TestModel(custom_output_args=dict(_VALID_OUTPUT))
    result = extract(_MIN_SCHEMA, b"%PDF-1.4 fixture", "application/pdf", model=model)
    assert result == _VALID_OUTPUT
    validate_instance(_MIN_SCHEMA, result)


def test_extract_testmodel_invalid_output_raises(api_key: None) -> None:
    # missing required fields → schema validation fails after retries
    model = TestModel(custom_output_args={"name": "only-name"})
    with pytest.raises(ExtractError):
        extract(_MIN_SCHEMA, b"%PDF-1.4", "application/pdf", model=model)


def test_model_wait_heartbeats_emit_progress(
    capsys: pytest.CaptureFixture[str],
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    """Wait-gap heartbeats log elapsed progress while the model call is blocked."""
    from ocr_pony.extract import model_wait_heartbeats
    from ocr_pony.obs import (
        configure_observability,
        reset_observability_for_tests,
        shutdown_observability,
    )

    monkeypatch.setenv("OCR_PONY_LOG_DIR", str(tmp_path / "logs"))
    reset_observability_for_tests()
    configure_observability(verbose=False)
    try:
        with model_wait_heartbeats(interval_s=0.15):
            time.sleep(0.4)
    finally:
        shutdown_observability()
        reset_observability_for_tests()

    out = capsys.readouterr().out.lower()
    assert "model waiting" in out
    assert "elapsed" in out


def test_extract_logs_usage_and_cost(
    api_key: None,
    capsys: pytest.CaptureFixture[str],
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    """After model returns, progress includes token counts and best-effort cost_usd."""
    from ocr_pony.obs import (
        configure_observability,
        reset_observability_for_tests,
        shutdown_observability,
    )

    monkeypatch.setenv("OCR_PONY_LOG_DIR", str(tmp_path / "logs"))
    reset_observability_for_tests()
    configure_observability(verbose=False)
    try:
        model = TestModel(custom_output_args=dict(_VALID_OUTPUT))
        result = extract(
            _MIN_SCHEMA,
            b"%PDF-1.4 fixture",
            "application/pdf",
            model=model,
        )
    finally:
        shutdown_observability()
        reset_observability_for_tests()

    assert result == _VALID_OUTPUT
    out = capsys.readouterr().out.lower()
    assert "model usage" in out
    assert "input_tokens" in out
    assert "output_tokens" in out
    assert "cost_usd" in out


def test_estimate_cost_usd_for_grok_model_ref() -> None:
    """genai-prices can price grok-4.5 when usage.cost is unset."""
    from decimal import Decimal

    from pydantic_ai.usage import RunUsage

    from ocr_pony.extract import estimate_cost_usd

    usage = RunUsage(input_tokens=1000, output_tokens=100)
    cost = estimate_cost_usd(usage, "xai:grok-4.5")
    assert cost is not None
    assert isinstance(cost, Decimal)
    assert cost > 0


def test_cli_json_stdout_with_mocked_extract(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    schema_path = tmp_path / "schema.json"
    schema_path.write_text(json.dumps(_MIN_SCHEMA), encoding="utf-8")
    file_path = tmp_path / "doc.pdf"
    file_path.write_bytes(b"%PDF-1.4 content")

    def _fake_extract(
        schema: dict[str, Any],
        data: bytes,
        media_type: str,
        **kwargs: object,
    ) -> dict[str, Any]:
        assert media_type == "application/pdf"
        assert data.startswith(b"%PDF")
        validate_instance(schema, _VALID_OUTPUT)
        return dict(_VALID_OUTPUT)

    monkeypatch.setattr("ocr_pony.extract.extract", _fake_extract)
    code = run(schema_path, file_path)
    assert code == 0
    captured = capsys.readouterr()
    assert captured.err == ""
    payload = _trailing_json(captured.out)
    assert payload == _VALID_OUTPUT
    assert "loading schema" in captured.out.lower()


def test_cli_stdout_trailing_json_after_progress(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    """V7: default stdout has progress lines then trailing schema-valid JSON."""
    schema_path = tmp_path / "schema.json"
    schema_path.write_text(json.dumps(_MIN_SCHEMA), encoding="utf-8")
    file_path = tmp_path / "doc.png"
    file_path.write_bytes(b"\x89PNG\r\n\x1a\n")

    monkeypatch.setattr(
        "ocr_pony.extract.extract",
        lambda *a, **k: dict(_VALID_OUTPUT),
    )
    assert run(schema_path, file_path) == 0
    out = capsys.readouterr().out
    parsed = _trailing_json(out)
    assert isinstance(parsed, dict)
    assert parsed == _VALID_OUTPUT
    assert "loading" in out.lower()
