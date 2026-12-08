import uuid
import re
import random
from datetime import datetime, timedelta
from io import BytesIO
from PIL import Image

from database import users_col
from GeminiAPI import GeminiAPI

MAX_IMAGE_SIZE = 10 * 1024 * 1024
ALLOWED_FORMATS = {"JPEG": "image/jpeg", "PNG": "image/png", "WEBP": "image/webp"}

MAX_ACTIVE_TASKS = 10
DAILY_TASK_COUNT = 2
EXPIRED_HUNGER_PENALTY = 5
MAX_EXPIRED_HUNGER_LOSS = 70

DAILY_TASK_POOL = [
    {"name": "Drink a full glass of water", "description": "Take a photo of your glass or water bottle", "pointValue": 10},
    {"name": "Make your bed", "description": "Photo of your neatly made bed", "pointValue": 15},
    {"name": "Clear your desk", "description": "Photo of your tidy desk surface", "pointValue": 20},
    {"name": "Wash the dishes", "description": "Photo of a clean, empty sink", "pointValue": 25},
    {"name": "Take out the trash", "description": "Photo of an emptied trash bin or tied bag", "pointValue": 20},
    {"name": "Read 15 pages", "description": "Photo of your open book or study notes", "pointValue": 20},
    {"name": "Go for a 15-minute walk", "description": "Photo taken outdoors during your walk", "pointValue": 25},
    {"name": "Stretch for 10 minutes", "description": "Photo of your workout mat or stretching space", "pointValue": 15},
    {"name": "Wipe down kitchen counters", "description": "Photo of clean kitchen countertops", "pointValue": 20},
    {"name": "Fold and put away laundry", "description": "Photo of folded clothes", "pointValue": 25},
    {"name": "Organize your backpack", "description": "Photo of your neatly packed bag", "pointValue": 15},
    {"name": "Write a to-do list", "description": "Photo of your written checklist for the day", "pointValue": 15},
    {"name": "Eat a piece of fruit", "description": "Photo of your fruit snack", "pointValue": 10},
    {"name": "Study for 30 minutes", "description": "Photo of your study setup or notes", "pointValue": 25},
    {"name": "Vacuum or sweep your floor", "description": "Photo of your clean room floor", "pointValue": 25},
    {"name": "Water your plants", "description": "Photo of a freshly watered plant", "pointValue": 15},
    {"name": "Clean your bathroom mirror", "description": "Photo of a spotless mirror", "pointValue": 15},
    {"name": "Prep a healthy meal", "description": "Photo of the meal you prepared", "pointValue": 25},
    {"name": "Review class notes", "description": "Photo of your notebook or lecture slides", "pointValue": 20},
    {"name": "Clean your keyboard/mouse", "description": "Photo of your clean peripherals", "pointValue": 15},
    {"name": "Sort your mail or papers", "description": "Photo of a neat stack of sorted papers", "pointValue": 15},
    {"name": "Do 20 pushups or squats", "description": "Photo of your workout space", "pointValue": 20},
    {"name": "Refill your water bottle", "description": "Photo of your full water bottle", "pointValue": 10},
    {"name": "Put away stray shoes", "description": "Photo of your shoes lined up neatly", "pointValue": 15},
    {"name": "Tidy up your nightstand", "description": "Photo of a clutter-free nightstand", "pointValue": 15},
]


def _parse_expire_time(raw_str: str) -> datetime:
    """Parses 'YYYY-MM-DD HH:MM' (local military time) with fallback for legacy ISO 'Z' strings."""
    if not raw_str:
        return datetime.min
    try:
        return datetime.strptime(raw_str, "%Y-%m-%d %H:%M")
    except ValueError:
        dt = datetime.fromisoformat(raw_str.replace("Z", "+00:00"))
        return dt.astimezone().replace(tzinfo=None)


