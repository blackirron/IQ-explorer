# IQ Explorer

Two honest, related features:

**Reasoning Quiz** - pattern recognition, verbal reasoning, logical
deduction, numerical reasoning, adaptive difficulty. Freshly generated
questions every time via LLM, not a fixed question bank.

**Conversation Insights** - paste a chat transcript (from Claude, ChatGPT,
Gemini, etc.) and get a reflection of your conversational *style* - how you
follow up, how many topics you cover, how you respond when given a vague
answer. No score, no intelligence claim, no mental-state speculation -
by design, not just by prompt instruction (see below).

## What this deliberately is NOT

Neither feature estimates IQ, intelligence, or cognitive ability, and the
app says so explicitly on the intro screen. A real IQ score comes from a
standardized, normed instrument (WAIS, Stanford-Binet, Raven's Matrices)
administered by a licensed psychologist - the norms against a real
population are what make the number meaningful. Neither an LLM-generated
puzzle quiz nor an LLM's read of your chat style has that validity.

This matters even more for Conversation Insights than the quiz: guessing
someone's intelligence from how they type in a casual AI chat would
systematically penalize non-native English speakers, people typing on
mobile, people with dyslexia or ADHD - none of which have anything to do
with intelligence. So this endpoint's response schema has **no numeric
score field at all** - verified in testing that even when a model tries to
inject `iq_estimate` or `intelligence_level` into its JSON output, Pydantic's
`response_model` silently strips it before it reaches the client. That's a
structural guarantee, not just a prompt asking nicely.

Reasoning Quiz results are framed as a "Reasoning Score" (0-100, this
session only) plus a per-category breakdown, with growth-oriented copy
regardless of outcome.

## How it works
- `app/services/question_generator.py` - category-specific prompts, one puzzle at a time
- `app/routers/quiz.py` - `/api/question` generates and hides the answer server-side; `/api/answer` verifies it. Correct answer is never sent to the client until after they've answered, and each question can only be answered once (in-memory store, popped on use)
- `app/routers/insights.py` - `/api/insights` analyzes a pasted transcript; response schema has no field a score could occupy
- `app/static/index.html` - two-tab UI; quiz mode has adaptive difficulty (2-correct streak moves up, 2-wrong moves down), rotates evenly through all 4 categories

## Run locally
```bash
pip install -r requirements.txt --break-system-packages
cp .env.example .env   # fill in GROQ_API_KEY
uvicorn app.main:app --reload
```

## Deploy (Render)
1. Push to a new GitHub repo
2. Render → New → Web Service → connect repo → Docker
3. Environment tab: `GROQ_API_KEY`, `ENVIRONMENT=production`
4. Deploy — health check is `/health`

## Known limitation
The in-memory answer store isn't backed by a database - fine at portfolio
traffic levels, but would need Redis or similar for real concurrent-user
scale, and doesn't survive a server restart mid-quiz.

## Future Scope
- Improve quiz at answers
- Utilise only the user written prompts for IQ estimation and llm response only for context
