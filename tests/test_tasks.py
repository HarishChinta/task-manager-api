import pytest
from fastapi.testclient import TestClient

from app.main import app
from app import models


@pytest.fixture
def client():
    models.tasks.clear()
    models.tasks.extend([
        {
            "id": 1,
            "title": "Learn Python",
            "description": "Python basics",
            "completed": True
        },
        {
            "id": 2,
            "title": "Learn FastAPI",
            "description": "Build an API",
            "completed": False
        }
    ])
    models.next_task_id = 3

    return TestClient(app)


def test_home(client):
    response = client.get("/")
    assert response.status_code == 200


def test_get_all_tasks(client):
    response = client.get("/tasks")

    assert response.status_code == 200
    assert len(response.json()) == 2


def test_get_task_by_id(client):
    response = client.get("/tasks/1")

    assert response.status_code == 200
    assert response.json()["title"] == "Learn Python"


def test_task_not_found(client):
    response = client.get("/tasks/999")

    assert response.status_code == 404


def test_create_task(client):
    response = client.post(
        "/tasks",
        json={
            "title": "Learn pytest",
            "description": "Test my API"
        }
    )

    assert response.status_code == 201
    assert response.json()["title"] == "Learn pytest"


def test_create_task_invalid_title(client):
    response = client.post(
        "/tasks",
        json={
            "title": "",
            "description": "Invalid task"
        }
    )

    assert response.status_code == 422


def test_update_task(client):
    response = client.put(
        "/tasks/1",
        json={
            "title": "Updated Python",
            "description": "Advanced Python",
            "completed": True
        }
    )

    assert response.status_code == 200
    assert response.json()["title"] == "Updated Python"


def test_complete_task(client):
    response = client.patch("/tasks/2/complete")

    assert response.status_code == 200
    assert response.json()["completed"] is True


def test_delete_task(client):
    response = client.delete("/tasks/1")

    assert response.status_code == 200
    assert len(models.tasks) == 1




def test_filter_completed_tasks(client):
    response = client.get("/tasks?completed=true")
    assert response.status_code == 200
    assert len(response.json()) == 1
    assert response.json()[0]["completed"] is True


def test_filter_incomplete_tasks(client):
    response = client.get("/tasks?completed=false")
    assert response.status_code == 200
    assert len(response.json()) == 1
    assert response.json()[0]["completed"] is False


def test_update_task_not_found(client):
    response = client.put(
        "/tasks/999",
        json={
            "title": "Updated Title",
            "description": "Updated Description",
            "completed": True
        }
    )
    assert response.status_code == 404


def test_complete_task_not_found(client):
    response = client.patch("/tasks/999/complete")
    assert response.status_code == 404


def test_delete_task_not_found(client):
    response = client.delete("/tasks/999")
    assert response.status_code == 404


def test_create_task_whitespace_title(client):
    response = client.post(
        "/tasks",
        json={
            "title": "   ",
            "description": "Whitespace only"
        }
    )
    assert response.status_code == 422

