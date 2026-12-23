# Task Manager REST API

A RESTful backend service built with **FastAPI**, **SQLAlchemy 2.0**, **PostgreSQL**, and **Pydantic** for creating, managing, filtering, and persisting tasks. Designed with clean separation of concerns, strict schema validation, transaction-safe CRUD operations, semantic HTTP status codes, and automated integration testing via **Pytest**.

---

## Features

* **Persistent PostgreSQL Storage:** Stores and retrieves task data reliably using **SQLAlchemy 2.0 ORM** and the modern `psycopg` (v3) PostgreSQL driver, with explicit transaction rollback protection.
* **Full CRUD Task Management:** Create, retrieve, update, and delete tasks via clean, resource-oriented REST endpoints.
* **Status Filtering:** Filter task lists dynamically using optional boolean query parameters (`?completed=true` / `?completed=false`).
* **Dedicated State Transitions:** Includes a dedicated `PATCH` endpoint (`/tasks/{task_id}/complete`) for marking tasks complete without requiring a full payload overwrite.
* **Strict Request & Response Validation:** Enforces field constraints (`min_length`, `max_length`, data types, and whitespace checks) via separate Pydantic v2 schemas (`TaskCreate`, `TaskUpdate`, `TaskResponse`), automatically rejecting invalid payloads with `422 Unprocessable Entity`.
* **Consistent Error Handling & Health Checks:** Includes a `/health/db` endpoint to verify live PostgreSQL connectivity and returns structured `404 Not Found` JSON responses for non-existent task IDs.
* **Interactive API Documentation:** Automatically generates live Swagger UI and ReDoc playgrounds for testing endpoints directly in the browser.
* **Isolated Automated Testing:** Ships with a `pytest` suite using FastAPI's `TestClient` and dependency overrides (`app.dependency_overrides[get_db]`) so tests run in isolation without touching your PostgreSQL database.

---

## Tech Stack

* **Language:** Python 3
* **Framework:** FastAPI
* **ORM & Database:** SQLAlchemy 2.0 & PostgreSQL (`psycopg` v3)
* **Data Validation & Config:** Pydantic v2 & `python-dotenv`
* **ASGI Server:** Uvicorn
* **Testing:** Pytest & HTTPX (`TestClient`)

---

## Project Structure

```text
task-manager-api/
├── app/
│   ├── __init__.py
│   ├── main.py          # FastAPI application, routes, and session dependency injection
│   ├── database.py      # SQLAlchemy engine, SessionLocal factory, Base, and get_db()
│   ├── models.py        # SQLAlchemy ORM Task model mapped to PostgreSQL
│   ├── schemas.py       # Pydantic v2 request/response validation schemas
│   └── crud.py          # SQLAlchemy 2.0 CRUD queries with transaction rollback handling
├── tests/
│   ├── __init__.py
│   └── test_tasks.py    # Isolated pytest integration test suite
├── .env                 # Local PostgreSQL environment variables (ignored by Git)
├── .gitignore           # Git ignore rules (.env, .venv, __pycache__, etc.)
├── pyproject.toml       # Pytest path configuration
└── requirements.txt     # Pinned project dependencies
```

---

## API Endpoints

| Method | Endpoint | Description | Request Body / Query Parameters | Success Code |
| :--- | :--- | :--- | :--- | :--- |
| `GET` | `/` | Welcome message | None | `200 OK` |
| `GET` | `/health/db` | Verify live PostgreSQL database connection | None | `200 OK` |
| `GET` | `/tasks` | Retrieve all tasks | Optional query: `?completed=true` or `?completed=false` | `200 OK` |
| `GET` | `/tasks/{task_id}` | Retrieve a single task by ID | Path param: `task_id` (`int`) | `200 OK` |
| `POST` | `/tasks` | Create a new task | JSON: `{"title": "string", "description": "string"}` | `201 Created` |
| `PUT` | `/tasks/{task_id}` | Fully update an existing task | JSON: `{"title": "string", "description": "string", "completed": bool}` | `200 OK` |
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
*(Or install directly: `pip install fastapi "uvicorn[standard]" "sqlalchemy>=2.0" "psycopg[binary]" python-dotenv pytest httpx`)*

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

### 4. Start the Development Server

```bash
uvicorn app.main:app --reload
```

Database tables are generated automatically on startup via `Base.metadata.create_all(bind=engine)`. Once running, access the API and interactive documentation in your browser:
* **API Base URL:** `http://127.0.0.1:8000`
* **Swagger UI Docs:** `http://127.0.0.1:8000/docs`
* **ReDoc Docs:** `http://127.0.0.1:8000/redoc`

---

## Running Tests

Execute the isolated test suite with verbose output:

```bash
pytest -v
```

---

## Future Improvements

* [x] Replace in-memory storage with **PostgreSQL** using **SQLAlchemy 2.0**.
* [ ] Add **Alembic** for version-controlled database schema migrations.
* [ ] Implement **JWT Authentication** and user-task relationships.
* [ ] Containerize the application using **Docker** and **Docker Compose**.
