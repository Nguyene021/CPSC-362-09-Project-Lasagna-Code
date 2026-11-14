
import logging

from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
    status,
)
from pydantic import BaseModel, Field
from starlette.concurrency import run_in_threadpool

from backend.app.services.custom_tasks import (
    CustomTaskInput,
    create_custom_task,
)
from .completions import (
    get_authenticated_user_id,
    get_users_collection,
)


router = APIRouter(
    prefix="/api/tasks",
    tags=["custom-tasks"]
)

logger = logging.getLogger(__name__)


class CustomTaskResponse(BaseModel):
    taskID: str
    name: str
    description: str
    expireTime: str
    pointValue: int = Field(ge=1, le=50)


@router.post(
    "/custom",
    response_model=CustomTaskResponse,
    status_code=status.HTTP_201_CREATED,
)
async def create_custom_task_endpoint(
    task: CustomTaskInput,
    user_id: str = Depends(get_authenticated_user_id),
    users_collection=Depends(get_users_collection),
):
    try:
        return await run_in_threadpool(
            create_custom_task,
            user_id,
            task,
            users_collection,
        )

    except HTTPException:
        raise

    except Exception:
        logger.exception("Custom task creation failed")

        raise HTTPException(
            status_code=503,
            detail="Custom task creation unavailable.",
        )
