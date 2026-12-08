import uuid
import re
import secrets
import string
import bcrypt
from pymongo.errors import DuplicateKeyError

from database import users_col
from TaskAPI import TaskAPI

USERNAME_REGEX = re.compile(r"^[A-Za-z0-9_]{3,20}$")
ROOM_CODE_CHARS = string.ascii_uppercase + string.digits
STARTER_COINS = 100


def _ensure_indexes():
    """Enforces unique usernames and UUIDs without breaking legacy docs."""
    for field in ("username_lower", "uuid"):
        try:
            users_col.create_index(
                field,
                unique=True,
                partialFilterExpression={field: {"$type": "string"}},
            )
        except Exception:
            pass

_ensure_indexes()

def _generate_unique_uuid() -> str:
    while True:
        candidate = f"user_{uuid.uuid4().hex}"
        if not users_col.find_one({"uuid": candidate}, {"_id": 1}):
            return candidate

def _generate_unique_room_code() -> str:
    for _ in range(20):
        code = "".join(secrets.choice(ROOM_CODE_CHARS) for _ in range(6))
        if not users_col.find_one({"room_code": code}, {"_id": 1}):
            return code
    return uuid.uuid4().hex[:6].upper()


class AuthAPI:

    @staticmethod
    def hash_password(password: str) -> str:
        return bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")

    @staticmethod
    def verify_password(password: str, password_hash: str) -> bool:
        try:
            return bcrypt.checkpw(password.encode("utf-8"), password_hash.encode("utf-8"))
        except ValueError:
            return False

    @staticmethod
    def register(username: str, password: str):
        clean_username = str(username).strip()
        raw_password = str(password)

        if not USERNAME_REGEX.fullmatch(clean_username):
            return {
                "success": False,
                "error": "Username must be 3-20 characters (letters, numbers, underscores only).",
            }

        pw_bytes = raw_password.encode("utf-8")
        if len(raw_password) < 6:
            return {"success": False, "error": "Password must be at least 6 characters."}
        if len(pw_bytes) > 72:
            return {"success": False, "error": "Password must be 72 bytes or fewer."}

        username_lower = clean_username.lower()

        if users_col.find_one({"username_lower": username_lower}, {"_id": 1}):
            return {"success": False, "error": "Username is already taken."}

        new_uuid = _generate_unique_uuid()
        new_user = {
            "uuid": new_uuid,
            "username": clean_username,
            "username_lower": username_lower,
            "password_hash": AuthAPI.hash_password(raw_password),
            "room_code": _generate_unique_room_code(),
            "currency": STARTER_COINS,
            "pet": {"currentHunger": 100},
            "last_daily_date": "",
            "taskDict": {},
            "inventory": {
                "total_owned": {},
                "placed_furniture": {},
            },
        }

        try:
            users_col.insert_one(new_user)
        except DuplicateKeyError:
            return {"success": False, "error": "Username is already taken."}

        # Give new accounts their first batch of daily tasks immediately
        TaskAPI.assignDailyTasks(new_uuid)

        clean_user = users_col.find_one(
            {"uuid": new_uuid},
            {"_id": 0, "password_hash": 0},
        )
        return {
            "success": True,
            "user": clean_user,
            "expired_tasks": [],
            "hunger_lost": 0,
        }

    @staticmethod
    def login(username: str, password: str):
        clean_username = str(username).strip()
        raw_password = str(password)

        if not clean_username or not raw_password:
            return {"success": False, "error": "Username and password are required."}

        user = users_col.find_one({"username_lower": clean_username.lower()})
        if not user or "password_hash" not in user:
            return {"success": False, "error": "Invalid username or password."}

        if not AuthAPI.verify_password(raw_password, user["password_hash"]):
            return {"success": False, "error": "Invalid username or password."}

        user_uuid = user["uuid"]

        # Clear expired tasks first so freed slots can receive daily tasks
        expired_res = TaskAPI.checkExpiredTasks(user_uuid)
        TaskAPI.assignDailyTasks(user_uuid)

        clean_user = users_col.find_one(
            {"uuid": user_uuid},
            {"_id": 0, "password_hash": 0},
        )
        return {
            "success": True,
            "user": clean_user,
            "expired_tasks": expired_res.get("expired_tasks", []),
            "hunger_lost": expired_res.get("hunger_lost", 0),
        }