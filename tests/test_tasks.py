from datetime import timedelta
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.main import app
from app.database import Base, get_db
from app import models  # Ensures User & Task tables are registered on Base.metadata
from app.security import create_access_token


from unittest.mock import patch
from sqlalchemy.exc import SQLAlchemyError
from app import crud, schemas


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


@pytest.fixture(autouse=True)
def setup_and_teardown_db():
    app.dependency_overrides[get_db] = override_get_db
    Base.metadata.create_all(bind=test_engine)
    yield
    Base.metadata.drop_all(bind=test_engine)
    app.dependency_overrides.clear()


client = TestClient(app)


# ==========================================
# HELPER FIXTURES (Register + Login -> Headers)
# ==========================================

def register_and_login(
    username: str, email: str, password: str
) -> tuple[dict, dict[str, str]]:
    reg_res = client.post(
        "/auth/register",
        json={"username": username, "email": email, "password": password},
    )
    assert reg_res.status_code == 201
    user_data = reg_res.json()

    login_res = client.post(
        "/auth/token",
        data={"username": username, "password": password},
    )
    assert login_res.status_code == 200
    token = login_res.json()["access_token"]
    return user_data, {"Authorization": f"Bearer {token}"}


@pytest.fixture
def sample_auth():
    """Creates a default authenticated user and returns (user_dict, auth_headers)."""
    return register_and_login("harish", "harish@example.com", "strongpass123")


@pytest.fixture
def user_a_headers():
    _, headers = register_and_login("user_a", "a@example.com", "strongpass123")
    return headers


@pytest.fixture
def user_b_headers():
    _, headers = register_and_login("user_b", "b@example.com", "strongpass456")
    return headers


# ==========================================
# 1. AUTHENTICATION & TOKEN VALIDATION TESTS
# ==========================================

def test_register_new_user():
    res = client.post(
        "/auth/register",
        json={
            "username": "alice",
            "email": "alice@example.com",
            "password": "securepassword123",
        },
    )
    assert res.status_code == 201
    data = res.json()
    assert data["username"] == "alice"
    assert data["email"] == "alice@example.com"
    assert "id" in data
    assert "password" not in data
    assert "hashed_password" not in data


def test_register_duplicate_username_and_email_rejection():
    client.post(
        "/auth/register",
        json={
            "username": "alice",
            "email": "alice@example.com",
            "password": "securepassword123",
        },
    )

    # Duplicate username -> 409 Conflict
    dup_user = client.post(
        "/auth/register",
        json={
            "username": "alice",
            "email": "different@example.com",
            "password": "securepassword123",
        },
    )
    assert dup_user.status_code == 409

    # Duplicate email -> 409 Conflict
    dup_email = client.post(
        "/auth/register",
        json={
            "username": "different_alice",
            "email": "alice@example.com",
            "password": "securepassword123",
        },
    )
    assert dup_email.status_code == 409


def test_login_with_correct_and_wrong_password():
    client.post(
        "/auth/register",
        json={
            "username": "alice",
            "email": "alice@example.com",
            "password": "securepassword123",
        },
    )

    # Valid credentials -> 200 + Bearer token
    ok_res = client.post(
        "/auth/token",
        data={"username": "alice", "password": "securepassword123"},
    )
    assert ok_res.status_code == 200
    assert "access_token" in ok_res.json()
    assert ok_res.json()["token_type"] == "bearer"

    # Wrong password -> 401 Unauthorized
    bad_res = client.post(
        "/auth/token",
        data={"username": "alice", "password": "wrongpassword"},
    )
    assert bad_res.status_code == 401


def test_unauthenticated_and_invalid_tokens_rejected():
    # Missing token -> 401
    assert client.get("/tasks").status_code == 401

    # Malformed/invalid token -> 401
    assert (
        client.get(
            "/tasks",
            headers={"Authorization": "Bearer invalid.jwt.token"},
        ).status_code
        == 401
    )

    # Expired token -> 401
    user_data, _ = register_and_login("expired_user", "exp@example.com", "password123")
    expired_token = create_access_token(
        data={"sub": str(user_data["id"])},
        expires_delta=timedelta(minutes=-5),
    )
    assert (
        client.get(
            "/tasks",
            headers={"Authorization": f"Bearer {expired_token}"},
        ).status_code
        == 401
    )


