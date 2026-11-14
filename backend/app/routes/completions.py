
import logging
from io import BytesIO

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from pydantic import BaseModel
from PIL import Image, UnidentifiedImageError
from starlette.concurrency import run_in_threadpool

from backend.app.services.task_completion import complete_task


router = APIRouter(
    prefix="/api/tasks",
    tags=["task-completion"]
)

logger = logging.getLogger(__name__)

MAX_IMAGE_SIZE = 5 * 1024 * 1024

ALLOWED_FORMATS = {
    "JPEG": "image/jpeg",
    "PNG": "image/png",
    "WEBP": "image/webp"
}


class CompletionResponse(BaseModel):
    task_id: str
    verified: bool
    points_awarded: int
    reason: str


# Temporary security guard.
# Replace this with real authentication before deployment.
def get_authenticated_user_id():
    raise HTTPException(
        status_code=503,
        detail="Task rewards require authentication."
    )


# Load the MongoDB collection only when needed
def get_users_collection():
    from app.database import users_col
    return users_col


@router.post(
    "/{task_id}/complete",
    response_model=CompletionResponse
)
async def complete_task_endpoint(
    task_id: str,
    image: UploadFile = File(...),
    user_id: str = Depends(get_authenticated_user_id),
    users_collection=Depends(get_users_collection)
):
    # Read image with a 5 MB limit
    image_bytes = await image.read(MAX_IMAGE_SIZE + 1)
    await image.close()

    if not image_bytes or len(image_bytes) > MAX_IMAGE_SIZE:
        raise HTTPException(
            status_code=400,
            detail="Image must be between 1 byte and 5 MB."
        )

    # Validate actual image format
    try:
        with Image.open(BytesIO(image_bytes)) as img:
            image_format = img.format

            if img.width * img.height > 12_000_000:
                raise ValueError("Image too large")

            img.verify()

    except (
        UnidentifiedImageError,
        OSError,
        ValueError,
        Image.DecompressionBombError
    ):
        raise HTTPException(
            status_code=400,
            detail="Invalid image."
        )

    mime_type = ALLOWED_FORMATS.get(image_format)

    if mime_type is None:
        raise HTTPException(
            status_code=400,
            detail="Unsupported image format."
        )

    try:
        return await run_in_threadpool(
            complete_task,
            user_id,
            task_id,
            image_bytes,
            mime_type,
            users_collection
        )

    except HTTPException:
        raise

    except Exception:
        logger.exception("Task completion failed")
        raise HTTPException(
            status_code=503,
            detail="Task completion service unavailable."
        )
