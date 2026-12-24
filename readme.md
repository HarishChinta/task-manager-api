# Task Manager REST API

A RESTful backend service built with **FastAPI**, **SQLAlchemy 2.0**, **PostgreSQL**, **Alembic**, and **Pydantic** for creating, managing, filtering, and persisting user-owned tasks. Designed with clean separation of concerns, relational database modeling, strict schema validation, version-controlled database migrations, transaction-safe CRUD operations, semantic HTTP status codes, and automated integration testing via **Pytest**.

---

## Features

* **Persistent PostgreSQL Storage:** Stores and retrieves user and task data reliably using **SQLAlchemy 2.0 ORM** and the modern `psycopg` (v3) PostgreSQL driver, with explicit transaction rollback protection.
* **Relational Data Modeling (One-to-Many):** Connects `User` and `Task` tables via foreign keys (`tasks.user_id -> users.id`), bidirectional ORM relationships (`relationship()` / `back_populates`), cascade deletes, and SQL JOINs (`joinedload`) for retrieving tasks alongside their owners.
* **Version-Controlled Schema Migrations:** Uses **Alembic** to track, apply, and roll back database schema changes safely without dropping existing data.
* **User & Task CRUD Management:** Create users, assign tasks to specific owners, retrieve isolated per-user task lists, and update or delete tasks via clean REST endpoints.
* **User & Status Filtering:** Filter task lists dynamically using optional query parameters (`?user_id=1`, `?completed=true` / `?completed=false`) and assign validated priority levels (`low`, `medium`, `high`).
* **Dedicated State Transitions:** Includes a dedicated `PATCH` endpoint (`/tasks/{task_id}/complete`) for marking tasks complete without requiring a full payload overwrite.
* **Strict Request & Response Validation:** Enforces field constraints (`min_length`, `max_length`, data types, priority literals, and whitespace checks) via separate Pydantic v2 schemas (`UserCreate`, `UserResponse`, `TaskCreate`, `TaskUpdate`, `TaskResponse`, `TaskWithUserResponse`), rejecting invalid payloads with `422 Unprocessable Entity`.
* **Consistent Error Handling & Health Checks:** Includes a `/health/db` endpoint to verify live PostgreSQL connectivity, handles duplicate users cleanly (`400 Bad Request`), and returns structured `404 Not Found` JSON responses for non-existent user or task IDs.
* **Interactive API Documentation:** Automatically generates live Swagger UI and ReDoc playgrounds for testing endpoints directly in the browser.
* **Isolated Automated Testing:** Ships with a `pytest` suite using FastAPI's `TestClient`, dependency overrides (`app.dependency_overrides[get_db]`), and SQLite `PRAGMA foreign_keys=ON` enforcement to verify data isolation and foreign-key constraints in isolation.

---

## Tech Stack

* **Language:** Python 3
* **Framework:** FastAPI
* **ORM & Database:** SQLAlchemy 2.0 & PostgreSQL (`psycopg` v3)
* **Schema Migrations:** Alembic
* **Data Validation & Config:** Pydantic v2 & `python-dotenv`
* **ASGI Server:** Uvicorn
* **Testing:** Pytest & HTTPX (`TestClient`)

---

## Project Structure

```text
task-manager-api/
├── app/
│   ├── __init__.py
│   ├── main.py          # FastAPI application, user/task routes, and session injection
│   ├── database.py      # SQLAlchemy engine, SessionLocal factory, Base, and get_db()
│   ├── models.py        # SQLAlchemy ORM User and Task models with foreign-key relationship
│   ├── schemas.py       # Pydantic v2 request/response and joined validation schemas
│   └── crud.py          # SQLAlchemy 2.0 user/task CRUD queries and joinedload queries
├── migrations/
│   ├── versions/        # Versioned Alembic migration scripts
│   ├── env.py           # Alembic environment configuration linked to app metadata
│   └── script.py.mako   # Template for generating new migration revisions
├── tests/
│   ├── __init__.py
│   └── test_tasks.py    # Isolated pytest suite for CRUD, relationships, and data isolation
├── alembic.ini          # Alembic CLI configuration
├── .env                 # Local PostgreSQL environment variables (ignored by Git)
├── .gitignore           # Git ignore rules (.env, .venv, __pycache__, etc.)
├── pyproject.toml       # Pytest path configuration
└── requirements.txt     # Pinned project dependencies
```

---

## API Endpoints

### System & Users

| Method | Endpoint | Description | Request Body / Query Parameters | Success Code |
| :--- | :--- | :--- | :--- | :--- |
| `GET` | `/` | Welcome message | None | `200 OK` |
| `GET` | `/health/db` | Verify live PostgreSQL database connection | None | `200 OK` |
| `POST` | `/users` | Create a new user | JSON: `{"username": "string", "email": "user@example.com"}` | `201 Created` |
| `GET` | `/users/{user_id}/tasks` | Retrieve all tasks belonging to a specific user | Path: `user_id` (`int`), Optional query: `?completed=true/false` | `200 OK` |

### Tasks

| Method | Endpoint | Description | Request Body / Query Parameters | Success Code |
| :--- | :--- | :--- | :--- | :--- |
| `GET` | `/tasks` | Retrieve all tasks | Optional query: `?user_id=1`, `?completed=true/false` | `200 OK` |
| `GET` | `/tasks/{task_id}` | Retrieve a single task with its owner (`JOIN`) | Path param: `task_id` (`int`) | `200 OK` |
| `POST` | `/tasks` | Create a new task for a user | Query: `?user_id=1`, JSON: `{"title": "string", "description": "string", "priority": "medium"}` | `201 Created` |
| `PUT` | `/tasks/{task_id}` | Fully update an existing task | JSON: `{"title": "string", "description": "string", "completed": bool, "priority": "high"}` | `200 OK` |
| `PATCH` | `/tasks/{task_id}/complete` | Mark a task as completed | Path param: `task_id` (`int`) | `200 OK` |
| `DELETE` | `/tasks/{task_id}` | Delete a task by ID | Path param: `task_id` (`int`) | `200 OK` |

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
*(Or install directly: `pip install fastapi "uvicorn[standard]" "sqlalchemy>=2.0" "psycopg[binary]" alembic python-dotenv pytest httpx`)*

### 3. Configure PostgreSQL & Environment Variables

1. Ensure PostgreSQL is running locally and create a database named `task_manager` (via pgAdmin or `CREATE DATABASE task_manager;`).
2. Create a `.env` file in the root project directory:
   ```env
   DB_USER=postgres
   DB_PASSWORD=your_password
   DB_HOST=localhost
   DB_PORT=5432
   DB_NAME=task_manager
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
* **API Base URL:** `http://127.0.0.1:8000`
* **Swagger UI Docs:** `http://127.0.0.1:8000/docs`
* **ReDoc Docs:** `http://127.0.0.1:8000/redoc`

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

## Running Tests

Execute the isolated test suite with verbose output:

```bash
pytest -v
```

---

## Future Improvements

* [x] Replace in-memory storage with **PostgreSQL** using **SQLAlchemy 2.0**.
* [x] Add **Alembic** for version-controlled database schema migrations.
* [x] Add **User** model and one-to-many user-task relationships with foreign keys and SQL JOINs.
* [ ] Implement **JWT Authentication**, password hashing, and OAuth2 user authorization.
* [ ] Containerize the application using **Docker** and **Docker Compose**.
