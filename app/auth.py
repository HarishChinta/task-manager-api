from typing import Annotated
from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy import select
from sqlalchemy.orm import Session
from app import models, security
from app.database import get_db

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/auth/token")


def get_current_user(
    token: Annotated[str, Depends(oauth2_scheme)],
    db: Annotated[Session, Depends(get_db)],
) -> models.User:
    auth_error = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Invalid or expired credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    claims = security.decode_access_token(token)
    if not claims or not claims.get("sub"):
        raise auth_error

    try:
        user_id = int(claims["sub"])
    except (ValueError, TypeError):
        raise auth_error

    user = db.scalar(select(models.User).where(models.User.id == user_id))
    if not user:
        raise auth_error
    return user

