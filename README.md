# 🤖 Adaptive RAG — Agentic AI Chatbot

[![Python 3.12](https://img.shields.io/badge/Python-3.12-blue.svg)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-Latest-009688.svg)](https://fastapi.tiangolo.com/)
[![LangGraph](https://img.shields.io/badge/LangGraph-Latest-orange.svg)](https://langchain-ai.github.io/langgraph/)
[![Chroma](https://img.shields.io/badge/Chroma-VectorDB-purple.svg)](https://www.trychroma.com/)
[![MongoDB](https://img.shields.io/badge/MongoDB-Optional-47A248.svg)](https://www.mongodb.com/)

An intelligent, end-to-end **Retrieval-Augmented Generation** system powered by
agentic AI architecture. It combines **adaptive query routing**,
**self-correcting retrieval**, and a **pluggable LLM layer** (Gemini / OpenAI / Groq)
to provide accurate, context-aware answers.

The system automatically picks the best strategy for each query — indexed docs,
general knowledge, or live web search — using **LangGraph** to orchestrate the flow.

---

## 📋 Table of Contents

- [Key Features](#-key-features)
- [Architecture](#%EF%B8%8F-architecture)
- [Project Structure](#-project-structure)
- [API Endpoints](#-api-endpoints)
- [Setup & Run](#-setup--run)
- [Example Usage](#-example-usage)
- [Configuration](#-configuration)
- [Pluggable LLM Providers](#-pluggable-llm-providers)
- [Testing](#-testing)
- [Security Notes](#-security-notes)
- [Deployment](#-deployment)
- [Technology Stack](#-technology-stack)
- [FAQ](#-faq)
- [Roadmap](#%EF%B8%8F-roadmap)
- [Project Status](#-project-status)
- [License](#-license)

---

## 🎯 Key Features

### 🧠 Intelligent Query Routing
- **Adaptive Classification**: Each query is routed to the most suitable pipeline.
- **Three Routes**:
  - **`index`** — answerable from uploaded documents
  - **`general`** — answerable from common knowledge
  - **`search`** — needs real-time information via Tavily

### 📚 Advanced RAG Pipeline
- **Document Processing**: Chunking + embedding for PDF and TXT files.
- **Vector Search**: Local-first, persistent **Chroma** vector store.
- **Relevance Grading**: LLM grades retrieved chunks before generation.
- **Query Rewriting**: Bad retrievals trigger a rewrite-and-retry loop.

### 🤖 Agentic Architecture
- **ReAct Agent** wrapped around the retriever tool.
- **Tool Description Enhancement** via LLM (helps the agent decide when to search).
- **Pluggable LLM Provider**: switch Gemini / OpenAI / Groq via one `.env` line.

### 💾 Chat History
- **MongoDB Backend** (async via Motor) for production.
- **In-memory Fallback** for zero-setup development.
- Same interface — one-import swap.

### ⚡ API-First
- **FastAPI** with auto-generated Swagger / ReDoc docs.
- Async I/O end-to-end.
- Domain logic kept **decoupled from HTTP** for testability.

---

## 🏗️ Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                     Client (Angular / Swagger)              │
└──────────────────────────────┬──────────────────────────────┘
                               │ HTTP
                               ▼
┌─────────────────────────────────────────────────────────────┐
│                       FastAPI Backend                       │
│   • POST   /rag/query                                       │
│   • POST   /rag/documents/upload                            │
│   • DELETE /rag/sessions/{id}                               │
└──────────────────────────────┬──────────────────────────────┘
                               │
                               ▼
┌─────────────────────────────────────────────────────────────┐
│                   LangGraph Orchestration                   │
│                                                             │
│         query_analysis ──► [routing_tool]                   │
│            │                  │                             │
│      ┌─────┴────┬─────────────┴──────┐                      │
│      ▼          ▼                    ▼                      │
│  retriever  general_llm          web_search                 │
│      │          │                    │                      │
│      ▼          ▼                    ▼                      │
│   grade ──[doc_tool]                generate                │
│      │                                                      │
│   ┌──┴────┐                                                 │
│   ▼       ▼                                                 │
│ generate  rewrite ──► (back to retriever)                   │
└──────────────────────────────┬──────────────────────────────┘
                               │
        ┌──────────────────────┼──────────────────────┐
        ▼                      ▼                      ▼
┌─────────────┐        ┌──────────────┐       ┌──────────────┐
│   Chroma    │        │ Gemini /     │       │   Tavily     │
│ (vector DB) │        │ OpenAI/Groq  │       │ (web search) │
└─────────────┘        └──────────────┘       └──────────────┘
                               │
                               ▼
                       ┌──────────────┐
                       │   MongoDB    │
                       │ (chat hist)  │
                       └──────────────┘
```

### Graph Nodes

| Node            | Purpose |
|-----------------|---------|
| `query_analysis`| LLM classifies query → `index` / `general` / `search` |
| `retriever`     | ReAct agent invokes the Chroma retriever tool |
| `grade`         | LLM scores context relevance (`yes` / `no`) |
| `rewrite`       | LLM rewrites query for better retrieval, loops back |
| `web_search`    | Tavily search fallback |
| `general_llm`   | Direct LLM answer for general knowledge |
| `generate`      | Composes final user-facing answer from context |

---

## 📦 Project Structure

```
AdaptiveRag/
├── main.py                           # FastAPI entry point
├── requirements.txt
├── .env                              # Secrets (gitignored)
├── .gitignore
├── ARCHITECTURE.md                   # Visual architecture doc
├── description.txt                   # Auto-generated tool description
│
├── config/
│   ├── settings.py                   # Pydantic settings ← .env
│   ├── config.py                     # YAML prompt loader
│   └── prompts.yaml                  # All LLM prompts
│
├── core/
│   └── logger.py                     # Shared logger
│
├── api/
│   └── routes.py                     # /rag/query, /rag/documents/upload
│
├── llms/
│   └── llm_factory.py                # Pluggable LLM + embeddings
│                                     # (Gemini / OpenAI / Groq)
├── db/
│   └── mongo_client.py               # Async Mongo singleton
│
├── memory/
│   ├── chathistory_in_memory.py      # Dev / fallback
│   └── chat_history_mongo.py         # Production (async)
│
├── models/
│   ├── state.py                      # GraphState (message-based)
│   ├── query_request.py              # API request schema
│   ├── grade.py                      # Relevance score model
│   ├── route_identifier.py           # Router output model
│   └── verification_result.py        # Hallucination check model
│
├── rag/
│   ├── retriever_setup.py            # Chroma + retriever tool
│   ├── document_upload.py            # PDF/TXT → chunks → Chroma
│   ├── reAct_agent.py                # ReAct agent over retriever
│   └── graph_builder.py              # Adaptive LangGraph
│
├── tools/
│   ├── common_tools.py               # LLM description enhancement
│   └── graph_tools.py                # routing_tool, doc_tool, verify_answer
│
├── data/                             # Uploaded files (gitignored)
└── chroma_store/                     # Chroma persistent DB (gitignored)
```

---

## 🔌 API Endpoints

### Base URL
```
http://localhost:8000
```

### 1. Query Endpoint

```http
POST /rag/query
Content-Type: application/json

{
  "query": "How many days of casual leave?",
  "session_id": "user_session_123"
}
```

**Response:**
```json
{
  "result": {
    "type": "ai",
    "content": "You have 5 days of casual leave per year..."
  }
}
```

| Field        | Type   | Required | Description                          |
|--------------|--------|----------|--------------------------------------|
| `query`      | string | ✅       | User's question                      |
| `session_id` | string | ✅       | Unique conversation identifier       |

**Status Codes:** `200` OK · `422` validation error · `500` server error

---

### 2. Document Upload Endpoint

```http
POST /rag/documents/upload
X-Description: LTIM HR leave policy

Form Data:
- file: <PDF or TXT file>
```

**Response:**
```json
{ "status": true }
```

| Field            | Where      | Required | Description                             |
|------------------|------------|----------|-----------------------------------------|
| `X-Description`  | header     | ✅       | Document description (LLM-enhanced)     |
| `file`           | form-data  | ✅       | `.pdf` or `.txt` file                   |

**Status Codes:** `200` OK · `400` unsupported / empty · `500` server error

---

### 3. Clear Session Endpoint

```http
DELETE /rag/sessions/{session_id}
```

Clears all chat history for the given session.

**Response:**
```json
{ "status": "cleared", "session_id": "user_session_123" }
```

---

## 📖 Setup & Run

### Prerequisites

- **Python 3.12** (recommended — 3.13 / 3.14 may have compatibility issues with some libs)
- **MongoDB** (optional — local Docker or Atlas; in-memory fallback works without it)
- API key for **at least one** LLM provider (Gemini / OpenAI / Groq)
- **Tavily** key (only if you want web-search routing)

### 1. Clone & Install

```bash
git clone <your-repo-url>
cd AdaptiveRag

# Create venv
python -m venv venv

# Activate
venv\Scripts\activate          # Windows
# source venv/bin/activate     # Mac/Linux

pip install -r requirements.txt
```

### 2. Configure `.env`

Minimal config — just the secrets:

```env
# Pick one provider: gemini | openai | groq
LLM_PROVIDER=gemini

# Fill in only the provider(s) you'll use
OPENAI_API_KEY=
GOOGLE_API_KEY=your-gemini-key
GROQ_API_KEY=

# Optional — for web-search route
TAVILY_API_KEY=

# Optional — defaults to localhost
MONGODB_URL=mongodb://localhost:27017
```

**Get a free Gemini key:** https://aistudio.google.com/apikey

### 3. (Optional) Start MongoDB

```bash
# Easiest: Docker
docker run -d -p 27017:27017 --name mongodb mongo
```

Or set `MONGODB_URL` to a MongoDB Atlas connection string.

> **Skip this step** to use in-memory chat history.
> Just import `ChatInMemoryHistory` instead of `ChatHistory` in `api/routes.py`.

### 4. Run

```bash
uvicorn main:app --reload
```

| URL                              | Purpose                               |
|----------------------------------|---------------------------------------|
| http://localhost:8000/           | Service info                          |
| http://localhost:8000/health     | Liveness check                        |
| http://localhost:8000/docs       | **Swagger UI** (interactive testing)  |
| http://localhost:8000/redoc      | ReDoc (alternative docs)              |

---

## 💻 Example Usage

### Swagger UI (easiest)

1. Open `http://localhost:8000/docs`
2. **Upload a doc**: `POST /rag/documents/upload`
   - Header `X-Description`: `My HR policy`
   - File: pick any `.pdf` or `.txt`
3. **Query it**: `POST /rag/query`
   - Body: `{"query": "...", "session_id": "u1"}`

### cURL

```bash
# Upload
curl -X POST http://localhost:8000/rag/documents/upload \
  -H "X-Description: HR leave policy" \
  -F "file=@data/leave_policy.txt"

# Query
curl -X POST http://localhost:8000/rag/query \
  -H "Content-Type: application/json" \
  -d '{"query":"casual leave days?","session_id":"u1"}'

# Clear history
curl -X DELETE http://localhost:8000/rag/sessions/u1
```

> **Windows PowerShell:** use `curl.exe` instead of `curl` (PowerShell's `curl` is an alias for `Invoke-WebRequest`).

### Python

```python
import requests

BASE = "http://localhost:8000"

# Upload
with open("data/leave_policy.txt", "rb") as f:
    r = requests.post(
        f"{BASE}/rag/documents/upload",
        headers={"X-Description": "HR leave policy"},
        files={"file": f},
    )
print(r.json())

# Query
r = requests.post(
    f"{BASE}/rag/query",
    json={"query": "casual leave days?", "session_id": "u1"},
)
print(r.json())
```

---

## 🔧 Configuration

### `.env` — Secrets only

Only what changes per environment / per developer (API keys, DB URL, provider toggle).

### `config/settings.py` — Code constants

Model names, chunk size, top-k, Chroma paths, etc. **Change in code, not `.env`.**

```python
# Sample knobs from settings.py
TOP_K: int = 4
CHUNK_SIZE: int = 1000
CHUNK_OVERLAP: int = 150
CHROMA_PERSIST_DIR: str = "./chroma_store"
CHROMA_DOCS_COLLECTION: str = "documents"
```

### `config/prompts.yaml` — All LLM prompts

| Key                | Used by                |
|--------------------|------------------------|
| `system_prompt`    | ReAct agent            |
| `classify_prompt`  | `query_analysis` node  |
| `grading_prompt`   | `grade` node           |
| `rewrite_prompt`   | `rewrite` node         |
| `generate_prompt`  | `generate` node        |
| `verify_prompt`    | `verify_answer` tool   |

Edit prompts → restart server → new behavior. No code change required.

---

## 🔄 Pluggable LLM Providers

Change one line in `.env`:

```env
LLM_PROVIDER=gemini    # or "openai" or "groq"
```

| Provider | LLM Model                      | Embedding Model                       |
|----------|--------------------------------|---------------------------------------|
| **Gemini** | `gemini-2.0-flash`           | `models/text-embedding-004`           |
| **OpenAI** | `gpt-4o`                     | `text-embedding-3-small`              |
| **Groq**   | `llama-3.3-70b-versatile`    | ⚠️ falls back to Gemini/OpenAI         |

Models are configured in `config/settings.py` and resolved at runtime by `llms/llm_factory.py`.

> **Note:** Groq doesn't provide an embeddings API. The factory automatically falls back to Gemini or OpenAI for embeddings (whichever has a key configured).

---

## 🧪 Testing

### Smoke Test
```bash
curl http://localhost:8000/health
# {"status":"healthy"}
```

### Functional Tests via Swagger

| Test                 | Query                                   | Expected Route |
|----------------------|-----------------------------------------|----------------|
| Indexed doc query    | "How many casual leave days?"           | `index`        |
| General knowledge    | "What is the capital of France?"        | `general`      |
| Real-time            | "Who won the 2026 T20 World Cup?"       | `search`       |

### Multi-turn Conversation

Use the **same `session_id`** across queries:

```
1. {"query": "casual leave days?",   "session_id": "u1"}   → "5 days"
2. {"query": "and sick leave?",      "session_id": "u1"}   → "10 days"   (resolved via history)
3. {"query": "total of both?",       "session_id": "u1"}   → "15 days"
```

### Persistence Test (Mongo only)

1. Query with `session_id: u1`
2. Stop server (`Ctrl+C`)
3. Start server again
4. Same `session_id` → history still there ✅

---

## 🔐 Security Notes

- `.env` is **gitignored** — never commit secrets
- For production: enable rate limiting, HTTPS, authentication
- Restrict CORS in `main.py` (currently `["*"]`)
- Use MongoDB with auth in production
- Validate file size limits before accepting uploads

---

## 🚀 Deployment

### Development
```bash
uvicorn main:app --reload
```

### Production
```bash
uvicorn main:app --host 0.0.0.0 --port 8000 --workers 4
```

### Recommended Production Stack
- **Reverse proxy:** nginx (TLS termination, gzip, rate limit)
- **Process manager:** systemd / Docker / Kubernetes
- **Chroma:** mount `chroma_store/` as a persistent volume
- **MongoDB:** Atlas or self-hosted with auth + TLS
- **Logs:** stdout (already done via `core/logger.py`) → collect via Docker / k8s
- **Secrets:** k8s secrets / Docker secrets / cloud secret manager (never `.env` in prod)

---

## 📚 Technology Stack

| Layer                | Technology                        |
|----------------------|-----------------------------------|
| **API**              | FastAPI + Uvicorn                 |
| **Orchestration**    | LangGraph                         |
| **LLM Framework**    | LangChain                         |
| **LLM Providers**    | Gemini · OpenAI · Groq (pluggable)|
| **Vector Store**     | Chroma (on-disk persistent)       |
| **Chat History**     | MongoDB (Motor async) / in-memory |
| **Web Search**       | Tavily                            |
| **Config**           | Pydantic Settings + YAML          |
| **Document Loaders** | PyPDF, TextLoader                 |

---

## ❓ FAQ

**Q: Can I switch LLM providers without code changes?**
A: Yes — change `LLM_PROVIDER` in `.env` and restart. Same for swapping in-memory vs Mongo chat history (one import line in `api/routes.py`).

**Q: Do I need MongoDB?**
A: No — the in-memory fallback works for development. Mongo is recommended for production / persistence across restarts.

**Q: Do I need Tavily?**
A: Only if you want the `search` route to actually work. Without it, queries that classify as `search` will fail. Index and general routes work without Tavily.

**Q: Does Chroma need a separate server?**
A: No — Chroma runs embedded and persists to `./chroma_store/`. Documents survive restarts automatically.

**Q: Can I upload multiple documents?**
A: Yes — each upload appends chunks to the Chroma collection. All become searchable. Use one description per logical document.

**Q: How big can my documents be?**
A: Limited by memory + embedding API quotas. Chunk size and overlap are configurable in `config/settings.py`.

**Q: Why Python 3.12 specifically?**
A: Newer versions (3.13/3.14) may break some LangChain / Chroma / Motor dependencies. 3.12 is the safest sweet spot today.

**Q: Where do I edit prompts?**
A: `config/prompts.yaml`. Restart server after editing — no code change needed.


---

## 📈 Project Status

- ✅ Multi-LLM factory (Gemini / OpenAI / Groq)
- ✅ Chroma persistent vector store
- ✅ Document upload + LLM-enhanced descriptions
- ✅ Adaptive query routing (`index` / `general` / `search`)
- ✅ Self-correcting retrieval (grade + rewrite loop)
- ✅ Web search fallback (Tavily)
- ✅ ReAct agent over retriever tool
- ✅ MongoDB chat history (with in-memory fallback)
- ✅ FastAPI + Swagger / ReDoc auto-docs
- ✅ Angular frontend


---

**Last Updated:** 2026-06-19
