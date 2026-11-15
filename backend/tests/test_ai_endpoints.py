
from io import BytesIO

from fastapi.testclient import TestClient
from PIL import Image

from backend import main
from backend.gemini_api import EvidenceResult, TaskScoreResult
from backend import gemini_api


# Connect the testing tool to our FastAPI application
client = TestClient(main.app)


# Generate a small valid JPEG image for testing
def create_test_image():
    image = Image.new("RGB", (100, 100), "white")
    buffer = BytesIO()
    image.save(buffer, format="JPEG")
    return buffer.getvalue()


# TEST 1: Verify a successfully scored custom task
def test_score_custom_task(monkeypatch):

    def fake_score(name, description, minutes):
        return TaskScoreResult(
            point_value=25,
            reason="Moderate difficulty task."
        )

    monkeypatch.setattr(gemini_api, "score_custom_task", fake_score)

    response = client.post(
        "/api/ai/score-task",
        json={
            "name": "Clean bedroom",
            "description": "Vacuum and organize the bedroom.",
            "time_limit_minutes": 60
        }
    )

    assert response.status_code == 200
    assert response.json()["point_value"] == 25


# TEST 2: Reject an invalid time limit
def test_invalid_time_limit():

    response = client.post(
        "/api/ai/score-task",
        json={
            "name": "Clean bedroom",
            "description": "Clean the room.",
            "time_limit_minutes": 0
        }
    )

    assert response.status_code == 422


# TEST 3: Accept valid photo evidence
def test_verify_success(monkeypatch):

    def fake_verify(*args):
        return EvidenceResult(
            verified=True,
            reason="Photo supports task completion."
        )

    monkeypatch.setattr(gemini_api, "verify_evidence", fake_verify)

    response = client.post(
        "/api/ai/verify",
        data={
            "task_name": "Clean desk",
            "task_description": "Organize the desk."
        },
        files={
            "image": (
                "test.jpg",
                create_test_image(),
                "image/jpeg"
            )
        }
    )

    assert response.status_code == 200
    assert response.json()["verified"] is True


# TEST 4: Reject insufficient photo evidence
def test_verify_rejection(monkeypatch):

    def fake_verify(*args):
        return EvidenceResult(
            verified=False,
            reason="Image does not prove completion."
        )

    monkeypatch.setattr(gemini_api, "verify_evidence", fake_verify)

    response = client.post(
        "/api/ai/verify",
        data={
            "task_name": "Wash dishes",
            "task_description": "Wash all dishes."
        },
        files={
            "image": (
                "test.jpg",
                create_test_image(),
                "image/jpeg"
            )
        }
    )

    assert response.status_code == 200
    assert response.json()["verified"] is False


# TEST 5: Reject a non-image upload
def test_invalid_image():

    response = client.post(
        "/api/ai/verify",
        data={
            "task_name": "Clean desk",
            "task_description": "Organize desk."
        },
        files={
            "image": (
                "test.txt",
                b"This is not an image",
                "text/plain"
            )
        }
    )

    assert response.status_code == 400


# TEST 6: Reject missing required fields
def test_missing_task_name():

    response = client.post(
        "/api/ai/verify",
        data={
            "task_description": "Clean the desk."
        },
        files={
            "image": (
                "test.jpg",
                create_test_image(),
                "image/jpeg"
            )
        }
    )

    assert response.status_code == 422


# TEST 7: Handle a Gemini service failure
def test_gemini_unavailable(monkeypatch):

    def fake_failure(*args):
        raise RuntimeError("Simulated Gemini outage")

    monkeypatch.setattr(gemini_api, "score_custom_task", fake_failure)

    response = client.post(
        "/api/ai/score-task",
        json={
            "name": "Clean bedroom",
            "description": "Organize and vacuum.",
            "time_limit_minutes": 60
        }
    )

    assert response.status_code == 503
    assert response.json()["detail"] == (
        "Task scoring service unavailable."
    )
