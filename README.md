# Course "Python in Industrial Environment"

## Lab #4

**Author:** liu_yilin

**Instructor:** Kiryl Atrokhau

**Topic:** Library

**Level:** excellent (in progress)

**Application:** TBD

**Repository:** TBD

## What is implemented

- FastAPI application with Jinja2 templates and SQLite storage
- Database layer that creates tables and demo books at startup
- Book catalogue with status badges, status filtering and text search
- Book creation, editing and deleting pages with form validation
- Loan workflow: borrow a book, return a loan and view loan history
- Deleting a book removes its loans through a cascading foreign key
- Signed session and password hashing helpers
- 12 pytest tests using a temporary database

## Running on your computer

```bash
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```

Open http://127.0.0.1:8000/ and http://127.0.0.1:8000/docs.

Set `SESSION_SECRET_KEY` in the environment before using accounts.

## Deployment

TBD
