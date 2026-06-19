import os
import tempfile

from fastapi import UploadFile, File, HTTPException
from langchain_community.document_loaders import PyPDFLoader, TextLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter

from config.settings import settings
from rag.retriever_setup import retriever_chain
from tools.common_tools import enhance_description_with_llm
from core.logger import logger


def documents(description: str, file: UploadFile = File(...)):
    
    filename = file.filename or ""
    logger.info(f"Uploading: {filename}")

    if not filename.endswith(".pdf") and not filename.endswith(".txt"):
        raise HTTPException(
            status_code=400,
            detail="Only PDF and TXT files are supported",
        )

    file_bytes = file.file.read()
    if not file_bytes:
        raise HTTPException(status_code=400, detail="Uploaded file is empty")

    with tempfile.NamedTemporaryFile(
        delete=False,
        suffix=os.path.splitext(filename)[1],
    ) as tmp_file:
        tmp_file.write(file_bytes)
        tmp_path = tmp_file.name

    if filename.endswith(".pdf"):
        loader = PyPDFLoader(tmp_path)
    else:
        loader = TextLoader(tmp_path, encoding="utf-8")

    try:
        docs = loader.load()
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Error loading file: {e}",
        )
    finally:
        if os.path.exists(tmp_path):
            os.unlink(tmp_path)

    if not docs:
        raise HTTPException(
            status_code=400,
            detail="No content could be extracted from the file",
        )
    logger.info(f"Loaded {len(docs)} pages/sections from {filename}")

    for d in docs:
        d.metadata["source"] = filename
        d.metadata["description"] = description

    try:
        description_llm = enhance_description_with_llm(description)
    except Exception as e:
        logger.warning(f"LLM description enhancement failed: {e}")
        description_llm = description or "the user's uploaded documents."

    with open("description.txt", "w", encoding="utf-8") as f:
        f.write(description_llm)

    with open("description.txt", "r", encoding="utf-8") as f:
        logger.info("Document description from storage:")
        logger.info(f.read())

    splitter = RecursiveCharacterTextSplitter(
        chunk_size=settings.CHUNK_SIZE,
        chunk_overlap=settings.CHUNK_OVERLAP,
    )
    chunks = splitter.split_documents(docs)
    logger.info(
        f"Chunked into {len(chunks)} segments "
        f"(size={settings.CHUNK_SIZE}, overlap={settings.CHUNK_OVERLAP})"
    )

    return retriever_chain(chunks)