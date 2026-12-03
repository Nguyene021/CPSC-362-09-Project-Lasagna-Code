import os
import time
from dotenv import load_dotenv
from google import genai
from google.genai import types
from pydantic import BaseModel, Field

# 1. Connect environment
load_dotenv()

# Ordered fallback chain (deduplicated at runtime)
DEFAULT_FALLBACK_MODELS = [
    "gemini-3.5-flash-lite",
    "gemini-3.1-flash-lite",
    "gemini-3.6-flash",
    "gemini-3.8-flash",
]

TRANSIENT_ERROR_MARKERS = ("503", "UNAVAILABLE", "429", "RESOURCE_EXHAUSTED")


# 2. Define the exact JSON structures Gemini must return
class TaskScoreResult(BaseModel):
    point_value: int = Field(ge=1, le=50)
    reason: str


class EvidenceResult(BaseModel):
    verified: bool
    reason: str


class GeminiAPI:
    @staticmethod
    def _get_model_chain():
        primary = os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite")
        return list(dict.fromkeys([primary, *DEFAULT_FALLBACK_MODELS]))

    @staticmethod
    def _generate_with_fallback(contents, config):
        client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))
        last_err = None

        for model in GeminiAPI._get_model_chain():
            try:
                return client.models.generate_content(
                    model=model,
                    contents=contents,
                    config=config,
                )
            except Exception as e:
                last_err = e
                err_str = str(e)
                if any(marker in err_str for marker in TRANSIENT_ERROR_MARKERS):
                    print(f"[GeminiAPI] {model} hit transient error ({err_str[:80]}...), trying fallback...")
                    time.sleep(0.5)
                    continue
                raise

        if last_err is not None:
            raise last_err
        raise RuntimeError("No Gemini models configured")

    @staticmethod
    def scoreCustomTask(task_name, task_description, time_limit_minutes):
        prompt = f"""
        Evaluate the difficulty of this task from 1 to 50 points.
        Task: {task_name}
        Description: {task_description}
        Time Limit: {time_limit_minutes} minutes
        """

        try:
            response = GeminiAPI._generate_with_fallback(
                contents=prompt,
                config=types.GenerateContentConfig(
                    system_instruction="You are the Pawgress task difficulty evaluator. Do not reward exaggerated descriptions.",
                    response_mime_type="application/json",
                    response_schema=TaskScoreResult,
                    temperature=0,
                ),
            )

            if not response.text:
                raise ValueError("Gemini returned an empty response")
            data = TaskScoreResult.model_validate_json(response.text)
            return {"success": True, "points": data.point_value, "reason": data.reason}

        except Exception as e:
            return {"success": False, "error": str(e)}

    @staticmethod
    def verifyEvidence(task_name, task_description, image_bytes, mime_type):
        prompt = f"""
        Task: {task_name}
        Description: {task_description}
        Examine this photo. Does it provide sufficient evidence that the task was completed?
        """

        try:
            response = GeminiAPI._generate_with_fallback(
                contents=[
                    types.Part.from_bytes(data=image_bytes, mime_type=mime_type),
                    prompt,
                ],
                config=types.GenerateContentConfig(
                    system_instruction="You are the photo evidence evaluator for Pawgress. Reject unclear or unrelated images.",
                    response_mime_type="application/json",
                    response_schema=EvidenceResult,
                    temperature=0,
                ),
            )

            if not response.text:
                raise ValueError("Gemini returned an empty response")
            data = EvidenceResult.model_validate_json(response.text)
            return {"success": True, "verified": data.verified, "reason": data.reason}

        except Exception as e:
            return {"success": False, "error": str(e)}