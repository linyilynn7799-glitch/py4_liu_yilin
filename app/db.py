"""SQLite connection management and startup initialisation."""

import os
import sqlite3
from pathlib import Path
from typing import Iterator

from .models import CREATE_BOOKS, CREATE_LOANS, CREATE_USERS, DEMO_BOOKS

BASE_DIR = Path(__file__).resolve().parent.parent
DB_PATH = Path(os.getenv("LIBRARY_DB_PATH", BASE_DIR / "library.db"))


def connect() -> sqlite3.Connection:
    """Open a connection with foreign keys enabled and row access by name."""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db() -> None:
    """Create the tables and insert demo books when the database is empty."""
    conn = connect()
    try:
        conn.executescript(";\n".join((CREATE_USERS, CREATE_BOOKS, CREATE_LOANS)))
        count = conn.execute("SELECT COUNT(*) FROM books").fetchone()[0]
        if count == 0:
            conn.executemany(
                "INSERT INTO books (title, author, year) VALUES (?, ?, ?)",
                DEMO_BOOKS,
            )
        conn.commit()
    finally:
        conn.close()


def get_db() -> Iterator[sqlite3.Connection]:
    """FastAPI dependency that yields one connection per request."""
    conn = connect()
    try:
        yield conn
    finally:
        conn.close()
