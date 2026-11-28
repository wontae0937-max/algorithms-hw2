"""A fixed-capacity string-key hash table using linear probing."""

from typing import Generic, TypeVar


_Value = TypeVar("_Value")


class LinearProbingTable(Generic[_Value]):
    """Hash table with Horner hashing and open addressing."""

    def __init__(self, capacity: int = 8) -> None:
        if (
            isinstance(capacity, bool)
            or not isinstance(capacity, int)
            or capacity <= 0
        ):
            raise ValueError("capacity must be a positive integer")

        self.capacity = capacity
        self._slots: list[tuple[str, _Value] | None] = [None] * capacity
        self._length = 0
        self.last_probe_count = 0

    def _index(self, key: str) -> int:
        if not isinstance(key, str):
            raise TypeError("keys must be strings")
        result = 0
        for character in key:
            result = (result * 31 + ord(character)) % self.capacity
        return result

    def _find(self, key: str) -> tuple[int | None, int | None]:
        start = self._index(key)
        self.last_probe_count = 0
        for offset in range(self.capacity):
            index = (start + offset) % self.capacity
            self.last_probe_count += 1
            entry = self._slots[index]
            if entry is None:
                return None, index
            if entry[0] == key:
                return index, None
        return None, None

    def put(self, key: str, value: _Value) -> None:
        existing_index, empty_index = self._find(key)
        if existing_index is not None:
            self._slots[existing_index] = (key, value)
            return
        if empty_index is None:
            raise OverflowError("hash table is full")

        self._slots[empty_index] = (key, value)
        self._length += 1

    def get(self, key: str) -> _Value:
        index, _ = self._find(key)
        if index is None:
            raise KeyError(key)
        entry = self._slots[index]
        if entry is None:
            raise KeyError(key)
        return entry[1]

    def contains(self, key: str) -> bool:
        index, _ = self._find(key)
        return index is not None

    def __len__(self) -> int:
        return self._length
