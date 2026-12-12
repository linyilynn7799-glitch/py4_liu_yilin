"""Tests for book pages, filtering and the loan workflow."""

from datetime import date, timedelta

import pytest
from fastapi.testclient import TestClient

from app import db
from app.main import app

FUTURE = (date.today() + timedelta(days=7)).isoformat()


@pytest.fixture()
def client():
    with TestClient(app, follow_redirects=False) as test_client:
        test_client.post(
            "/register", data={"username": "pageuser", "password": "password123"}
        )
        yield test_client


def find_book_id(title: str) -> int:
    conn = db.connect()
    try:
        row = conn.execute("SELECT id FROM books WHERE title = ?", (title,)).fetchone()
        assert row is not None
        return int(row["id"])
    finally:
        conn.close()


def find_loan_id(book_id: int) -> int:
    conn = db.connect()
    try:
        row = conn.execute(
            "SELECT id FROM loans WHERE book_id = ?", (book_id,)
        ).fetchone()
        assert row is not None
        return int(row["id"])
    finally:
        conn.close()


def test_create_book(client):
    response = client.post(
        "/books/new",
        data={"title": "Test Book", "author": "Someone", "year": "2020"},
    )
    assert response.status_code == 303
    assert response.headers["location"] == "/"
    assert "Test Book" in client.get("/").text


def test_create_book_requires_title_and_author(client):
    response = client.post(
        "/books/new", data={"title": "  ", "author": "Someone", "year": ""}
    )
    assert response.status_code == 400
    assert "required" in response.text


def test_edit_book(client):
    client.post(
        "/books/new",
        data={"title": "Old Title", "author": "Someone", "year": "2001"},
    )
    book_id = find_book_id("Old Title")
    response = client.post(
        f"/books/{book_id}/edit",
        data={"title": "Renamed Book", "author": "Someone Else", "year": "2002"},
    )
    assert response.status_code == 303
    detail = client.get(f"/books/{book_id}").text
    assert "Renamed Book" in detail
    assert "Someone Else" in detail


def test_delete_book_cascades_loans(client):
    client.post(
        "/books/new", data={"title": "Doomed", "author": "Someone", "year": ""}
    )
    book_id = find_book_id("Doomed")
    client.post(
        f"/books/{book_id}/borrow", data={"borrower": "Alice", "due_date": FUTURE}
    )
    assert find_loan_id(book_id)

    response = client.post(f"/books/{book_id}/delete")
    assert response.status_code == 303
    conn = db.connect()
    try:
        assert conn.execute("SELECT COUNT(*) FROM loans").fetchone()[0] == 0
        assert conn.execute("SELECT COUNT(*) FROM books WHERE id = ?", (book_id,)).fetchone()[0] == 0
    finally:
        conn.close()


def test_borrow_and_return(client):
    book_id = find_book_id("Clean Code")
    response = client.post(
        f"/books/{book_id}/borrow", data={"borrower": "Alice", "due_date": FUTURE}
    )
    assert response.status_code == 303
    detail = client.get(f"/books/{book_id}").text
    assert "Alice" in detail
    assert "on loan" in detail

    loan_id = find_loan_id(book_id)
    response = client.post(f"/loans/{loan_id}/return")
    assert response.status_code == 303
    assert "available" in client.get(f"/books/{book_id}").text


def test_filter_by_status(client):
    book_id = find_book_id("Clean Code")
    client.post(
        f"/books/{book_id}/borrow", data={"borrower": "Alice", "due_date": FUTURE}
    )
    response = client.get("/", params={"status": "on loan"})
    assert "Clean Code" in response.text
    assert "Python Crash Course" not in response.text


def test_search_by_title(client):
    response = client.get("/", params={"q": "python"})
    assert "Python Crash Course" in response.text
    assert "Clean Code" not in response.text


def test_borrow_rejects_second_loan(client):
    book_id = find_book_id("Clean Code")
    client.post(
        f"/books/{book_id}/borrow", data={"borrower": "Alice", "due_date": FUTURE}
    )
    response = client.post(
        f"/books/{book_id}/borrow", data={"borrower": "Bob", "due_date": FUTURE}
    )
    assert response.status_code == 400
    assert "already on loan" in response.text


def test_missing_book_returns_404(client):
    assert client.get("/books/9999").status_code == 404


def test_delete_missing_book_returns_404(client):
    assert client.post("/books/9999/delete").status_code == 404