# ==========================================
# 2. PROTECTED TASK CRUD TESTS
# ==========================================

def test_create_and_get_all_tasks(sample_auth):
    user, headers = sample_auth
    res = client.post(
        "/tasks",
        json={"title": "Learn SQLAlchemy", "description": "Day 9"},
        headers=headers,
    )
    assert res.status_code == 201
    assert res.json()["title"] == "Learn SQLAlchemy"
    assert res.json()["user_id"] == user["id"]

    list_res = client.get("/tasks", headers=headers)
    assert list_res.status_code == 200
    assert len(list_res.json()) == 1


def test_filter_tasks_by_completed(sample_auth):
    _, headers = sample_auth
    t1 = client.post("/tasks", json={"title": "Task 1"}, headers=headers).json()
    client.post("/tasks", json={"title": "Task 2"}, headers=headers)
    client.patch(f"/tasks/{t1['id']}/complete", headers=headers)

    completed_res = client.get("/tasks?completed=true", headers=headers)
    assert len(completed_res.json()) == 1
    assert completed_res.json()[0]["title"] == "Task 1"

    pending_res = client.get("/tasks?completed=false", headers=headers)
    assert len(pending_res.json()) == 1
    assert pending_res.json()[0]["title"] == "Task 2"


def test_get_and_update_task(sample_auth):
    _, headers = sample_auth
    created = client.post(
        "/tasks",
        json={"title": "Old Title", "description": "Old"},
        headers=headers,
    ).json()
    task_id = created["id"]

    # Retrieve by ID
    get_res = client.get(f"/tasks/{task_id}", headers=headers)
    assert get_res.status_code == 200
    assert get_res.json()["title"] == "Old Title"

    # Full update (PUT)
    put_res = client.put(
        f"/tasks/{task_id}",
        json={"title": "New Title", "description": "Updated", "completed": True},
        headers=headers,
    )
    assert put_res.status_code == 200
    assert put_res.json()["title"] == "New Title"
    assert put_res.json()["completed"] is True


def test_complete_and_delete_task(sample_auth):
    _, headers = sample_auth
    created = client.post(
        "/tasks", json={"title": "To Delete"}, headers=headers
    ).json()
    task_id = created["id"]

    patch_res = client.patch(f"/tasks/{task_id}/complete", headers=headers)
    assert patch_res.status_code == 200
    assert patch_res.json()["completed"] is True

    del_res = client.delete(f"/tasks/{task_id}", headers=headers)
    assert del_res.status_code == 200
    assert del_res.json()["task_id"] == task_id


def test_missing_task_returns_404(sample_auth):
    _, headers = sample_auth
    assert client.get("/tasks/999", headers=headers).status_code == 404
    assert (
        client.put(
            "/tasks/999", json={"title": "X", "completed": False}, headers=headers
        ).status_code
        == 404
    )
    assert client.patch("/tasks/999/complete", headers=headers).status_code == 404
    assert client.delete("/tasks/999", headers=headers).status_code == 404


def test_invalid_input_returns_422(sample_auth):
    _, headers = sample_auth
    # Whitespace-only title should fail custom validator
    res = client.post("/tasks", json={"title": "   "}, headers=headers)
    assert res.status_code == 422


# ==========================================
# 3. CROSS-USER AUTHORIZATION & DB INTEGRITY
# ==========================================

def test_user_multiple_tasks_and_data_isolation(user_a_headers, user_b_headers):
    # User A creates 2 tasks; User B creates 1 task
    t_a1 = client.post(
        "/tasks", json={"title": "A Task 1"}, headers=user_a_headers
    ).json()
    t_a2 = client.post(
        "/tasks", json={"title": "A Task 2"}, headers=user_a_headers
    ).json()
    t_b1 = client.post(
        "/tasks", json={"title": "B Task 1"}, headers=user_b_headers
    ).json()

    # User A's GET /tasks only returns User A's tasks
    a_tasks_res = client.get("/tasks", headers=user_a_headers)
    assert a_tasks_res.status_code == 200
    a_tasks = a_tasks_res.json()
    assert len(a_tasks) == 2
    assert {t["id"] for t in a_tasks} == {t_a1["id"], t_a2["id"]}
    assert t_b1["id"] not in {t["id"] for t in a_tasks}

    # User B's GET /tasks only returns User B's task
    b_tasks_res = client.get("/tasks", headers=user_b_headers)
    assert b_tasks_res.status_code == 200
    assert len(b_tasks_res.json()) == 1
    assert b_tasks_res.json()[0]["id"] == t_b1["id"]  



     # Cross-user access on User A's task returns 404 for User B on every endpoint
    target_id = t_a1["id"]
    assert client.get(f"/tasks/{target_id}", headers=user_b_headers).status_code == 404
    assert (
        client.put(
            f"/tasks/{target_id}",
            json={"title": "Hacked", "completed": True},
            headers=user_b_headers,
        ).status_code
        == 404
    )
    assert (
        client.patch(f"/tasks/{target_id}/complete", headers=user_b_headers).status_code
        == 404
    )
    assert client.delete(f"/tasks/{target_id}", headers=user_b_headers).status_code == 404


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


