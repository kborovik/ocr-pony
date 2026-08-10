"""Load and precheck JSON Schema files."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, cast  # cast used for jsonschema stub looseness

from jsonschema import Draft202012Validator, ValidationError
from jsonschema.exceptions import SchemaError as JsonSchemaMetaError

from ocr_pony.errors import ExtractError, SchemaError

JsonObject = dict[str, Any]


def load_schema(path: Path) -> JsonObject:
    """Load a JSON Schema from *path*.

    Raises:
        SchemaError: file missing/unreadable, not an object, or not a valid meta-schema.
    """
    if not path.is_file():
        raise SchemaError(f"schema not found or not a file: {path}")

    try:
        raw = path.read_text(encoding="utf-8")
    except OSError as exc:
        raise SchemaError(f"cannot read schema: {path}: {exc}") from exc

    try:
        loaded: object = json.loads(raw)
    except json.JSONDecodeError as exc:
        raise SchemaError(f"schema is not valid JSON: {path}: {exc}") from exc

    if not isinstance(loaded, dict):
        raise SchemaError(f"schema root must be a JSON object: {path}")

    schema = cast(JsonObject, loaded)
    try:
        Draft202012Validator.check_schema(schema)
    except JsonSchemaMetaError as exc:
        raise SchemaError(f"invalid JSON Schema: {path}: {exc}") from exc

    return schema


def validate_instance(schema: JsonObject, instance: JsonObject) -> None:
    """Validate *instance* against *schema*.

    Raises:
        ExtractError: instance fails schema validation (message lists errors).
    """
    validator = Draft202012Validator(schema)
    try:
        # jsonschema stubs mark validate as partially unknown under strict pyright.
        validator.validate(instance)  # pyright: ignore[reportUnknownMemberType]
    except ValidationError as exc:
        path = list(exc.absolute_path) if exc.absolute_path else ["<root>"]
        raise ExtractError(f"output failed schema validation: {path}: {exc.message}") from exc
