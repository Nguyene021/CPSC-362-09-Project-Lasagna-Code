
from io import BytesIO

from fastapi import FastAPI
from fastapi.testclient import TestClient
from PIL import Image

from backend.app.routes import ai
from backend.gemini_service import EvidenceResult, TaskScoreResult


# Create a test app using our new AI router
app = FastAPI()
app.include_router(ai.router)

client = TestClient(app)


def create_test_image():
    image = Image.new("RGB", (100, 100), "white")
    buffer = BytesIO()
    image.save(buffer, format="JPEG")
    return buffer.getvalue()


# TEST 1: Both AI endpoints are registered
def test_ai_routes_registered():
    paths = app.openapi()["paths"]

    assert "/api/ai/verify" in paths
    assert "/api/ai/score-task" in paths


# TEST 2: Gemini task scoring works through the router
def test_ai_scoring(monkeypatch):

    def fake_score(*args):
        return TaskScoreResult(
            point_value=30,
            reason="Moderately difficult task."
        )

    monkeypatch.setattr(ai, "score_custom_task", fake_score)

    response = client.post(
        "/api/ai/score-task",
        json={
            "name": "Clean bedroom",
            "description": "Vacuum and organize the room.",
            "time_limit_minutes": 60
        }
    )

    assert response.status_code == 200
    assert response.json()["point_value"] == 30


# TEST 3: Photo verification works through the router
def test_ai_verification(monkeypatch):

    def fake_verify(*args):
        return EvidenceResult(
            verified=True,
            reason="Photo supports task completion."
        )

    monkeypatch.setattr(ai, "verify_evidence", fake_verify)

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
