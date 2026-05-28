"""
core_logic/load_balancer.py
────────────────────────────
Min-Heap load balancer for automatic doctor assignment.

Design:
  - _counts dict is the source of truth: {doctor_id -> workload_count}
  - _heap is a min-heap of (workload, doctor_id) tuples.
  - increment_load / decrement_load update _counts and push a new
    entry onto the heap. Stale heap entries (where heap workload !=
    _counts[doctor_id]) are skipped on pop — lazy cleanup.
  - get_least_busy_doctor() pops until it finds a valid (non-stale)
    entry, then pushes it back so the heap stays intact.
  - initialize() loads current workloads from DB via get_all_workloads().

Complexity:
  initialize()              O(N log N)
  get_least_busy_doctor()   O(log N) amortised
  increment_load()          O(log N)
  decrement_load()          O(log N)
"""

import heapq
import threading
from typing import Optional


class DoctorLoadBalancer:

    def __init__(self):
        self._heap: list   = []
        self._counts: dict = {}   # {doctor_id: current_workload}
        self._names: dict  = {}   # {doctor_id: name}  for response enrichment
        self._lock         = threading.Lock()

    # ── Public API ────────────────────────────────────────────

    def initialize(self) -> None:
        """
        Load current doctor workloads from DB and build the heap.
        Called once by create_app() at startup.
        Safe to call again to refresh.
        """
        from models.doctor import get_all_workloads
        doctors = get_all_workloads()

        with self._lock:
            self._heap.clear()
            self._counts.clear()
            self._names.clear()

            for doc in doctors:
                did      = doc["doctor_id"]
                workload = int(doc["workload"])
                self._counts[did] = workload
                self._names[did]  = doc["name"]
                heapq.heappush(self._heap, (workload, did))

    def get_least_busy_doctor(self) -> Optional[dict]:
        """
        Return the doctor with the lowest current workload.
        Does NOT modify workload counts — caller must call
        increment_load() after assigning the appointment.

        Returns dict {doctor_id, name, workload} or None if no doctors.
        """
        with self._lock:
            while self._heap:
                workload, did = self._heap[0]
                # Skip stale entries
                if self._counts.get(did, -1) != workload:
                    heapq.heappop(self._heap)
                    continue
                return {
                    "doctor_id": did,
                    "name":      self._names.get(did, ""),
                    "workload":  workload,
                }
            return None

    def increment_load(self, doctor_id: str) -> None:
        """
        Increment workload for a doctor (patient assigned / called in).
        """
        with self._lock:
            if doctor_id not in self._counts:
                self._counts[doctor_id] = 0
            self._counts[doctor_id] += 1
            heapq.heappush(self._heap, (self._counts[doctor_id], doctor_id))

    def decrement_load(self, doctor_id: str) -> None:
        """
        Decrement workload for a doctor (consultation completed).
        Clamps at 0 — never goes negative.
        """
        with self._lock:
            if doctor_id in self._counts:
                self._counts[doctor_id] = max(0, self._counts[doctor_id] - 1)
                heapq.heappush(self._heap, (self._counts[doctor_id], doctor_id))

    def get_workload(self, doctor_id: str) -> int:
        """Return current workload count for a doctor."""
        with self._lock:
            return self._counts.get(doctor_id, 0)

    def get_all_workloads(self) -> list:
        """Return list of {doctor_id, name, workload} for all doctors."""
        with self._lock:
            return [
                {"doctor_id": did, "name": self._names.get(did, ""), "workload": cnt}
                for did, cnt in sorted(self._counts.items(), key=lambda x: x[1])
            ]
