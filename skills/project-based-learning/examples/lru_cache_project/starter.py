"""Starter implementation: naive FIFO cache (ignores recency promotion on get/overwrite)."""
from __future__ import annotations

from collections import deque


class LRUCache:
    def __init__(self, capacity: int) -> None:
        self.capacity = capacity
        self._store: dict[str, int] = {}
        self._order: deque[str] = deque()

    def get(self, key: str) -> int:
        # Bug: does NOT promote key to most-recently-used
        return self._store.get(key, -1)

    def put(self, key: str, value: int) -> None:
        if key in self._store:
            self._store[key] = value
            return
        if len(self._store) >= self.capacity:
            old = self._order.popleft()
            del self._store[old]
        self._store[key] = value
        self._order.append(key)
