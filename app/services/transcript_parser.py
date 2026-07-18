"""
Splits a pasted chat transcript into {role, content} turns using common
speaker-label patterns (ChatGPT's "You said:" / "ChatGPT said:", plain
"User:" / "Assistant:", etc).

Returns None when no reliable turn structure is detected, rather than
guessing - the caller falls back to asking the LLM to distinguish speakers
itself in that case. Deterministic parsing beats prompting when the format
is recognizable; graceful fallback beats a fragile parser pretending to be
confident when it isn't.
"""

import re

USER_LABELS = r"(you|user|human|me)"
ASSISTANT_LABELS = r"(chatgpt|claude|gemini|assistant|ai|bot|copilot)"

USER_PATTERN = re.compile(rf"^{USER_LABELS}\s*(said)?\s*:\s*(.*)$", re.IGNORECASE)
ASSISTANT_PATTERN = re.compile(rf"^{ASSISTANT_LABELS}\s*(said)?\s*:\s*(.*)$", re.IGNORECASE)

MIN_USER_TURNS_FOR_RELIABLE_PARSE = 2


def parse_transcript(text: str) -> list[dict] | None:
    lines = text.split("\n")
    turns = []
    current_role = None
    current_lines = []

    def flush():
        if current_role and current_lines:
            content = "\n".join(current_lines).strip()
            if content:
                turns.append({"role": current_role, "content": content})

    for line in lines:
        stripped = line.strip()

        user_match = USER_PATTERN.match(stripped)
        assistant_match = ASSISTANT_PATTERN.match(stripped)

        if user_match:
            flush()
            current_role = "user"
            inline_content = user_match.group(3).strip()
            current_lines = [inline_content] if inline_content else []
        elif assistant_match:
            flush()
            current_role = "assistant"
            inline_content = assistant_match.group(3).strip()
            current_lines = [inline_content] if inline_content else []
        elif current_role:
            current_lines.append(line)
        # lines before the first detected marker are dropped (preamble/headers)

    flush()

    user_turn_count = sum(1 for t in turns if t["role"] == "user")
    if user_turn_count < MIN_USER_TURNS_FOR_RELIABLE_PARSE:
        return None

    return turns


def build_analysis_text(turns: list[dict], assistant_context_chars: int = 150) -> str:
    """Formats parsed turns so user messages are the primary material and
    assistant replies are clearly marked as background context only."""
    lines = []
    user_num = 0
    for turn in turns:
        if turn["role"] == "user":
            user_num += 1
            lines.append(f"[USER MESSAGE {user_num}]: {turn['content']}")
        else:
            snippet = turn["content"][:assistant_context_chars]
            if len(turn["content"]) > assistant_context_chars:
                snippet += "..."
            lines.append(f"[assistant replied, for context only]: {snippet}")
    return "\n\n".join(lines)
