from typing import Literal, Optional
from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload
from app.models import Task, User
from app.schemas import TaskCreate, TaskUpdate, UserCreate

SORT_COLUMNS = {
    "created_at": Task.created_at,
    "priority": Task.priority,
    "title": Task.title,
}


# --- USER CRUD OPERATIONS ---


def get_user_by_username(db: Session, username: str) -> User | None:
    return db.scalar(select(User).where(User.username == username))

def get_user_by_email(db: Session, email: str) -> User | None:
    return db.scalar(select(User).where(User.email == email))

def create_user(db: Session, user: UserCreate, hashed_password: str) -> User:
    db_user = User(
        username=user.username,
        email=user.email,
        hashed_password=hashed_password,
    )
    try:
        db.add(db_user)
        db.commit()
        db.refresh(db_user)
        return db_user
    except Exception:
        db.rollback()
        raise


def get_user(db: Session, user_id: int) -> User | None:
    return db.scalar(select(User).where(User.id == user_id))


# --- TASK CRUD OPERATIONS ---

def get_tasks(
    db: Session,
    user_id: Optional[int] = None,
    completed: Optional[bool] = None,
    priority: Optional[str] = None,
    sort_by: Literal["created_at", "priority", "title"] = "created_at",
    order: Literal["asc", "desc"] = "desc",
    skip: int = 0,
    limit: int = 10,
) -> list[Task]:
    stmt = select(Task)

    # Filter by user if user_id is provided (ensures User A only sees User A's tasks)
    if user_id is not None:
        stmt = stmt.where(Task.user_id == user_id)

    # Filtering
    if completed is not None:
        stmt = stmt.where(Task.completed == completed)
    if priority is not None:
        stmt = stmt.where(Task.priority == priority)

    # Safe allowlist sorting with deterministic tie-breaker
    sort_column = SORT_COLUMNS.get(sort_by, Task.created_at)
    if order == "asc":
        stmt = stmt.order_by(sort_column.asc(), Task.id.asc())
    else:
        stmt = stmt.order_by(sort_column.desc(), Task.id.desc())

    # Database-level pagination
    stmt = stmt.offset(skip).limit(limit)

    return list(db.scalars(stmt).all())



def get_task(db: Session, task_id: int, user_id: int) -> Task | None:
    return db.scalar(
        select(Task).where(Task.id == task_id, Task.user_id == user_id)
    )



def get_task_with_user(db: Session, task_id: int, user_id: int) -> Task | None:
    stmt = (
        select(Task)
        .options(joinedload(Task.user))
        .where(Task.id == task_id, Task.user_id == user_id)
    )
    return db.scalar(stmt)



def create_task(db: Session, task: TaskCreate, user_id: int) -> Task:
    # 5. Prevent assigning a task to a nonexistent user
    user = get_user(db, user_id)
    if not user:
        raise ValueError(f"User with id {user_id} does not exist")

    # 2. Create a task belonging to that user
    db_task = Task(
        title=task.title,
        description=task.description,
        priority=task.priority,
        user_id=user_id,
    )
    try:
        db.add(db_task)
        db.commit()          # Saves the INSERT to PostgreSQL
        db.refresh(db_task)  # Reloads the object to get the auto-generated 'id'
        return db_task
    except Exception:
        db.rollback()        # Undoes the failed transaction cleanly
        raise


def update_task(
    db: Session, task_id: int, user_id: int, updated_task: TaskUpdate
) -> Task | None:
    db_task = get_task(db, task_id=task_id, user_id=user_id)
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


def complete_task(db: Session, task_id: int, user_id: int) -> Task | None:
    db_task = get_task(db, task_id=task_id, user_id=user_id)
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


def delete_task(db: Session, task_id: int, user_id: int) -> Task | None:
    db_task = get_task(db, task_id=task_id, user_id=user_id)
    if not db_task:
        return None

    try:
        db.delete(db_task)
        db.commit()
        return db_task
    except Exception:
        db.rollback()
        raise