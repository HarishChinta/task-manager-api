from typing import Annotated, Literal, Optional
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app import crud, models, schemas
from app.auth import get_current_user
from app.database import get_db

router = APIRouter(prefix="/tasks", tags=["Tasks"])


@router.get("", response_model=list[schemas.TaskResponse])
def list_tasks(
    current_user: Annotated[models.User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
    completed: Optional[bool] = None,
    priority: Optional[schemas.PriorityLevel] = None,
    sort_by: Literal["created_at", "priority", "title"] = "created_at",
    order: Literal["asc", "desc"] = "desc",
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=10, ge=1, le=100),
):
    return crud.get_tasks(
        db,
        user_id=current_user.id,
        completed=completed,
        priority=priority,
        sort_by=sort_by,
        order=order,
        skip=skip,
        limit=limit,
    )


@router.post(
    "",
    response_model=schemas.TaskResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_new_task(
    task_in: schemas.TaskCreate,
    current_user: Annotated[models.User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
):
    return crud.create_task(db, task=task_in, user_id=current_user.id)


@router.get("/{task_id}", response_model=schemas.TaskResponse)
def read_single_task(
    task_id: int,
    current_user: Annotated[models.User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
):
    task = crud.get_task(db, task_id=task_id, user_id=current_user.id)
    if not task:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Task not found",
        )
    return task


@router.put("/{task_id}", response_model=schemas.TaskResponse)
def replace_task(
    task_id: int,
    task_in: schemas.TaskUpdate,
    current_user: Annotated[models.User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
):
    task = crud.update_task(
        db, task_id=task_id, user_id=current_user.id, updated_task=task_in
    )
    if not task:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Task not found",
        )
    return task


@router.patch("/{task_id}/complete", response_model=schemas.TaskResponse)
def mark_task_complete(
    task_id: int,
    current_user: Annotated[models.User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
):
    task = crud.complete_task(db, task_id=task_id, user_id=current_user.id)
    if not task:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Task not found",
        )
    return task


@router.delete("/{task_id}")
def remove_task(
    task_id: int,
    current_user: Annotated[models.User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
):
    deleted = crud.delete_task(db, task_id=task_id, user_id=current_user.id)
    if not deleted:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Task not found",
        )
    return {"detail": "Task deleted", "task_id": task_id}
