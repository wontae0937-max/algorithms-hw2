"""In-memory URL shortener backed by the project's custom hash table."""

from urllib.parse import urlsplit

from src.base62 import decode, encode
from src.hash_table import HashTable


_url_to_code: HashTable[str] = HashTable()
_code_to_url: HashTable[str] = HashTable()
_next_id = 0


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
    _next_id += 1
    _url_to_code.put(url, code)
    _code_to_url.put(code, url)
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
    for node in _url_to_code._entries:
        index = _url_to_code._index(node.key)
        buckets[index].append((node.key, node.value))
    return capacity, buckets
