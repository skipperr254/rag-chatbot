import re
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

CITATION_RE = re.compile(r"\[(\d+)\]")


def _generate_stream(conversation_id: str, message: str) -> Iterator[bytes]:
    history = store.recent(conversation_id)

    try:
        search_query = condense_question(history, message)
        retrieval = retrieve(search_query)
        system_prompt = build_system_prompt(retrieval.context)

        usage_sink: dict = {}
        full_answer = ""
        for token in stream_answer(system_prompt, history, message, usage_sink=usage_sink):
            full_answer += token
            yield ndjson_event({"type": "token", "text": token})

        # Retrieval returns its top-k regardless of relevance, so a source can
        # be lexically close to the query (e.g. "Django" + "dependency
        # injection" overlaps heavily with FastAPI's own docs on that topic)
        # without actually answering it -- a relevance-score threshold can't
        # reliably tell those apart (tested: a wrong-framework question can
        # still score as high as a genuinely relevant one). What's reliable is
        # whether the model actually cited the source in its answer, since the
        # system prompt requires citing every fact it uses and never inventing
        # a citation. So sources are only revealed once we know which ones (if
        # any) were actually used -- which also means they land after the
        # answer text instead of before it, matching normal chat UX.
        cited_ids = {int(n) for n in CITATION_RE.findall(full_answer)}
        cited_sources = [s for s in retrieval.sources if s.id in cited_ids]
        sources_payload = [
            {"id": s.id, "title": s.title, "section": s.section, "url": s.url, "snippet": s.snippet}
            for s in cited_sources
        ]
        yield ndjson_event({"type": "sources", "sources": sources_payload})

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
