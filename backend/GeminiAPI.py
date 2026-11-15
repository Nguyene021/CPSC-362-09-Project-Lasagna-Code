import os
from dotenv import load_dotenv
from google import genai
from google.genai import types
from pydantic import BaseModel, Field

# 1. Connect environment
load_dotenv()

# 2. Define the exact JSON structures Gemini must return
class TaskScoreResult(BaseModel):
    point_value: int = Field(ge=1, le=50)
    reason: str

class EvidenceResult(BaseModel):
    verified: bool
    reason: str

class GeminiAPI:
    @staticmethod
    def scoreCustomTask(task_name, task_description, time_limit_minutes):
        client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))
        
        prompt = f"""
        Evaluate the difficulty of this task from 1 to 50 points.
        Task: {task_name}
        Description: {task_description}
        Time Limit: {time_limit_minutes} minutes
        """
        
        try:
            response = client.models.generate_content(
                model=os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite"),
                contents=prompt,
                config=types.GenerateContentConfig(
                    system_instruction="You are the Pawgress task difficulty evaluator. Do not reward exaggerated descriptions.",
                    response_mime_type="application/json",
                    response_schema=TaskScoreResult,
                    temperature=0
                )
            )
            
            data = TaskScoreResult.model_validate_json(response.text)
            return {"success": True, "points": data.point_value, "reason": data.reason}
            
        except Exception as e:
            return {"success": False, "error": str(e)}

    @staticmethod
    def verifyEvidence(task_name, task_description, image_bytes, mime_type):
        client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))
        
        prompt = f"""
        Task: {task_name}
        Description: {task_description}
        Examine this photo. Does it provide sufficient evidence that the task was completed?
        """
        
        try:
            response = client.models.generate_content(
                model=os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite"),
                contents=[
                    types.Part.from_bytes(data=image_bytes, mime_type=mime_type),
                    prompt
                ],
                config=types.GenerateContentConfig(
                    system_instruction="You are the photo evidence evaluator for Pawgress. Reject unclear or unrelated images.",
                    response_mime_type="application/json",
                    response_schema=EvidenceResult,
                    temperature=0
                )
            )
            
            data = EvidenceResult.model_validate_json(response.text)
            return {"success": True, "verified": data.verified, "reason": data.reason}
            
        except Exception as e:
            return {"success": False, "error": str(e)}