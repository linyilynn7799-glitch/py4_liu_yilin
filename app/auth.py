"""Password hashing and signed session cookies."""

import hashlib
import hmac
import os
import secrets
import sqlite3
from typing import Optional
from urllib.parse import quote

from fastapi import Depends, HTTPException, Request, status

from . import db, repository

ALGORITHM = "pbkdf2_sha256"
ITERATIONS = 200_000
COOKIE_NAME = "library_session"


def hash_password(password: str) -> str:
    """Hash a password with a random salt."""
    salt = secrets.token_bytes(16)
    digest = hashlib.pbkdf2_hmac(
        "sha256", password.encode("utf-8"), salt, ITERATIONS
    )
    return f"{ALGORITHM}${ITERATIONS}${salt.hex()}${digest.hex()}"


def verify_password(password: str, stored: str) -> bool:
    """Check a password against a stored hash in constant time."""
    try:
        algorithm, iterations, salt_hex, digest_hex = stored.split("$")
        if algorithm != ALGORITHM:
            return False
        digest = hashlib.pbkdf2_hmac(
            "sha256",
            password.encode("utf-8"),
            bytes.fromhex(salt_hex),
            int(iterations),
        )
        return hmac.compare_digest(digest.hex(), digest_hex)
    except (ValueError, TypeError):
        return False


def get_session_key() -> str:
    """Read the signing key from the environment."""
    key = os.getenv("SESSION_SECRET_KEY")
    if not key:
        raise RuntimeError("SESSION_SECRET_KEY environment variable is required")
    return key


def sign_session(username: str) -> str:
    """Create a signed cookie value for a username."""
    signature = hmac.new(
        get_session_key().encode("utf-8"),
        username.encode("utf-8"),
        hashlib.sha256,
    )
    return f"{username}.{signature.hexdigest()}"


def read_session(token: Optional[str]) -> Optional[str]:
    """Return the username from a valid cookie, otherwise None."""
    if not token or "." not in token:
        return None
    username, signature = token.rsplit(".", 1)
    expected = hmac.new(
        get_session_key().encode("utf-8"),
        username.encode("utf-8"),
        hashlib.sha256,
    )
    if hmac.compare_digest(signature, expected.hexdigest()):
        return username
    return None


def user_from_token(
    token: Optional[str], conn: sqlite3.Connection
) -> Optional[dict]:
    """Look up the user identified by a signed session cookie."""
    username = read_session(token)
    if username is None:
        return None
    return repository.get_user_by_username(conn, username)


def get_current_user(
    request: Request, conn: sqlite3.Connection = Depends(db.get_db)
) -> dict:
    """FastAPI dependency: return the signed-in user or raise 401."""
    user = user_from_token(request.cookies.get(COOKIE_NAME), conn)
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Not authenticated",
            headers={"WWW-Authenticate": "Session"},
        )
    return user


def login_redirect(path: str, query: str = "") -> str:
    """Build the login URL including the page the user wanted to visit."""
    target = path + (f"?{query}" if query else "")
    return f"/login?next={quote(target, safe='')}"


def safe_next(target: str) -> str:
    """Only allow local absolute paths as post-login redirects."""
    if target.startswith("/") and not target.startswith("//"):
        return target
    return "/"
