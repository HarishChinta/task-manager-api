# Task Manager REST API

A RESTful backend service built with **FastAPI** and **Pydantic** for creating, managing, filtering, and tracking tasks. Designed with clean separation of concerns, strict schema validation, semantic HTTP status codes, and automated integration testing via **Pytest**.

---

## Features

* **Full CRUD Task Management:** Create, retrieve, update, and delete tasks via clean, resource-oriented REST endpoints.
* **Status Filtering:** Filter task lists dynamically using optional boolean query parameters (`?completed=true` / `?completed=false`).
* **Dedicated State Transitions:** Includes a dedicated `PATCH` endpoint (`/tasks/{task_id}/complete`) for marking tasks complete without requiring a full payload overwrite.
* **Strict Request & Response Validation:** Enforces field constraints (`min_length`, `max_length`, data types, and default values) via separate Pydantic schemas (`TaskCreate`, `TaskUpdate`, `TaskResponse`), automatically rejecting invalid payloads with `422 Unprocessable Entity`.
* **Consistent Error Handling:** Returns structured `404 Not Found` JSON error responses when querying, updating, or deleting non-existent task IDs.
* **Interactive API Documentation:** Automatically generates live Swagger UI and ReDoc playgrounds for testing endpoints directly in the browser.
* **Automated Integration Testing:** Ships with a `pytest` suite using FastAPI's `TestClient` and isolated test fixtures to validate endpoints, edge cases, and error responses.

---

## Tech Stack

* **Language:** Python 3
* **Framework:** FastAPI
* **Data Validation:** Pydantic v2
* **ASGI Server:** Uvicorn
* **Testing:** Pytest & HTTPX (`TestClient`)

---

## Project Structure

```text
task-manager-api/
├── app/
│   ├── __init__.py
│   ├── main.py          # FastAPI application and RESTful route handlers
│   ├── models.py        # In-memory task store and auto-incrementing ID tracker
│   └── schemas.py       # Pydantic request/response validation schemas
├── tests/
│   ├── __init__.py
│   └── test_tasks.py    # Automated pytest integration test suite
└── requirements.txt     # Pinned project dependencies
```

---

## API Endpoints

| Method | Endpoint | Description | Request Body / Query Parameters | Success Code |
| :--- | :--- | :--- | :--- | :--- |
| `GET` | `/` | Health check / welcome message | None | `200 OK` |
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

### 3. Start the Development Server

```bash
uvicorn app.main:app --reload
```

Once the server is running, access the API and interactive documentation in your browser:
* **API Base URL:** `http://127.0.0.1:8000`
* **Swagger UI Docs:** `http://127.0.0.1:8000/docs`
* **ReDoc Docs:** `http://127.0.0.1:8000/redoc`

> **Note:** Task data is currently stored in memory (`app/models.py`) and will reset whenever the server restarts.

---

## Running Tests

Execute the automated test suite with verbose output:

```bash
python -m pytest -v
```

---

## Future Improvements

* [ ] Replace in-memory storage (`app/models.py`) with **PostgreSQL** using **SQLAlchemy** and **Alembic** migrations.
* [ ] Implement **JWT Authentication** for user-specific task ownership.
* [ ] Containerize the application using **Docker** and **Docker Compose**.
