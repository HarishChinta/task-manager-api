# Task Manager REST API

A production-oriented, multi-user RESTful backend service built with **FastAPI**, **SQLAlchemy 2.0**, **PostgreSQL**, **Alembic**, **PyJWT**, **Pydantic**, and **Docker** for registering users, authenticating via OAuth2 Bearer tokens, and managing isolated user-owned tasks. Designed with clean separation of concerns, Argon2 password hashing, relational database modeling, version-controlled schema migrations, database-level pagination/filtering/sorting, global error handling, transaction-safe CRUD operations, semantic HTTP status codes, containerized deployment, and automated security & integration testing via **Pytest**.

---

## Features

* **OAuth2 & JWT Authentication:** Secures endpoints using signed **JSON Web Tokens (`PyJWT`)** with configurable expiration (`ACCESS_TOKEN_EXPIRE_MINUTES`) and FastAPI's `OAuth2PasswordBearer` dependency injection (`get_current_user`).
* **Argon2 Password Hashing:** Hashes passwords securely with `pwdlib[argon2]` before storing them in PostgreSQL, includes dummy-hash verification to mitigate timing attacks, and never exposes password hashes in API responses.
* **Strict Cross-User Authorization & Isolation:** Derives task ownership strictly from the authenticated JWT subject (`sub`) rather than client-supplied user IDs, returning `404 Not Found` if a user attempts to access, modify, or delete another user's task.
* **Pagination, Filtering & Safe Sorting:** Queries tasks at the PostgreSQL level with validated offset pagination (`skip >= 0`, `1 <= limit <= 100`), status and priority filtering (`completed`, `priority`), and allowlist-validated sorting (`created_at`, `priority`, `title` in `asc` or `desc` order).
* **Persistent PostgreSQL Storage:** Stores and retrieves user and task data reliably using **SQLAlchemy 2.0 ORM** and the `psycopg` (v3) PostgreSQL driver, with explicit transaction rollback protection and global `SQLAlchemyError` exception handling that prevents internal database details from leaking.
* **Relational Data Modeling (One-to-Many):** Connects `User` and `Task` tables via foreign keys (`tasks.user_id -> users.id`), unique constraints on `username` and `email`, bidirectional ORM relationships (`relationship()` / `back_populates`), timestamp tracking (`created_at`), and cascade deletes.
* **Version-Controlled Schema Migrations:** Uses **Alembic** to track, apply, and roll back database schema changes safely without dropping existing data.
* **Strict Request & Response Validation:** Enforces field constraints (`min_length`, `max_length`, `EmailStr`, priority literals, and whitespace checks) via Pydantic v2 schemas (`UserCreate`, `UserResponse`, `Token`, `TaskCreate`, `TaskUpdate`, `TaskResponse`), rejecting invalid payloads with `422 Unprocessable Entity`.
* **Containerized Multi-Service Deployment:** Ships with a `Dockerfile` and `docker-compose.yml` orchestrating the FastAPI application and PostgreSQL 16 database with automatic Alembic migrations on startup and health-checked service dependencies.
* **Interactive API Documentation:** Automatically generates live Swagger UI and ReDoc playgrounds with built-in OAuth2 Bearer token authorization.
* **Isolated Automated Testing & Coverage:** Ships with a `pytest` and `pytest-cov` suite using FastAPI's `TestClient`, dependency overrides (`app.dependency_overrides[get_db]`), and SQLite `PRAGMA foreign_keys=ON` enforcement covering registration, login, expired/invalid tokens, cross-user isolation, pagination/filtering/sorting, transaction rollbacks, and foreign-key constraints.

---

## Tech Stack

* **Language:** Python 3
* **Framework:** FastAPI
* **Authentication & Security:** PyJWT, `pwdlib[argon2]`, OAuth2 Password Bearer
* **ORM & Database:** SQLAlchemy 2.0 & PostgreSQL (`psycopg` v3)
* **Schema Migrations:** Alembic
* **Data Validation & Config:** Pydantic v2 (`EmailStr`) & `python-dotenv`
* **Containerization:** Docker & Docker Compose
* **ASGI Server:** Uvicorn
* **Testing & Coverage:** Pytest, `pytest-cov` & HTTPX (`TestClient`)

---

## Architecture Overview

Every authenticated request flows through a layered architecture with strict separation of concerns:

