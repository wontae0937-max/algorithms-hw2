"""A string-key hash table using separate chaining and Horner hashing."""

from typing import Generic, TypeVar


_Value = TypeVar("_Value")


class _Node(Generic[_Value]):
    __slots__ = ("key", "value", "next")

    def __init__(self, key: str, value: _Value) -> None:
        self.key = key
        self.value = value
        self.next: _Node[_Value] | None = None


class HashTable(Generic[_Value]):
    """Hash table with insertion-ordered chains and optional load-based resizing."""

    def __init__(
        self,
        capacity: int = 8,
        max_load: float | None = 1.0,
    ) -> None:
        if (
            isinstance(capacity, bool)
            or not isinstance(capacity, int)
            or capacity <= 0
        ):
            raise ValueError("capacity must be a positive integer")
        if max_load is not None and max_load <= 0:
            raise ValueError("max_load must be positive or None")

        self.capacity = capacity
        self.max_load = max_load
        self._buckets: list[_Node[_Value] | None] = [None] * capacity
        self._entries: list[_Node[_Value]] = []
        self._length = 0
        self.last_probe_count = 0

    def _index(self, key: str, capacity: int | None = None) -> int:
        if not isinstance(key, str):
            raise TypeError("keys must be strings")
        bucket_count = self.capacity if capacity is None else capacity
        result = 0
        for character in key:
            result = (result * 31 + ord(character)) % bucket_count
        return result

    def _find(self, key: str) -> tuple[_Node[_Value] | None, _Node[_Value] | None]:
        index = self._index(key)
        previous: _Node[_Value] | None = None
        node = self._buckets[index]
        self.last_probe_count = 0
        while node is not None:
            self.last_probe_count += 1
            if node.key == key:
                return node, previous
            previous = node
            node = node.next
        return None, previous

    def put(self, key: str, value: _Value) -> None:
        node, previous = self._find(key)
        if node is not None:
            node.value = value
            return

        node = _Node(key, value)
        index = self._index(key)
        if previous is None:
            self._buckets[index] = node
        else:
            previous.next = node
        self._entries.append(node)
        self._length += 1

        if self.max_load is not None and self._length / self.capacity > self.max_load:
            self._resize()

    def get(self, key: str) -> _Value:
        node, _ = self._find(key)
        if node is None:
            raise KeyError(key)
        return node.value

    def contains(self, key: str) -> bool:
        node, _ = self._find(key)
        return node is not None

    def __len__(self) -> int:
        return self._length

    def _resize(self) -> None:
        self.capacity *= 2
        self._buckets = [None] * self.capacity
        tails: list[_Node[_Value] | None] = [None] * self.capacity
        for node in self._entries:
            node.next = None
            index = self._index(node.key)
            if tails[index] is None:
                self._buckets[index] = node
            else:
                tails[index].next = node
            tails[index] = node
