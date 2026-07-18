import httpx
from fastapi import Header, HTTPException

from app.core.config import settings


async def get_current_user(authorization: str | None = Header(default=None)) -> dict:
    """Expects 'Authorization: Bearer <supabase access token>'. Verifies it
    against Supabase's own auth endpoint - we never decode/trust the token
    ourselves, Supabase is the source of truth on whether it's valid."""
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Missing or malformed Authorization header")

    token = authorization.removeprefix("Bearer ").strip()

    async with httpx.AsyncClient(timeout=10) as client:
        resp = await client.get(
            f"{settings.SUPABASE_URL}/auth/v1/user",
            headers={
                "apikey": settings.SUPABASE_ANON_KEY,
                "Authorization": f"Bearer {token}",
            },
        )

    if resp.status_code != 200:
        raise HTTPException(status_code=401, detail="Invalid or expired session - please log in again")

    user = resp.json()
    return {"id": user["id"], "email": user.get("email", "")}
