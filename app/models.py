"""SQLite schema, demo data and status helpers for the library."""

import sqlite3
from datetime import date

CREATE_USERS = """
CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    username TEXT NOT NULL UNIQUE,
    password_hash TEXT NOT NULL,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
)
"""

CREATE_BOOKS = """
CREATE TABLE IF NOT EXISTS books (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    title TEXT NOT NULL,
    author TEXT NOT NULL,
    year INTEGER,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
)
"""

CREATE_LOANS = """
CREATE TABLE IF NOT EXISTS loans (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    book_id INTEGER NOT NULL REFERENCES books(id) ON DELETE CASCADE,
    user_id INTEGER REFERENCES users(id) ON DELETE CASCADE,
    borrower TEXT NOT NULL,
    borrow_date TEXT NOT NULL,
    due_date TEXT NOT NULL,
    returned_at TEXT
)
"""

DEMO_BOOKS = [
    ("Clean Code", "Robert C. Martin", 2008),
    ("The Pragmatic Programmer", "Andrew Hunt and David Thomas", 1999),
    ("Python Crash Course", "Eric Matthes", 2019),
    ("Design Patterns", "Erich Gamma et al.", 1994),
]


def book_status(book_id: int, conn: sqlite3.Connection) -> str:
    """Return 'available', 'on loan' or 'overdue' for a book."""
    loan = conn.execute(
        """
        SELECT due_date, returned_at
        FROM loans
        WHERE book_id = ?
        ORDER BY borrow_date DESC, id DESC
        LIMIT 1
        """,
        (book_id,),
    ).fetchone()
    if loan is None or loan["returned_at"] is not None:
        return "available"
    if loan["due_date"] < date.today().isoformat():
        return "overdue"
    return "on loan"
