"""Data access functions for books and loans."""

import sqlite3
from datetime import date
from typing import Optional

from .models import book_status


def list_books(
    conn: sqlite3.Connection, status: str = "all", query: str = ""
) -> list[dict]:
    """Return books with computed status, optionally filtered and searched."""
    rows = conn.execute(
        "SELECT id, title, author, year FROM books ORDER BY id"
    ).fetchall()
    books = [dict(row) | {"status": book_status(row["id"], conn)} for row in rows]
    if query:
        needle = query.strip().lower()
        books = [
            book
            for book in books
            if needle in book["title"].lower() or needle in book["author"].lower()
        ]
    if status in {"available", "on loan", "overdue"}:
        books = [book for book in books if book["status"] == status]
    return books


def get_book(conn: sqlite3.Connection, book_id: int) -> Optional[dict]:
    """Return one book with its status, or None when it does not exist."""
    row = conn.execute(
        "SELECT id, title, author, year FROM books WHERE id = ?", (book_id,)
    ).fetchone()
    if row is None:
        return None
    return dict(row) | {"status": book_status(book_id, conn)}


def create_book(
    conn: sqlite3.Connection, title: str, author: str, year: Optional[int]
) -> int:
    """Insert a book and return its id."""
    cursor = conn.execute(
        "INSERT INTO books (title, author, year) VALUES (?, ?, ?)",
        (title, author, year),
    )
    conn.commit()
    return int(cursor.lastrowid)


def update_book(
    conn: sqlite3.Connection,
    book_id: int,
    title: str,
    author: str,
    year: Optional[int],
) -> None:
    """Update all editable fields of a book."""
    conn.execute(
        "UPDATE books SET title = ?, author = ?, year = ? WHERE id = ?",
        (title, author, year, book_id),
    )
    conn.commit()


def delete_book(conn: sqlite3.Connection, book_id: int) -> None:
    """Delete a book; its loans are removed by the foreign key cascade."""
    conn.execute("DELETE FROM books WHERE id = ?", (book_id,))
    conn.commit()


def get_loan(
    conn: sqlite3.Connection, loan_id: int, user_id: Optional[int] = None
) -> Optional[dict]:
    """Return one loan, restricted to its owner when user_id is given."""
    query = """
        SELECT loans.id, loans.book_id, books.title AS book_title,
               loans.borrower, loans.borrow_date, loans.due_date, loans.returned_at
        FROM loans JOIN books ON books.id = loans.book_id
        WHERE loans.id = ?
    """
    params: list = [loan_id]
    if user_id is not None:
        query += " AND loans.user_id = ?"
        params.append(user_id)
    row = conn.execute(query, tuple(params)).fetchone()
    return dict(row) if row is not None else None


def list_loans(
    conn: sqlite3.Connection,
    book_id: Optional[int] = None,
    user_id: Optional[int] = None,
) -> list[dict]:
    """Return loans, optionally restricted to one book and/or one owner."""
    query = """
        SELECT loans.id, loans.book_id, books.title AS book_title,
               loans.borrower, loans.borrow_date, loans.due_date, loans.returned_at
        FROM loans JOIN books ON books.id = loans.book_id
    """
    conditions = []
    params: list = []
    if book_id is not None:
        conditions.append("loans.book_id = ?")
        params.append(book_id)
    if user_id is not None:
        conditions.append("loans.user_id = ?")
        params.append(user_id)
    if conditions:
        query += " WHERE " + " AND ".join(conditions)
    query += " ORDER BY loans.id DESC"
    return [dict(row) for row in conn.execute(query, tuple(params)).fetchall()]


def borrow_book(
    conn: sqlite3.Connection,
    book_id: int,
    borrower: str,
    due_date: str,
    user_id: int,
) -> int:
    """Record a loan owned by user_id and return its id."""
    cursor = conn.execute(
        """
        INSERT INTO loans (book_id, user_id, borrower, borrow_date, due_date)
        VALUES (?, ?, ?, ?, ?)
        """,
        (book_id, user_id, borrower.strip(), date.today().isoformat(), due_date),
    )
    conn.commit()
    return int(cursor.lastrowid)


def return_loan(
    conn: sqlite3.Connection, loan_id: int, user_id: Optional[int] = None
) -> bool:
    """Mark an active loan as returned today; only its owner may do so."""
    query = "UPDATE loans SET returned_at = ? WHERE id = ? AND returned_at IS NULL"
    params: list = [date.today().isoformat(), loan_id]
    if user_id is not None:
        query += " AND user_id = ?"
        params.append(user_id)
    cursor = conn.execute(query, tuple(params))
    conn.commit()
    return cursor.rowcount > 0


def update_book_fields(
    conn: sqlite3.Connection, book_id: int, changes: dict
) -> None:
    """Apply a partial update using only known column names."""
    if not changes:
        return
    assignments = ", ".join(f"{field} = ?" for field in changes)
    conn.execute(
        f"UPDATE books SET {assignments} WHERE id = ?",
        (*changes.values(), book_id),
    )
    conn.commit()


def delete_loan(
    conn: sqlite3.Connection, loan_id: int, user_id: Optional[int] = None
) -> bool:
    """Remove a loan record; only its owner may do so."""
    query = "DELETE FROM loans WHERE id = ?"
    params: list = [loan_id]
    if user_id is not None:
        query += " AND user_id = ?"
        params.append(user_id)
    cursor = conn.execute(query, tuple(params))
    conn.commit()
    return cursor.rowcount > 0


def loan_status(loan: dict) -> str:
    """Return 'returned', 'overdue' or 'active' for a loan."""
    if loan["returned_at"]:
        return "returned"
    if loan["due_date"] < date.today().isoformat():
        return "overdue"
    return "active"


def create_user(conn: sqlite3.Connection, username: str, password_hash: str) -> int:
    """Insert a user and return its id."""
    cursor = conn.execute(
        "INSERT INTO users (username, password_hash) VALUES (?, ?)",
        (username, password_hash),
    )
    conn.commit()
    return int(cursor.lastrowid)


def get_user_by_username(
    conn: sqlite3.Connection, username: str
) -> Optional[dict]:
    """Return a user by username, or None."""
    row = conn.execute(
        "SELECT id, username, password_hash FROM users WHERE username = ?",
        (username,),
    ).fetchone()
    return dict(row) if row is not None else None


def get_user_by_id(conn: sqlite3.Connection, user_id: int) -> Optional[dict]:
    """Return a user by id, or None."""
    row = conn.execute(
        "SELECT id, username FROM users WHERE id = ?", (user_id,)
    ).fetchone()
    return dict(row) if row is not None else None
