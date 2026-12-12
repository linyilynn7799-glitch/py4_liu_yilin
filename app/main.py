"""FastAPI application and page routes."""

import sqlite3
from contextlib import asynccontextmanager
from datetime import date
from pathlib import Path
from typing import Optional

from fastapi import Depends, FastAPI, Form, HTTPException, Request
from fastapi.responses import RedirectResponse
from fastapi.staticfiles import StaticFiles

from . import auth, db, repository
from .api import router as api_router
from .auth_views import router as auth_router
from .templating import templates

BASE_DIR = Path(__file__).resolve().parent


@asynccontextmanager
async def lifespan(app: FastAPI):
    db.init_db()
    yield


app = FastAPI(title="Library Service", lifespan=lifespan)
app.include_router(api_router)
app.include_router(auth_router)
app.mount("/static", StaticFiles(directory=BASE_DIR / "static"), name="static")


PUBLIC_PATHS = {"/login", "/register", "/docs", "/redoc", "/openapi.json", "/favicon.ico"}


@app.middleware("http")
async def attach_current_user(request: Request, call_next):
    """Expose the current user and require login for protected pages.

    API requests are left to the router-level dependency, which returns 401,
    while protected HTML pages redirect to /login with a next parameter.
    """
    path = request.url.path
    if path.startswith("/static"):
        return await call_next(request)
    conn = db.connect()
    try:
        request.state.user = auth.user_from_token(
            request.cookies.get(auth.COOKIE_NAME), conn
        )
    finally:
        conn.close()
    if request.state.user is None and not path.startswith("/api"):
        if path not in PUBLIC_PATHS:
            return RedirectResponse(
                auth.login_redirect(path, request.url.query), status_code=303
            )
    return await call_next(request)


def parse_year(value: str) -> Optional[int]:
    """Convert an optional form year into an integer."""
    text = value.strip()
    return int(text) if text.isdigit() else None


def parse_due_date(value: str) -> Optional[str]:
    """Validate a due date and return it in ISO format."""
    try:
        due = date.fromisoformat(value)
    except ValueError:
        return None
    if due < date.today():
        return None
    return due.isoformat()


@app.get("/")
def index(
    request: Request,
    status: str = "all",
    q: str = "",
    conn: sqlite3.Connection = Depends(db.get_db),
):
    books = repository.list_books(conn, status=status, query=q)
    return templates.TemplateResponse(
        request, "index.html", {"books": books, "status": status, "q": q}
    )


@app.get("/books/new")
def new_book(request: Request):
    return templates.TemplateResponse(
        request, "book_form.html", {"book": None, "error": None}
    )


@app.post("/books/new")
def create_book(
    request: Request,
    title: str = Form(...),
    author: str = Form(...),
    year: str = Form(""),
    conn: sqlite3.Connection = Depends(db.get_db),
):
    title, author = title.strip(), author.strip()
    if not title or not author:
        return templates.TemplateResponse(
            request,
            "book_form.html",
            {
                "book": {"title": title, "author": author, "year": year},
                "error": "Title and author are required.",
            },
            status_code=400,
        )
    repository.create_book(conn, title, author, parse_year(year))
    return RedirectResponse("/", status_code=303)


@app.get("/books/{book_id}")
def book_detail(
    request: Request,
    book_id: int,
    conn: sqlite3.Connection = Depends(db.get_db),
):
    book = repository.get_book(conn, book_id)
    if book is None:
        raise HTTPException(status_code=404, detail="Book not found")
    loans = repository.list_loans(conn, book_id, request.state.user["id"])
    return templates.TemplateResponse(
        request,
        "detail.html",
        {"book": book, "loans": loans, "today": date.today().isoformat()},
    )


@app.get("/books/{book_id}/edit")
def edit_book(
    request: Request,
    book_id: int,
    conn: sqlite3.Connection = Depends(db.get_db),
):
    book = repository.get_book(conn, book_id)
    if book is None:
        raise HTTPException(status_code=404, detail="Book not found")
    return templates.TemplateResponse(
        request, "book_form.html", {"book": book, "error": None}
    )


@app.post("/books/{book_id}/edit")
def update_book(
    request: Request,
    book_id: int,
    title: str = Form(...),
    author: str = Form(...),
    year: str = Form(""),
    conn: sqlite3.Connection = Depends(db.get_db),
):
    if repository.get_book(conn, book_id) is None:
        raise HTTPException(status_code=404, detail="Book not found")
    title, author = title.strip(), author.strip()
    if not title or not author:
        return templates.TemplateResponse(
            request,
            "book_form.html",
            {
                "book": {"id": book_id, "title": title, "author": author, "year": year},
                "error": "Title and author are required.",
            },
            status_code=400,
        )
    repository.update_book(conn, book_id, title, author, parse_year(year))
    return RedirectResponse(f"/books/{book_id}", status_code=303)


@app.post("/books/{book_id}/delete")
def delete_book(
    book_id: int, conn: sqlite3.Connection = Depends(db.get_db)
):
    if repository.get_book(conn, book_id) is None:
        raise HTTPException(status_code=404, detail="Book not found")
    repository.delete_book(conn, book_id)
    return RedirectResponse("/", status_code=303)


@app.get("/books/{book_id}/borrow")
def borrow_form(
    request: Request,
    book_id: int,
    conn: sqlite3.Connection = Depends(db.get_db),
):
    book = repository.get_book(conn, book_id)
    if book is None:
        raise HTTPException(status_code=404, detail="Book not found")
    return templates.TemplateResponse(
        request,
        "borrow.html",
        {
            "book": book,
            "error": None,
            "default_due": date.today().isoformat(),
        },
    )


@app.post("/books/{book_id}/borrow")
def borrow_book(
    request: Request,
    book_id: int,
    borrower: str = Form(...),
    due_date: str = Form(...),
    conn: sqlite3.Connection = Depends(db.get_db),
):
    book = repository.get_book(conn, book_id)
    if book is None:
        raise HTTPException(status_code=404, detail="Book not found")
    due = parse_due_date(due_date)
    error = None
    if book["status"] != "available":
        error = "This book is already on loan."
    elif not borrower.strip():
        error = "Borrower name is required."
    elif due is None:
        error = "Due date must be today or later."
    if error:
        return templates.TemplateResponse(
            request,
            "borrow.html",
            {
                "book": book,
                "error": error,
                "default_due": due_date,
                "borrower": borrower,
            },
            status_code=400,
        )
    repository.borrow_book(conn, book_id, borrower, due, request.state.user["id"])
    return RedirectResponse(f"/books/{book_id}", status_code=303)


@app.post("/loans/{loan_id}/return")
def return_loan(
    request: Request,
    loan_id: int,
    conn: sqlite3.Connection = Depends(db.get_db),
):
    loan = repository.get_loan(conn, loan_id, request.state.user["id"])
    if loan is None:
        raise HTTPException(status_code=404, detail="Loan not found")
    repository.return_loan(conn, loan_id, request.state.user["id"])
    return RedirectResponse(f"/books/{loan['book_id']}", status_code=303)


@app.get("/loans")
def loans_page(
    request: Request, conn: sqlite3.Connection = Depends(db.get_db)
):
    return templates.TemplateResponse(
        request,
        "loans.html",
        {
            "loans": repository.list_loans(conn, user_id=request.state.user["id"]),
            "today": date.today().isoformat(),
        },
    )
