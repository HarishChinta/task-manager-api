import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.main import app
from app.database import Base, get_db
from app import models  # Ensures User & Task tables are registered on Base.metadata

SQLALCHEMY_TEST_URL = "sqlite://"
test_engine = create_engine(
    SQLALCHEMY_TEST_URL,
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)

# Enable Foreign Key enforcement in SQLite (off by default in SQLite, on by default in PostgreSQL)
@event.listens_for(test_engine, "connect")
def set_sqlite_pragma(dbapi_connection, connection_record):
    cursor = dbapi_connection.cursor()
    cursor.execute("PRAGMA foreign_keys=ON")
    cursor.close()

TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=test_engine)


def override_get_db():
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()


app.dependency_overrides[get_db] = override_get_db


@pytest.fixture(autouse=True)
def setup_and_teardown_db():
    Base.metadata.create_all(bind=test_engine)
    yield
    Base.metadata.drop_all(bind=test_engine)


@pytest.fixture
def sample_user():
    """Creates a default user for existing task CRUD tests."""
    res = client.post(
        "/users",
        json={"username": "harish", "email": "harish@example.com"},
    )
    assert res.status_code == 201
    return res.json()


client = TestClient(app)


# ==========================================
# 1. EXISTING TASK CRUD TESTS (Updated with user_id)
# ==========================================

def test_create_and_get_all_tasks(sample_user):
    user_id = sample_user["id"]
    res = client.post(
        f"/tasks?user_id={user_id}",
        json={"title": "Learn SQLAlchemy", "description": "Day 8"},
    )
    assert res.status_code == 201
    assert res.json()["title"] == "Learn SQLAlchemy"
    assert res.json()["user_id"] == user_id

    list_res = client.get("/tasks")
    assert list_res.status_code == 200
    assert len(list_res.json()) == 1


def test_filter_tasks_by_completed(sample_user):
    user_id = sample_user["id"]
    t1 = client.post(f"/tasks?user_id={user_id}", json={"title": "Task 1"}).json()
    client.post(f"/tasks?user_id={user_id}", json={"title": "Task 2"})
    client.patch(f"/tasks/{t1['id']}/complete")

    completed_res = client.get("/tasks?completed=true")
    assert len(completed_res.json()) == 1
    assert completed_res.json()[0]["title"] == "Task 1"

    pending_res = client.get("/tasks?completed=false")
    assert len(pending_res.json()) == 1
    assert pending_res.json()[0]["title"] == "Task 2"


def test_get_and_update_task(sample_user):
    user_id = sample_user["id"]
    created = client.post(
        f"/tasks?user_id={user_id}",
        json={"title": "Old Title", "description": "Old"},
    ).json()
    task_id = created["id"]

    # Retrieve by ID (now returns TaskWithUserResponse via SQL JOIN)
    get_res = client.get(f"/tasks/{task_id}")
    assert get_res.status_code == 200
    assert get_res.json()["title"] == "Old Title"
    assert get_res.json()["user"]["username"] == "harish"

    # Full update (PUT)
    put_res = client.put(
        f"/tasks/{task_id}",
        json={"title": "New Title", "description": "Updated", "completed": True},
    )
    assert put_res.status_code == 200
    assert put_res.json()["title"] == "New Title"
    assert put_res.json()["completed"] is True


def test_complete_and_delete_task(sample_user):
    user_id = sample_user["id"]
    created = client.post(f"/tasks?user_id={user_id}", json={"title": "To Delete"}).json()
    task_id = created["id"]

    patch_res = client.patch(f"/tasks/{task_id}/complete")
    assert patch_res.status_code == 200
    assert patch_res.json()["completed"] is True

    del_res = client.delete(f"/tasks/{task_id}")
    assert del_res.status_code == 200
    assert del_res.json()["task"]["id"] == task_id


def test_missing_task_returns_404():
    assert client.get("/tasks/999").status_code == 404
    assert client.put("/tasks/999", json={"title": "X", "completed": False}).status_code == 404
    assert client.patch("/tasks/999/complete").status_code == 404
    assert client.delete("/tasks/999").status_code == 404


def test_invalid_input_returns_422(sample_user):
    user_id = sample_user["id"]
    # Whitespace-only title should fail custom validator
    res = client.post(f"/tasks?user_id={user_id}", json={"title": "   "})
    assert res.status_code == 422


# ==========================================
# 2. STEP 7: USER RELATIONSHIPS & ISOLATION TESTS
# ==========================================

def test_create_user_and_duplicate_rejection():
    res = client.post(
        "/users",
        json={"username": "alice", "email": "alice@example.com"},
    )
    assert res.status_code == 201
    data = res.json()
    assert data["username"] == "alice"
    assert data["email"] == "alice@example.com"
    assert "id" in data

    # Duplicate username/email should fail cleanly with 400
    dup_res = client.post(
        "/users",
        json={"username": "alice", "email": "alice@example.com"},
    )
    assert dup_res.status_code == 400


def test_user_multiple_tasks_and_data_isolation():
    # Create User A and User B
    user_a = client.post("/users", json={"username": "user_a", "email": "a@example.com"}).json()
    user_b = client.post("/users", json={"username": "user_b", "email": "b@example.com"}).json()

    # User A creates 2 tasks; User B creates 1 task
    t_a1 = client.post(f"/tasks?user_id={user_a['id']}", json={"title": "A Task 1"}).json()
    t_a2 = client.post(f"/tasks?user_id={user_a['id']}", json={"title": "A Task 2"}).json()
    t_b1 = client.post(f"/tasks?user_id={user_b['id']}", json={"title": "B Task 1"}).json()

    # Verify each task belongs to the right user
    assert t_a1["user_id"] == user_a["id"]
    assert t_a2["user_id"] == user_a["id"]
    assert t_b1["user_id"] == user_b["id"]

    # User A's task list only contains User A's tasks (no User B tasks)
    a_tasks_res = client.get(f"/users/{user_a['id']}/tasks")
    assert a_tasks_res.status_code == 200
    a_tasks = a_tasks_res.json()
    assert len(a_tasks) == 2
    assert {t["id"] for t in a_tasks} == {t_a1["id"], t_a2["id"]}
    assert t_b1["id"] not in {t["id"] for t in a_tasks}

    # User B's task list only contains User B's task
    b_tasks_res = client.get(f"/users/{user_b['id']}/tasks")
    assert b_tasks_res.status_code == 200
    assert len(b_tasks_res.json()) == 1
    assert b_tasks_res.json()[0]["id"] == t_b1["id"]


def test_reject_nonexistent_user_id():
    # Creating a task for a nonexistent user_id returns 404
    res = client.post("/tasks?user_id=9999", json={"title": "Orphan Task"})
    assert res.status_code == 404
    assert "does not exist" in res.json()["detail"]

    # Fetching tasks for a nonexistent user_id returns 404
    get_res = client.get("/users/9999/tasks")
    assert get_res.status_code == 404


def test_database_foreign_key_constraint():
    # Bypass API/CRUD validation to verify database-level ForeignKey enforcement
    db = TestingSessionLocal()
    try:
        orphan_task = models.Task(title="Direct DB Insert", user_id=9999)
        db.add(orphan_task)
        with pytest.raises(IntegrityError):
            db.commit()
        db.rollback()
    finally:
        db.close()
