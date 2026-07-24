from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import settings
from app.database import init_db
from app.routers import complaints, chat


@asynccontextmanager
async def lifespan(_app: FastAPI):
    init_db()
    yield


app = FastAPI(
    title=settings.APP_NAME,
    description=(
        "AI-powered Customer Complaint Management System for API & FDF "
        "pharmaceutical manufacturing - AIVOA Round 1 Full Stack assessment."
    ),
    version="0.1.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/api/health", tags=["health"])
def health_check():
    return {
        "status": "ok",
        "app": settings.APP_NAME,
        "groq_model_fast": settings.GROQ_MODEL_FAST,
        "groq_model_reasoning": settings.GROQ_MODEL_REASONING,
        "groq_api_key_configured": bool(settings.GROQ_API_KEY),
    }


app.include_router(complaints.router)
app.include_router(chat.router)
