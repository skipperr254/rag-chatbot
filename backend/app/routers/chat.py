import uuid
from typing import Iterator

from fastapi import APIRouter
from fastapi.responses import StreamingResponse

from app.generation.claude_client import stream_answer
from app.generation.condenser import condense_question
from app.generation.prompt import build_system_prompt
from app.memory.store import store
from app.models.schemas import ChatRequest
from app.retrieval.pipeline import retrieve
from app.streaming.ndjson import ndjson_event

router = APIRouter()


def _generate_stream(conversation_id: str, message: str) -> Iterator[bytes]:
    history = store.recent(conversation_id)

    try:
        search_query = condense_question(history, message)
        retrieval = retrieve(search_query)

        sources_payload = [
            {"id": s.id, "title": s.title, "section": s.section, "url": s.url, "snippet": s.snippet}
            for s in retrieval.sources
        ]
        yield ndjson_event({"type": "sources", "sources": sources_payload})

        system_prompt = build_system_prompt(retrieval.context)
        usage_sink: dict = {}
        full_answer = ""
        for token in stream_answer(system_prompt, history, message, usage_sink=usage_sink):
            full_answer += token
            yield ndjson_event({"type": "token", "text": token})

        store.append(conversation_id, "user", message)
        store.append(conversation_id, "assistant", full_answer)

        yield ndjson_event(
            {"type": "done", "conversation_id": conversation_id, "usage": usage_sink}
        )
    except Exception as exc:  # surface a clean error event instead of a bare 500 mid-stream
        yield ndjson_event({"type": "error", "message": str(exc)})


@router.post("/api/chat")
def chat(request: ChatRequest) -> StreamingResponse:
    conversation_id = request.conversation_id or str(uuid.uuid4())
    return StreamingResponse(
        _generate_stream(conversation_id, request.message),
        media_type="application/x-ndjson",
    )
