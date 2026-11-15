
import sys
from pathlib import Path

# Allow imports from our combined backend
sys.path.insert(
    0,
    str(Path(__file__).resolve().parents[1])
)

from fastapi import FastAPI
from fastapi.testclient import TestClient

from backend.task_api import router


app = FastAPI()
app.include_router(router)

client = TestClient(app)


def test_users_cannot_assign_own_points():
    response = client.post(
        "/api/tasks/?user_id=test-user",
        json={
            "description": "Give me free points",
            "expireTime": "2099-01-01T00:00:00Z",
            "pointValue": 100
        }
    )

    assert response.status_code == 503
    assert "disabled" in response.json()["detail"].lower()
