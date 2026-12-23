import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.main import app
from app.database import Base, get_db

# 1. Create an isolated in-memory SQLite database just for testing
SQLALCHEMY_TEST_URL = "sqlite://"
test_engine = create_engine(
    SQLALCHEMY_TEST_URL,
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=test_engine)

# 2. Override the get_db dependency so tests never touch your real PostgreSQL DB
def override_get_db():
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()

app.dependency_overrides[get_db] = override_get_db

@pytest.fixture(autouse=True)
def setup_and_teardown_db():
    # Create fresh tables before each test, drop them after
    Base.metadata.create_all(bind=test_engine)
    yield
    Base.metadata.drop_all(bind=test_engine)

client = TestClient(app)

def test_create_and_get_tasks():
    # Create a task
    post_res = client.post(
        "/tasks",
        json={"title": "Test Pytest Task", "description": "Testing isolated DB"}
    )
    assert post_res.status_code == 201
    data = post_res.json()
    assert data["title"] == "Test Pytest Task"
    assert data["completed"] is False
    assert "id" in data

    # Retrieve all tasks
    get_res = client.get("/tasks")
    assert get_res.status_code == 200
    tasks = get_res.json()
    assert len(tasks) == 1
    assert tasks[0]["title"] == "Test Pytest Task"

def test_complete_and_delete_task():
    create_res = client.post("/tasks", json={"title": "Finish Day 5"})
    task_id = create_res.json()["id"]

    # Mark complete (PATCH)
    patch_res = client.patch(f"/tasks/{task_id}/complete")
    assert patch_res.status_code == 200
    assert patch_res.json()["completed"] is True

    # Delete task
    del_res = client.delete(f"/tasks/{task_id}")
    assert del_res.status_code == 200
    assert del_res.json()["message"] == "Task deleted successfully"

    # Confirm 404 after delete
    get_res = client.get(f"/tasks/{task_id}")
    assert get_res.status_code == 404
