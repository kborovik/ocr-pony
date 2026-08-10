"""Schema precheck tests (V8)."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from ocr_pony.errors import SchemaError
from ocr_pony.schema import load_schema


def test_load_schema_missing(tmp_path: Path) -> None:
    missing = tmp_path / "nope.json"
    with pytest.raises(SchemaError, match="not found"):
        load_schema(missing)


def test_load_schema_invalid_json(tmp_path: Path) -> None:
    path = tmp_path / "bad.json"
    path.write_text("{not json", encoding="utf-8")
    with pytest.raises(SchemaError, match="not valid JSON"):
        load_schema(path)


def test_load_schema_not_object(tmp_path: Path) -> None:
    path = tmp_path / "array.json"
    path.write_text("[1, 2]", encoding="utf-8")
    with pytest.raises(SchemaError, match="must be a JSON object"):
        load_schema(path)


def test_load_schema_invalid_meta(tmp_path: Path) -> None:
    path = tmp_path / "meta.json"
    # type must be a string or array of strings — int is invalid meta-schema
    path.write_text(json.dumps({"type": 123}), encoding="utf-8")
    with pytest.raises(SchemaError, match="invalid JSON Schema"):
        load_schema(path)


def test_load_schema_ok(tmp_path: Path) -> None:
    path = tmp_path / "ok.json"
    schema = {
        "type": "object",
        "properties": {"name": {"type": "string"}},
        "required": ["name"],
    }
    path.write_text(json.dumps(schema), encoding="utf-8")
    loaded = load_schema(path)
    assert loaded["type"] == "object"
    assert "name" in loaded["properties"]
