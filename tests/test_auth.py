"""Tests for registration, login and logout pages."""

import pytest
from fastapi.testclient import TestClient

from app import auth, db
from app.main import app


@pytest.fixture()
def client():
    with TestClient(app, follow_redirects=False) as test_client:
        yield test_client


def stored_user(username: str) -> dict:
    conn = db.connect()
    try:
        row = conn.execute(
            "SELECT id, username, password_hash FROM users WHERE username = ?",
            (username,),
        ).fetchone()
        assert row is not None
        return dict(row)
    finally:
        conn.close()


def test_register_page_is_available(client):
    response = client.get("/register")
    assert response.status_code == 200
    assert "Create an account" in response.text


def test_register_creates_user_with_hash(client):
    response = client.post(
        "/register", data={"username": "alice", "password": "password123"}
    )
    assert response.status_code == 303
    user = stored_user("alice")
    assert user["password_hash"] != "password123"
    assert user["password_hash"].startswith("pbkdf2_sha256$")


def test_register_rejects_taken_username(client):
    client.post("/register", data={"username": "alice", "password": "password123"})
    response = client.post(
        "/register", data={"username": "alice", "password": "password123"}
    )
    assert response.status_code == 400
    assert "already taken" in response.text


def test_register_rejects_short_password(client):
    response = client.post(
        "/register", data={"username": "alice", "password": "short"}
    )
    assert response.status_code == 400
    assert "at least 8" in response.text


def test_login_rejects_wrong_password(client):
    client.post("/register", data={"username": "alice", "password": "password123"})
    response = client.post(
        "/login", data={"username": "alice", "password": "wrongpass"}
    )
    assert response.status_code == 400
    assert "Wrong username or password" in response.text


def test_login_sets_session_cookie(client):
    client.post("/register", data={"username": "alice", "password": "password123"})
    response = client.post(
        "/login", data={"username": "alice", "password": "password123"}
    )
    assert response.status_code == 303
    assert auth.COOKIE_NAME in client.cookies
    page = client.get("/").text
    assert "alice" in page
    assert "Log out" in page


def test_logout_clears_session_cookie(client):
    client.post("/register", data={"username": "alice", "password": "password123"})
    client.post("/login", data={"username": "alice", "password": "password123"})
    response = client.post("/logout")
    assert response.status_code == 303
    assert auth.COOKIE_NAME not in client.cookies
    page = client.get("/")
    assert page.status_code == 303
    assert "/login?next=" in page.headers["location"]
