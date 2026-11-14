
import re
from datetime import datetime, timezone

from fastapi import HTTPException
from backend.gemini_service import verify_evidence


def complete_task(
    user_id: str,
    task_id: str,
    image_bytes: bytes,
    mime_type: str,
    users_collection,
    verify_fn=verify_evidence,
):
    """
    Verify task evidence, award currency, and remove
    the completed task.

    user_id must come from authentication in the
    final application.
    """

    # 1. Validate the task ID before using it
    if not re.fullmatch(r"task_[A-Za-z0-9_]+", task_id):
        raise HTTPException(
            status_code=400,
            detail="Invalid task ID"
        )

    if not image_bytes:
        raise HTTPException(
            status_code=400,
            detail="Image is required"
        )

    # 2. Retrieve the user's task from the database
    task_path = f"taskDict.{task_id}"

    user = users_collection.find_one(
        {"uuid": user_id},
        {"_id": 0, task_path: 1}
    )

    if user is None:
        raise HTTPException(
            status_code=404,
            detail="User not found"
        )

    task = (user.get("taskDict") or {}).get(task_id)

    if task is None:
        raise HTTPException(
            status_code=404,
            detail="Task not found"
        )

    # 3. Validate the stored expiration time
    raw_expiration = task.get("expireTime")

    try:
        if isinstance(raw_expiration, datetime):
            expiration = raw_expiration
        else:
            expiration = datetime.fromisoformat(
                raw_expiration.replace("Z", "+00:00")
            )

        if expiration.tzinfo is None:
            raise ValueError("Timezone missing")

    except (ValueError, TypeError, AttributeError):
        raise HTTPException(
            status_code=500,
            detail="Invalid stored task expiration"
        )

    if expiration <= datetime.now(timezone.utc):
        raise HTTPException(
            status_code=410,
            detail="Task has expired"
        )

    # 4. Validate the stored reward
    points = task.get("pointValue")

    if type(points) is not int or not 0 <= points <= 100:
        raise HTTPException(
            status_code=500,
            detail="Invalid stored task reward"
        )

    # 5. Use trusted task information from the database
    description = task.get("description")

    if not isinstance(description, str) or not description.strip():
        raise HTTPException(
            status_code=500,
            detail="Invalid stored task description"
        )

    task_name = task.get("name") or description

    # 6. Ask Gemini to verify the submitted photo
    verification = verify_fn(
        task_name,
        description,
        image_bytes,
        mime_type
    )

    # 7. Rejected evidence earns no currency
    if not verification.verified:
        return {
            "task_id": task_id,
            "verified": False,
            "points_awarded": 0,
            "reason": verification.reason
        }

    # 8. Atomically award currency and remove the task
    result = users_collection.update_one(
        {
            "uuid": user_id,
            f"{task_path}.pointValue": points,
            f"{task_path}.expireTime": raw_expiration,
            "$expr": {
                "$gt": [
                    {
                        "$toDate":
                            f"${task_path}.expireTime"
                    },
                    "$$NOW"
                ]
            }
        },
        {
            "$inc": {"currency": points},
            "$unset": {task_path: ""}
        }
    )

    # If another request already completed the task,
    # or the task expired, nothing is awarded.
    if result.matched_count != 1:
        raise HTTPException(
            status_code=409,
            detail=(
                "Task is no longer eligible "
                "for completion"
            )
        )

    # 9. Return the successful result
    return {
        "task_id": task_id,
        "verified": True,
        "points_awarded": points,
        "reason": verification.reason
    }
