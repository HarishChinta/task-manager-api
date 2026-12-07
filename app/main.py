from fastapi import FastAPI, HTTPException, status
from typing import Optional

from app import models
from app.schemas import TaskCreate, TaskUpdate, TaskResponse

app = FastAPI(
    title="Task Manager API",
    description="A REST API for managing tasks",
    version="1.0.0"
)


@app.get("/")
def home():
    return {"message": "Welcome to Task Manager API"}


# 1. Get all tasks
@app.get("/tasks", response_model=list[TaskResponse])
def get_tasks(completed: Optional[bool] = None):
    if completed is None:
        return models.tasks

    return [
        task for task in models.tasks
        if task["completed"] == completed
    ]


# 2. Get a task by ID
@app.get("/tasks/{task_id}", response_model=TaskResponse)
def get_task(task_id: int):
    for task in models.tasks:
        if task["id"] == task_id:
            return task

    raise HTTPException(
        status_code=status.HTTP_404_NOT_FOUND,
        detail="Task not found"
    )


# 3. Create a task
@app.post(
    "/tasks",
    response_model=TaskResponse,
    status_code=status.HTTP_201_CREATED
)
def create_task(task: TaskCreate):
    new_task = {
        "id": models.next_task_id,
        "title": task.title,
        "description": task.description,
        "completed": False
    }

    models.tasks.append(new_task)
    models.next_task_id += 1

    return new_task


# 4. Update a task
@app.put("/tasks/{task_id}", response_model=TaskResponse)
def update_task(task_id: int, updated_task: TaskUpdate):
    for task in models.tasks:
        if task["id"] == task_id:
            task["title"] = updated_task.title
            task["description"] = updated_task.description
            task["completed"] = updated_task.completed
            return task

    raise HTTPException(
        status_code=status.HTTP_404_NOT_FOUND,
        detail="Task not found"
    )


# 5. Mark a task as completed
@app.patch("/tasks/{task_id}/complete", response_model=TaskResponse)
def complete_task(task_id: int):
    for task in models.tasks:
        if task["id"] == task_id:
            task["completed"] = True
            return task

    raise HTTPException(
        status_code=status.HTTP_404_NOT_FOUND,
        detail="Task not found"
    )


# 6. Delete a task
@app.delete("/tasks/{task_id}")
def delete_task(task_id: int):
    for index, task in enumerate(models.tasks):
        if task["id"] == task_id:
            deleted_task = models.tasks.pop(index)
            return {
                "message": "Task deleted successfully",
                "task": deleted_task
            }

    raise HTTPException(
        status_code=status.HTTP_404_NOT_FOUND,
        detail="Task not found"
    )
