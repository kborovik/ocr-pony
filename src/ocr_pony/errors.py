"""CLI error types and exit codes."""

from __future__ import annotations


class OcrPonyError(Exception):
    """Base error for ocr-pony; message is safe for stderr."""

    exit_code: int = 1

    def __init__(self, message: str, *, exit_code: int = 1) -> None:
        super().__init__(message)
        self.exit_code = exit_code
        self.message = message


class SchemaError(OcrPonyError):
    """Invalid or unreadable JSON Schema."""

    def __init__(self, message: str) -> None:
        super().__init__(message, exit_code=2)


class DocumentError(OcrPonyError):
    """Missing, unreadable, or unsupported document file."""

    def __init__(self, message: str) -> None:
        super().__init__(message, exit_code=3)


class ConfigError(OcrPonyError):
    """Missing configuration (e.g. API key)."""

    def __init__(self, message: str) -> None:
        super().__init__(message, exit_code=4)


class ExtractError(OcrPonyError):
    """Model or validation failure during extraction."""

    def __init__(self, message: str) -> None:
        super().__init__(message, exit_code=5)
