"""
Pure streak-calculation logic. No database, no network - just dates in,
new streak state out. Kept separate from the DB layer specifically so it's
testable without touching Supabase.
"""

from datetime import date


def compute_streak_update(last_activity_date: date | None, current_streak: int, longest_streak: int, today: date) -> dict:
    """
    Rules:
    - No prior activity, or last activity was before yesterday: streak resets to 1
    - Last activity was yesterday: streak increments
    - Last activity was already today: no change (already counted today's activity)
    - longest_streak is updated if the new current_streak exceeds it
    """
    if last_activity_date == today:
        new_streak = current_streak
    elif last_activity_date is not None and (today - last_activity_date).days == 1:
        new_streak = current_streak + 1
    else:
        new_streak = 1

    new_longest = max(longest_streak, new_streak)

    return {
        "current_streak": new_streak,
        "longest_streak": new_longest,
        "last_activity_date": today,
        "streak_continued_today": last_activity_date != today,
    }
