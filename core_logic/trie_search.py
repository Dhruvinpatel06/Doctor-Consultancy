"""
core_logic/trie_search.py
──────────────────────────
Prefix Trie for real-time medicine name autocomplete.

Design:
  - Each TrieNode holds a dict of children (char -> TrieNode)
    and a list of medicine dicts at terminal nodes.
  - insert() walks/creates nodes for each character of the
    medicine name (uppercased for case-insensitive search).
  - search(prefix) walks to the prefix node then collects
    all medicines in the subtree via DFS.
  - load_from_db() bulk-inserts all medicines at app startup.
    Re-callable to refresh after new medicines are added.

Complexity:
  insert(name, L chars)   O(L)
  search(prefix, L chars) O(L + K)  where K = number of results
  load_from_db()          O(M * L)  where M = total medicines
"""

import threading


class _TrieNode:
    __slots__ = ("children", "medicines")

    def __init__(self):
        self.children: dict  = {}
        self.medicines: list = []   # populated at the terminal node of each name


class MedicineTrie:

    def __init__(self):
        self._root  = _TrieNode()
        self._lock  = threading.RLock()
        self._loaded = False

    # ── Public API ────────────────────────────────────────────

    def insert(self, medicine_name: str, medicine_id: str,
               unit_price: float, stock_qty: int) -> None:
        """
        Insert a medicine into the trie.
        Stored at the terminal node of the uppercased name.
        """
        with self._lock:
            self._insert_unlocked(medicine_name, medicine_id, unit_price, stock_qty)

    def _insert_unlocked(self, medicine_name: str, medicine_id: str,
                        unit_price: float, stock_qty: int) -> None:
        """Internal helper for insertion without re-acquiring lock."""
        key = medicine_name.upper()
        node = self._root
        for ch in key:
            if ch not in node.children:
                node.children[ch] = _TrieNode()
            node = node.children[ch]
        # Store full medicine info at terminal node
        node.medicines.append({
            "medicine_id":   medicine_id,
            "medicine_name": medicine_name,
            "unit_price":    unit_price,
            "stock_qty":     stock_qty,
        })

    def search(self, prefix: str, limit: int = 10) -> list:
        """
        Return up to `limit` medicines whose names start with `prefix`.
        Case-insensitive. Returns [] if no matches.

        Args:
            prefix: search string e.g. 'par', 'PAR', 'Par'
            limit:  max results to return (default 10)

        Returns:
            list of dicts: [{medicine_id, medicine_name, unit_price, stock_qty}, ...]
        """
        if not prefix:
            return []

        key = prefix.upper()
        with self._lock:
            node = self._root
            for ch in key:
                if ch not in node.children:
                    return []
                node = node.children[ch]
            # Collect all medicines in this subtree
            results = []
            self._dfs(node, results, limit)
            return results

    def load_from_db(self) -> None:
        """
        Bulk-load all medicines from the database into the trie.
        Safe to call multiple times — clears and rebuilds on each call.
        Called once by create_app() at startup.
        """
        from models.medicine import get_all_medicines
        medicines = get_all_medicines()

        with self._lock:
            self._root   = _TrieNode()   # reset
            self._loaded = False
            for med in medicines:
                self._insert_unlocked(
                    med["medicine_name"],
                    med["medicine_id"],
                    float(med["unit_price"]),
                    int(med["stock_qty"]),
                )
            self._loaded = True

    def is_loaded(self) -> bool:
        return self._loaded

    # ── Private helpers ───────────────────────────────────────

    def _dfs(self, node: _TrieNode, results: list, limit: int) -> None:
        """Depth-first collection of all medicines under a subtree node."""
        if len(results) >= limit:
            return
        if node.medicines:
            for med in node.medicines:
                if len(results) >= limit:
                    return
                results.append(med)
        for child in node.children.values():
            if len(results) >= limit:
                return
            self._dfs(child, results, limit)
