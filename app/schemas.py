from datetime import datetime
from typing import Literal
from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator

PriorityLevel = Literal["low", "medium", "high"]

# --- USER SCHEMAS ---
class UserCreate(BaseModel):
    username: str = Field(min_length=3, max_length=50)
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)

    @field_validator("username")
    @classmethod
    def validate_username(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("Username cannot contain only whitespace")
        return value

class UserResponse(BaseModel):
    id: int
    username: str
    email: EmailStr

    model_config = ConfigDict(from_attributes=True)


class Token(BaseModel):
    access_token: str
    token_type: str

# --- TASK SCHEMAS ---
class TaskCreate(BaseModel):
    title: str = Field(min_length=1, max_length=100)
    description: str = Field(default="", max_length=500)
    priority: PriorityLevel = "medium"

    @field_validator("title")
    @classmethod
    def validate_title(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("Title cannot contain only whitespace")
        return value

class TaskUpdate(BaseModel):
    title: str = Field(min_length=1, max_length=100)
    description: str = Field(default="", max_length=500)
    completed: bool
    priority: PriorityLevel = "medium"

    @field_validator("title")
    @classmethod
    def validate_title(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("Title cannot contain only whitespace")
        return value

class TaskResponse(BaseModel):
    id: int
    title: str
    description: str
    completed: bool
    priority: str
    created_at: datetime
    user_id: int  # Shows which user owns this task

    model_config = ConfigDict(from_attributes=True)

class TaskWithUserResponse(TaskResponse):
    # Embeds the full User object loaded via SQL JOIN
    user: UserResponse

