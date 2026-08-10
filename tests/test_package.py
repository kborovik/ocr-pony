"""Package import smoke (suite layout + make test green)."""

from __future__ import annotations

from ocr_pony import __version__


def test_version_is_set() -> None:
    assert __version__
    assert isinstance(__version__, str)
