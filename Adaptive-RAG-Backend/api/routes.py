from fastapi import APIRouter, UploadFile, File, Header, HTTPException
from pydantic import BaseModel
from langchain_core.messages import HumanMessage, AIMessage

from memory.chathistory_in_memory import ChatInMemoryHistory
from models.query_request import QueryRequest
from rag.document_upload import documents
from rag.graph_builder import builder
from core.logger import logger


router = APIRouter()

def _to_str(content) -> str:
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        return "".join(
            p if isinstance(p, str)
            else p.get("text", "") if isinstance(p, dict)
            else ""
            for p in content
        )
    return str(content)


class RenameRequest(BaseModel):
    name: str

@router.post("/rag/query")
async def rag_query(req: QueryRequest):
    """Process a RAG query with conversation history."""
   
    chat_history = ChatInMemoryHistory.get_session_history(req.session_id)

    chat_history.add_message(HumanMessage(content=req.query))

    messages = chat_history.messages
    result = builder.invoke({"messages": messages})
    output_text = _to_str(result["messages"][-1].content)

    chat_history.add_message(AIMessage(content=output_text))
    ChatInMemoryHistory.touch(req.session_id)

    meta = ChatInMemoryHistory.metadata.get(req.session_id, {})
    if meta.get("name") == "Untitled" and len(messages) <= 2:
        short_name = req.query[:40] + ("..." if len(req.query) > 40 else "")
        ChatInMemoryHistory.rename(req.session_id, short_name)

    return {"result": {"type": "ai", "content": output_text}}


@router.post("/rag/documents/upload")
async def upload_file(
    file: UploadFile = File(...),
    description: str = Header(..., alias="X-Description"),
):
    try:
        status_upload = documents(description, file)
        return {"status": status_upload}
    except HTTPException:
        raise
    except Exception as e:
        logger.exception("Document upload failed")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/rag/sessions")
async def list_sessions():
    return {"sessions": ChatInMemoryHistory.list_sessions()}


@router.delete("/rag/sessions/{session_id}")
async def clear_session(session_id: str):
    ChatInMemoryHistory.clear_history(session_id)
    return {"status": "cleared", "session_id": session_id}


@router.put("/rag/sessions/{session_id}/name")
async def rename_session(session_id: str, body: RenameRequest):
    ChatInMemoryHistory.rename(session_id, body.name)
    return {"status": "renamed", "name": body.name}


@router.get("/rag/sessions/{session_id}/history")
async def get_history(session_id: str):
    chat_history = ChatInMemoryHistory.get_existing(session_id)

    if chat_history is None:
        return {"messages": []}

    messages = chat_history.messages
    return {
        "messages": [
            {
                "role": "user" if m.type == "human" else "bot",
                "text": _to_str(m.content),
            }
            for m in messages
        ]
    }