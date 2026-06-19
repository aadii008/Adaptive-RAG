from typing import Optional, Dict, List
from datetime import datetime

from langchain_core.chat_history import BaseChatMessageHistory
from langchain_community.chat_message_histories import ChatMessageHistory


class ChatInMemoryHistory:

    store: Dict[str, BaseChatMessageHistory] = {}
    metadata: Dict[str, dict] = {}

    @classmethod
    def get_session_history(
        cls,
        session_id: str,
        config: Optional[dict] = None,
    ) -> BaseChatMessageHistory:
        """
        Get or create chat history for a session.
        Use this for WRITING (sending messages).
        """
        if session_id not in cls.store:
            cls.store[session_id] = ChatMessageHistory()
            cls.metadata[session_id] = {
                "name": "Untitled",
                "created": datetime.utcnow().isoformat(),
                "updated": datetime.utcnow().isoformat(),
            }
        return cls.store[session_id]

    @classmethod
    def get_existing(cls, session_id: str) -> Optional[BaseChatMessageHistory]:
        """
        Return existing session or None — does NOT create a new entry.
        Use this for READING (loading history for display).
        """
        return cls.store.get(session_id)

    @classmethod
    def touch(cls, session_id: str) -> None:
        """Update the 'updated' timestamp when a new message arrives."""
        if session_id in cls.metadata:
            cls.metadata[session_id]["updated"] = datetime.utcnow().isoformat()

    @classmethod
    def rename(cls, session_id: str, name: str) -> None:
        """Rename a session."""
        if session_id in cls.metadata:
            cls.metadata[session_id]["name"] = name

    @classmethod
    def list_sessions(cls) -> List[dict]:
        """
        Return all sessions sorted by most recently updated.
        Filters out empty sessions (defense in depth against ghosts).
        """
        out = []
        for sid, meta in cls.metadata.items():
            history = cls.store.get(sid)
            count = len(history.messages) if history else 0

            if count == 0:
                continue

            out.append({
                "session_id": sid,
                "name": meta.get("name", "Untitled"),
                "created": meta.get("created"),
                "updated": meta.get("updated"),
                "message_count": count,
            })
        return sorted(out, key=lambda x: x["updated"] or "", reverse=True)

    @classmethod
    def clear_history(cls, session_id: str) -> None:
        """Delete a session entirely."""
        cls.store.pop(session_id, None)
        cls.metadata.pop(session_id, None)