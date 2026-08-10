"""PydanticAI + xAI Grok OCR extraction."""

from __future__ import annotations

import threading
import time
from collections.abc import Generator
from contextlib import contextmanager
from decimal import Decimal
from typing import Any

import logfire
from pydantic_ai import Agent, BinaryContent, ModelRetry, StructuredDict
from pydantic_ai.exceptions import UnexpectedModelBehavior, UserError
from pydantic_ai.usage import RunUsage

from ocr_pony.config import (
    DEFAULT_MODEL,
    DEFAULT_MODEL_HEARTBEAT_S,
    ENV_XAI_API_KEY,
    require_api_key,
)
from ocr_pony.errors import ConfigError, ExtractError
from ocr_pony.schema import JsonObject, validate_instance

_INSTRUCTIONS: str = (
    "You are an OCR extraction engine. "
    "Read the attached document and extract every field defined by the output JSON Schema. "
    "Use null only where the schema allows null. "
    "Do not invent values that are not supported by the document. "
    "Return only structured data matching the schema."
)


@contextmanager
def model_wait_heartbeats(*, interval_s: float = DEFAULT_MODEL_HEARTBEAT_S) -> Generator[None]:
    """Emit progress while a long model call is in flight (fills the wait gap).

    Logs ``model waiting elapsed=Ns`` every *interval_s* until the context exits.
    First heartbeat fires after *interval_s* (no spam at t=0).
    """
    if interval_s <= 0:
        yield
        return

    stop = threading.Event()
    started = time.monotonic()

    def _loop() -> None:
        while not stop.wait(interval_s):
            elapsed = time.monotonic() - started
            logfire.info(
                "model waiting elapsed={elapsed:.0f}s (still running)",
                elapsed=elapsed,
            )

    thread = threading.Thread(
        target=_loop,
        name="ocr-pony-model-heartbeat",
        daemon=True,
    )
    thread.start()
    try:
        yield
    finally:
        stop.set()
        thread.join(timeout=max(interval_s, 1.0))


def estimate_cost_usd(usage: RunUsage, model: str | Any) -> Decimal | None:
    """Best-effort USD cost from usage (provider cost or genai-prices fallback).

    Returns:
        Decimal cost in USD, or None when pricing is unavailable.
    """
    if usage.cost is not None:
        return usage.cost

    if not isinstance(model, str) or not model.strip():
        return None

    # ``xai:grok-4.5`` → ``grok-4.5`` for genai-prices model_ref.
    model_ref = model.split(":", 1)[-1]
    try:
        from genai_prices import calc_price
        from genai_prices.types import Usage as PriceUsage

        calc = calc_price(
            PriceUsage(
                input_tokens=usage.input_tokens,
                output_tokens=usage.output_tokens,
            ),
            model_ref=model_ref,
            provider_id="x-ai",
        )
        return calc.total_price
    except Exception:
        return None


def log_model_usage(usage: RunUsage, model: str | Any) -> None:
    """Print token counts and best-effort cost as a progress line."""
    cost = estimate_cost_usd(usage, model)
    cost_usd: str = f"{cost}" if cost is not None else "unknown"
    logfire.info(
        "model usage requests={requests} input_tokens={input_tokens} "
        "output_tokens={output_tokens} total_tokens={total_tokens} cost_usd={cost_usd}",
        requests=usage.requests,
        input_tokens=usage.input_tokens,
        output_tokens=usage.output_tokens,
        total_tokens=usage.total_tokens,
        cost_usd=cost_usd,
    )


def extract(
    schema: JsonObject,
    data: bytes,
    media_type: str,
    *,
    model: str = DEFAULT_MODEL,
    heartbeat_s: float = DEFAULT_MODEL_HEARTBEAT_S,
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
            logfire.info("model call start model={model}", model=str(model))
            with model_wait_heartbeats(interval_s=heartbeat_s):
                result = agent.run_sync(
                    [
                        "Extract structured data from this document according to the JSON Schema.",
                        BinaryContent(data=data, media_type=media_type),
                    ]
                )
        except UserError as exc:
            msg = str(exc)
            if ENV_XAI_API_KEY in msg:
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

        log_model_usage(result.usage, model)
        logfire.info("model call end")

        output: JsonObject = result.output

        # Final hard gate (validator already ran; re-check for V1).
        validate_instance(schema, output)
        return output
