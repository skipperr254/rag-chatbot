from typing import Optional

from pydantic import BaseModel


class ChatRequest(BaseModel):
    conversation_id: Optional[str] = None
    message: str


class SourceRefOut(BaseModel):
    id: int
    title: str
    section: str
    url: Optional[str]
    snippet: str
