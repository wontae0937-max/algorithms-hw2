"""In-memory URL shortener backed by a selectable custom hash table."""

from typing import Literal
from urllib.parse import urlsplit

from src.base62 import decode, encode
from src.hash_table import HashTable
from src.linear_probing import LinearProbingTable


_TableType = Literal["hash", "linear_probing"]
_Table = HashTable[str] | LinearProbingTable[str]
_LINEAR_PROBING_CAPACITY = 100_000

_url_to_code: _Table = HashTable()
_code_to_url: _Table = HashTable()
_table_type: _TableType = "hash"
_next_id = 0


def configure_table(
    table_type: _TableType = "hash",
    capacity: int | None = None,
) -> None:
    """Select a backend and reset the in-memory URL mappings."""
    global _url_to_code, _code_to_url, _table_type, _next_id

    if table_type not in ("hash", "linear_probing"):
        raise ValueError("table_type must be 'hash' or 'linear_probing'")
    selected_capacity = capacity
    if selected_capacity is None:
        selected_capacity = (
            _LINEAR_PROBING_CAPACITY if table_type == "linear_probing" else 8
        )

    if table_type == "hash":
        _url_to_code = HashTable(capacity=selected_capacity)
        _code_to_url = HashTable(capacity=selected_capacity)
    elif table_type == "linear_probing":
        _url_to_code = LinearProbingTable(capacity=selected_capacity)
        _code_to_url = LinearProbingTable(capacity=selected_capacity)

    _table_type = table_type
    _next_id = 0


def table_type() -> _TableType:
    """Return the currently configured backend name."""
    return _table_type


def _validate_url(url: str) -> None:
    if not isinstance(url, str):
        raise ValueError("URL must be a string")
    if len(url) > 2048:
        raise ValueError("URL must be at most 2048 characters")
    if any(
        character.isspace() or ord(character) < 32 or ord(character) == 127
        for character in url
    ):
        raise ValueError("URL must not contain whitespace or control characters")

    try:
        parts = urlsplit(url)
        port = parts.port
    except ValueError as error:
        raise ValueError(f"invalid URL: {error}") from None

    if parts.scheme.lower() not in ("http", "https") or not parts.netloc or not parts.hostname:
        raise ValueError("URL must be an absolute HTTP or HTTPS URL with a host")
    if parts.netloc.endswith(":"):
        raise ValueError("URL must not have an empty port")
    if port is not None and not 0 <= port <= 65535:
        raise ValueError("URL port is out of range")


def shorten(url: str) -> str:
    """Return a stable Base62 code for a valid absolute HTTP(S) URL."""
    global _next_id

    _validate_url(url)
    if _url_to_code.contains(url):
        return _url_to_code.get(url)

    code = encode(_next_id)
    _url_to_code.put(url, code)
    _code_to_url.put(code, url)
    _next_id += 1
    return code


def expand(code: str) -> str:
    """Return the original URL associated with a canonical Base62 code."""
    try:
        value = decode(code)
    except TypeError:
        raise ValueError("code must be a Base62 string") from None

    if encode(value) != code:
        raise KeyError(code)
    return _code_to_url.get(code)


def url_table_snapshot() -> tuple[int, list[list[tuple[str, str]]]]:
    """Return a read-only copy of URL-to-code entries grouped by bucket."""
    capacity = _url_to_code.capacity
    buckets: list[list[tuple[str, str]]] = [[] for _ in range(capacity)]
    if isinstance(_url_to_code, LinearProbingTable):
        for index, entry in enumerate(_url_to_code._slots):
            if entry is not None:
                buckets[index].append(entry)
    else:
        for node in _url_to_code._entries:
            index = _url_to_code._index(node.key)
            buckets[index].append((node.key, node.value))
    return capacity, buckets
