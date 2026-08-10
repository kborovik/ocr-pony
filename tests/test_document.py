"""Document precheck tests (V9)."""

from __future__ import annotations

from pathlib import Path

import pytest

from ocr_pony.document import load_document, media_type_for
from ocr_pony.errors import DocumentError


def test_load_document_missing(tmp_path: Path) -> None:
    missing = tmp_path / "missing.pdf"
    with pytest.raises(DocumentError, match="not found"):
        load_document(missing)


def test_load_document_empty(tmp_path: Path) -> None:
    path = tmp_path / "empty.pdf"
    path.write_bytes(b"")
    with pytest.raises(DocumentError, match="empty"):
        load_document(path)


def test_load_document_unsupported_type(tmp_path: Path) -> None:
    path = tmp_path / "notes.txt"
    path.write_text("hello", encoding="utf-8")
    with pytest.raises(DocumentError, match="unsupported file type"):
        load_document(path)


def test_load_document_pdf_ok(tmp_path: Path) -> None:
    path = tmp_path / "scan.pdf"
    path.write_bytes(b"%PDF-1.4 minimal")
    data, media = load_document(path)
    assert data.startswith(b"%PDF")
    assert media == "application/pdf"


def test_media_type_for_png() -> None:
    assert media_type_for(Path("x.PNG")) == "image/png"
