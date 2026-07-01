from typing import Optional

import anthropic

from app.config import settings

_client: Optional[anthropic.Anthropic] = None

CONDENSER_INSTRUCTIONS = (
    "Given the conversation so far and a new user message, rewrite the new message as a fully "
    "standalone question suitable for a documentation search engine. Return only the rewritten "
    "question, nothing else."
)


def _get_client() -> anthropic.Anthropic:
    global _client
    if _client is None:
        _client = anthropic.Anthropic(api_key=settings.anthropic_api_key, timeout=20.0)
    return _client


def condense_question(history: list[dict], user_message: str) -> str:
    """Rewrite a follow-up message (which may rely on pronouns/context) into
    a standalone question for embedding/retrieval only -- the original
    message + history is still what's sent to the main generation call, so
    the assistant's reply reads naturally. Skipped entirely on the first
    message of a conversation (no-op, and it's a wasted call anyway)."""
    if not history:
        return user_message

    client = _get_client()
    transcript = "\n".join(f"{m['role']}: {m['content']}" for m in history)
    response = client.messages.create(
        model=settings.condenser_model,
        max_tokens=200,
        system=CONDENSER_INSTRUCTIONS,
        messages=[
            {
                "role": "user",
                "content": f"Conversation so far:\n{transcript}\n\nNew message: {user_message}",
            }
        ],
    )
    return response.content[0].text.strip()
