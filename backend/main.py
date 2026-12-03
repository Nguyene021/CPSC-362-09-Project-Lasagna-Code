from fastapi import FastAPI, UploadFile, File, Form
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Dict, Any
from datetime import datetime, timezone, timedelta
from fastapi.responses import JSONResponse
from database import users_col
from TaskAPI import TaskAPI
from RoomAPI import RoomAPI

app = FastAPI()

# Allow local frontend dev servers (Vite & CRA)
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "http://localhost:3000",
        "http://127.0.0.1:3000",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ==========================================
# REQUEST SCHEMAS
# ==========================================

class CreateTaskRequest(BaseModel):
    uuid: str
    task_name: str
    description: str
    time_limit: int  # Adjust type if your TaskAPI expects a string/float


class UpdateRoomRequest(BaseModel):
    uuid: str
    edit_data: Dict[str, Any]


# ==========================================
# ROUTES
# ==========================================

@app.get("/user/{uuid}")
def get_user(uuid: str):
    """Fetches initial tasks, points, and room inventory for the frontend."""
    # Exclude MongoDB's _id field so FastAPI can JSON-serialize cleanly
    user = users_col.find_one({"uuid": uuid}, {"_id": 0})
    if not user:
        return {"success": False, "error": "User not found"}
    return {"success": True, "user": user}


@app.post("/tasks/create")
def create_task(req: CreateTaskRequest):
    return TaskAPI.createCustomTask(
        req.uuid,
        req.task_name,
        req.description,
        req.time_limit
    )


@app.post("/tasks/complete")
async def complete_task(
    uuid: str = Form(...),
    task_id: str = Form(...),
    image: UploadFile = File(...)
):
    image_bytes = await image.read()
    return TaskAPI.completeTask(uuid, task_id, image_bytes)


@app.post("/room/update")
def update_room(req: UpdateRoomRequest):
    return RoomAPI.validateNewLayout(req.uuid, req.edit_data)

@app.get("/room/visit/{room_code}")
def visit_room(room_code: str):
    result = RoomAPI.visitRoom(room_code)
    if not result["success"]:
        status = 404 if result["error"] == "Room not found." else 400
        return JSONResponse(status_code=status, content=result)
    return result


@app.post("/test/reset")
def reset_test_user():
    """Resets the dedicated E2E test user to match TaskAPI & RoomAPI schemas."""
    future_expire = (
        datetime.now(timezone.utc) + timedelta(hours=24)
    ).isoformat().replace("+00:00", "Z")

    seed_user = {
        "uuid": "e2e_test_user",
        "currency": 0,
        "taskDict": {
            "task_seed_1": {
            "taskID": "task_seed_1",
            "name": "Clean desk",
            "description": "Clear clutter and wipe down desk surface",
            "pointValue": 50,
            "expireTime": future_expire
            },
            "task_seed_2": {
                "taskID": "task_seed_2",
                "name": "Wash dishes",
                "description": "Wash and dry all dishes in the sink",
                "pointValue": 40,
                "expireTime": future_expire
            }
        },
        "inventory": {
            "total_owned": {
                "chair": 2,
                "table": 2,
                "lamp": 2,
                "bed": 1
            },
            "placed_furniture": {
                "chair": [{"x": 1, "y": 1}, {"x": 2, "y": 2}],
                "bed": [{"x": 3, "y": 3}]
            }
        }
    }
    users_col.replace_one({"uuid": "e2e_test_user"}, seed_user, upsert=True)
    return {"success": True, "user": seed_user}