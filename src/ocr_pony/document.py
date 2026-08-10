"""Document file precheck and media-type resolution."""

from __future__ import annotations

from pathlib import Path

from ocr_pony.errors import DocumentError

# Extension → MIME for multimodal BinaryContent.
_MEDIA_TYPES: dict[str, str] = {
    ".pdf": "application/pdf",
    ".png": "image/png",
    ".jpg": "image/jpeg",
    ".jpeg": "image/jpeg",
    ".gif": "image/gif",
    ".webp": "image/webp",
    ".tif": "image/tiff",
    ".tiff": "image/tiff",
}


def media_type_for(path: Path) -> str:
    """Resolve MIME type from path suffix."""
    suffix = path.suffix.lower()
    media = _MEDIA_TYPES.get(suffix)
    if media is None:
        supported = ", ".join(sorted(_MEDIA_TYPES))
        raise DocumentError(f"unsupported file type {suffix!r} for {path}; supported: {supported}")
    return media


def load_document(path: Path) -> tuple[bytes, str]:
    """Read document bytes and MIME type.

    Raises:
        DocumentError: missing, unreadable, or unsupported type.
    """
    if not path.is_file():
        raise DocumentError(f"document not found or not a file: {path}")

    media_type = media_type_for(path)

    try:
        data = path.read_bytes()
    except OSError as exc:
        raise DocumentError(f"cannot read document: {path}: {exc}") from exc

    if not data:
        raise DocumentError(f"document is empty: {path}")

    return data, media_type
