"""Local-only Logfire observability (V11).

Cloud send is always off. Spans/logs export to ``OCR_PONY_LOG_DIR``
(default ``.logs``). Console/progress output is stdout only when verbose.
"""

from __future__ import annotations

import os
import sys
from collections.abc import Sequence
from pathlib import Path

import logfire
from logfire import ConsoleOptions
from opentelemetry.sdk.trace import ReadableSpan
from opentelemetry.sdk.trace.export import (
    SimpleSpanProcessor,
    SpanExporter,
    SpanExportResult,
)

DEFAULT_LOG_DIR: str = ".logs"
ENV_LOG_DIR: str = "OCR_PONY_LOG_DIR"
ENV_SEND_TO_LOGFIRE: str = "LOGFIRE_SEND_TO_LOGFIRE"

_configured: bool = False
_instrumented: bool = False
_log_dir: Path | None = None


class JsonlSpanExporter(SpanExporter):
    """Append OTel spans as JSON lines to a local file."""

    def __init__(self, path: Path) -> None:
        self._path = path

    def export(self, spans: Sequence[ReadableSpan]) -> SpanExportResult:
        self._path.parent.mkdir(parents=True, exist_ok=True)
        with self._path.open("a", encoding="utf-8") as fh:
            for span in spans:
                fh.write(span.to_json())
                fh.write("\n")
        return SpanExportResult.SUCCESS

    def shutdown(self) -> None:
        return None

    def force_flush(self, timeout_millis: int = 30000) -> bool:
        return True


def resolve_log_dir() -> Path:
    """Return the local log/span directory from env or default."""
    raw = os.environ.get(ENV_LOG_DIR)
    if raw is None or raw.strip() == "":
        return Path(DEFAULT_LOG_DIR)
    return Path(raw)


def configure_observability(*, verbose: bool = False) -> Path:
    """Configure Logfire for local-only export.

    Forces ``LOGFIRE_SEND_TO_LOGFIRE=false``, creates the log dir, writes
    spans to ``<log_dir>/spans.jsonl``, and enables console output on
    stdout only when *verbose* is True (default quiet → pure JSON stdout).

    Returns:
        Resolved log directory path.
    """
    global _configured, _log_dir

    # V11 / I.env: force no cloud send; token not required.
    os.environ[ENV_SEND_TO_LOGFIRE] = "false"

    log_dir = resolve_log_dir()
    log_dir.mkdir(parents=True, exist_ok=True)
    _log_dir = log_dir

    console: ConsoleOptions | bool
    if verbose:
        console = ConsoleOptions(
            colors="auto",
            span_style="simple",
            include_timestamps=False,
            include_tags=False,
            verbose=False,
            show_project_link=False,
            output=sys.stdout,
        )
    else:
        console = False

    spans_path = log_dir / "spans.jsonl"
    processor = SimpleSpanProcessor(JsonlSpanExporter(spans_path))

    # Re-configure is allowed when already configured in tests; logfire
    # warns but still applies. Prefer single process-wide configure.
    logfire.configure(
        send_to_logfire=False,
        data_dir=log_dir,
        console=console,
        service_name="ocr-pony",
        additional_span_processors=[processor],
        inspect_arguments=False,
        metrics=False,
    )
    _configured = True
    return log_dir


def instrument_observability() -> None:
    """Instrument PydanticAI agents once (V11, V3)."""
    global _instrumented
    if _instrumented:
        return
    logfire.instrument_pydantic_ai()
    _instrumented = True


def shutdown_observability() -> None:
    """Flush pending spans/logs (call on process exit)."""
    logfire.force_flush()


def is_configured() -> bool:
    """Whether :func:`configure_observability` has run this process."""
    return _configured


def current_log_dir() -> Path | None:
    """Log dir from last configure, or None if not yet configured."""
    return _log_dir


def reset_observability_for_tests() -> None:
    """Reset module flags (tests only). Does not undo OTel global state."""
    global _configured, _instrumented, _log_dir
    _configured = False
    _instrumented = False
    _log_dir = None
