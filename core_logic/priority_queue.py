"""
core_logic/priority_queue.py
─────────────────────────────
Priority queue for patient triage using Python's heapq (min-heap).

Design:
  - Heap entries: (priority_level, timestamp, appointment_id, doctor_id)
    Min-heap naturally gives priority 1 (Critical) first since 1 < 2 < 5.
    No negation needed.
  - timestamp is a monotonically increasing integer used as a tiebreaker
    so FIFO order is preserved within the same priority level.
  - Lazy deletion: remove() marks an appointment_id in _deleted set.
    pop_highest() and get_all_sorted() skip deleted entries.
  - _map: {appointment_id -> entry} for O(1) existence check
    and doctor override (re-push with priority 0).

Complexity:
  push()           O(log N)
  pop_highest()    O(log N) amortised
  remove()         O(1)  lazy mark
  get_all_sorted() O(N log N)
  override()       O(log N)
"""

import heapq
import threading
from typing import Optional


class PatientPriorityQueue:

    def __init__(self):
        self._heap: list   = []
        self._deleted: set = set()    # Store deleted entry timestamps (ts)
        self._map: dict    = {}       # appointment_id -> heap entry tuple
        self._counter: int = 0        # monotonic timestamp for FIFO tiebreak
        self._lock         = threading.Lock()

    # ── Public API ────────────────────────────────────────────

    def push(self, appointment_id: str, priority_level: int,
             doctor_id: str = None) -> None:
        """
        Add or re-add an appointment to the queue.
        If already present, old entry is lazily deleted and re-pushed
        with the new priority (used after receptionist triage updates).

        priority_level: 1=Critical, 2=Major, 3-5=General
        """
        with self._lock:
            if appointment_id in self._map:
                old_entry = self._map[appointment_id]
                self._deleted.add(old_entry[1]) # Mark old timestamp as deleted
            self._counter += 1
            entry = (priority_level, self._counter, appointment_id, doctor_id)
            heapq.heappush(self._heap, entry)
            self._map[appointment_id] = entry

    def pop_highest(self, doctor_id: str = None) -> Optional[dict]:
        """
        Remove and return the highest-priority (lowest priority_level) appointment.
        If doctor_id is given, pops the best entry for that doctor only.
        Returns dict {appointment_id, priority_level, doctor_id} or None.
        """
        with self._lock:
            while self._heap:
                pri, ts, appt_id, entry_doc_id = self._heap[0]
                if ts in self._deleted:
                    heapq.heappop(self._heap)
                    self._deleted.discard(ts)
                    continue
                if doctor_id and entry_doc_id != doctor_id:
                    break
                heapq.heappop(self._heap)
                self._map.pop(appt_id, None)
                return {"appointment_id": appt_id,
                        "priority_level": pri,
                        "doctor_id":      entry_doc_id}
            if doctor_id:
                return self._pop_for_doctor(doctor_id)
            return None

    def remove(self, appointment_id: str) -> bool:
        """Lazily remove an appointment. Returns True if it was present."""
        with self._lock:
            if appointment_id in self._map:
                old_entry = self._map[appointment_id]
                self._deleted.add(old_entry[1])
                self._map.pop(appointment_id, None)
                return True
            return False

    def override(self, appointment_id: str, doctor_id: str = None) -> bool:
        """
        Doctor override: move appointment to absolute front by
        re-pushing with priority 0 (beats all real priorities 1-5).
        O(1) lookup via _map. Returns True if found, False otherwise.
        """
        with self._lock:
            if appointment_id not in self._map:
                return False
            old_entry = self._map[appointment_id]
            self._deleted.add(old_entry[1])
            self._counter += 1
            entry = (0, self._counter, appointment_id, doctor_id)
            heapq.heappush(self._heap, entry)
            self._map[appointment_id] = entry
            return True

    def get_all_sorted(self, doctor_id: str = None) -> list:
        """
        Return all active entries sorted by priority ASC then timestamp ASC.
        Does NOT remove items. Optionally filter by doctor_id.
        Returns list of {appointment_id, priority_level, doctor_id}.
        """
        with self._lock:
            result = []
            for pri, ts, appt_id, entry_doc_id in self._heap:
                if ts in self._deleted:
                    continue
                if doctor_id and entry_doc_id != doctor_id:
                    continue
                result.append({
                    "appointment_id": appt_id,
                    "priority_level": pri,
                    "doctor_id":      entry_doc_id,
                    "_ts":            ts,
                })
            result.sort(key=lambda x: (x["priority_level"], x["_ts"]))
            for r in result:
                del r["_ts"]
            return result

    def is_queued(self, appointment_id: str) -> bool:
        with self._lock:
            return appointment_id in self._map

    def size(self, doctor_id: str = None) -> int:
        with self._lock:
            count = 0
            for _, ts, appt_id, entry_doc_id in self._heap:
                if ts in self._deleted:
                    continue
                if doctor_id and entry_doc_id != doctor_id:
                    continue
                count += 1
            return count

    def load_from_db(self) -> None:
        """Load all Queued appointments from DB into the heap at startup."""
        from models.appointment import get_queued_appointments
        for row in get_queued_appointments():
            self.push(row["appointment_id"],
                      row["priority_level"],
                      row["doctor_id"])

    def clear(self) -> None:
        with self._lock:
            self._heap.clear()
            self._deleted.clear()
            self._map.clear()
            self._counter = 0

    # ── Private ───────────────────────────────────────────────

    def _pop_for_doctor(self, doctor_id: str) -> Optional[dict]:
        """Pop best entry for a specific doctor when top belongs to another."""
        candidates = [
            (pri, ts, appt_id, entry_doc_id)
            for pri, ts, appt_id, entry_doc_id in self._heap
            if ts not in self._deleted and entry_doc_id == doctor_id
        ]
        if not candidates:
            return None
        best = min(candidates, key=lambda x: (x[0], x[1]))
        pri, ts, appt_id, entry_doc_id = best
        self._deleted.add(ts)
        self._map.pop(appt_id, None)
        return {"appointment_id": appt_id,
                "priority_level": pri,
                "doctor_id":      entry_doc_id}
