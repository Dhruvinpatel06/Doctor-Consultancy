"""
database/connection.py
──────────────────────
Single source of truth for all Oracle DB connectivity.

Public API:
    get_connection()                        → pooled cx (must be released after use)
    execute_query(sql, params={})           → list[dict]  (SELECT)
    execute_transaction(ops)                → None        (INSERT/UPDATE/DELETE, atomic)

`ops` for execute_transaction is a list of (sql_string, params_dict) tuples.
All column names are lowercased in returned dicts so Python code stays clean.
"""

import oracledb
from typing import Optional
import config

# ── Thin mode: no Oracle Instant Client required ─────────────────────────────
# oracledb defaults to Thin mode automatically — do NOT call init_oracle_client()
# unless you specifically need Thick mode (Oracle Instant Client installed).
# Thin mode supports all features used in this project.
#
# To switch to Thick mode (optional), uncomment the line below and set the
# lib_dir to your Oracle Instant Client path:
#   oracledb.init_oracle_client(lib_dir=r"C:\oracle\instantclient_21_9")

# ── Module-level pool singleton ───────────────────────────────────────────────
_pool: Optional[oracledb.ConnectionPool] = None


def _get_pool() -> oracledb.ConnectionPool:
    """Return the module-level pool, creating it on first call."""
    global _pool
    if _pool is None:
        _pool = oracledb.create_pool(
            user=config.DB_USER,
            password=config.DB_PASS,
            dsn=config.DB_DSN,
            min=config.POOL_MIN,
            max=config.POOL_MAX,
            increment=config.POOL_INC,
        )
    return _pool


def get_connection() -> oracledb.Connection:
    """
    Acquire a connection from the pool.
    Caller is responsible for releasing it:
        conn = get_connection()
        try:
            ...
        finally:
            conn.close()   # returns to pool, does NOT close the physical connection
    """
    return _get_pool().acquire()


# ── Internal helper ───────────────────────────────────────────────────────────

def _rows_to_dicts(cursor: oracledb.Cursor) -> list[dict]:
    """
    Convert cursor results to a list of dicts with lowercase column names.
    Oracle returns column names in UPPERCASE — we normalise to lowercase
    so all downstream code uses consistent keys (e.g. 'patient_id' not 'PATIENT_ID').
    """
    if cursor.description is None:
        return []
    columns = [col[0].lower() for col in cursor.description]
    rows = cursor.fetchall()
    result = []
    for row in rows:
        row_dict = {}
        for col, val in zip(columns, row):
            # Convert Oracle DATE / TIMESTAMP objects to ISO string for JSON safety
            if hasattr(val, 'isoformat'):
                val = val.isoformat(sep=' ', timespec='seconds')
            row_dict[col] = val
        result.append(row_dict)
    return result


# ── Public helpers ────────────────────────────────────────────────────────────

def execute_query(sql: str, params: dict = None) -> list[dict]:
    """
    Execute a SELECT statement and return results as a list of dicts.

    Args:
        sql:    SQL string with named bind variables, e.g. 'SELECT * FROM PATIENT WHERE patient_id = :pid'
        params: dict of bind values,                  e.g. {'pid': 'PAT001'}

    Returns:
        list of dicts, one per row, keys are lowercase column names.
        Returns [] on no results.

    Raises:
        oracledb.DatabaseError on any DB error (caller handles).
    """
    if params is None:
        params = {}
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute(sql, params)
            return _rows_to_dicts(cur)
    finally:
        conn.close()  # returns connection to pool


def execute_transaction(ops: list[tuple]) -> int:
    """
    Execute multiple INSERT/UPDATE/DELETE operations in one transaction.
    Returns the total number of rows affected across all operations.
    """
    conn = _get_pool().acquire()
    total_affected = 0
    try:
        with conn.cursor() as cur:
            for sql, params in ops:
                cur.execute(sql, params if params else {})
                if cur.rowcount > 0:
                    total_affected += cur.rowcount
        conn.commit()
        return total_affected
    except Exception:
        conn.rollback()
        raise
    finally:
        _get_pool().release(conn)


def execute_query_one(sql: str, params: dict = None) -> Optional[dict]:
    """
    Convenience wrapper — returns the first row as a dict, or None if no rows.
    """
    results = execute_query(sql, params)
    return results[0] if results else None