```text
Client (Swagger UI / HTTP Request with Bearer JWT)
   │
   ▼
FastAPI Routers (app/routers/auth.py, app/routers/tasks.py)
   ├── Pydantic v2 Validation (schemas.py) ──► 422 on invalid input
   └── OAuth2 Dependency (auth.py) ──────────► Verifies JWT & loads current_user (401 on failure)
   │
   ▼
CRUD & Business Logic (app/crud.py)
   └── User-scoped SQLAlchemy 2.0 select() queries, allowlist sorting & rollbacks
   │
   ▼
SQLAlchemy Session & Global Exception Handler (database.py, main.py)
   └── Transaction management & safe 500 error responses
   │
   ▼
PostgreSQL Database (users & tasks tables managed by Alembic)
```

---

## Project Structure

```text
task-manager-api/
├── app/
│   ├── __init__.py
│   ├── main.py              # FastAPI app initialization, global error handlers, health check & routers
│   ├── database.py          # SQLAlchemy engine, SessionLocal factory, Base, and get_db()
│   ├── models.py            # SQLAlchemy ORM User and Task models (with priority & created_at)
│   ├── schemas.py           # Pydantic v2 auth, user, token, and task validation schemas
│   ├── crud.py              # SQLAlchemy 2.0 user and user-scoped task CRUD, filtering & pagination
│   ├── security.py          # Argon2 password hashing and PyJWT token encode/decode utilities
│   ├── auth.py              # Reusable get_current_user OAuth2 Bearer dependency
│   └── routers/
│       ├── __init__.py
│       ├── auth.py          # POST /auth/register and POST /auth/token endpoints
│       └── tasks.py         # JWT-protected /tasks CRUD, filtering, sorting & pagination endpoints
├── migrations/
│   ├── versions/            # Versioned Alembic migration scripts
│   ├── env.py               # Alembic environment configuration linked to app metadata
│   └── script.py.mako       # Template for generating new migration revisions
├── tests/
│   ├── __init__.py
│   └── test_tasks.py        # Isolated pytest suite for auth, JWT validation, CRUD, pagination & isolation
├── alembic.ini              # Alembic CLI configuration
├── Dockerfile               # Container image definition for the FastAPI application
├── docker-compose.yml       # Multi-container orchestration for FastAPI and PostgreSQL
├── .dockerignore            # Files excluded from Docker build context
├── .env                     # Local environment variables & SECRET_KEY (ignored by Git)
├── .env.example             # Template of required environment variables
├── .gitignore               # Git ignore rules (.env, .venv, __pycache__, .coverage, etc.)
├── pyproject.toml           # Pytest path configuration
└── requirements.txt         # Pinned project dependencies
```

---

## API Endpoints

### System & Authentication

| Method | Endpoint | Auth Required | Description | Request Payload | Success Code |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `GET` | `/` | No | Welcome message | None | `200 OK` |
| `GET` | `/health/db` | No | Verify live PostgreSQL connection | None | `200 OK` |
| `POST` | `/auth/register` | No | Register a new user account | JSON: `{"username": "string", "email": "user@example.com", "password": "string"}` | `201 Created` |
| `POST` | `/auth/token` | No | Authenticate and obtain a JWT access token | Form data: `username` & `password` (`OAuth2PasswordRequestForm`) | `200 OK` |

### Protected Tasks (`Authorization: Bearer <token>`)

| Method | Endpoint | Auth Required | Description | Request Body / Query Parameters | Success Code |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `GET` | `/tasks` | **Yes** | Retrieve paginated, filtered & sorted tasks owned by the current user | Optional query params: `completed`, `priority`, `sort_by`, `order`, `skip`, `limit` | `200 OK` |
| `POST` | `/tasks` | **Yes** | Create a new task for the current user | JSON: `{"title": "string", "description": "string", "priority": "medium"}` | `201 Created` |
| `GET` | `/tasks/{task_id}` | **Yes** | Retrieve a single owned task by ID | Path param: `task_id` (`int`) | `200 OK` |
| `PUT` | `/tasks/{task_id}` | **Yes** | Fully update an owned task | JSON: `{"title": "string", "description": "string", "completed": bool, "priority": "high"}` | `200 OK` |
| `PATCH` | `/tasks/{task_id}/complete` | **Yes** | Mark an owned task as completed | Path param: `task_id` (`int`) | `200 OK` |
| `DELETE` | `/tasks/{task_id}` | **Yes** | Delete an owned task by ID | Path param: `task_id` (`int`) | `200 OK` |

### Pagination, Filtering & Sorting Examples (`GET /tasks`)

All query parameters can be combined in a single request:

* **Paginate results (default `skip=0`, `limit=10`, max `limit=100`):**
  ```http
  GET /tasks?skip=0&limit=10
  ```
