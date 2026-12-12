"""Registration, login and logout pages."""

import sqlite3

from fastapi import APIRouter, Depends, Form, Request
from fastapi.responses import RedirectResponse

from . import auth, db, repository
from .templating import templates

router = APIRouter()


@router.get("/register")
def register_form(request: Request):
    return templates.TemplateResponse(request, "register.html", {"error": None})


@router.post("/register")
def register(
    request: Request,
    username: str = Form(...),
    password: str = Form(...),
    conn: sqlite3.Connection = Depends(db.get_db),
):
    username = username.strip()
    error = None
    if len(username) < 3:
        error = "Username must be at least 3 characters."
    elif len(password) < 8:
        error = "Password must be at least 8 characters."
    elif repository.get_user_by_username(conn, username) is not None:
        error = "Username is already taken."
    if error:
        return templates.TemplateResponse(
            request,
            "register.html",
            {"error": error, "username": username},
            status_code=400,
        )
    repository.create_user(conn, username, auth.hash_password(password))
    response = RedirectResponse("/", status_code=303)
    response.set_cookie(
        auth.COOKIE_NAME,
        auth.sign_session(username),
        httponly=True,
        samesite="lax",
    )
    return response


@router.get("/login")
def login_form(request: Request, next: str = ""):
    return templates.TemplateResponse(
        request, "login.html", {"error": None, "next": auth.safe_next(next)}
    )


@router.post("/login")
def login(
    request: Request,
    username: str = Form(...),
    password: str = Form(...),
    next: str = Form(""),
    conn: sqlite3.Connection = Depends(db.get_db),
):
    user = repository.get_user_by_username(conn, username.strip())
    if user is None or not auth.verify_password(password, user["password_hash"]):
        return templates.TemplateResponse(
            request,
            "login.html",
            {
                "error": "Wrong username or password.",
                "username": username,
                "next": auth.safe_next(next),
            },
            status_code=400,
        )
    response = RedirectResponse(auth.safe_next(next), status_code=303)
    response.set_cookie(
        auth.COOKIE_NAME,
        auth.sign_session(user["username"]),
        httponly=True,
        samesite="lax",
    )
    return response


@router.post("/logout")
def logout():
    response = RedirectResponse("/", status_code=303)
    response.delete_cookie(auth.COOKIE_NAME)
    return response
