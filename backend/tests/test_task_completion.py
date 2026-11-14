
from copy import deepcopy
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace

import pytest
from fastapi import HTTPException

from backend.app.services.task_completion import complete_task
from backend.gemini_service import EvidenceResult


def expiration_in(minutes):
    return (
        datetime.now(timezone.utc) + timedelta(minutes=minutes)
    ).isoformat().replace("+00:00", "Z")


# Simulated MongoDB collection
class FakeUsersCollection:
    def __init__(self):
        self.user = {
            "uuid": "user-1",
            "currency": 100,
            "taskDict": {
                "task_123": {
                    "taskID": "task_123",
                    "name": "Clean desk",
                    "description": "Organize the desk.",
                    "pointValue": 30,
                    "expireTime": expiration_in(60)
                }
            }
        }
        self.before_write = None

    def find_one(self, query, projection=None):
        if query["uuid"] != self.user["uuid"]:
            return None
        return deepcopy(self.user)

    def update_one(self, query, changes):
        if self.before_write:
            self.before_write(self.user)

        if query["uuid"] != self.user["uuid"]:
            return SimpleNamespace(matched_count=0)

        task_path = next(iter(changes["$unset"]))
        task_id = task_path.split(".")[1]
        task = self.user["taskDict"].get(task_id)

        if task is None:
            return SimpleNamespace(matched_count=0)

        # Simulate the conditions of the atomic update
        if task["pointValue"] != query[
            f"{task_path}.pointValue"
        ]:
            return SimpleNamespace(matched_count=0)

        if task["expireTime"] != query[
            f"{task_path}.expireTime"
        ]:
            return SimpleNamespace(matched_count=0)

        assert query["$expr"] == {
            "$gt": [
                {"$toDate": f"${task_path}.expireTime"},
                "$$NOW"
            ]
        }

        expiration = datetime.fromisoformat(
            task["expireTime"].replace("Z", "+00:00")
        )

        if expiration <= datetime.now(timezone.utc):
            return SimpleNamespace(matched_count=0)

        # Apply both updates together
        self.user["currency"] += changes["$inc"]["currency"]
        del self.user["taskDict"][task_id]

        return SimpleNamespace(matched_count=1)


def approve(*args):
    return EvidenceResult(
        verified=True,
        reason="Photo supports completion."
    )


def reject(*args):
    return EvidenceResult(
        verified=False,
        reason="Insufficient evidence."
    )


def submit(db, verifier=approve, user_id="user-1",
           task_id="task_123"):
    return complete_task(
        user_id,
        task_id,
        b"simulated-image",
        "image/jpeg",
        db,
        verify_fn=verifier
    )


# TEST 1: Award currency and prevent repeat payouts
def test_success_and_duplicate_prevention():
    db = FakeUsersCollection()

    result = submit(db)

    assert result["verified"] is True
    assert result["points_awarded"] == 30
    assert db.user["currency"] == 130
    assert "task_123" not in db.user["taskDict"]

    with pytest.raises(HTTPException) as error:
        submit(db)

    assert error.value.status_code == 404
    assert db.user["currency"] == 130


# TEST 2: Rejected evidence changes nothing
def test_rejected_evidence():
    db = FakeUsersCollection()

    result = submit(db, verifier=reject)

    assert result["verified"] is False
    assert result["points_awarded"] == 0
    assert db.user["currency"] == 100
    assert "task_123" in db.user["taskDict"]


# TEST 3: Expired task cannot earn currency
def test_expired_task():
    db = FakeUsersCollection()
    db.user["taskDict"]["task_123"]["expireTime"] = (
        expiration_in(-60)
    )

    def should_not_call_gemini(*args):
        pytest.fail("Gemini should not be called")

    with pytest.raises(HTTPException) as error:
        submit(db, verifier=should_not_call_gemini)

    assert error.value.status_code == 410
    assert db.user["currency"] == 100


# TEST 4: Unknown user cannot earn currency
def test_unknown_user():
    db = FakeUsersCollection()

    with pytest.raises(HTTPException) as error:
        submit(db, user_id="nonexistent-user")

    assert error.value.status_code == 404
    assert db.user["currency"] == 100


# TEST 5: Reject unsafe task IDs
def test_invalid_task_id():
    db = FakeUsersCollection()

    with pytest.raises(HTTPException) as error:
        submit(db, task_id="task.bad.path")

    assert error.value.status_code == 400
    assert db.user["currency"] == 100


# TEST 6: Gemini outage changes nothing
def test_gemini_outage():
    db = FakeUsersCollection()

    def failing_gemini(*args):
        raise RuntimeError("Gemini unavailable")

    with pytest.raises(RuntimeError):
        submit(db, verifier=failing_gemini)

    assert db.user["currency"] == 100
    assert "task_123" in db.user["taskDict"]


# TEST 7: Concurrent deletion cannot award currency
def test_task_removed_during_verification():
    db = FakeUsersCollection()

    # Another request completes/removes the task
    # before our atomic update executes.
    db.before_write = lambda user: (
        user["taskDict"].pop("task_123", None)
    )

    with pytest.raises(HTTPException) as error:
        submit(db)

    assert error.value.status_code == 409
    assert db.user["currency"] == 100
