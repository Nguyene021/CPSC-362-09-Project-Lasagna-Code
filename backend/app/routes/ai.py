
import logging
from io import BytesIO

from fastapi import APIRouter, File, Form, HTTPException, UploadFile
from pydantic import BaseModel, Field
from PIL import Image, UnidentifiedImageError
from starlette.concurrency import run_in_threadpool

from backend.gemini_service import (
    EvidenceResult,
    TaskScoreResult,
    verify_evidence,
    score_custom_task,
)

router = APIRouter(prefix="/api/ai", tags=["AI"])
logger = logging.getLogger(__name__)

MAX_IMAGE_SIZE = 5 * 1024 * 1024

ALLOWED_FORMATS = {
    "JPEG": "image/jpeg",
    "PNG": "image/png",
    "WEBP": "image/webp",
}


class CustomTaskRequest(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    description: str = Field(min_length=1, max_length=500)
    time_limit_minutes: int = Field(ge=1, le=1440)


@router.post("/verify", response_model=EvidenceResult)
async def verify_task(
    task_name: str = Form(min_length=1, max_length=100),
    task_description: str = Form(
        min_length=1, max_length=500
    ),
    image: UploadFile = File(...),
):
    image_bytes = await image.read(MAX_IMAGE_SIZE + 1)

    if not image_bytes or len(image_bytes) > MAX_IMAGE_SIZE:
        raise HTTPException(
            status_code=400,
            detail="Image must be between 1 byte and 5 MB."
        )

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
        Image.DecompressionBombError,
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

    try:
        return await run_in_threadpool(
            verify_evidence,
            task_name,
            task_description,
            image_bytes,
            mime_type,
        )

    except Exception:
        logger.exception("Gemini verification failed")
        raise HTTPException(
            status_code=503,
            detail="Verification service unavailable."
        )


@router.post("/score-task", response_model=TaskScoreResult)
async def score_task(task: CustomTaskRequest):
    try:
        return await run_in_threadpool(
            score_custom_task,
            task.name,
            task.description,
            task.time_limit_minutes,
        )

    except Exception:
        logger.exception("Gemini task scoring failed")
        raise HTTPException(
            status_code=503,
            detail="Task scoring service unavailable."
        )
