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
- Login is required for all HTML pages: anonymous visitors are redirected to
  `/login?next=...` and returned to the page they requested after signing in;
  `/login`, `/register`, `/docs` and `/static/*` stay public
- Every `/api` endpoint requires the same signed session cookie and returns
  `401` with `WWW-Authenticate: Session` when the visitor is not logged in
- Loans are private to their owner: a user only lists, views, returns and
  deletes their own loans, and another user's loan returns `404`. The book
  catalogue itself is shared between users so the catalogue CRUD stays usable
- 39 pytest tests using a temporary database

## Authentication

The service uses a **signed session cookie** named `library_session`. Sign in
through `/login` (or create an account at `/register`) to obtain it; the browser
then sends the cookie automatically on subsequent page and API requests. The
cookie is signed with `SESSION_SECRET_KEY`, which must be set as an environment
variable. For `/api`, requests without a valid session return `401` with
`WWW-Authenticate: Session`, so `/docs` "Try it out" calls work once you are
signed in from the same browser.
