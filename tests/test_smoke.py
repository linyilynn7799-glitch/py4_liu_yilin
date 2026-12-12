"""Smoke tests for the initial project skeleton."""

import pytest
from fastapi.testclient import TestClient

from app.main import app


@pytest.fixture()
def client():
    with TestClient(app, follow_redirects=False) as test_client:
        yield test_client


def test_index_returns_demo_books(client):
    client.post("/register", data={"username": "smokeuser", "password": "password123"})
    response = client.get("/")
    assert response.status_code == 200
    assert "Clean Code" in response.text


def test_docs_is_available(client):
    response = client.get("/docs")
    assert response.status_code == 200
