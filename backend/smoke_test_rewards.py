
from datetime import datetime, timedelta, timezone
from uuid import uuid4

from fastapi import HTTPException

from backend.app.database import db
from backend.app.services.task_completion import complete_task
from backend.gemini_service import EvidenceResult


# Separate test collection - NOT the real UserData
test_collection = db["Pawgress_Reward_Test"]

# Generate unique test identifiers
user_id = f"test_{uuid4().hex}"
task_id = f"task_{uuid4().hex}"

expiration = (
    datetime.now(timezone.utc) + timedelta(hours=1)
).isoformat().replace("+00:00", "Z")


def fake_gemini(*args):
    return EvidenceResult(
        verified=True,
        reason="Simulated successful verification."
    )


try:
    # 1. Create a temporary test user
    test_collection.insert_one({
        "uuid": user_id,
        "currency": 100,
        "taskDict": {
            task_id: {
                "taskID": task_id,
                "name": "Clean desk",
                "description": "Organize the desk.",
                "pointValue": 30,
                "expireTime": expiration
            }
        }
    })

    print("Temporary test user created.")

    # 2. Complete the task with simulated approval
    result = complete_task(
        user_id=user_id,
        task_id=task_id,
        image_bytes=b"simulated-image",
        mime_type="image/jpeg",
        users_collection=test_collection,
        verify_fn=fake_gemini
    )

    # 3. Check the result
    user = test_collection.find_one({"uuid": user_id})

    assert result["verified"] is True
    assert result["points_awarded"] == 30
    assert user["currency"] == 130
    assert task_id not in user["taskDict"]

    print("PASS: Currency increased from 100 to 130.")
    print("PASS: Completed task removed from MongoDB.")

    # 4. Attempt to claim the reward again
    try:
        complete_task(
            user_id=user_id,
            task_id=task_id,
            image_bytes=b"simulated-image",
            mime_type="image/jpeg",
            users_collection=test_collection,
            verify_fn=fake_gemini
        )
        raise AssertionError("Duplicate reward was accepted!")

    except HTTPException as error:
        assert error.status_code in (404, 409)

    # 5. Confirm currency was not awarded twice
    user = test_collection.find_one({"uuid": user_id})
    assert user["currency"] == 130

    print("PASS: Duplicate reward prevented.")
    print("All MongoDB reward tests passed!")

finally:
    # Always remove our temporary test document
    test_collection.delete_one({"uuid": user_id})
    print("Temporary test data cleaned up.")
