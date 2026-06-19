from pydantic import BaseModel, Field


class QueryRequest(BaseModel):
    query: str
    session_id: str