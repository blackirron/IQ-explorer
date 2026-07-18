import uuid
from collections import OrderedDict

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel

from app.core.security import verify_token
from app.services.question_generator import generate_question, CATEGORIES, DIFFICULTIES

router = APIRouter()

# In-memory store: question_id -> {correct_index, explanation}. Capped and
# trimmed FIFO-style since this is a demo app, not backed by a database -
# fine for portfolio-scale traffic, would need Redis or similar at real scale.
_answer_store: "OrderedDict[str, dict]" = OrderedDict()
MAX_STORED_ANSWERS = 500


def _store_answer(question_id: str, correct_index: int, explanation: str):
    _answer_store[question_id] = {"correct_index": correct_index, "explanation": explanation}
    while len(_answer_store) > MAX_STORED_ANSWERS:
        _answer_store.popitem(last=False)


class QuestionRequest(BaseModel):
    category: str
    difficulty: str = "medium"


class QuestionResponse(BaseModel):
    question_id: str
    category: str
    difficulty: str
    prompt: str
    options: list[str]


class AnswerRequest(BaseModel):
    question_id: str
    selected_index: int


class AnswerResponse(BaseModel):
    correct: bool
    correct_index: int
    explanation: str


@router.get("/api/categories")
async def get_categories():
    return {"categories": CATEGORIES, "difficulties": DIFFICULTIES}


@router.post("/api/question", response_model=QuestionResponse, dependencies=[Depends(verify_token)])
async def get_question(payload: QuestionRequest):
    if payload.category not in CATEGORIES:
        raise HTTPException(status_code=400, detail=f"Unknown category. Use one of: {CATEGORIES}")
    if payload.difficulty not in DIFFICULTIES:
        raise HTTPException(status_code=400, detail=f"Unknown difficulty. Use one of: {DIFFICULTIES}")

    try:
        question = await generate_question(payload.category, payload.difficulty)
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"Question generation failed: {exc}")

    question_id = str(uuid.uuid4())
    _store_answer(question_id, question["correct_index"], question["explanation"])

    return QuestionResponse(
        question_id=question_id,
        category=question["category"],
        difficulty=question["difficulty"],
        prompt=question["prompt"],
        options=question["options"],
    )


@router.post("/api/answer", response_model=AnswerResponse, dependencies=[Depends(verify_token)])
async def submit_answer(payload: AnswerRequest):
    stored = _answer_store.pop(payload.question_id, None)
    if stored is None:
        raise HTTPException(
            status_code=404,
            detail="Question not found or already answered - it may have expired.",
        )

    if not (0 <= payload.selected_index <= 3):
        raise HTTPException(status_code=400, detail="selected_index must be 0-3")

    correct = payload.selected_index == stored["correct_index"]

    return AnswerResponse(
        correct=correct,
        correct_index=stored["correct_index"],
        explanation=stored["explanation"],
    )
