import uuid
import re
from datetime import datetime, timedelta, timezone
from io import BytesIO
from PIL import Image

# Import shared database connection and AI utility
from database import users_col
from GeminiAPI import GeminiAPI 

MAX_IMAGE_SIZE = 10 * 1024 * 1024
ALLOWED_FORMATS = {"JPEG": "image/jpeg", "PNG": "image/png", "WEBP": "image/webp"}

class TaskAPI:
    
    @staticmethod
    def createCustomTask(uuid_str, name, description, time_limit_minutes):
        # 1. Type forcing and stripping
        name = str(name).strip()
        description = str(description).strip()
        
        # 2. String length validation
        if not name or len(name) > 100:
            return {"success": False, "error": "Task name must be between 1 and 100 characters."}
        if not description or len(description) > 500:
            return {"success": False, "error": "Task description must be between 1 and 500 characters."}
            
        # 3. Time limit boundary validation
        if type(time_limit_minutes) is not int or not (1 <= time_limit_minutes <= 1440):
            return {"success": False, "error": "Time limit must be an integer between 1 and 1440 minutes (24 hours)."}
            
        # 4. Database spam protection (20-task cap)
        user_record = users_col.find_one({"uuid": uuid_str}, {"_id": 0, "taskDict": 1})
        if not user_record:
             return {"success": False, "error": "User not found in database."}
             
        active_tasks = user_record.get("taskDict", {})
        if len(active_tasks) >= 20:
            return {"success": False, "error": "Maximum of 20 active tasks reached. Complete or delete some first."}
            
        # 5. Get score from Gemini 
        ai_result = GeminiAPI.scoreCustomTask(name, description, time_limit_minutes)
        if not ai_result.get("success"):
            return {"success": False, "error": ai_result.get("error", "AI scoring failed")}
            
        # 6. Build the MongoDB payload
        task_id = f"task_{uuid.uuid4().hex}"
        expiration = datetime.now(timezone.utc) + timedelta(minutes=time_limit_minutes)
        
        new_task = {
            "taskID": task_id,
            "name": name,
            "description": description,
            "expireTime": expiration.isoformat().replace("+00:00", "Z"),
            "pointValue": ai_result["points"]
        }
        
        # 7. Commit to database
        result = users_col.update_one(
            {"uuid": uuid_str},
            {"$set": {f"taskDict.{task_id}": new_task}}
        )
        
        if result.matched_count == 0:
            return {"success": False, "error": "Failed to save task to database."}
            
        return {"success": True, "task": new_task}

    @staticmethod
    def completeTask(uuid_str, task_id, image_bytes):
        # 1. Validate ID format and image security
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

        # 2. Fetch task details from MongoDB
        task_path = f"taskDict.{task_id}"
        user = users_col.find_one({"uuid": uuid_str}, {"_id": 0, task_path: 1})
        
        if not user or "taskDict" not in user or task_id not in user["taskDict"]:
            return {"success": False, "error": "Task not found"}
            
        task = user["taskDict"][task_id]
        
        # 3. Pre-flight Expiration Check
        raw_expiration = task.get("expireTime")
        expiration = datetime.fromisoformat(raw_expiration.replace("Z", "+00:00"))
        
        if expiration <= datetime.now(timezone.utc):
            return {"success": False, "error": "Task has expired"}

        # 4. Send to Gemini for verification
        description = task.get("description", "")
        task_name = task.get("name") or description
        
        verification = GeminiAPI.verifyEvidence(task_name, description, image_bytes, mime_type)
        
        if not verification.get("success") or not verification.get("verified"):
            return {
                "success": False, 
                "verified": False, 
                "reason": verification.get("reason") or verification.get("error") or "Evidence rejected or API failed"
            }

        # 5. Atomic transaction: Verify time again in the DB, award currency, and delete task
        points = task.get("pointValue", 0)
        
        result = users_col.update_one(
            {
                "uuid": uuid_str,
                f"{task_path}.pointValue": points,
                # The $expr ensures it hasn't expired between our check and this DB write
                "$expr": {"$gt": [{"$toDate": f"${task_path}.expireTime"}, "$$NOW"]}
            },
            {
                "$inc": {"currency": points},
                "$unset": {task_path: ""}
            }
        )

        if result.matched_count == 0:
            return {"success": False, "error": "Task expired or was already completed"}

        return {
            "success": True,
            "verified": True,
            "points_awarded": points,
            "reason": verification["reason"]
        }