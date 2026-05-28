import os

# Try to load credentials from _db_helpers/db_env.bat if they are not already set in environment
_helpers_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "_db_helpers")
_db_env_path = os.path.join(_helpers_dir, "db_env.bat")
if os.path.exists(_db_env_path):
    try:
        with open(_db_env_path, "r", encoding="utf-8") as _f:
            for _line in _f:
                _line_stripped = _line.strip()
                if _line_stripped.startswith("set "):
                    _parts = _line_stripped[4:].split("=", 1)
                    if len(_parts) == 2:
                        _key, _val = _parts[0].strip(), _parts[1].strip()
                        _env_key = f"DCS_{_key}"
                        if _env_key not in os.environ:
                            os.environ[_env_key] = _val
    except Exception:
        pass

# ── Oracle Database Connection ──────────────────────────────────────────────
# Set these as environment variables before running:
#   set DCS_DB_USER=your_username
#   set DCS_DB_PASS=your_password
#   set DCS_DB_DSN=localhost:1521/XE
#
# Or edit the fallback defaults below for local development only.
# NEVER commit real credentials to version control.

DB_USER = os.environ.get("DCS_DB_USER", "system")
DB_PASS = os.environ.get("DCS_DB_PASS", "1111")
DB_DSN  = os.environ.get("DCS_DB_DSN",  "localhost:1521/FREE")

# ── Connection Pool Settings ─────────────────────────────────────────────────
POOL_MIN  = 2
POOL_MAX  = 10
POOL_INC  = 1        # connections added when pool is exhausted

# ── Flask Settings ────────────────────────────────────────────────────────────
SECRET_KEY = os.environ.get("DCS_SECRET_KEY", "dcs-dev-secret-key-change-in-prod")
DEBUG      = os.environ.get("DCS_DEBUG", "true").lower() == "true"
