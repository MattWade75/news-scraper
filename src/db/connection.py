"""SQLite connection helper with WAL mode."""

import sqlite3
from contextlib import contextmanager
from src.config import DB_PATH, DATA_DIR


def get_connection(db_path=None):
    """Return a connection with WAL mode enabled."""
    path = db_path or DB_PATH
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(path))
    conn.execute("PRAGMA journal_mode=WAL")
    conn.row_factory = sqlite3.Row
    return conn


@contextmanager
def db_connection(db_path=None):
    """Context manager that commits on success, rolls back on error."""
    conn = get_connection(db_path)
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()
