"""Request models for the JSON API."""

from datetime import date
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field


class BookCreate(BaseModel):
    """Fields required to create a book."""

    model_config = ConfigDict(str_strip_whitespace=True)

    title: str = Field(min_length=1, max_length=200)
    author: str = Field(min_length=1, max_length=200)
    year: Optional[int] = Field(default=None, ge=0, le=2100)


class BookUpdate(BaseModel):
    """Fields that may be changed on a book."""

    model_config = ConfigDict(str_strip_whitespace=True)

    title: Optional[str] = Field(default=None, min_length=1, max_length=200)
    author: Optional[str] = Field(default=None, min_length=1, max_length=200)
    year: Optional[int] = Field(default=None, ge=0, le=2100)


class LoanCreate(BaseModel):
    """Fields required to borrow a book."""

    model_config = ConfigDict(str_strip_whitespace=True)

    book_id: int = Field(gt=0)
    borrower: str = Field(min_length=1, max_length=200)
    due_date: date