# ==========================================
# 4. PAGINATION, FILTERING, SORTING & ROLLBACKS
# ==========================================

def test_pagination_with_25_tasks_and_limits(sample_auth):
    _, headers = sample_auth
    for i in range(1, 26):
        res = client.post(
            "/tasks",
            json={"title": f"Task {i:02d}", "priority": "medium"},
            headers=headers,
        )
        assert res.status_code == 201

    # Default pagination returns first 10 items
    page1 = client.get("/tasks", headers=headers)
    assert page1.status_code == 200
    assert len(page1.json()) == 10

    # Offset pagination (skip=20, limit=10 -> remaining 5 items)
    page3 = client.get("/tasks?skip=20&limit=10", headers=headers)
    assert page3.status_code == 200
    assert len(page3.json()) == 5

    # Ensure pages do not overlap
    page1_ids = {t["id"] for t in page1.json()}
    page3_ids = {t["id"] for t in page3.json()}
    assert page1_ids.isdisjoint(page3_ids)

    # Maximum page size > 100 is rejected -> 422
    assert client.get("/tasks?limit=101", headers=headers).status_code == 422

    # Negative skip is rejected -> 422
    assert client.get("/tasks?skip=-1", headers=headers).status_code == 422


def test_filtering_sorting_and_pagination_combined(sample_auth):
    _, headers = sample_auth
    tasks_payload = [
        {"title": "Charlie", "priority": "high"},
        {"title": "Alpha", "priority": "high"},
        {"title": "Bravo", "priority": "high"},
        {"title": "Delta", "priority": "low"},
    ]
    created_ids = []
    for item in tasks_payload:
        res = client.post("/tasks", json=item, headers=headers)
        assert res.status_code == 201
        created_ids.append(res.json())

    # Mark "Delta" (low) and "Charlie" (high) completed
    client.patch(f"/tasks/{created_ids[0]['id']}/complete", headers=headers)
    client.patch(f"/tasks/{created_ids[3]['id']}/complete", headers=headers)

    # Filter by priority=high & completed=false, sort by title asc, paginate
    res = client.get(
        "/tasks?priority=high&completed=false&sort_by=title&order=asc&skip=0&limit=10",
        headers=headers,
    )
    assert res.status_code == 200
    titles = [t["title"] for t in res.json()]
    assert titles == ["Alpha", "Bravo"]

    # Pagination on top of filtered + sorted result (skip=1, limit=1 -> "Bravo")
    paged = client.get(
        "/tasks?priority=high&completed=false&sort_by=title&order=asc&skip=1&limit=1",
        headers=headers,
    )
    assert paged.status_code == 200
    assert [t["title"] for t in paged.json()] == ["Bravo"]

    # Invalid sort_by or priority -> 422
    assert client.get("/tasks?sort_by=password", headers=headers).status_code == 422
    assert client.get("/tasks?priority=urgent", headers=headers).status_code == 422


def test_crud_rollback_on_commit_failure(sample_auth):
    user, _ = sample_auth
    db = TestingSessionLocal()
    try:
        with patch.object(db, "commit", side_effect=SQLAlchemyError("Simulated failure")):
            with pytest.raises(SQLAlchemyError):
                crud.create_task(
                    db,
                    task=schemas.TaskCreate(title="Should Rollback", priority="high"),
                    user_id=user["id"],
                )

        # Verify session rolled back cleanly and task was not persisted
        assert crud.get_tasks(db, user_id=user["id"]) == []
    finally:
        db.close()


