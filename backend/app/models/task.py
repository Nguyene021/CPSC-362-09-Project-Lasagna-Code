# task.py
# - defines data models used by Pawgress task management system
# - uses Pydantic to validate task information, including descriptions, expiration dates, and credit values
# - defines the structures used when creating tasks and returning task information through API.

from datetime import datetime, timezone
from pydantic import BaseModel, Field, field_validator


class TaskCreate(BaseModel):
    description: str = Field(
        min_length=1,
        max_length=500
    )

    expireTime: datetime

    pointValue: int = Field(
        ge=0,
        le=100
    )

    @field_validator("description")
    @classmethod
    def validate_description(cls, value):
        value = value.strip()

        if not value:
            raise ValueError(
                "Task description cannot be empty"
            )

        return value

    @field_validator("expireTime")
    @classmethod
    def validate_expiration(cls, value):
        if value.tzinfo is None:
            raise ValueError(
                "Expiration must include a timezone"
            )

        if value <= datetime.now(timezone.utc):
            raise ValueError(
                "Expiration must be in the future"
            )

        return value


class Task(BaseModel):
    taskID: str
    description: str
    expireTime: datetime
    pointValue: int


class TaskResponse(Task):
    expired: bool