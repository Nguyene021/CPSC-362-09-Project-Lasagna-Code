
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from backend.database import check_database_connection
from backend.task_api import router as task_router
from backend.gemini_api import router as gemini_router


# Database connection on startup
@asynccontextmanager
async def lifespan(app: FastAPI):
    check_database_connection()
    yield


# Main FastAPI application
app = FastAPI(
    title="Pawgress API",
    description="Backend API for Pawgress",
    version="1.0.0",
    lifespan=lifespan,
)


# Allow the React frontend to communicate
# with the backend during development
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:3000",
        "http://127.0.0.1:3000",
        "http://localhost:5173",
        "http://127.0.0.1:5173",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# Register the two API modules
app.include_router(task_router)
app.include_router(gemini_router)


@app.get("/health")
def health_check():
    return {"status": "ok"}
