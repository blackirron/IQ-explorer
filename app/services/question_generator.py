from app.services.llm_client import ask_llm
from app.services.json_utils import extract_json_object

CATEGORIES = ["pattern", "verbal", "logic", "numerical"]
DIFFICULTIES = ["easy", "medium", "hard"]

CATEGORY_BRIEFS = {
    "pattern": (
        "a sequence-completion puzzle (numbers, letters, or symbols). Give a "
        "sequence with a clear, single, derivable rule and ask what comes next."
    ),
    "verbal": (
        "a verbal reasoning puzzle: a word analogy (A is to B as C is to ?) or "
        "an odd-one-out among four words that share a category except one."
    ),
    "logic": (
        "a short deductive logic puzzle - 2-4 premises (e.g. 'All X are Y', "
        "'Some Y are Z') and a question about what must logically follow. "
        "Keep it solvable from the premises alone, no outside knowledge needed."
    ),
    "numerical": (
        "a numerical reasoning puzzle - a short word problem or number "
        "relationship that requires arithmetic or basic algebraic reasoning, "
        "not just recalling a fact."
    ),
}

DIFFICULTY_BRIEFS = {
    "easy": "should be solvable in under 15 seconds by most adults with a moment's thought",
    "medium": "should require genuine multi-step reasoning, solvable in 30-60 seconds",
    "hard": "should be genuinely challenging - multiple reasoning steps or a non-obvious rule, but still solvable from the information given, no trick questions or ambiguous wording",
}

SYSTEM_PROMPT_TEMPLATE = (
    "You write original reasoning puzzles for a casual cognitive-skills quiz. "
    "This is explicitly NOT a clinical or standardized IQ test - it's a fun "
    "reasoning exercise, so puzzles should be engaging and fair, never "
    "trick questions or reliant on obscure trivia.\n\n"
    "Write ONE {difficulty} difficulty puzzle that is {category_brief}\n\n"
    "Difficulty guidance: {difficulty_brief}\n\n"
    "Requirements:\n"
    "- Exactly ONE of the four options is unambiguously correct\n"
    "- The three distractors must be plausible but clearly wrong once reasoned through\n"
    "- Never reuse a well-known riddle or puzzle verbatim - write an original one\n"
    "- The explanation should teach the reasoning, not just restate the answer\n\n"
    "Respond with ONLY a JSON object, no other text, no markdown fences, in "
    "exactly this shape: "
    '{{"prompt": "<the puzzle text>", "options": ["<A>", "<B>", "<C>", "<D>"], '
    '"correct_index": <0-3>, "explanation": "<1-2 sentences teaching the reasoning>"}}'
)


async def generate_question(category: str, difficulty: str) -> dict:
    if category not in CATEGORIES:
        raise ValueError(f"Unknown category: {category}")
    if difficulty not in DIFFICULTIES:
        raise ValueError(f"Unknown difficulty: {difficulty}")

    system = SYSTEM_PROMPT_TEMPLATE.format(
        difficulty=difficulty,
        category_brief=CATEGORY_BRIEFS[category],
        difficulty_brief=DIFFICULTY_BRIEFS[difficulty],
    )

    last_error = None
    last_raw = ""

    for attempt in range(2):
        try:
            raw = await ask_llm("Generate the puzzle now.", system=system)
            last_raw = raw
            parsed = extract_json_object(raw)

            prompt = str(parsed.get("prompt", "")).strip()
            options = parsed.get("options", [])
            correct_index = parsed.get("correct_index")
            explanation = str(parsed.get("explanation", "")).strip()

            if not prompt or not isinstance(options, list) or len(options) != 4:
                raise ValueError("Model returned malformed question (missing prompt or wrong option count)")
            if not isinstance(correct_index, int) or not (0 <= correct_index <= 3):
                raise ValueError("Model returned invalid correct_index")

            return {
                "category": category,
                "difficulty": difficulty,
                "prompt": prompt,
                "options": [str(o).strip() for o in options],
                "correct_index": correct_index,
                "explanation": explanation or "No explanation provided.",
            }
        except Exception as exc:
            last_error = exc
            continue

    # Both attempts failed - surface what the model actually said, since
    # "No JSON object found" alone gives no way to diagnose why.
    snippet = last_raw[:250].replace("\n", " ").strip() if last_raw else "(empty response)"
    raise ValueError(
        f"Failed after 2 attempts: {last_error}. Model's last response started with: {snippet!r}"
    )
