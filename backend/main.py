import logging
from io import BytesIO

from fastapi import FastAPI, File, Form, UploadFile, HTTPException
from PIL import Image, UnidentifiedImageError
from starlette.concurrency import run_in_threadpool
from pydantic import BaseModel, Field

from backend.gemini_service import (
    EvidenceResult,
    TaskScoreResult,
    verify_evidence,
    score_custom_task
)

app = FastAPI(title="Pawgress API")

logger = logging.getLogger(__name__)

# Maximum upload size: 5 MB
MAX_IMAGE_SIZE = 5 * 1024 * 1024

ALLOWED_FORMATS = {
    "JPEG": "image/jpeg",
    "PNG": "image/png",
    "WEBP": "image/webp",
}


# Test whether the backend is running
@app.get("/")
def home():
    return {"message": "Pawgress backend is running!"}


# Send photo evidence to Gemini
@app.post("/api/ai/verify", response_model=EvidenceResult)
async def verify_task(
    task_name: str = Form(min_length=1, max_length=100),
    task_description: str = Form(
        min_length=1, max_length=500
    ),
    image: UploadFile = File(...)
):

    # Read image, allowing no more than 5 MB
    image_bytes = await image.read(MAX_IMAGE_SIZE + 1)

    if not image_bytes or len(image_bytes) > MAX_IMAGE_SIZE:
        raise HTTPException(
            status_code=400,
            detail="Image must be between 1 byte and 5 MB."
        )

    # Verify that the uploaded bytes are a real image
    try:
        with Image.open(BytesIO(image_bytes)) as img:
            image_format = img.format

            if img.width * img.height > 12_000_000:
                raise ValueError("Image dimensions too large")

            img.verify()

    except (
        UnidentifiedImageError,
        OSError,
        ValueError,
        Image.DecompressionBombError
    ):
        raise HTTPException(
            status_code=400,
            detail="Invalid or oversized image."
        )

    mime_type = ALLOWED_FORMATS.get(image_format)

    if mime_type is None:
        raise HTTPException(
            status_code=400,
            detail="Only JPEG, PNG, and WEBP are supported."
        )

    # Call your existing Gemini function
    try:
        result = await run_in_threadpool(
            verify_evidence,
            task_name,
            task_description,
            image_bytes,
            mime_type
        )
        return result

    except Exception:
        logger.exception("Gemini verification failed")
        raise HTTPException(
            status_code=503,
            detail="Verification service unavailable."
        )


# Request format for a custom task
class CustomTaskRequest(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    description: str = Field(
        min_length=1,
        max_length=500
    )
    time_limit_minutes: int = Field(ge=1, le=1440)


# Send a custom task to Gemini for difficulty scoring
@app.post(
    "/api/ai/score-task",
    response_model=TaskScoreResult
)
async def score_task(task: CustomTaskRequest):

    try:
        result = await run_in_threadpool(
            score_custom_task,
            task.name,
            task.description,
            task.time_limit_minutes
        )

        return result

    except Exception:
        logger.exception("Gemini task scoring failed")

        raise HTTPException(
            status_code=503,
            detail="Task scoring service unavailable."
        )
