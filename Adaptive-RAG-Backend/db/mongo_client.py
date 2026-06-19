from typing import Optional

from motor.motor_asyncio import AsyncIOMotorClient, AsyncIOMotorDatabase

from config.settings import settings
from core.logger import logger


_client: Optional[AsyncIOMotorClient] = None


def get_client() -> AsyncIOMotorClient:
    global _client
    if _client is None:
        logger.info(f"Connecting to MongoDB at {settings.MONGODB_URL}")
        _client = AsyncIOMotorClient(
            settings.MONGODB_URL,
            serverSelectionTimeoutMS=3000,
        )
    return _client


def get_db() -> AsyncIOMotorDatabase:
    """Return the application's MongoDB database."""
    return get_client()[settings.MONGODB_DB_NAME]

db = get_db()