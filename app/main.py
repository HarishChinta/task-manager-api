from fastapi import FastAPI, HTTPException, status, Depends
from sqlalchemy import text
from sqlalchemy.orm import Session
from typing import Optional

from app import crud, models  # NEW: Import database helper functions instead of in-memory list
from app.database import engine, Base, get_db  # NEW: Import engine & Base for table creation
from app.schemas import TaskCreate, TaskUpdate, TaskResponse

# NEW: Automatically creates the 'tasks' table in PostgreSQL if it doesn't exist yet
# Base.metadata.create_all(bind=engine)  <-- Replaced by Alembic migrations!

app = FastAPI(
    title="Task Manager API",
    description="A REST API for managing tasks",
    version="1.0.0"
)


@app.get("/")
def home():
    return {"message": "Welcome to Task Manager API"}


# Database connection health check (Unchanged)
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


# 1. Get all tasks (with optional ?completed=true/false filter)
@app.get("/tasks", response_model=list[TaskResponse])
def get_tasks(
    completed: Optional[bool] = None,
    db: Session = Depends(get_db)  # CHANGED: Inject a PostgreSQL session for this request
):
    # CHANGED: Replaced Python list comprehension with a SQL SELECT query in crud.py
    return crud.get_tasks(db=db, completed=completed)


# 2. Get a task by ID
@app.get("/tasks/{task_id}", response_model=TaskResponse)
def get_task(
    task_id: int,
    db: Session = Depends(get_db)  # CHANGED: Inject DB session
):
    # CHANGED: Query PostgreSQL by primary key instead of looping through models.tasks
    task = crud.get_task(db=db, task_id=task_id)
    if not task:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Task not found"
        )
    return task


# 3. Create a task
@app.post(
    "/tasks",
    response_model=TaskResponse,
    status_code=status.HTTP_201_CREATED
)
def create_task(
    task: TaskCreate,
    db: Session = Depends(get_db)  # CHANGED: Inject DB session
):
    # CHANGED: PostgreSQL now auto-generates 'id' (no more models.next_task_id!)
    return crud.create_task(db=db, task=task)


# 4. Update a task
@app.put("/tasks/{task_id}", response_model=TaskResponse)
def update_task(
    task_id: int,
    updated_task: TaskUpdate,
    db: Session = Depends(get_db)  # CHANGED: Inject DB session
):
    # CHANGED: Updates the row in PostgreSQL and commits the transaction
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
    db: Session = Depends(get_db)  # CHANGED: Inject DB session
):
    # CHANGED: Sets completed=True directly in PostgreSQL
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
    db: Session = Depends(get_db)  # CHANGED: Inject DB session
):
    # CHANGED: Deletes the row from PostgreSQL
    deleted_task = crud.delete_task(db=db, task_id=task_id)
    if not deleted_task:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Task not found"
        )

    # Convert the deleted SQLAlchemy object to a Pydantic schema before returning
    return {
        "message": "Task deleted successfully",
        "task": TaskResponse.model_validate(deleted_task)
    }



