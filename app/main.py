"""FastAPI application and page routes."""

import sqlite3
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import Depends, FastAPI, Request
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from . import db
from .models import book_status

BASE_DIR = Path(__file__).resolve().parent


@asynccontextmanager
async def lifespan(app: FastAPI):
    db.init_db()
    yield


app = FastAPI(title="Library Service", lifespan=lifespan)
app.mount("/static", StaticFiles(directory=BASE_DIR / "static"), name="static")
templates = Jinja2Templates(directory=str(BASE_DIR / "templates"))


@app.get("/")
def index(request: Request, conn: sqlite3.Connection = Depends(db.get_db)):
    rows = conn.execute(
        "SELECT id, title, author, year FROM books ORDER BY id"
    ).fetchall()
    books = [dict(row) | {"status": book_status(row["id"], conn)} for row in rows]
    return templates.TemplateResponse(request, "index.html", {"books": books})