def _to_military_datetime(due_date: str, due_time: str, meridiem: str):
    """Converts ('YYYY-MM-DD', '11:59', 'PM') -> (datetime, 'YYYY-MM-DD 23:59')."""
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", str(due_date).strip()):
        return None, "Invalid date format. Use YYYY-MM-DD."

    m = re.fullmatch(r"(\d{1,2}):(\d{2})", str(due_time).strip())
    if not m:
        return None, "Invalid time format. Use HH:MM (e.g. 11:59)."

    hour = int(m.group(1))
    minute = int(m.group(2))
    mer = str(meridiem).strip().upper()

    if not (1 <= hour <= 12) or not (0 <= minute <= 59):
        return None, "Time must be between 1:00 and 12:59."
    if mer not in ("AM", "PM"):
        return None, "Meridiem must be AM or PM."

    # 12-hour to 24-hour military conversion
    if mer == "AM" and hour == 12:
        hour_24 = 0
    elif mer == "PM" and hour != 12:
        hour_24 = hour + 12
    else:
        hour_24 = hour

    military_str = f"{due_date.strip()} {hour_24:02d}:{minute:02d}"
    try:
        dt = datetime.strptime(military_str, "%Y-%m-%d %H:%M")
    except ValueError:
        return None, "Invalid calendar date."

    if dt <= datetime.now():
        return None, "Due date and time must be in the future."

    return dt, military_str


