from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.database import check_database_connection
from app.routes.tasks import router as tasks_router
from app.routes.ai import router as ai_router
from app.routes.completions import router as completion_router
from app.routes.custom_tasks import router as custom_tasks_router


@asynccontextmanager
async def lifespan(app: FastAPI):
    check_database_connection()
    print("Connected to PawgressCluster!")
    yield


app = FastAPI(
    title="Pawgress API",
    lifespan=lifespan
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:3000",
        "http://localhost:5173"
    ],
    allow_credentials=True,
    allow_methods=["GET", "POST", "DELETE"],
    allow_headers=["*"]
)

app.include_router(tasks_router)
app.include_router(ai_router)
app.include_router(completion_router)
app.include_router(custom_tasks_router)

@app.get("/")
def home():
    return {"message": "Pawgress API is running"}