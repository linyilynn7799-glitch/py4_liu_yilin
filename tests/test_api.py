"""Tests for the JSON API and generated documentation."""

from datetime import date, timedelta

import pytest
from fastapi.testclient import TestClient

from app import db
from app.main import app

FUTURE = (date.today() + timedelta(days=7)).isoformat()


@pytest.fixture()
def client():
    with TestClient(app) as test_client:
        test_client.post(
            "/register", data={"username": "apiuser", "password": "password123"}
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


def test_docs_and_openapi_are_available(client):
    assert client.get("/docs").status_code == 200
    schema = client.get("/openapi.json").json()
    assert "/api/books" in schema["paths"]
    assert "/api/loans" in schema["paths"]


def test_api_list_books(client):
    response = client.get("/api/books")
    assert response.status_code == 200
    data = response.json()
    assert len(data) == 4
    assert data[0]["title"] == "Clean Code"
    assert "status" in data[0]


def test_api_get_book_not_found(client):
    response = client.get("/api/books/9999")
    assert response.status_code == 404
    assert response.json()["detail"] == "Book not found"


def test_api_create_book_returns_201(client):
    response = client.post(
        "/api/books", json={"title": "API Book", "author": "Writer", "year": 2024}
    )
    assert response.status_code == 201
    data = response.json()
    assert data["title"] == "API Book"
    assert data["id"] > 0


def test_api_create_book_rejects_empty_title(client):
    response = client.post("/api/books", json={"title": "", "author": "Writer"})
    assert response.status_code == 422


def test_api_patch_book(client):
    book_id = find_book_id("Clean Code")
    response = client.patch(
        f"/api/books/{book_id}", json={"title": "Clean Code Revised"}
    )
    assert response.status_code == 200
    assert response.json()["title"] == "Clean Code Revised"


def test_api_delete_book_returns_204(client):
    book_id = find_book_id("Clean Code")
    response = client.delete(f"/api/books/{book_id}")
    assert response.status_code == 204
    assert response.content == b""
    assert client.get(f"/api/books/{book_id}").status_code == 404


def test_api_borrow_and_return(client):
    book_id = find_book_id("Clean Code")
    response = client.post(
        "/api/loans",
        json={"book_id": book_id, "borrower": "Alice", "due_date": FUTURE},
    )
    assert response.status_code == 201
    loan = response.json()
    assert loan["status"] == "active"

    response = client.patch(f"/api/loans/{loan['id']}/return")
    assert response.status_code == 200
    assert response.json()["status"] == "returned"


def test_api_rejects_invalid_due_date(client):
    book_id = find_book_id("Clean Code")
    response = client.post(
        "/api/loans",
        json={"book_id": book_id, "borrower": "Alice", "due_date": "not-a-date"},
    )
    assert response.status_code == 422


def test_api_delete_loan_returns_204(client):
    book_id = find_book_id("Clean Code")
    created = client.post(
        "/api/loans",
        json={"book_id": book_id, "borrower": "Alice", "due_date": FUTURE},
    ).json()
    response = client.delete(f"/api/loans/{created['id']}")
    assert response.status_code == 204
    assert client.get(f"/api/loans/{created['id']}").status_code == 404
