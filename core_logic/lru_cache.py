"""
core_logic/lru_cache.py
────────────────────────
O(1) LRU Cache for patient medical history.

Design:
  - Uses collections.OrderedDict which maintains insertion order
    and supports O(1) move_to_end().
  - get()  → moves key to end (most recently used), returns data
  - put()  → adds to end, evicts the front (least recently used)
    if capacity is exceeded.
  - invalidate() → removes a specific key (called when a new
    medical record is created for a patient so stale data is evicted).

Complexity:
  get()        O(1)
  put()        O(1)
  invalidate() O(1)
"""

import threading
from collections import OrderedDict
from typing import Optional


class LRUCache:

    def __init__(self, capacity: int = 50):
        self._capacity = capacity
        self._cache: OrderedDict = OrderedDict()
        self._lock = threading.Lock()

    # ── Public API ────────────────────────────────────────────

    def get(self, patient_id: str) -> Optional[list]:
        """
        Return cached history for patient_id, or None on cache miss.
        Moves the accessed key to the end (most recently used).
        """
        with self._lock:
            if patient_id not in self._cache:
                return None
            self._cache.move_to_end(patient_id)
            return self._cache[patient_id]

    def put(self, patient_id: str, data: list) -> None:
        """
        Store patient history in cache.
        Evicts the least recently used entry if over capacity.
        """
        with self._lock:
            if patient_id in self._cache:
                self._cache.move_to_end(patient_id)
            self._cache[patient_id] = data
            if len(self._cache) > self._capacity:
                self._cache.popitem(last=False)   # evict LRU (front)

    def invalidate(self, patient_id: str) -> bool:
        """
        Remove a patient's cached history.
        Called after create_full_prescription() so the next
        get_patient_history() call fetches fresh data from DB.
        Returns True if the key was present, False otherwise.
        """
        with self._lock:
            if patient_id in self._cache:
                del self._cache[patient_id]
                return True
            return False

    def clear(self) -> None:
        """Clear entire cache. Used in testing."""
        with self._lock:
            self._cache.clear()

    def size(self) -> int:
        with self._lock:
            return len(self._cache)

    def contains(self, patient_id: str) -> bool:
        with self._lock:
            return patient_id in self._cache
