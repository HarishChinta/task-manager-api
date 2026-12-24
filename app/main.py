from typing import Optional
from fastapi import FastAPI, HTTPException, status, Depends
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app import crud
from app.database import get_db
from app.schemas import (
    TaskCreate,
    TaskUpdate,
    TaskResponse,
    TaskWithUserResponse,
    UserCreate,
    UserResponse,
)

app = FastAPI(
    title="Task Manager API",
    description="A REST API for managing tasks",
    version="1.0.0"
)


@app.get("/")
def home():
    return {"message": "Welcome to Task Manager API"}


@app.get("/health/db")
def test_db_connection(db: Session = Depends(get_db)):
    try:
        result = db.execute(text("SELECT 1")).scalar()
        return {"status": "connected", "db_response": result}
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Database connection failed: {str(e)}"
        )


# --- USER ENDPOINTS ---

# Create a user
@app.post(
    "/users",
    response_model=UserResponse,
    status_code=status.HTTP_201_CREATED
)
def create_user(
    user: UserCreate,
    db: Session = Depends(get_db)
):
    try:
        return crud.create_user(db=db, user=user)
    except IntegrityError:
        # Handles duplicate username or email cleanly instead of a 500 error
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Username or email already exists"
        )


# Get all tasks belonging to a specific user
@app.get("/users/{user_id}/tasks", response_model=list[TaskResponse])
def get_user_tasks(
    user_id: int,
    completed: Optional[bool] = None,
    db: Session = Depends(get_db)
):
    user = crud.get_user(db=db, user_id=user_id)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found"
        )
    return crud.get_tasks(db=db, user_id=user_id, completed=completed)


# --- TASK ENDPOINTS ---

# 1. Get all tasks (with optional ?user_id=1 and ?completed=true/false filters)
@app.get("/tasks", response_model=list[TaskResponse])
def get_tasks(
    user_id: Optional[int] = None,
    completed: Optional[bool] = None,
    db: Session = Depends(get_db)
):
    return crud.get_tasks(db=db, user_id=user_id, completed=completed)


# 2. Get a task by ID along with its owner (SQL JOIN via joinedload)
@app.get("/tasks/{task_id}", response_model=TaskWithUserResponse)
def get_task(
    task_id: int,
    db: Session = Depends(get_db)
):
    task = crud.get_task_with_user(db=db, task_id=task_id)
    if not task:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Task not found"
        )
    return task


# 3. Create a task for a specific user (e.g., POST /tasks?user_id=1)
@app.post(
    "/tasks",
    response_model=TaskResponse,
    status_code=status.HTTP_201_CREATED
)
def create_task(
    task: TaskCreate,
    user_id: int,
    db: Session = Depends(get_db)
):
    try:
        return crud.create_task(db=db, task=task, user_id=user_id)
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e)
        )


# 4. Update a task
@app.put("/tasks/{task_id}", response_model=TaskResponse)
def update_task(
    task_id: int,
    updated_task: TaskUpdate,
    db: Session = Depends(get_db)
):
    task = crud.update_task(db=db, task_id=task_id, updated_task=updated_task)
    if not task:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Task not found"
        )
    return task


# 5. Mark a task as completed
@app.patch("/tasks/{task_id}/complete", response_model=TaskResponse)
def complete_task(
    task_id: int,
    db: Session = Depends(get_db)
):
    task = crud.complete_task(db=db, task_id=task_id)
    if not task:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Task not found"
        )
    return task


# 6. Delete a task
@app.delete("/tasks/{task_id}")
def delete_task(
    task_id: int,
    db: Session = Depends(get_db)
):
    deleted_task = crud.delete_task(db=db, task_id=task_id)
    if not deleted_task:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Task not found"
        )

    return {
        "message": "Task deleted successfully",
        "task": TaskResponse.model_validate(deleted_task)
    }



