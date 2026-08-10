"""PydanticAI + xAI Grok OCR extraction."""

from __future__ import annotations

import os
from typing import Any

import logfire
from pydantic_ai import Agent, BinaryContent, ModelRetry, StructuredDict
from pydantic_ai.exceptions import UnexpectedModelBehavior, UserError

from ocr_pony.errors import ConfigError, ExtractError
from ocr_pony.schema import JsonObject, validate_instance

DEFAULT_MODEL: str = "xai:grok-4.5"

_INSTRUCTIONS: str = (
    "You are an OCR extraction engine. "
    "Read the attached document and extract every field defined by the output JSON Schema. "
    "Use null only where the schema allows null. "
    "Do not invent values that are not supported by the document. "
    "Return only structured data matching the schema."
)


def require_api_key() -> str:
    """Return XAI_API_KEY or raise ConfigError."""
    key = os.environ.get("XAI_API_KEY")
    if key is None or key.strip() == "":
        raise ConfigError("XAI_API_KEY is not set; export it to call xAI Grok")
    return key


def extract(
    schema: JsonObject,
    data: bytes,
    media_type: str,
    *,
    model: str = DEFAULT_MODEL,
) -> JsonObject:
    """Run multimodal OCR and return schema-valid JSON object.

    Raises:
        ConfigError: missing API key.
        ExtractError: model failure or invalid structured output after retries.
    """
    require_api_key()

    with logfire.span(
        "ocr-pony.extract",
        media_type=media_type,
        model=str(model),
        bytes=len(data),
    ):
        name = str(schema.get("title") or schema.get("$id") or "ExtractedDocument")
        description = str(schema.get("description") or "Fields extracted from the document")
        output_type = StructuredDict(schema, name=name, description=description)

        agent: Agent[None, dict[str, Any]] = Agent(
            model,
            output_type=output_type,
            instructions=_INSTRUCTIONS,
            retries=2,
        )

        def _validate_against_schema(output: dict[str, Any]) -> dict[str, Any]:
            try:
                validate_instance(schema, output)
            except ExtractError as exc:
                raise ModelRetry(exc.message) from exc
            return output

        agent.output_validator(_validate_against_schema)

        try:
            result = agent.run_sync(
                [
                    "Extract structured data from this document according to the JSON Schema.",
                    BinaryContent(data=data, media_type=media_type),
                ]
            )
        except UserError as exc:
            msg = str(exc)
            if "XAI_API_KEY" in msg:
                raise ConfigError(msg) from exc
            raise ExtractError(msg) from exc
        except UnexpectedModelBehavior as exc:
            raise ExtractError(f"model failed to produce valid output: {exc}") from exc
        except ExtractError:
            raise
        except ConfigError:
            raise
        except Exception as exc:
            raise ExtractError(f"extraction failed: {exc}") from exc

        output: JsonObject = result.output

        # Final hard gate (validator already ran; re-check for V1).
        validate_instance(schema, output)
        return output
