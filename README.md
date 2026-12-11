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
- JSON API at `/api/books` and `/api/loans` with GET, POST, PATCH and DELETE,
  returning 200, 201, 204, 404 and 422; interactive documentation at `/docs`
- Registration, login and logout pages with PBKDF2 password hashes and a signed
  session cookie; the signing key is read from `SESSION_SECRET_KEY`
- 29 pytest tests using a temporary database
