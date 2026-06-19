import os

from langchain_core.documents import Document
from langchain_core.tools import create_retriever_tool
from langchain_chroma import Chroma

from config.settings import settings
from llms.llm_factory import embeddings
from core.logger import logger

def _get_vectorstore() -> Chroma:
    """Return the persistent Chroma vector store."""
    os.makedirs(settings.CHROMA_PERSIST_DIR, exist_ok=True)
    return Chroma(
        collection_name=settings.CHROMA_DOCS_COLLECTION,
        embedding_function=embeddings,
        persist_directory=settings.CHROMA_PERSIST_DIR,
    )


def _document_count() -> int:
    """Return the current number of documents in the Chroma collection."""
    try:
        return _get_vectorstore()._collection.count()
    except Exception as e:
        logger.warning(f"Could not get document count: {e}")
        return 0


def has_documents() -> bool:
    """Quick check — does the vector store have any documents?"""
    return _document_count() > 0


def retriever_chain(chunks: list[Document]) -> bool:
    if not chunks:
        logger.warning("retriever_chain called with empty chunk list — nothing to store")
        return False

    try:
        vectorstore = _get_vectorstore()
        vectorstore.add_documents(chunks)
        new_total = vectorstore._collection.count()
        logger.info(
            f"Chroma indexed {len(chunks)} new chunks "
            f"(total in collection: {new_total})"
        )
        return True
    except Exception as e:
        logger.error(f"Error storing documents in Chroma: {e}")
        return False


def get_retriever():

    try:
        vectorstore = _get_vectorstore()
        count = vectorstore._collection.count()

        retriever = vectorstore.as_retriever(
            search_kwargs={"k": settings.TOP_K}
        )

        description = "the user's uploaded documents."
        if os.path.exists("description.txt"):
            with open("description.txt", "r", encoding="utf-8") as f:
                file_desc = f.read().strip()
                if file_desc:
                    description = file_desc

        if count == 0:
            tool_description = (
                "Search the user's uploaded documents. "
                "NOTE: No documents have been uploaded yet — calling this tool "
                "will return no results. Prefer general knowledge or web search."
            )
            logger.warning("Retriever tool initialized but collection is EMPTY")
        else:
            tool_description = (
                f"Use this tool **only** to answer questions about: {description}\n"
                f"The store currently contains {count} indexed chunks.\n"
                "Don't use this tool to answer anything else."
            )
            logger.info(f"Retriever tool ready | docs in collection: {count}")

        retriever_tool = create_retriever_tool(
            retriever,
            name="retriever_customer_uploaded_documents",
            description=tool_description,
        )
        return retriever_tool

    except Exception as e:
        logger.error(f"Error initializing retriever: {e}")
        raise