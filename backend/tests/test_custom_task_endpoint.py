
from types import SimpleNamespace

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from backend import task_api as custom_route
from backend import task_api as completions
from backend.task_api import create_custom_task_record as create_custom_task
from backend.gemini_api import TaskScoreResult


app = FastAPI()
app.include_router(custom_route.router)
client = TestClient(app)


class FakeCollection:
    def __init__(self):
        self.tasks = {}

    def find_one(self, query, projection=None):
        if query.get("uuid") == "user-1":
            return {"_id": "fake-user"}
        return None

    def update_one(self, query, update):
        if query.get("uuid") != "user-1":
            return SimpleNamespace(matched_count=0)

        for path, value in update["$set"].items():
            task_id = path.split(".")[1]
            self.tasks[task_id] = value

        return SimpleNamespace(matched_count=1)


def payload():
    return {
        "name": "Clean bedroom",
        "description": "Vacuum and organize the room.",
        "time_limit_minutes": 60,
    }


@pytest.fixture
def authorized():
    db = FakeCollection()

    app.dependency_overrides[
        completions.get_authenticated_user_id
    ] = lambda: "user-1"

    app.dependency_overrides[
        completions.get_users_collection
    ] = lambda: db

    yield db

    app.dependency_overrides.clear()


# TEST 1: Authentication is required
def test_authentication_required():
    response = client.post(
        "/api/tasks/custom",
        json=payload(),
    )

    assert response.status_code == 503


# TEST 2: Custom task gets AI-generated points
def test_create_custom_task(monkeypatch, authorized):

    def fake_score(*args):
        return TaskScoreResult(
            point_value=30,
            reason="Moderate effort.",
        )

    def fake_create(user_id, task, db):
        return create_custom_task(
            user_id,
            task,
            db,
            score_fn=fake_score,
        )

    monkeypatch.setattr(
        custom_route,
        "create_custom_task_record",
        fake_create,
    )

    response = client.post(
        "/api/tasks/custom",
        json=payload(),
    )

    assert response.status_code == 201

    data = response.json()

    assert data["pointValue"] == 30
    assert data["name"] == "Clean bedroom"
    assert data["taskID"] in authorized.tasks


# TEST 3: Invalid time limit is rejected
def test_invalid_time_limit(authorized):

    data = payload()
    data["time_limit_minutes"] = 0

    response = client.post(
        "/api/tasks/custom",
        json=data,
    )

    assert response.status_code == 422
    assert authorized.tasks == {}


# TEST 4: Gemini failure returns service error
def test_scoring_failure(monkeypatch, authorized):

    def failing_create(*args):
        raise RuntimeError("Gemini unavailable")

    monkeypatch.setattr(
        custom_route,
        "create_custom_task_record",
        failing_create,
    )

    response = client.post(
        "/api/tasks/custom",
        json=payload(),
    )

    assert response.status_code == 503
    assert authorized.tasks == {}
