from typing import Optional
from sqlalchemy import select
from sqlalchemy.orm import Session
from app.models import Task
from app.schemas import TaskCreate, TaskUpdate


def get_tasks(db: Session, completed: Optional[bool] = None) -> list[Task]:
    stmt = select(Task)
    # Apply WHERE completed = True/False only if the query parameter was passed
    if completed is not None:
        stmt = stmt.where(Task.completed == completed)
    return list(db.scalars(stmt).all())


def get_task(db: Session, task_id: int) -> Task | None:
    return db.scalar(select(Task).where(Task.id == task_id))


def create_task(db: Session, task: TaskCreate) -> Task:
    # Create a SQLAlchemy Task object (completed defaults to False in models.py)
    db_task = Task(title=task.title, description=task.description, priority=task.priority)
    try:
        db.add(db_task)
        db.commit()          # Saves the INSERT to PostgreSQL
        db.refresh(db_task)  # Reloads the object to get the auto-generated 'id'
        return db_task
    except Exception:
        db.rollback()        # Undoes the failed transaction cleanly
        raise


def update_task(db: Session, task_id: int, updated_task: TaskUpdate) -> Task | None:
    db_task = get_task(db, task_id)
    if not db_task:
        return None

    db_task.title = updated_task.title
    db_task.description = updated_task.description
    db_task.priority = updated_task.priority
    db_task.completed = updated_task.completed

    try:
        db.commit()
        db.refresh(db_task)
        return db_task
    except Exception:
        db.rollback()
        raise


def complete_task(db: Session, task_id: int) -> Task | None:
    db_task = get_task(db, task_id)
    if not db_task:
        return None

    db_task.completed = True

    try:
        db.commit()
        db.refresh(db_task)
        return db_task
    except Exception:
        db.rollback()
        raise


def delete_task(db: Session, task_id: int) -> Task | None:
    db_task = get_task(db, task_id)
    if not db_task:
        return None

    try:
        db.delete(db_task)
        db.commit()
        return db_task  # Returned so main.py can include it in the delete response
    except Exception:
        db.rollback()
        raise
