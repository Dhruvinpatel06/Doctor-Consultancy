"""
core_logic/__init__.py
───────────────────────
Module-level singleton instances for all data structures.
These are imported by Flask routes and initialized once in create_app().

Usage in routes:
    from core_logic import priority_queue, medicine_trie, history_cache
    from core_logic import load_balancer, slot_allocator
"""

from core_logic.priority_queue      import PatientPriorityQueue
from core_logic.trie_search         import MedicineTrie
from core_logic.lru_cache           import LRUCache
from core_logic.load_balancer       import DoctorLoadBalancer
from core_logic.time_slot_allocator import TimeSlotAllocator

# ── Singleton instances ───────────────────────────────────────────────────────
priority_queue  = PatientPriorityQueue()   # Max-Heap: patient triage
medicine_trie   = MedicineTrie()           # Trie: medicine autocomplete
history_cache   = LRUCache(capacity=50)    # LRU: patient history
load_balancer   = DoctorLoadBalancer()     # Min-Heap: doctor assignment
slot_allocator  = TimeSlotAllocator()      # Sliding Window: scheduling
