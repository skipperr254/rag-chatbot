class ConversationStore:
    """Plain in-process, in-memory chat history. Ephemeral by design -- this
    is a single-process portfolio demo, not production infra with real
    persistence (see README "Future improvements")."""

    def __init__(self) -> None:
        self._conversations: dict[str, list[dict]] = {}

    def get(self, conversation_id: str) -> list[dict]:
        return self._conversations.setdefault(conversation_id, [])

    def append(self, conversation_id: str, role: str, content: str) -> None:
        self.get(conversation_id).append({"role": role, "content": content})

    def recent(self, conversation_id: str, n: int = 6) -> list[dict]:
        return self.get(conversation_id)[-n:]


store = ConversationStore()
