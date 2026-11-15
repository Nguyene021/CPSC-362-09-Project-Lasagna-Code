
from io import BytesIO

import pytest
from fastapi import FastAPI, HTTPException
from fastapi.testclient import TestClient
from PIL import Image

from backend import task_api as completions


app = FastAPI()
app.include_router(completions.router)
client = TestClient(app)


def make_test_image():
    buffer = BytesIO()
    Image.new("RGB", (100, 100), "white").save(
        buffer, format="JPEG"
    )
    return buffer.getvalue()


def upload(image_bytes=None):
    if image_bytes is None:
        image_bytes = make_test_image()

    return client.post(
        "/api/tasks/task_123/complete",
        files={
            "image": ("test.jpg", image_bytes, "image/jpeg")
        }
    )


@pytest.fixture
def authenticated():
    # Simulate a logged-in user and database
    app.dependency_overrides[
        completions.get_authenticated_user_id
    ] = lambda: "user-1"

    app.dependency_overrides[
        completions.get_users_collection
    ] = lambda: object()

    yield

    app.dependency_overrides.clear()


# TEST 1: No authentication means no rewards
def test_authentication_required():
    response = upload()
    assert response.status_code == 503


# TEST 2: Approved completion
def test_success(monkeypatch, authenticated):

    def fake_complete(*args):
        return {
            "task_id": "task_123",
            "verified": True,
            "points_awarded": 30,
            "reason": "Evidence accepted."
        }

    monkeypatch.setattr(
        completions, "complete_task", fake_complete
    )

    response = upload()

    assert response.status_code == 200
    assert response.json()["points_awarded"] == 30


# TEST 3: Rejected evidence
def test_rejection(monkeypatch, authenticated):

    def fake_complete(*args):
        return {
            "task_id": "task_123",
            "verified": False,
            "points_awarded": 0,
            "reason": "Insufficient evidence."
        }

    monkeypatch.setattr(
        completions, "complete_task", fake_complete
    )

    response = upload()

    assert response.status_code == 200
    assert response.json()["verified"] is False
    assert response.json()["points_awarded"] == 0


# TEST 4: Invalid image
def test_invalid_image(authenticated):
    response = upload(b"not a real image")
    assert response.status_code == 400


# TEST 5: Preserve duplicate-completion conflicts
def test_conflict(monkeypatch, authenticated):

    def fake_complete(*args):
        raise HTTPException(
            status_code=409,
            detail="Task already completed"
        )

    monkeypatch.setattr(
        completions, "complete_task", fake_complete
    )

    response = upload()
    assert response.status_code == 409
