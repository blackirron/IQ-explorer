from fastapi import APIRouter
from app.core.config import settings

router = APIRouter()


@router.get("/api/config")
async def get_public_config():
    return {
        "supabase_url": settings.SUPABASE_URL,
        "supabase_anon_key": settings.SUPABASE_ANON_KEY,
    }
