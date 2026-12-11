"""Test configuration: keep tests away from the working database."""

import os
import secrets
import tempfile
from pathlib import Path

import pytest

TEST_DB = Path(tempfile.gettempdir()) / "py4_library_test.db"
if TEST_DB.exists():
    TEST_DB.unlink()
os.environ["LIBRARY_DB_PATH"] = str(TEST_DB)
os.environ["SESSION_SECRET_KEY"] = secrets.token_hex(32)


@pytest.fixture(autouse=True)
def clean_test_db():
    """Give every test a fresh database with only the demo books."""
    if TEST_DB.exists():
        TEST_DB.unlink()
    yield
