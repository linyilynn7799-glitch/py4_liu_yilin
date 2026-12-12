"""JSON API routes mounted under /api."""

import sqlite3
from datetime import date
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Response, status

from . import db, repository
from .auth import get_current_user
from .schemas import BookCreate, BookUpdate, LoanCreate

router = APIRouter(
    prefix="/api", tags=["library"], dependencies=[Depends(get_current_user)]
)


@router.get("/books", status_code=status.HTTP_200_OK)
def api_list_books(conn: sqlite3.Connection = Depends(db.get_db)):
    return repository.list_books(conn)


@router.get("/books/{book_id}")
def api_get_book(
    book_id: int, conn: sqlite3.Connection = Depends(db.get_db)
):
    book = repository.get_book(conn, book_id)
    if book is None:
        raise HTTPException(status_code=404, detail="Book not found")
    return book


@router.post("/books", status_code=status.HTTP_201_CREATED)
def api_create_book(
    payload: BookCreate, conn: sqlite3.Connection = Depends(db.get_db)
):
    book_id = repository.create_book(
        conn, payload.title, payload.author, payload.year
    )
    return repository.get_book(conn, book_id)


@router.patch("/books/{book_id}")
def api_update_book(
    book_id: int,
    payload: BookUpdate,
    conn: sqlite3.Connection = Depends(db.get_db),
):
    if repository.get_book(conn, book_id) is None:
        raise HTTPException(status_code=404, detail="Book not found")
    repository.update_book_fields(conn, book_id, payload.model_dump(exclude_unset=True))
    return repository.get_book(conn, book_id)


@router.delete("/books/{book_id}", status_code=status.HTTP_204_NO_CONTENT)
def api_delete_book(
    book_id: int, conn: sqlite3.Connection = Depends(db.get_db)
):
    if repository.get_book(conn, book_id) is None:
        raise HTTPException(status_code=404, detail="Book not found")
    repository.delete_book(conn, book_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get("/loans", status_code=status.HTTP_200_OK)
def api_list_loans(
    book_id: Optional[int] = None,
    conn: sqlite3.Connection = Depends(db.get_db),
    user: dict = Depends(get_current_user),
):
    loans = repository.list_loans(conn, book_id, user["id"])
    return [loan | {"status": repository.loan_status(loan)} for loan in loans]


@router.get("/loans/{loan_id}")
def api_get_loan(
    loan_id: int,
    conn: sqlite3.Connection = Depends(db.get_db),
    user: dict = Depends(get_current_user),
):
    loan = repository.get_loan(conn, loan_id, user["id"])
    if loan is None:
        raise HTTPException(status_code=404, detail="Loan not found")
    return loan | {"status": repository.loan_status(loan)}


@router.post("/loans", status_code=status.HTTP_201_CREATED)
def api_borrow_book(
    payload: LoanCreate,
    conn: sqlite3.Connection = Depends(db.get_db),
    user: dict = Depends(get_current_user),
):
    book = repository.get_book(conn, payload.book_id)
    if book is None:
        raise HTTPException(status_code=404, detail="Book not found")
    if book["status"] != "available":
        raise HTTPException(status_code=422, detail="Book is already on loan")
    if payload.due_date < date.today():
        raise HTTPException(status_code=422, detail="Due date must be today or later")
    loan_id = repository.borrow_book(
        conn,
        payload.book_id,
        payload.borrower,
        payload.due_date.isoformat(),
        user["id"],
    )
    return repository.get_loan(conn, loan_id, user["id"]) | {"status": "active"}


@router.patch("/loans/{loan_id}/return")
def api_return_loan(
    loan_id: int,
    conn: sqlite3.Connection = Depends(db.get_db),
    user: dict = Depends(get_current_user),
):
    loan = repository.get_loan(conn, loan_id, user["id"])
    if loan is None:
        raise HTTPException(status_code=404, detail="Loan not found")
    repository.return_loan(conn, loan_id, user["id"])
    return repository.get_loan(conn, loan_id, user["id"]) | {"status": "returned"}


@router.delete("/loans/{loan_id}", status_code=status.HTTP_204_NO_CONTENT)
def api_delete_loan(
    loan_id: int,
    conn: sqlite3.Connection = Depends(db.get_db),
    user: dict = Depends(get_current_user),
):
    if repository.get_loan(conn, loan_id, user["id"]) is None:
        raise HTTPException(status_code=404, detail="Loan not found")
    repository.delete_loan(conn, loan_id, user["id"])
    return Response(status_code=status.HTTP_204_NO_CONTENT)
