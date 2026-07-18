from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from app.core.config import settings
from app.routers import health, quiz, insights, profile, public_config

app = FastAPI(title=settings.APP_NAME)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(health.router)
app.include_router(quiz.router)
app.include_router(insights.router)
app.include_router(profile.router)
app.include_router(public_config.router)

app.mount("/", StaticFiles(directory="app/static", html=True), name="static")
