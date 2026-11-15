
from types import SimpleNamespace

import pytest

from backend.task_api import (
    CustomTaskInput,
    create_custom_task_record as create_custom_task,
)
from backend.gemini_api import TaskScoreResult


# Simulates the MongoDB UserData collection
class FakeUsersCollection:

    def __init__(self):
        self.user = {
            "uuid": "test-user",
            "currency": 0,
            "taskDict": {}
        }

    def find_one(self, query, projection=None):
        if query.get("uuid") == self.user["uuid"]:
            return self.user
        return None

    def update_one(self, query, update):
        if query.get("uuid") != self.user["uuid"]:
            return SimpleNamespace(matched_count=0)

        for path, value in update["$set"].items():
            task_id = path.split(".")[1]
            self.user["taskDict"][task_id] = value

        return SimpleNamespace(matched_count=1)


def fake_score(name, description, minutes):
    return TaskScoreResult(
        point_value=30,
        reason="Moderately difficult task."
    )


# TEST 1: Custom task is created successfully
def test_create_custom_task():

    db = FakeUsersCollection()

    task = CustomTaskInput(
        name="Clean bedroom",
        description="Vacuum and organize the room.",
        time_limit_minutes=60
    )

    result = create_custom_task(
        "test-user",
        task,
        db,
        score_fn=fake_score
    )

    assert result["pointValue"] == 30
    assert result["name"] == "Clean bedroom"
    assert result["taskID"] in db.user["taskDict"]


# TEST 2: Invalid user is rejected
def test_invalid_user():

    db = FakeUsersCollection()

    task = CustomTaskInput(
        name="Clean bedroom",
        description="Vacuum the floor.",
        time_limit_minutes=60
    )

    with pytest.raises(Exception) as error:
        create_custom_task(
            "nonexistent-user",
            task,
            db,
            score_fn=fake_score
        )

    assert error.value.status_code == 404
    assert db.user["taskDict"] == {}


# TEST 3: Gemini failure does not create a task
def test_gemini_failure():

    db = FakeUsersCollection()

    task = CustomTaskInput(
        name="Clean bedroom",
        description="Organize the room.",
        time_limit_minutes=60
    )

    def failing_score(*args):
        raise RuntimeError("Gemini unavailable")

    with pytest.raises(RuntimeError):
        create_custom_task(
            "test-user",
            task,
            db,
            score_fn=failing_score
        )

    assert db.user["taskDict"] == {}
