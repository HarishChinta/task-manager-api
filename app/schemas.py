from typing import Literal
from pydantic import BaseModel, ConfigDict, Field, field_validator

PriorityLevel = Literal["low", "medium", "high"]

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

    model_config = ConfigDict(from_attributes=True)
