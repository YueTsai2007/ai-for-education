"""Reference solution: O(1) LRU cache backed by collections.OrderedDict with zero-capacity safety."""
from __future__ import annotations

from collections import OrderedDict


class LRUCache:
    def __init__(self, capacity: int) -> None:
        self.capacity = max(0, int(capacity))
        self._store: OrderedDict[str, int] = OrderedDict()

    def get(self, key: str) -> int:
        if key not in self._store:
            return -1
        self._store.move_to_end(key, last=True)
        return self._store[key]

    def put(self, key: str, value: int) -> None:
        if self.capacity == 0:
            return
        if key in self._store:
            self._store[key] = value
            self._store.move_to_end(key, last=True)
            return
        if len(self._store) >= self.capacity:
            self._store.popitem(last=False)
        self._store[key] = value
