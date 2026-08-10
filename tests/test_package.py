"""Package import smoke (suite layout + make test green)."""

from __future__ import annotations

from importlib.metadata import version

from ocr_pony import __version__


def test_version_is_set() -> None:
    assert __version__
    assert isinstance(__version__, str)


def test_version_matches_package_metadata() -> None:
    """--version must track pyproject / installed dist, not a hardcoded string."""
    assert __version__ == version("ocr-pony")
