"""
Thin wrapper around Supabase's REST API (PostgREST). Uses the service_role
key, which bypasses Row Level Security - that's intentional here, since the
backend is the trusted layer that decides what a user is allowed to do
(after verifying their identity via core/supabase_auth.py). RLS in
schema.sql matters if the frontend ever talks to Supabase directly with
the anon key instead of going through this backend.
"""

import httpx
from app.core.config import settings


def _headers() -> dict:
    return {
        "apikey": settings.SUPABASE_SERVICE_ROLE_KEY,
        "Authorization": f"Bearer {settings.SUPABASE_SERVICE_ROLE_KEY}",
        "Content-Type": "application/json",
    }


def _rest_url(path: str) -> str:
    return f"{settings.SUPABASE_URL}/rest/v1/{path}"


async def get_profile(user_id: str) -> dict | None:
    async with httpx.AsyncClient(timeout=15) as client:
        resp = await client.get(
            _rest_url("profiles"),
            headers=_headers(),
            params={"id": f"eq.{user_id}", "select": "*"},
        )
        resp.raise_for_status()
        rows = resp.json()
        return rows[0] if rows else None


async def update_profile(user_id: str, fields: dict) -> dict:
    async with httpx.AsyncClient(timeout=15) as client:
        resp = await client.patch(
            _rest_url("profiles"),
            headers={**_headers(), "Prefer": "return=representation"},
            params={"id": f"eq.{user_id}"},
            json=fields,
        )
        resp.raise_for_status()
        rows = resp.json()
        return rows[0] if rows else {}


async def insert_quiz_attempt(user_id: str, score: int, category_breakdown: dict) -> dict:
    async with httpx.AsyncClient(timeout=15) as client:
        resp = await client.post(
            _rest_url("quiz_attempts"),
            headers={**_headers(), "Prefer": "return=representation"},
            json={"user_id": user_id, "score": score, "category_breakdown": category_breakdown},
        )
        resp.raise_for_status()
        rows = resp.json()
        return rows[0] if rows else {}


async def get_quiz_attempts(user_id: str) -> list[dict]:
    async with httpx.AsyncClient(timeout=15) as client:
        resp = await client.get(
            _rest_url("quiz_attempts"),
            headers=_headers(),
            params={"user_id": f"eq.{user_id}", "select": "*", "order": "completed_at.desc"},
        )
        resp.raise_for_status()
        return resp.json()


async def get_earned_achievement_keys(user_id: str) -> set[str]:
    async with httpx.AsyncClient(timeout=15) as client:
        resp = await client.get(
            _rest_url("achievements"),
            headers=_headers(),
            params={"user_id": f"eq.{user_id}", "select": "achievement_key"},
        )
        resp.raise_for_status()
        return {row["achievement_key"] for row in resp.json()}


async def insert_achievement(user_id: str, achievement_key: str) -> None:
    async with httpx.AsyncClient(timeout=15) as client:
        resp = await client.post(
            _rest_url("achievements"),
            headers=_headers(),
            json={"user_id": user_id, "achievement_key": achievement_key},
        )
        # 409 = already exists (the unique constraint doing its job on a
        # race condition) - not a real error, safe to ignore
        if resp.status_code not in (201, 409):
            resp.raise_for_status()


async def get_leaderboard() -> list[dict]:
    async with httpx.AsyncClient(timeout=15) as client:
        resp = await client.get(_rest_url("leaderboard"), headers=_headers())
        resp.raise_for_status()
        return resp.json()
