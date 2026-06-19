from datetime import datetime
from typing import List, Optional

from langchain_core.chat_history import BaseChatMessageHistory
from langchain_core.messages import BaseMessage, messages_from_dict

from db.mongo_client import db
from core.logger import logger


collection = db["chat_history"]


class MongoDBChatMessageHistory(BaseChatMessageHistory):

    def __init__(self, session_id: str):
        self.session_id = session_id

    async def add_message(self, message: BaseMessage) -> None:
        await collection.insert_one({
            "session_id": self.session_id,
            "type": message.type,
            "content": message.content,
            "additional_kwargs": message.additional_kwargs or {},
            "timestamp": datetime.utcnow(),
        })

    async def get_messages(self, limit: int = 1000) -> List[BaseMessage]:
        cursor = (
            collection
            .find({"session_id": self.session_id})
            .sort("timestamp", 1)
            .limit(limit)
        )
        docs = await cursor.to_list(length=limit)

        return messages_from_dict([
            {
                "type": d["type"],
                "data": {
                    "content": d["content"],
                    "additional_kwargs": d.get("additional_kwargs", {}),
                },
            }
            for d in docs
        ])

    async def clear(self) -> None:
        result = await collection.delete_many({"session_id": self.session_id})
        logger.info(
            f"Cleared session {self.session_id} "
            f"({result.deleted_count} messages)"
        )

class ChatHistory:
    @classmethod
    def get_session_history(
        cls,
        session_id: str,
        config: Optional[dict] = None,
    ) -> MongoDBChatMessageHistory:
        return MongoDBChatMessageHistory(session_id)