class TaskAPI:

    @staticmethod
    def createCustomTask(uuid_str, name, description, due_date, due_time, meridiem):
        name = str(name).strip()
        description = str(description).strip()

        if not name or len(name) > 100:
            return {"success": False, "error": "Task name must be between 1 and 100 characters."}
        if not description or len(description) > 500:
            return {"success": False, "error": "Task description must be between 1 and 500 characters."}

        expiration_dt, military_or_err = _to_military_datetime(due_date, due_time, meridiem)
        if expiration_dt is None:
            return {"success": False, "error": military_or_err}

        user_record = users_col.find_one({"uuid": uuid_str}, {"_id": 0, "taskDict": 1})
        if not user_record:
            return {"success": False, "error": "User not found in database."}

        active_tasks = user_record.get("taskDict", {})
        if len(active_tasks) >= MAX_ACTIVE_TASKS:
            return {
                "success": False,
                "error": f"Maximum of {MAX_ACTIVE_TASKS} active tasks reached. Complete some first.",
            }

        minutes_until_due = max(1, int((expiration_dt - datetime.now()).total_seconds() // 60))
        ai_result = GeminiAPI.scoreCustomTask(name, description, minutes_until_due)
        if not ai_result.get("success"):
            return {"success": False, "error": ai_result.get("error", "AI scoring failed")}

        task_id = f"task_{uuid.uuid4().hex}"
        new_task = {
            "taskID": task_id,
            "name": name,
            "description": description,
            "expireTime": military_or_err,  # "YYYY-MM-DD HH:MM"
            "pointValue": ai_result["points"],
        }

        result = users_col.update_one(
            {"uuid": uuid_str},
            {"$set": {f"taskDict.{task_id}": new_task}},
        )
        if result.matched_count == 0:
            return {"success": False, "error": "Failed to save task to database."}

        return {"success": True, "task": new_task}

    @staticmethod
    def checkExpiredTasks(uuid_str):
        """Checks for expired tasks, removes them in MongoDB, docks pet hunger (max -70, floor 0), and returns them."""
        user = users_col.find_one(
            {"uuid": uuid_str},
            {"_id": 0, "taskDict": 1, "pet": 1},
        )
        if not user:
            return {"success": False, "error": "User not found."}

        task_dict = user.get("taskDict", {})
        now = datetime.now()
        expired_tasks = []
        unset_fields = {}

        for task_id, task in list(task_dict.items()):
            exp_dt = _parse_expire_time(task.get("expireTime", ""))
            if exp_dt <= now:
                expired_tasks.append(task)
                unset_fields[f"taskDict.{task_id}"] = ""
                del task_dict[task_id]

        current_hunger = user.get("pet", {}).get("currentHunger", 100)
        hunger_lost = 0

        if expired_tasks:
            hunger_lost = min(len(expired_tasks) * EXPIRED_HUNGER_PENALTY, MAX_EXPIRED_HUNGER_LOSS)
            new_hunger = max(0, current_hunger - hunger_lost)

            users_col.update_one(
                {"uuid": uuid_str},
                {
                    "$unset": unset_fields,
                    "$set": {"pet.currentHunger": new_hunger},
                },
            )
            current_hunger = new_hunger

        return {
            "success": True,
            "expired_tasks": expired_tasks,
            "hunger_lost": hunger_lost,
            "currentHunger": current_hunger,
            "taskDict": task_dict,
        }

    @staticmethod
    def assignDailyTasks(uuid_str):
        """Compares saved last_daily_date ('YYYY-MM-DD') to today; if it's a new date, assigns up to 2 random tasks."""
        user = users_col.find_one(
            {"uuid": uuid_str},
            {"_id": 0, "taskDict": 1, "last_daily_date": 1},
        )
        if not user:
            return {"success": False, "error": "User not found."}

        today_str = datetime.now().strftime("%Y-%m-%d")
        last_assigned_date = user.get("last_daily_date", "")

        # Already assigned today -> skip
        if last_assigned_date == today_str:
            return {"success": True, "assigned": [], "already_assigned_today": True}

        task_dict = user.get("taskDict", {})
        slots_available = max(0, MAX_ACTIVE_TASKS - len(task_dict))
        count_to_assign = min(DAILY_TASK_COUNT, slots_available)

        existing_names = {t.get("name", "").lower() for t in task_dict.values()}
        candidates = [t for t in DAILY_TASK_POOL if t["name"].lower() not in existing_names]

        chosen = random.sample(candidates, min(count_to_assign, len(candidates))) if count_to_assign > 0 else []
        expire_str = (datetime.now() + timedelta(hours=24)).strftime("%Y-%m-%d %H:%M")

        set_fields = {"last_daily_date": today_str}
        assigned = []

        for template in chosen:
            task_id = f"task_{uuid.uuid4().hex}"
            new_task = {
                "taskID": task_id,
                "name": template["name"],
                "description": template["description"],
                "expireTime": expire_str,
                "pointValue": template["pointValue"],
                "isDaily": True,
            }
            set_fields[f"taskDict.{task_id}"] = new_task
            assigned.append(new_task)

        users_col.update_one({"uuid": uuid_str}, {"$set": set_fields})

        return {"success": True, "assigned": assigned, "already_assigned_today": False}

    @staticmethod
    def completeTask(uuid_str, task_id, image_bytes):
        if not re.fullmatch(r"task_[A-Za-z0-9_]+", task_id):
            return {"success": False, "error": "Invalid task ID format"}

        if not image_bytes or len(image_bytes) > MAX_IMAGE_SIZE:
            return {"success": False, "error": "Image must be between 1 byte and 10MB"}

        try:
            with Image.open(BytesIO(image_bytes)) as img:
                image_format = img.format
                if img.width * img.height > 25_000_000:
                    return {"success": False, "error": "Image dimensions too large"}
                img.verify()
        except Exception:
            return {"success": False, "error": "Invalid or corrupt image payload"}

        mime_type = ALLOWED_FORMATS.get(image_format or "")
        if not mime_type:
            return {"success": False, "error": "Only JPEG, PNG, and WEBP supported"}

        task_path = f"taskDict.{task_id}"
        user = users_col.find_one({"uuid": uuid_str}, {"_id": 0, task_path: 1})

        if not user or "taskDict" not in user or task_id not in user["taskDict"]:
            return {"success": False, "error": "Task not found"}

        task = user["taskDict"][task_id]

        expiration = _parse_expire_time(task.get("expireTime", ""))
        if expiration <= datetime.now():
            return {"success": False, "error": "Task has expired"}

        description = task.get("description", "")
        task_name = task.get("name") or description

        verification = GeminiAPI.verifyEvidence(task_name, description, image_bytes, mime_type)

        if not verification.get("success") or not verification.get("verified"):
            return {
                "success": False,
                "verified": False,
                "reason": verification.get("reason") or verification.get("error") or "Evidence rejected or API failed",
            }

        if expiration <= datetime.now():
            return {"success": False, "error": "Task expired during verification"}

        points = task.get("pointValue", 0)
        result = users_col.update_one(
            {"uuid": uuid_str, f"{task_path}.pointValue": points},
            {
                "$inc": {"currency": points},
                "$unset": {task_path: ""},
            },
        )

        if result.matched_count == 0:
            return {"success": False, "error": "Task was already completed or removed"}

        return {
            "success": True,
            "verified": True,
            "points_awarded": points,
            "reason": verification["reason"],
        }