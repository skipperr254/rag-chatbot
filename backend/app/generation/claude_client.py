from typing import Iterator, Optional

import anthropic

from app.config import settings

_client: Optional[anthropic.Anthropic] = None


def _get_client() -> anthropic.Anthropic:
    global _client
    if _client is None:
        _client = anthropic.Anthropic(api_key=settings.anthropic_api_key, timeout=60.0)
    return _client


def stream_answer(
    system_prompt: str,
    history: list[dict],
    user_message: str,
    model: Optional[str] = None,
    max_tokens: int = 1024,
    usage_sink: Optional[dict] = None,
) -> Iterator[str]:
    """Stream the assistant's reply token-by-token. `history` is a list of
    {"role": "user"|"assistant", "content": str} dicts (already trimmed by
    the caller, see app/memory/store.py). If usage_sink is provided, it's
    populated with input/output token counts once the stream finishes --
    a generator can't `return` a value after yielding, so the caller passes
    in a dict to read after iterating."""
    client = _get_client()
    messages = [*history, {"role": "user", "content": user_message}]

    with client.messages.stream(
        model=model or settings.claude_model,
        max_tokens=max_tokens,
        system=system_prompt,
        messages=messages,
    ) as stream:
        yield from stream.text_stream
        usage = stream.get_final_message().usage
        print(f"  [usage] input_tokens={usage.input_tokens} output_tokens={usage.output_tokens}")
        if usage_sink is not None:
            usage_sink["input_tokens"] = usage.input_tokens
            usage_sink["output_tokens"] = usage.output_tokens
