# 🤖 Adaptive RAG — Architecture

An intelligent, end-to-end Retrieval-Augmented Generation system with
**adaptive query routing**, **self-correcting retrieval**, and **multi-LLM** support.

---

## 🎯 What It Does

```
User query
   │
   ▼
┌─────────────────────────────────────────────┐
│  Query Classifier (LLM)                     │
│  Decides: index / general / search          │
└────┬────────────┬─────────────┬─────────────┘
     │            │             │
     ▼            ▼             ▼
  Vector DB   General LLM   Web Search
  (Chroma)    (Direct)      (Tavily)
     │            │             │
     ▼            │             │
   Grade          │             │
   relevant?      │             │
     │            │             │
  ┌──┴──┐         │             │
 yes    no        │             │
  │     │         │             │
  │     ▼         │             │
  │  Rewrite      │             │
  │   query       │             │
  │     │         │             │
  │     └──► (back to retrieve) │
  ▼                             ▼
  Generate ◄─────────────── Generate
     │                          │
     └──────────┬───────────────┘
                ▼
           Final Answer
```

---

## 🧱 Component Stack

| Layer | Tech |
|---|---|
| **API** | FastAPI |
| **Orchestration** | LangGraph |
| **LLM** | Gemini / OpenAI / Groq (pluggable via `.env`) |
| **Embeddings** | Gemini `text-embedding-004` or OpenAI |
| **Vector Store** | Chroma (on-disk persistent) |
| **Chat History** | MongoDB (Motor async) + In-memory fallback |
| **Web Search** | Tavily |
| **Config** | Pydantic Settings + YAML prompts |

---

## 📁 Folder Structure

```
AdaptiveRag/
├── main.py                       # FastAPI app entry
├── requirements.txt
├── .env                          # secrets (gitignored)
│
├── config/
│   ├── settings.py               # Pydantic settings ← .env
│   ├── config.py                 # YAML prompt loader
│   └── prompts.yaml              # All LLM prompts
│
├── core/
│   └── logger.py                 # Shared logger
│
├── api/
│   └── routes.py                 # /rag/query, /rag/documents/upload
│
├── llms/
│   └── llm_factory.py            # Multi-provider LLM + embeddings
│
├── db/
│   └── mongo_client.py           # Async Mongo singleton
│
├── memory/
│   ├── chathistory_in_memory.py  # Dev / fallback
│   └── chat_history_mongo.py     # Production
│
├── models/
│   ├── state.py                  # GraphState (message-based)
│   ├── query_request.py          # API request schema
│   ├── grade.py                  # Structured relevance grade
│   ├── route_identifier.py       # Structured router output
│   └── verification_result.py    # Hallucination check
│
├── rag/
│   ├── retriever_setup.py        # Chroma vectorstore + retriever tool
│   ├── document_upload.py        # PDF/TXT → chunks → Chroma
│   ├── reAct_agent.py            # ReAct agent over retriever tool
│   └── graph_builder.py          # The adaptive LangGraph
│
└── tools/
    ├── common_tools.py           # LLM description enhancement
    └── graph_tools.py            # routing_tool, doc_tool, verify_answer
```

---

## 🌊 Request Flows

### A) Document upload

```
POST /rag/documents/upload  (file + X-Description)
   │
   ▼
documents()                                  [rag/document_upload.py]
   ├─ validate extension (.pdf / .txt)
   ├─ load via PyPDFLoader / TextLoader
   ├─ attach metadata (source, description)
   ├─ enhance_description_with_llm()         [tools/common_tools.py]
   ├─ write description.txt
   ├─ chunk (1000 chars, 150 overlap)
   └─ retriever_chain(chunks)                [rag/retriever_setup.py]
        └─ Chroma.add_documents()
```

### B) Query

```
POST /rag/query  ({query, session_id})
   │
   ▼
rag_query()                                  [api/routes.py]
   ├─ chat_history.add_message(HumanMessage)
   ├─ messages = chat_history.get_messages()
   │
   ├─ builder.invoke({messages})             [rag/graph_builder.py]
   │   │
   │   ▼ query_analysis                      classify → "index" / "general" / "search"
   │   │
   │   ├─ index  → retriever (ReAct agent)
   │   │            → grade
   │   │              ├─ yes → generate → END
   │   │              └─ no  → rewrite → retriever (loop)
   │   │
   │   ├─ general → general_llm → END
   │   │
   │   └─ search → web_search → generate → END
   │
   ├─ chat_history.add_message(AIMessage)
   └─ return {result: AIMessage}
```

---

## 🔌 API Endpoints

| Method | Path | Purpose |
|---|---|---|
| `GET`    | `/` | Service info |
| `GET`    | `/health` | Liveness check |
| `POST`   | `/rag/documents/upload` | Ingest PDF/TXT |
| `POST`   | `/rag/query` | RAG conversation |
| `DELETE` | `/rag/sessions/{id}` | Clear chat history |

---

## 🔑 Configuration

| Env var | Required for | Default |
|---|---|---|
| `LLM_PROVIDER` | always | `gemini` |
| `GOOGLE_API_KEY` | Gemini | — |
| `OPENAI_API_KEY` | OpenAI | — |
| `GROQ_API_KEY` | Groq | — |
| `TAVILY_API_KEY` | Web search route | — |
| `MONGODB_URL` | Mongo history | `mongodb://localhost:27017` |
| `MONGODB_DB_NAME` | Mongo history | `adaptive_rag` |

All other knobs (model names, chunk size, top_k) live in `config/settings.py`.

---

## 🧠 Design Decisions

| Decision | Why |
|---|---|
| Pluggable LLM via `llm_factory` | Switch Gemini ↔ OpenAI ↔ Groq via one `.env` change |
| Message-based `GraphState` | Conversation history flows through nodes naturally; ReAct-compatible |
| Chroma on-disk | Zero infra dependency for dev; persists across restarts |
| Async Mongo via Motor | Non-blocking history I/O; survives multi-worker deployments |
| Domain ↔ HTTP separation | `rag/` modules don't import FastAPI; testable in isolation |
| `description.txt` for retriever tool | Lets the ReAct agent know what's indexed → smarter tool selection |
| 2-step rewrite cap (planned) | Prevents infinite retrieval loops |

---

## 🚀 Run

```bash
# 1. Install
pip install -r requirements.txt

# 2. Config
cp .env.example .env
# (fill in GOOGLE_API_KEY at minimum)

# 3. Start MongoDB (for prod history)
docker run -d -p 27017:27017 --name mongodb mongo

# 4. Launch
uvicorn main:app --reload

# 5. Swagger UI
open http://localhost:8000/docs
```