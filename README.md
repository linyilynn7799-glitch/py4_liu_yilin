# Course "Python in Industrial Environment"

## Lab #4

**Author:** liu_yilin

**Instructor:** Kiryl Atrokhau

**Topic:** Library

**Level:** excellent

**Application:** https://py4-liu-yilin.onrender.com

**Repository:** https://github.com/linyilynn7799-glitch/py4_liu_yilin

## What is implemented

- FastAPI application with Jinja2 templates and SQLite storage
- Database layer that creates tables and demo books at startup
- Book catalogue with status badges, status filtering and text search
- Book creation, editing and deleting pages with form validation
- Loan workflow: borrow a book, return a loan and view loan history; the
  borrower is always the signed-in account and cannot be changed or forged
  through the page form or the API payload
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
- 42 pytest tests using a temporary database

## Running on your computer

```bash
python -m venv venv
# Windows:
venv\Scripts\activate
# macOS / Linux:
source venv/bin/activate

pip install -r requirements.txt

# Windows PowerShell:
$env:SESSION_SECRET_KEY = "replace-with-a-long-random-string"
# macOS / Linux:
export SESSION_SECRET_KEY="replace-with-a-long-random-string"

uvicorn app.main:app --reload
```

Open http://127.0.0.1:8000/ for the catalogue and
http://127.0.0.1:8000/docs for the interactive API documentation. The SQLite
database (`library.db`) is created automatically and populated with demo books
on first start. `SESSION_SECRET_KEY` must be set before using accounts; use any
long random string and keep it out of the repository.

Run the tests with:

```bash
python -m pytest -q
```

They use a temporary database and never touch `library.db`.

## Authentication

The service uses a **signed session cookie** named `library_session`. Sign in
through `/login` (or create an account at `/register`) to obtain it; the browser
then sends the cookie automatically on subsequent page and API requests. The
cookie is signed with `SESSION_SECRET_KEY`, which must be set as an environment
variable. For `/api`, requests without a valid session return `401` with
`WWW-Authenticate: Session`, so `/docs` "Try it out" calls work once you are
signed in from the same browser.

## Deployment

The service is deployed on Render from `render.yaml` (Blueprint) in this repo.

- **Build command:** `pip install -r requirements.txt`
- **Start command:** `uvicorn app.main:app --host 0.0.0.0 --port $PORT`
- **Runtime:** Python 3.12, pinned in `.python-version`
- **Plan:** free
- **Environment:** `SESSION_SECRET_KEY` is generated automatically by Render
  (`generateValue: true`). Never put a real key in the repository.

To create the service in the Render Dashboard, choose **New → Blueprint**,
connect this GitHub repository, and Render will read `render.yaml` and apply
the settings above automatically.

### Limitations of the free plan

- The service sleeps after a period of inactivity; the first request after a
  wake-up can take about a minute.
- SQLite stores `library.db` on the instance's temporary filesystem, which is
  not persistent. All data (accounts, books and loans) is reset after a
  redeploy or restart; the demo books are recreated automatically on startup.
  Do not enter real personal data on the hosted version.
- No custom domain is included on the free plan.