* **Filter by completion status (`true` or `false`) and priority (`low`, `medium`, `high`):**
  ```http
  GET /tasks?completed=false&priority=high
  ```
* **Sort by `created_at`, `priority`, or `title` (`asc` or `desc`):**
  ```http
  GET /tasks?sort_by=created_at&order=desc
  ```
* **Combine filtering, sorting, and pagination:**
  ```http
  GET /tasks?completed=false&priority=high&sort_by=title&order=asc&skip=0&limit=20
  ```

---

## Local Setup & Installation

### 1. Create and Activate a Virtual Environment

* **Windows (PowerShell):**
  ```powershell
  python -m venv .venv
  .venv\Scripts\Activate.ps1
  ```

* **macOS / Linux:**
  ```bash
  python3 -m venv .venv
  source .venv/bin/activate
  ```

### 2. Install Dependencies

```bash
pip install -r requirements.txt
```

### 3. Configure PostgreSQL & Environment Variables

1. Ensure PostgreSQL is running locally and create a database named `task_manager` (`CREATE DATABASE task_manager;`).
2. Copy `.env.example` to `.env` and fill in your PostgreSQL credentials and a random 64-character `SECRET_KEY`:
   ```powershell
   Copy-Item .env.example .env
   python -c "import secrets; print(secrets.token_hex(32))"
   ```
3. Example `.env`:
   ```env
   DB_USER=postgres
   DB_PASSWORD=your_password
   DB_HOST=localhost
   DB_PORT=5432
   DB_NAME=task_manager
   SECRET_KEY=your_generated_64_char_hex_secret
   ALGORITHM=HS256
   ACCESS_TOKEN_EXPIRE_MINUTES=30
   ```

### 4. Apply Database Migrations

Create and update database tables using Alembic:

```bash
alembic upgrade head
```

### 5. Start the Development Server

```bash
uvicorn app.main:app --reload
```

Once running, access the API and interactive documentation in your browser:
* **API Base URL:** `http://localhost:8000`
* **Swagger UI Docs:** `http://localhost:8000/docs`
* **ReDoc Docs:** `http://localhost:8000/redoc`

---

## Running with Docker & Docker Compose

1. Ensure **Docker Desktop** is running and your `.env` file is configured from `.env.example`.
2. Build and start both the FastAPI (`api`) and PostgreSQL (`db`) containers (pending Alembic migrations run automatically on startup):
   ```bash
   docker compose up --build -d
   ```
3. Verify the containerized service in your browser:
   * **Database Health Check:** `http://localhost:8000/health/db`
   * **Swagger UI Docs:** `http://localhost:8000/docs`
4. Stop the containers when finished (preserves database volume):
   ```bash
   docker compose down
   ```

---

## Authorizing Requests in Swagger UI

1. Open **`http://localhost:8000/docs`**.
2. Expand **`POST /auth/register`**, click **Try it out**, and create a user with a `username`, `email`, and `password` (minimum 8 characters).
3. Click the green **Authorize** button at the top right of Swagger UI.
4. Enter your registered **`username`** and **`password`** (leave `client_id` and `client_secret` blank) and click **Authorize**.
5. Swagger UI will automatically exchange your credentials via `POST /auth/token` and attach the `Authorization: Bearer <token>` header to all protected `/tasks` requests.

---

## Database Migrations

Database schema changes are managed with **Alembic**:

* **Apply all pending migrations:**
  ```bash
  alembic upgrade head
  ```
* **Roll back the most recent migration:**
  ```bash
  alembic downgrade -1
  ```
* **View migration history & current revision:**
  ```bash
  alembic history
  alembic current
  ```
* **Generate a new migration after modifying `app/models.py`:**
  ```bash
  alembic revision --autogenerate -m "describe schema change"
  ```

---

## Running Tests & Coverage

Execute the isolated test suite with verbose output:

```bash
pytest -v
```

Run tests with a line-by-line coverage report:

```bash
pytest --cov=app --cov-report=term-missing
```

---

## Completed Milestones

* [x] Replace in-memory storage with **PostgreSQL** using **SQLAlchemy 2.0**.
* [x] Add **Alembic** for version-controlled database schema migrations.
* [x] Add **User** model and one-to-many user-task relationships with foreign keys and SQL JOINs.
* [x] Implement **JWT Authentication**, password hashing, and OAuth2 user authorization.
* [x] Implement database-level pagination, filtering, allowlist sorting, and global error handling.
* [x] Containerize the application using **Docker** and **Docker Compose**.

