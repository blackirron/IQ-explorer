from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field

from app.core.security import verify_token
from app.services.llm_client import ask_llm
from app.services.json_utils import extract_json_object
from app.services.transcript_parser import parse_transcript, build_analysis_text

router = APIRouter()

MIN_CHARS = 300
MAX_CHARS = 8000

BASE_INSTRUCTIONS = (
    "You analyze a pasted AI-chat transcript for observable CONVERSATIONAL "
    "STYLE patterns only - how someone asks questions, follows up, and "
    "engages with a topic. This is explicitly NOT an assessment of "
    "intelligence, cognitive ability, or IQ, and NEVER an assessment of "
    "mental health, personality disorders, or emotional state. You must "
    "never mention IQ, intelligence level, cognitive ability, or any "
    "numeric score anywhere in your response. You must never speculate "
    "about the person's mental state, diagnosis, or psychological "
    "condition - stick strictly to describing HOW they communicate, not "
    "WHY or what it means about them as a person.\n"
    "\n"
    "Ground everything in specific, real details from the actual "
    "transcript - paraphrase real moments, don't write generic "
    "horoscope-style statements that could apply to anyone. Tone: warm, "
    "specific, a little playful - like a clever friend noticing your "
    "conversational habits, not a clinical report.\n"
)

STRUCTURED_ADDENDUM = (
    "\nThe transcript below has already been split into turns for you. "
    "Lines marked [USER MESSAGE N] are the actual human's words - base your "
    "entire analysis on these. Lines marked '[assistant replied, for context "
    "only]' are the AI's responses, included ONLY so you understand what the "
    "human was reacting to - never analyze the assistant's writing style, "
    "vocabulary, or tone. This distinction matters: judging someone by an "
    "AI's writing would be analyzing the wrong party entirely.\n"
)

RAW_ADDENDUM = (
    "\nThis transcript doesn't have clearly marked speakers. Use context to "
    "infer which lines are the human user versus the AI assistant - "
    "typically the AI's replies are longer, more structured, and expository, "
    "while the human's messages are shorter, more casual, and reactive. "
    "Base your analysis ONLY on what you infer to be the human's messages; "
    "use anything you infer to be the AI's replies purely as context for "
    "what was being discussed, never as material to analyze for style.\n"
)

SYSTEM_PROMPT_STRUCTURED = (
    BASE_INSTRUCTIONS
    + STRUCTURED_ADDENDUM
    + "\nRespond with ONLY a JSON object, no other text, no markdown fences, "
    "in exactly this shape: "
    '{"archetype": "<a short, fun 2-4 word label for their dominant '
    'conversational style, e.g. \'The Deep Diver\', \'The Practical Solver\'>", '
    '"archetype_blurb": "<one warm sentence explaining what that label means>", '
    '"traits": [{"name": "<trait name like Curiosity, Topic Range, '
    'Follow-Through, Communication Style>", "description": "<1-2 sentences, '
    'specific to this transcript>"}, ...exactly 4 traits...], '
    '"notable_moment": "<one specific paraphrased moment from the actual '
    'transcript that stood out, and why>"}'
)

SYSTEM_PROMPT_RAW = (
    BASE_INSTRUCTIONS
    + RAW_ADDENDUM
    + "\nRespond with ONLY a JSON object, no other text, no markdown fences, "
    "in exactly this shape: "
    '{"archetype": "<a short, fun 2-4 word label for their dominant '
    'conversational style, e.g. \'The Deep Diver\', \'The Practical Solver\'>", '
    '"archetype_blurb": "<one warm sentence explaining what that label means>", '
    '"traits": [{"name": "<trait name like Curiosity, Topic Range, '
    'Follow-Through, Communication Style>", "description": "<1-2 sentences, '
    'specific to this transcript>"}, ...exactly 4 traits...], '
    '"notable_moment": "<one specific paraphrased moment from the actual '
    'transcript that stood out, and why>"}'
)


class InsightsRequest(BaseModel):
    chat_text: str = Field(..., min_length=1)


class Trait(BaseModel):
    name: str
    description: str


class InsightsResponse(BaseModel):
    archetype: str
    archetype_blurb: str
    traits: list[Trait]
    notable_moment: str
    parse_mode: str  # "structured" or "raw" - surfaced so the UI can be honest about which path was used


@router.post("/api/insights", response_model=InsightsResponse, dependencies=[Depends(verify_token)])
async def analyze_conversation(payload: InsightsRequest):
    text = payload.chat_text.strip()

    if len(text) < MIN_CHARS:
        raise HTTPException(
            status_code=400,
            detail=f"Paste at least {MIN_CHARS} characters - too little conversation to reflect on meaningfully.",
        )
    if len(text) > MAX_CHARS:
        text = text[:MAX_CHARS]

    turns = parse_transcript(text)
    if turns:
        analysis_text = build_analysis_text(turns)
        system_prompt = SYSTEM_PROMPT_STRUCTURED
        parse_mode = "structured"
    else:
        analysis_text = text
        system_prompt = SYSTEM_PROMPT_RAW
        parse_mode = "raw"

    prompt = f"Here is the transcript:\n\n\"\"\"\n{analysis_text}\n\"\"\""

    last_error = None
    last_raw = ""
    parsed = None

    for attempt in range(2):
        try:
            raw = await ask_llm(prompt, system=system_prompt)
            last_raw = raw
            parsed = extract_json_object(raw)
            break
        except Exception as exc:
            last_error = exc
            continue

    if parsed is None:
        snippet = last_raw[:250].replace("\n", " ").strip() if last_raw else "(empty response)"
        raise HTTPException(
            status_code=502,
            detail=f"Analysis failed after 2 attempts: {last_error}. Model's last response started with: {snippet!r}",
        )

    archetype = str(parsed.get("archetype", "")).strip()
    archetype_blurb = str(parsed.get("archetype_blurb", "")).strip()
    notable_moment = str(parsed.get("notable_moment", "")).strip()
    raw_traits = parsed.get("traits", [])

    if not archetype or not isinstance(raw_traits, list) or len(raw_traits) == 0:
        raise HTTPException(status_code=502, detail="Model returned an incomplete analysis")

    traits = []
    for t in raw_traits[:4]:
        name = str(t.get("name", "")).strip()
        description = str(t.get("description", "")).strip()
        if name and description:
            traits.append(Trait(name=name, description=description))

    if not traits:
        raise HTTPException(status_code=502, detail="Model returned no valid traits")

    return InsightsResponse(
        archetype=archetype,
        archetype_blurb=archetype_blurb or "A distinct way of engaging with a conversation.",
        traits=traits,
        notable_moment=notable_moment or "No standout moment identified.",
        parse_mode=parse_mode,
    )
