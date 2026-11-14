
from datetime import datetime, timedelta, timezone
from uuid import uuid4

from fastapi import HTTPException
from pydantic import BaseModel, Field, field_validator

from backend.gemini_service import score_custom_task


# Data required to create a custom task
class CustomTaskInput(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    description: str = Field(min_length=1, max_length=500)
    time_limit_minutes: int = Field(ge=1, le=1440)

    @field_validator("name", "description")
    @classmethod
    def reject_blank_text(cls, value):
        value = value.strip()
        if not value:
            raise ValueError("Field cannot be blank")
        return value


def create_custom_task(
    user_id: str,
    task: CustomTaskInput,
    users_collection,
    score_fn=score_custom_task,
):
    """
    Create a task using a Gemini-generated point value.

    user_id must come from a trusted, authenticated source
    when this is connected to the public API.
    """

    # 1. Confirm the user exists
    user = users_collection.find_one(
        {"uuid": user_id},
        {"_id": 1}
    )

    if user is None:
        raise HTTPException(
            status_code=404,
            detail="User not found"
        )

    # 2. Ask Gemini to calculate difficulty
    score = score_fn(
        task.name,
        task.description,
        task.time_limit_minutes
    )

    # 3. Enforce the point limits on the backend
    points = score.point_value

    if not isinstance(points, int) or not 1 <= points <= 50:
        raise ValueError("Invalid Gemini point value")

    # 4. Generate a unique task ID
    task_id = f"task_{uuid4().hex}"

    # 5. Calculate the expiration time
    expiration = datetime.now(timezone.utc) + timedelta(
        minutes=task.time_limit_minutes
    )

    # 6. Construct the task
    new_task = {
        "taskID": task_id,
        "name": task.name,
        "description": task.description,
        "expireTime": expiration.isoformat().replace(
            "+00:00", "Z"
        ),
        "pointValue": points
    }

    # 7. Save the task to the user's task dictionary
    result = users_collection.update_one(
        {"uuid": user_id},
        {
            "$set": {
                f"taskDict.{task_id}": new_task
            }
        }
    )

    if result.matched_count == 0:
        raise HTTPException(
            status_code=404,
            detail="User not found"
        )

    # 8. Return the created task
    return new_task
