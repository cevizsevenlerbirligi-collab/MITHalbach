"""Bounded rejection handling for bodyless Vercel preview routes."""
from __future__ import annotations

from typing import Any, BinaryIO

MAX_REQUEST_BODY_BYTES = 4_500_000
MAX_HEADER_LINE_BYTES = 8192
READ_CHUNK_BYTES = 8192


def _header_values(headers: Any, name: str) -> list[str]:
    get_all = getattr(headers, "get_all", None)
    if get_all is not None:
        return get_all(name, [])
    value = headers.get(name)
    return [] if value is None else [value]


def _drain_exactly(stream: BinaryIO, size: int) -> bool:
    remaining = size
    while remaining:
        chunk = stream.read(min(READ_CHUNK_BYTES, remaining))
        if not chunk:
            return False
        remaining -= len(chunk)
    return True


def _drain_chunked(stream: BinaryIO) -> int | None:
    total = 0
    while True:
        line = stream.readline(128)
        if not line.endswith(b"\r\n"):
            return 400
        size_token = line[:-2].split(b";", 1)[0].strip()
        if not size_token or any(
            byte not in b"0123456789abcdefABCDEF" for byte in size_token
        ):
            return 400
        size = int(size_token, 16)
        if size == 0:
            trailer_bytes = 0
            while True:
                trailer = stream.readline(MAX_HEADER_LINE_BYTES + 1)
                trailer_bytes += len(trailer)
                if (not trailer.endswith(b"\r\n")
                        or trailer_bytes > MAX_HEADER_LINE_BYTES):
                    return 400
                if trailer == b"\r\n":
                    return 413 if total else None
        total += size
        if total > MAX_REQUEST_BODY_BYTES:
            return 413
        if not _drain_exactly(stream, size) or stream.read(2) != b"\r\n":
            return 400


def rejected_request_body_status(stream: BinaryIO, headers: Any) -> int | None:
    """Drain only bounded framing and return 400/413; body data is never accepted."""
    content_lengths = _header_values(headers, "Content-Length")
    transfer_encodings = _header_values(headers, "Transfer-Encoding")
    if len(content_lengths) > 1 or len(transfer_encodings) > 1:
        return 400
    if content_lengths and transfer_encodings:
        return 400
    if transfer_encodings:
        encoding = transfer_encodings[0].strip().lower()
        if encoding != "chunked":
            return 400
        return _drain_chunked(stream)
    if not content_lengths:
        return None

    raw_length = content_lengths[0].strip()
    if not raw_length or not raw_length.isascii() or not raw_length.isdigit():
        return 400
    normalized_length = raw_length.lstrip("0") or "0"
    if len(normalized_length) > len(str(MAX_REQUEST_BODY_BYTES)):
        return 413
    length = int(normalized_length)
    if length == 0:
        return None
    if length > MAX_REQUEST_BODY_BYTES:
        return 413
    return 413 if _drain_exactly(stream, length) else 400
