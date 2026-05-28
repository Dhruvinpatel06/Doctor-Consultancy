"""
models/medicine.py
──────────────────
Data Access Layer for the MEDICINE table.
Handles stock queries, search, and atomic stock deduction.
"""

from database.connection import execute_query, execute_query_one, execute_transaction


def get_all_medicines() -> list:
    """Return all medicines ordered by name."""
    return execute_query(
        """SELECT
               medicine_id,
               medicine_name,
               stock_qty,
               unit_price,
               expiry_date
           FROM MEDICINE
           ORDER BY medicine_id ASC"""
    )


def get_medicine_by_id(medicine_id: str) -> dict:
    """Fetch a single medicine by PK. Returns dict or None."""
    return execute_query_one(
        """SELECT medicine_id, medicine_name, stock_qty, unit_price, expiry_date
           FROM MEDICINE
           WHERE medicine_id = :mid""",
        {"mid": medicine_id}
    )


def search_medicine(prefix: str) -> list:
    """
    Return medicines whose name starts with the given prefix.
    Case-insensitive. Used by Trie fallback and direct DB search.
    """
    return execute_query(
        """SELECT medicine_id, medicine_name, stock_qty, unit_price, expiry_date
           FROM MEDICINE
           WHERE UPPER(medicine_name) LIKE UPPER(:prefix)
             AND stock_qty > 0
           ORDER BY medicine_id ASC""",
        {"prefix": prefix + "%"}
    )


def check_stock(medicine_id: str, required_qty: int) -> bool:
    """
    Return True if stock_qty >= required_qty, False otherwise.
    Also returns False if medicine not found.
    """
    row = execute_query_one(
        "SELECT stock_qty FROM MEDICINE WHERE medicine_id = :mid",
        {"mid": medicine_id}
    )
    if not row:
        return False
    return int(row["stock_qty"]) >= required_qty


def deduct_stock(medicine_id: str, qty: int) -> bool:
    """
    Atomically deduct qty from stock_qty.
    Returns True on success, False if insufficient stock or invalid ID.
    """
    affected = execute_transaction([
        (
            """UPDATE MEDICINE
               SET stock_qty = stock_qty - :qty
               WHERE medicine_id = :mid
                 AND stock_qty >= :qty""",
            {"qty": qty, "mid": medicine_id}
        )
    ])
    return affected > 0


def get_low_stock_medicines(threshold: int = 50) -> list:
    """Return medicines with stock_qty below threshold."""
    return execute_query(
        """SELECT medicine_id, medicine_name, stock_qty, unit_price, expiry_date
           FROM MEDICINE
           WHERE stock_qty < :threshold
           ORDER BY stock_qty ASC, medicine_id ASC""",
        {"threshold": threshold}
    )
