"""ocr-pony: schema-bound OCR extraction CLI."""

from __future__ import annotations

from importlib.metadata import PackageNotFoundError, version

__all__: list[str] = ["__version__"]

try:
    __version__: str = version("ocr-pony")
except PackageNotFoundError:  # pragma: no cover - only when not installed
    __version__ = "0.0.0+unknown"
