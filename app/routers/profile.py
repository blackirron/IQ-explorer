from datetime import date, datetime

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel

from app.core.supabase_auth import get_current_user
from app.core import supabase_client as db
from app.core.streaks import compute_streak_update
from app.core.achievements import evaluate_new_achievements, ACHIEVEMENT_DEFINITIONS

router = APIRouter()


class CategoryResult(BaseModel):
    correct: int
    total: int


class QuizCompleteRequest(BaseModel):
    score: int  # 0-100, matches the existing frontend's Reasoning Score
    category_breakdown: dict[str, CategoryResult]


def _parse_date(value: str | None) -> date | None:
    if not value:
        return None
    return datetime.fromisoformat(value).date()


@router.get("/api/me")
async def get_me(user: dict = Depends(get_current_user)):
    profile = await db.get_profile(user["id"])
    if profile is None:
        raise HTTPException(status_code=404, detail="Profile not found - this shouldn't happen if signup completed correctly")

    attempts = await db.get_quiz_attempts(user["id"])
    earned_keys = await db.get_earned_achievement_keys(user["id"])

    earned_achievements = [
        {"key": k, **{f: ACHIEVEMENT_DEFINITIONS[k][f] for f in ("name", "description")}}
        for k in earned_keys
        if k in ACHIEVEMENT_DEFINITIONS
    ]

    return {
        "username": profile["username"],
        "total_points": profile["total_points"],
        "current_streak": profile["current_streak"],
        "longest_streak": profile["longest_streak"],
        "total_quizzes": len(attempts),
        "average_score": round(sum(a["score"] for a in attempts) / len(attempts)) if attempts else 0,
        "recent_attempts": attempts[:10],
        "achievements": earned_achievements,
        "all_achievements": [
            {"key": k, "name": v["name"], "description": v["description"]}
            for k, v in ACHIEVEMENT_DEFINITIONS.items()
        ],
    }


@router.post("/api/quiz/complete")
async def complete_quiz(payload: QuizCompleteRequest, user: dict = Depends(get_current_user)):
    if not (0 <= payload.score <= 100):
        raise HTTPException(status_code=400, detail="score must be 0-100")

    profile = await db.get_profile(user["id"])
    if profile is None:
        raise HTTPException(status_code=404, detail="Profile not found")

    today = date.today()
    last_activity = _parse_date(profile.get("last_activity_date"))

    streak_update = compute_streak_update(
        last_activity_date=last_activity,
        current_streak=profile["current_streak"],
        longest_streak=profile["longest_streak"],
        today=today,
    )

    points_earned = payload.score
    new_total_points = profile["total_points"] + points_earned

    updated_profile = await db.update_profile(user["id"], {
        "total_points": new_total_points,
        "current_streak": streak_update["current_streak"],
        "longest_streak": streak_update["longest_streak"],
        "last_activity_date": streak_update["last_activity_date"].isoformat(),
    })

    breakdown_dict = {k: v.model_dump() for k, v in payload.category_breakdown.items()}
    await db.insert_quiz_attempt(user["id"], payload.score, breakdown_dict)

    attempts = await db.get_quiz_attempts(user["id"])
    all_categories_50_plus = all(
        (cat.correct / cat.total) >= 0.5 if cat.total > 0 else False
        for cat in payload.category_breakdown.values()
    )

    stats_for_achievements = {
        "total_quizzes": len(attempts),
        "best_score": max((a["score"] for a in attempts), default=payload.score),
        "current_streak": streak_update["current_streak"],
        "total_points": new_total_points,
        "all_categories_50_plus": all_categories_50_plus,
    }

    already_earned = await db.get_earned_achievement_keys(user["id"])
    new_achievements = evaluate_new_achievements(stats_for_achievements, already_earned)

    for achievement in new_achievements:
        await db.insert_achievement(user["id"], achievement["key"])

    return {
        "points_earned": points_earned,
        "total_points": new_total_points,
        "current_streak": streak_update["current_streak"],
        "streak_continued_today": streak_update["streak_continued_today"],
        "new_achievements": new_achievements,
    }


@router.get("/api/leaderboard")
async def leaderboard():
    return {"leaderboard": await db.get_leaderboard()}
