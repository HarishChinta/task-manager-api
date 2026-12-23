import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.main import app
from app.database import Base, get_db

SQLALCHEMY_TEST_URL = "sqlite://"
test_engine = create_engine(
    SQLALCHEMY_TEST_URL,
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)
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

client = TestClient(app)

def test_create_and_get_all_tasks():
    res = client.post("/tasks", json={"title": "Learn SQLAlchemy", "description": "Day 6"})
    assert res.status_code == 201
    assert res.json()["title"] == "Learn SQLAlchemy"

    list_res = client.get("/tasks")
    assert list_res.status_code == 200
    assert len(list_res.json()) == 1

def test_filter_tasks_by_completed():
    t1 = client.post("/tasks", json={"title": "Task 1"}).json()
    client.post("/tasks", json={"title": "Task 2"})
    client.patch(f"/tasks/{t1['id']}/complete")

    completed_res = client.get("/tasks?completed=true")
    assert len(completed_res.json()) == 1
    assert completed_res.json()[0]["title"] == "Task 1"

    pending_res = client.get("/tasks?completed=false")
    assert len(pending_res.json()) == 1
    assert pending_res.json()[0]["title"] == "Task 2"

def test_get_and_update_task():
    created = client.post("/tasks", json={"title": "Old Title", "description": "Old"}).json()
    task_id = created["id"]

    # Retrieve by ID
    get_res = client.get(f"/tasks/{task_id}")
    assert get_res.status_code == 200
    assert get_res.json()["title"] == "Old Title"

    # Full update (PUT)
    put_res = client.put(
        f"/tasks/{task_id}",
        json={"title": "New Title", "description": "Updated", "completed": True}
    )
    assert put_res.status_code == 200
    assert put_res.json()["title"] == "New Title"
    assert put_res.json()["completed"] is True

def test_complete_and_delete_task():
    created = client.post("/tasks", json={"title": "To Delete"}).json()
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

def test_invalid_input_returns_422():
    # Whitespace-only title should fail custom validator
    res = client.post("/tasks", json={"title": "   "})
    assert res.status_code == 422
