from fastapi import FastAPI, UploadFile, File, Form
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Dict, Any
from datetime import datetime, timezone, timedelta
from fastapi.responses import JSONResponse
from database import users_col
from TaskAPI import TaskAPI
from RoomAPI import RoomAPI
from StoreAPI import StoreAPI
from AuthAPI import AuthAPI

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

class BuyFurnitureRequest(BaseModel):
    uuid: str
    furniture_id: str
    amount: int = 1

class CreateTaskRequest(BaseModel):
    uuid: str
    task_name: str
    description: str
    due_date: str   # "YYYY-MM-DD"
    due_time: str   # "HH:MM" (12-hour)
    meridiem: str   # "AM" or "PM"

class DeleteTaskRequest(BaseModel):
    uuid: str
    task_id: str

class AuthRequest(BaseModel):
    username: str
    password: str

# ==========================================
# ROUTES
# ==========================================

@app.get("/user/{uuid}")
def get_user(uuid: str):
    """Syncs expired tasks + daily tasks on reload, then returns the fresh user profile."""
    if not users_col.find_one({"uuid": uuid}, {"_id": 1}):
        return {"success": False, "error": "User not found"}

    expired_res = TaskAPI.checkExpiredTasks(uuid)
    TaskAPI.assignDailyTasks(uuid)

    user = users_col.find_one({"uuid": uuid}, {"_id": 0, "password_hash": 0})
    return {
        "success": True,
        "user": user,
        "expired_tasks": expired_res.get("expired_tasks", []),
        "hunger_lost": expired_res.get("hunger_lost", 0),
    }

@app.post("/auth/register")
def register_user(req: AuthRequest):
    return AuthAPI.register(req.username, req.password)


@app.post("/auth/login")
def login_user(req: AuthRequest):
    return AuthAPI.login(req.username, req.password)


@app.post("/tasks/create")
def create_task(req: CreateTaskRequest):
    return TaskAPI.createCustomTask(
        req.uuid,
        req.task_name,
        req.description,
        req.due_date,
        req.due_time,
        req.meridiem,
    )

@app.post("/tasks/check-expired/{uuid}")
def check_expired_tasks(uuid: str):
    return TaskAPI.checkExpiredTasks(uuid)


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

@app.get("/shop/items")
def get_shop_items():
    return StoreAPI.getShopList()


@app.post("/shop/buy")
def buy_furniture(req: BuyFurnitureRequest):
    return StoreAPI.buyFurniture(req.uuid, req.furniture_id, req.amount)

class FeedPetRequest(BaseModel):
    uuid: str
    amount: int = 1

@app.post("/pet/feed")
def feed_pet(req: FeedPetRequest):
    return RoomAPI.feedPet(req.amount, req.uuid)


@app.post("/test/reset")
def reset_test_user():
    """Resets the dedicated E2E test user with full furniture, 99999 coins, and 5 tasks."""
    future_expire = (datetime.now() + timedelta(hours=24)).strftime("%Y-%m-%d %H:%M")

    seed_user = {
        "uuid": "e2e_test_user",
        "username": "mikey",
        "username_lower": "mikey",
        "password_hash": AuthAPI.hash_password("password123"),
        "room_code": "TEST01",
        "currency": 99999,
        "pet": {"currentHunger": 60},
        "last_daily_date": "",
        "taskDict": {
            "task_seed_1": {
                "taskID": "task_seed_1",
                "name": "Clean desk",
                "description": "Clear clutter and wipe down desk surface",
                "pointValue": 50,
                "expireTime": future_expire,
            },
            "task_seed_2": {
                "taskID": "task_seed_2",
                "name": "Wash dishes",
                "description": "Wash and dry all dishes in the sink",
                "pointValue": 40,
                "expireTime": future_expire,
            },
            "task_seed_3": {
                "taskID": "task_seed_3",
                "name": "Take out trash",
                "description": "Empty bedroom and kitchen trash bins",
                "pointValue": 30,
                "expireTime": future_expire,
            },
            "task_seed_4": {
                "taskID": "task_seed_4",
                "name": "Read 20 pages",
                "description": "Read 20 pages of a book or study notes",
                "pointValue": 45,
                "expireTime": future_expire,
            },
            "task_seed_5": {
                "taskID": "task_seed_5",
                "name": "Drink water",
                "description": "Finish a full bottle of water",
                "pointValue": 20,
                "expireTime": future_expire,
            },
        },
        "inventory": {
            "total_owned": {
                item_id: 2 for item_id in StoreAPI.masterShopDict.keys()
            },
            "placed_furniture": {},
        },
    }
    users_col.replace_one({"uuid": "e2e_test_user"}, seed_user, upsert=True)
    return {"success": True, "user": seed_user}