"""
Pure achievement-evaluation logic. Given a stats snapshot, returns which
achievement keys the user has newly earned (compared against what they
already had) - no database access here, that's the caller's job.
"""

ACHIEVEMENT_DEFINITIONS = {
    "first_steps": {
        "name": "First Steps",
        "description": "Complete your first quiz",
        "check": lambda stats: stats["total_quizzes"] >= 1,
    },
    "problem_solver": {
        "name": "Problem Solver",
        "description": "Complete 10 quizzes",
        "check": lambda stats: stats["total_quizzes"] >= 10,
    },
    "sharp_mind": {
        "name": "Sharp Mind",
        "description": "Score 80% or higher on a quiz",
        "check": lambda stats: stats["best_score"] >= 80,
    },
    "streak_master": {
        "name": "Streak Master",
        "description": "Maintain a 7-day streak",
        "check": lambda stats: stats["current_streak"] >= 7,
    },
    "century_club": {
        "name": "Century Club",
        "description": "Earn 1000 total points",
        "check": lambda stats: stats["total_points"] >= 1000,
    },
    "explorer": {
        "name": "Explorer",
        "description": "Score at least 50% in all four categories in one quiz",
        "check": lambda stats: stats.get("all_categories_50_plus", False),
    },
}


def evaluate_new_achievements(stats: dict, already_earned: set[str]) -> list[dict]:
    """Returns achievement definitions (with their key) that stats now
    qualify for but weren't already in already_earned. Order matches
    ACHIEVEMENT_DEFINITIONS insertion order for consistent display."""
    newly_earned = []
    for key, definition in ACHIEVEMENT_DEFINITIONS.items():
        if key in already_earned:
            continue
        if definition["check"](stats):
            newly_earned.append({
                "key": key,
                "name": definition["name"],
                "description": definition["description"],
            })
    return newly_earned
