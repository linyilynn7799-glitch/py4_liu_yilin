"""Tests for login enforcement, post-login redirects and per-user loan data."""

from datetime import date, timedelta
from urllib.parse import quote

import pytest
from fastapi.testclient import TestClient

from app import auth, db
from app.main import app

FUTURE = (date.today() + timedelta(days=7)).isoformat()
PASSWORD = "password123"


@pytest.fixture()
def client():
    with TestClient(app, follow_redirects=False) as test_client:
        yield test_client


def sign_up(client, username: str) -> None:
    """Create and sign in a user."""
    response = client.post(
        "/register", data={"username": username, "password": PASSWORD}
    )
    assert response.status_code == 303


def clean_code_id() -> int:
    conn = db.connect()
    try:
        row = conn.execute("SELECT id FROM books WHERE title = ?", ("Clean Code",)).fetchone()
        assert row is not None
        return int(row["id"])
    finally:
        conn.close()


def test_protected_page_redirects_to_login(client):
    response = client.get("/")
    assert response.status_code == 303
    assert response.headers["location"] == "/login?next=" + quote("/", safe="")


def test_protected_page_keeps_query_in_next(client):
    response = client.get("/", params={"status": "available"})
    assert response.status_code == 303
    assert quote("?status=available", safe="") in response.headers["location"]


def test_public_pages_remain_available(client):
    for path in ("/login", "/register", "/docs", "/openapi.json"):
        assert client.get(path).status_code == 200


def test_api_requires_login(client):
    assert client.get("/api/books").status_code == 401
    assert client.get("/api/loans").status_code == 401
    assert client.post("/api/books", json={"title": "X", "author": "Y"}).status_code == 401
    assert client.get("/api/books").json()["detail"] == "Not authenticated"


def test_login_redirects_to_next(client):
    sign_up(client, "alice")
    response = client.post(
        "/login",
        data={"username": "alice", "password": PASSWORD, "next": "/loans"},
    )
    assert response.status_code == 303
    assert response.headers["location"] == "/loans"


def test_login_ignores_external_next(client):
    sign_up(client, "alice")
    response = client.post(
        "/login",
        data={
            "username": "alice",
            "password": PASSWORD,
            "next": "https://example.com",
        },
    )
    assert response.status_code == 303
    assert response.headers["location"] == "/"


def test_loan_is_visible_only_to_its_owner(client):
    sign_up(client, "alice")
    book_id = clean_code_id()
    created = client.post(
        "/api/loans",
        json={"book_id": book_id, "due_date": FUTURE},
    )
    assert created.status_code == 201
    loan_id = created.json()["id"]
    assert loan_id in [loan["id"] for loan in client.get("/api/loans").json()]
    assert "alice" in client.get("/loans").text

    client.cookies.clear()
    sign_up(client, "bob")
    assert client.get("/api/loans").json() == []
    assert "alice" not in client.get("/loans").text
    assert "alice" not in client.get(f"/books/{book_id}").text
    assert client.get(f"/api/loans/{loan_id}").status_code == 404


def test_other_user_cannot_return_or_delete_loan(client):
    sign_up(client, "alice")
    book_id = clean_code_id()
    created = client.post(
        "/api/loans",
        json={"book_id": book_id, "due_date": FUTURE},
    )
    assert created.status_code == 201
    loan_id = created.json()["id"]

    client.cookies.clear()
    sign_up(client, "bob")
    assert client.patch(f"/api/loans/{loan_id}/return").status_code == 404
    assert client.delete(f"/api/loans/{loan_id}").status_code == 404
    assert client.post(f"/loans/{loan_id}/return").status_code == 404


def test_duplicate_registration_is_rejected(client):
    sign_up(client, "alice")
    client.cookies.clear()
    response = client.post(
        "/register", data={"username": "alice", "password": PASSWORD}
    )
    assert response.status_code == 400
    assert "already taken" in response.text


def test_api_401_header_names_auth_method(client):
    response = client.get("/api/books")
    assert response.status_code == 401
    assert response.headers["www-authenticate"] == "Session"


def test_borrower_is_taken_from_login_not_page_form(client):
    """A forged borrower field in the page form must be ignored."""
    sign_up(client, "alice")
    book_id = clean_code_id()
    response = client.post(
        f"/books/{book_id}/borrow",
        data={"borrower": "Someone Else", "due_date": FUTURE},
    )
    assert response.status_code == 303
    conn = db.connect()
    try:
        row = conn.execute(
            "SELECT borrower FROM loans WHERE book_id = ?", (book_id,)
        ).fetchone()
        assert row["borrower"] == "alice"
    finally:
        conn.close()


def test_borrower_is_taken_from_login_not_api_payload(client):
    """A borrower key in the API payload must not override the logged-in user."""
    sign_up(client, "alice")
    book_id = clean_code_id()
    created = client.post(
        "/api/loans",
        json={
            "book_id": book_id,
            "borrower": "Someone Else",
            "due_date": FUTURE,
        },
    )
    assert created.status_code == 201
    assert created.json()["borrower"] == "alice"


def test_borrow_form_shows_readonly_borrower(client):
    """The borrow page displays the account name with no editable input."""
    sign_up(client, "alice")
    book_id = clean_code_id()
    page = client.get(f"/books/{book_id}/borrow").text
    assert "alice" in page
    assert 'name="borrower"' not in page
