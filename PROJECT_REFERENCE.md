# Agentic Practice — Project Reference

> Generated: 2026-05-23  
> Working directory: `agentic_practice/`

---

## Table of Contents

1. [Project Overview](#1-project-overview)
2. [Directory Structure](#2-directory-structure)
3. [Architecture Overview](#3-architecture-overview)
4. [Enterprise AI — Detailed Breakdown](#4-enterprise-ai--detailed-breakdown)
   - [Entry Points](#41-entry-points)
   - [Configuration & Core Types](#42-configuration--core-types)
   - [Orchestrator (LangGraph)](#43-orchestrator-langgraph)
   - [Agents](#44-agents)
   - [Services](#45-services)
   - [API Layer](#46-api-layer)
   - [Jobs System](#47-jobs-system)
   - [Frontend](#48-frontend)
   - [Monitoring](#49-monitoring)
5. [Research Assistant — Detailed Breakdown](#5-research-assistant--detailed-breakdown)
6. [End-to-End Data Flow](#6-end-to-end-data-flow)
7. [Frameworks & Libraries](#7-frameworks--libraries)
8. [Deployment](#8-deployment)
9. [Known Bugs & Issues](#9-known-bugs--issues)
10. [Quick-Reference Cheatsheet](#10-quick-reference-cheatsheet)

---

## 1. Project Overview

This repository contains **two related but separate AI research pipeline systems**:

| System | Path | Purpose |
|---|---|---|
| `enterprise_ai` | `enterprise_ai/` | Production-grade multi-agent research system with REST API, job queue, RAG, memory, and monitoring |
| `research_assistant` | `research_assistant/` | Simpler prototype — 3-node pipeline using the same agent frameworks |

**What they do:** Accept a research topic, orchestrate multiple specialized AI agents to produce a polished, cited, evaluated research report.

**LLM Provider:** Groq API (model: `llama-3.3-70b-versatile`) — fast and cost-effective alternative to OpenAI.

---

## 2. Directory Structure

```
agentic_practice/
│
├── PROJECT_REFERENCE.md              ← this file
│
├── enterprise_ai/                    ← main production system
│   ├── main.py                       ← FastAPI server entry point
│   ├── cli.py                        ← CLI entry point
│   ├── requirements.txt
│   ├── .env                          ← GROQ_API_KEY, settings
│   ├── docker-compose.yml
│   ├── Dockerfile                    ← API container
│   ├── Dockerfile.streamlit          ← Frontend container
│   │
│   ├── config/
│   │   ├── settings.py               ← Pydantic Settings (all env vars)
│   │   └── logging_config.py         ← Structured logging setup
│   │
│   ├── core/
│   │   ├── state.py                  ← ResearchState TypedDict (36 fields)
│   │   ├── enums.py                  ← WorkflowStatus enum
│   │   └── exceptions.py             ← Custom exception hierarchy
│   │
│   ├── orchestrator/
│   │   ├── graph.py                  ← LangGraph 7-node pipeline DAG
│   │   ├── router.py                 ← Conditional routing logic
│   │   └── checkpointer.py           ← State persistence (MemorySaver)
│   │
│   ├── agents/
│   │   ├── base.py                   ← Abstract BaseAgent + retry logic
│   │   ├── research/
│   │   │   ├── agent.py              ← CrewAI researcher + writer
│   │   │   └── tasks.py              ← Crew task prompts
│   │   ├── analysis/agent.py         ← AutoGen pattern analyst
│   │   ├── critic/agent.py           ← AutoGen reviewer/critic
│   │   ├── fact_checker/agent.py     ← AutoGen fact checker
│   │   ├── citation/agent.py         ← AutoGen citation tagger
│   │   ├── translation/agent.py      ← PhiData translator
│   │   ├── writer/agent.py           ← PhiData polisher + file saver
│   │   └── evaluator/agent.py        ← AutoGen quality scorer
│   │
│   ├── services/
│   │   ├── rag/
│   │   │   ├── loader.py             ← PDF → ChromaDB vectorstore builder
│   │   │   └── retriever.py          ← top-4 context retrieval
│   │   ├── memory/
│   │   │   ├── manager.py            ← Redis/in-memory session store
│   │   │   └── semantic_memory.py    ← ChromaDB semantic memory
│   │   ├── tools/
│   │   │   ├── registry.py           ← Tool registry (tagged per agent)
│   │   │   ├── search.py             ← DuckDuckGo web search
│   │   │   ├── file_ops.py           ← Local file reader
│   │   │   └── summarizer.py         ← Extractive text summarizer
│   │   ├── database/
│   │   │   └── model.py              ← SQLAlchemy Report model (SQLite)
│   │   └── message_bus/
│   │       └── bus.py                ← Async message queue (defined, unused)
│   │
│   ├── api/
│   │   ├── app.py                    ← FastAPI app factory
│   │   ├── middleware.py             ← Rate limiter + API key auth
│   │   ├── schemas.py                ← Pydantic request/response models
│   │   └── routes/
│   │       ├── research.py           ← /api/v1/research endpoints
│   │       └── user.py               ← User history (stub/empty)
│   │
│   ├── jobs/
│   │   ├── store.py                  ← Job state (Redis or in-memory dict)
│   │   ├── worker.py                 ← Background job processor
│   │   └── manager.py                ← JobManager singleton
│   │
│   ├── frontend/
│   │   └── app.py                    ← Streamlit UI
│   │
│   ├── monitoring/
│   │   └── metrics.py                ← Prometheus metrics definitions
│   │
│   └── outputs/                      ← Generated .md reports saved here
│
└── research_assistant/               ← simpler prototype
    ├── main.py                       ← CLI entry
    ├── config.py                     ← Basic config (GPT-4o defaults)
    ├── orchestrator/graph.py         ← 3-node LangGraph (research→review→output)
    ├── research/crew.py              ← CrewAI research crew
    ├── review/autogen_review.py      ← AutoGen critic
    ├── output/phi_agent.py           ← PhiData polisher + saver
    ├── rag/
    │   ├── loader.py
    │   └── retriever.py
    ├── requirements.txt
    └── outputs/                      ← Generated reports
```

---

## 3. Architecture Overview

```
┌─────────────────────────────────────────────────────────────┐
│                    ENTRY POINTS                             │
│  CLI (cli.py)   FastAPI (main.py)   Streamlit (frontend/)  │
└────────────┬────────────┬───────────────────────────────────┘
             │            │
             │     ┌──────▼──────────┐
             │     │   API Layer     │  rate-limit, API key auth
             │     │  /api/v1/...    │
             │     └──────┬──────────┘
             │            │ BackgroundTask
             │     ┌──────▼──────────┐
             │     │   Jobs System   │  Redis or in-memory store
             │     │ worker/store    │
             └─────►──────┬──────────┘
                          │
             ┌────────────▼──────────────────────────────────┐
             │          ORCHESTRATOR (LangGraph)             │
             │                                               │
             │  research → analysis → review → citation      │
             │       → translation → output → evaluator      │
             │                                               │
             │  State: ResearchState (TypedDict, 36 fields)  │
             └─────┬──────────────────────────────────┬──────┘
                   │                                  │
        ┌──────────▼──────────┐          ┌────────────▼───────────┐
        │     7 AGENTS        │          │      SERVICES          │
        │                     │          │                        │
        │ research   (CrewAI) │          │ RAG      (ChromaDB)   │
        │ analysis  (AutoGen) │          │ Memory   (ChromaDB)   │
        │ critic    (AutoGen) │          │ Tools    (Registry)   │
        │ citation  (AutoGen) │          │ Database (SQLAlchemy) │
        │ translation(PhiData)│          │ Jobs     (Redis)      │
        │ writer    (PhiData) │          │ Metrics  (Prometheus) │
        │ evaluator (AutoGen) │          └────────────────────────┘
        └─────────────────────┘
                   │
                   ▼
            LLM: Groq API
         (llama-3.3-70b-versatile)
```

---

## 4. Enterprise AI — Detailed Breakdown

### 4.1 Entry Points

#### `main.py` — FastAPI Server
```python
uvicorn.run("api.app:app", host=settings.app_host, port=settings.app_port, reload=True)
```
Start with: `python main.py`  
Default: `http://localhost:8000`  
Docs: `http://localhost:8000/docs`

#### `cli.py` — Command Line
```python
python cli.py "LangGraph"
python cli.py "LangGraph" --user-id alice
```
Runs the full pipeline and prints the report + execution log to stdout.

---

### 4.2 Configuration & Core Types

#### `config/settings.py` — Pydantic Settings
All config is read from `.env` or environment variables:

| Setting | Default | Description |
|---|---|---|
| `groq_api_key` | required | Groq API key |
| `default_model` | `llama-3.3-70b-versatile` | Primary LLM |
| `groq_base_url` | `https://api.groq.com/openai/v1` | Groq endpoint |
| `app_host` | `0.0.0.0` | Server host |
| `app_port` | `8000` | Server port |
| `redis_url` | `redis://localhost:6379` | Redis connection |
| `rag_docs_dir` | `docs/` | PDF source directory |
| `chroma_persist_dir` | `chroma_db/` | ChromaDB storage |
| `log_level` | `INFO` | Logging level |

#### `core/state.py` — ResearchState
The single shared state object passed through every node in the graph. Key fields:

```python
class ResearchState(TypedDict):
    # inputs
    topic: str
    user_id: Optional[str]
    language: str            # default "English"
    session_id: str

    # pipeline outputs (set by each node)
    draft_report: str
    analysis_output: str
    reviewed_report: str
    final_report: str
    evaluation_scores: dict  # {accuracy, completeness, clarity, structure, relevance, overall}

    # metadata
    status: WorkflowStatus
    errors: List[str]
    execution_log: List[str]
    start_time: float
    end_time: Optional[float]
```

#### `core/enums.py` — WorkflowStatus
```
start → researching → drafted → reviewing → reviewed
     → polishing → cited → translated → complete → evaluated
     → failed  (any node can set this)
```

#### `core/exceptions.py`
```
EnterpriseAIError (base)
├── AgentExecutionError
├── RAGError
├── RateLimitError
└── ToolException
```

---

### 4.3 Orchestrator (LangGraph)

**File:** `orchestrator/graph.py`

Builds a `StateGraph[ResearchState]` with 7 nodes connected in sequence:

```
research_node
    ↓
analysis_node  (optional — falls through on error)
    ↓
review_node
    ↓
citation_node  (optional — falls through on error)
    ↓
translation_node  (skip if language == "English")
    ↓
output_node
    ↓
evaluator_node
    ↓
   END
```

**Key function:**
```python
from orchestrator.graph import run_workflow

result: ResearchState = run_workflow(topic="LangGraph", user_id="alice", language="English")
final_report = result["final_report"]
scores = result["evaluation_scores"]
```

**Routing:** `orchestrator/router.py` — `should_proceed(state)` checks `state["status"]` to return the next node name or `END`.

**Checkpointing:** `orchestrator/checkpointer.py` — returns `MemorySaver()` for in-memory state snapshots. Swap to `SqliteSaver` for durable persistence across restarts.

---

### 4.4 Agents

All agents inherit from `agents/base.py`:

```python
class BaseAgent(ABC):
    def execute(self, state: ResearchState) -> ResearchState: ...
    def run_with_retry(self, fn, max_retries=3, backoff=2.0): ...
    # retries on RateLimitError with exponential backoff
```

#### Agent Summary Table

| Agent | File | Framework | Input | Output |
|---|---|---|---|---|
| `ResearchAgent` | `agents/research/agent.py` | CrewAI | topic | `draft_report` |
| `AnalysisAgent` | `agents/analysis/agent.py` | AutoGen | draft | `analysis_output` |
| `CriticAgent` | `agents/critic/agent.py` | AutoGen | draft + analysis | `reviewed_report` |
| `FactCheckerAgent` | `agents/fact_checker/agent.py` | AutoGen | reviewed | (feedback) |
| `CitationAgent` | `agents/citation/agent.py` | AutoGen | reviewed | reviewed + `[Source needed]` tags + References |
| `TranslationAgent` | `agents/translation/agent.py` | PhiData | reviewed | translated version |
| `WriterAgent` | `agents/writer/agent.py` | PhiData | reviewed | `final_report` + saved `.md` file |
| `EvaluatorAgent` | `agents/evaluator/agent.py` | AutoGen | final + topic | `evaluation_scores` dict |

#### ResearchAgent (CrewAI)
Uses two CrewAI agents in sequence:
1. **Researcher**: Searches web (DuckDuckGo), retrieves RAG context, checks semantic memory for past research
2. **Writer**: Structures results into a markdown report

Tools assigned via `services/tools/registry.py`: `SearchTool`, `FileReadTool`, `SummarizerTool`

#### EvaluatorAgent (AutoGen)
Scores the final report on 5 dimensions (1–10 each):
- `accuracy`, `completeness`, `clarity`, `structure`, `relevance`
- Returns `overall` average and `summary` text

---

### 4.5 Services

#### RAG — `services/rag/`

```
loader.py:
  build_vectorstore(docs_dir) → ChromaDB collection "research_docs"
    • Loads PDFs with PyPDFLoader
    • Chunks with RecursiveCharacterTextSplitter (chunk_size=1000, overlap=200)
    • Embeds with HuggingFaceEmbeddings("all-MiniLM-L6-v2")
    • Persists to chroma_db/

retriever.py:
  get_relevant_context(query: str) → str
    • Retrieves top-4 similar chunks from vectorstore
    • Returns them joined as plain text
```

Place PDFs in `enterprise_ai/docs/` to add local knowledge. RAG context is prepended to the research prompt.

#### Memory — `services/memory/`

```
manager.py — MemoryManager
  • save_session(session_id, data, ttl=86400) → Redis SET or dict
  • get_session(session_id) → dict or None
  • Redis is optional; falls back to in-memory dict

semantic_memory.py — SemanticMemory
  • ChromaDB collection: "agent_memory"
  • remember(session_id, topic, report) → stores report embedding
  • recall(query, n_results=3) → returns top-3 past reports (first 500 chars each)
  • Used by ResearchAgent to check if similar research was done before
```

#### Tools — `services/tools/`

```
registry.py — Tool Registry
  tools = {
    "search":     SearchTool       (tags: ["research"])
    "file_read":  FileReadTool     (tags: ["research", "analysis"])
    "summarizer": SummarizerTool   (tags: ["research", "analysis", "review"])
  }
  get_tools_for_agent(agent_type: str) → list of tools matching tag

search.py — SearchTool (CrewAI BaseTool)
  • Wraps DuckDuckGo, returns top-5 results as text

file_ops.py — FileReadTool
  • Reads a local file by path, returns content as string

summarizer.py — SummarizerTool
  • Extractive: splits on ". " and returns first 5 sentences
```

#### Database — `services/database/model.py`

SQLAlchemy model stored in `reports.db` (SQLite):

```python
class Report(Base):
    id: int (PK)
    session_id: str
    topic: str
    user_id: str
    final_report: Text
    status: str
    created_at: datetime
    execution_time: float
```
> Note: This model is defined but not actively written to in the current codebase.

#### Message Bus — `services/message_bus/bus.py`

`MessageBus` with async queues per agent. Defined but not wired into the orchestrator — reserved for future event-driven architecture.

---

### 4.6 API Layer

**Base URL:** `http://localhost:8000`  
**Swagger UI:** `http://localhost:8000/docs`

#### Authentication
All `POST` routes require header:
```
X-API-Key: <your_api_key>
```
Configured in `.env`. Checked by `middleware.py:verify_api_key()`.

#### Rate Limiting
`slowapi` limits: **5 requests/minute** per IP on POST endpoints.

#### Endpoints

| Method | Path | Description |
|---|---|---|
| `POST` | `/api/v1/research` | Start a research job |
| `GET` | `/api/v1/research/status/{job_id}` | Poll job status |
| `GET` | `/api/v1/research/jobs` | List all jobs |
| `GET` | `/api/v1/research/stream/{job_id}` | SSE streaming status |
| `GET` | `/api/v1/health` | Health check |
| `GET` | `/api/v1/research/compare` | Compare two reports (buggy — see §9) |

#### Request/Response Schemas (`api/schemas.py`)

```python
# POST /api/v1/research
class ResearchRequest(BaseModel):
    topic: str
    user_id: Optional[str] = None
    language: str = "English"
    webhook_url: Optional[str] = None

# Response
{
  "job_id": "uuid-string",
  "status": "PENDING",
  "message": "Research started for topic: ..."
}

# GET /api/v1/research/status/{job_id}
{
  "job_id": "...",
  "status": "RUNNING" | "COMPLETED" | "FAILED",
  "result": { "final_report": "...", "evaluation_scores": {...}, "execution_log": [...] }
}

# GET /api/v1/health
{ "status": "ok" }
```

---

### 4.7 Jobs System

**Purpose:** Decouple API request handling from the long-running research pipeline.

```
store.py
  create_job(topic, user_id) → job_id (UUID)
  update_job(job_id, **fields) → None
  get_job(job_id) → dict | None
  list_jobs() → list[dict]
  
  Storage: Redis SETEX with 24h TTL (falls back to in-memory dict)

worker.py
  process_research_job(job_id, topic, user_id, language)
    1. update_job(status="RUNNING")
    2. run_workflow(topic, user_id, language) in thread executor
    3. update_job(status="COMPLETED", result={...})
    4. On exception: update_job(status="FAILED", error=str(e))

manager.py
  JobManager singleton — thin wrapper around store functions
```

Job lifecycle: `PENDING → RUNNING → COMPLETED | FAILED`

---

### 4.8 Frontend

**File:** `frontend/app.py` — Streamlit app

**Start:** `streamlit run frontend/app.py`  
(Or via Docker: see §8)

**UI Flow:**
1. Input: topic text box + language selector
2. Click "Start Research" → POST `/api/v1/research`
3. Polls `GET /api/v1/research/status/{job_id}` every 3 seconds
4. Shows progress indicators for each of the 7 pipeline stages
5. On completion: displays quality metric scores + full markdown report + execution log

---

### 4.9 Monitoring

**File:** `monitoring/metrics.py`

Prometheus metrics exposed at `/metrics` via `prometheus-fastapi-instrumentator`:
- HTTP request counts and latency (auto-instrumented)
- Custom metrics defined in `metrics.py` (counters/gauges for research jobs)

Scrape with Prometheus and visualize in Grafana.

---

## 5. Research Assistant — Detailed Breakdown

A simpler 3-stage prototype for the same core idea. Good reference for understanding the minimal pipeline.

**Start:** `python main.py` (prompts for topic)

### Pipeline

```
research_node → review_node → output_node → END
```

| Node | File | Framework | What it does |
|---|---|---|---|
| `research_node` | `research/crew.py` | CrewAI | Web search + RAG → draft |
| `review_node` | `review/autogen_review.py` | AutoGen | Critique + feedback |
| `output_node` | `output/phi_agent.py` | PhiData | Polish + save `.md` |

### Config (`config.py`)
Hardcoded GPT-4o settings — **does not match** the enterprise_ai Groq setup. Update this if running standalone.

---

## 6. End-to-End Data Flow

```
User Input: topic="LangGraph", language="Spanish"
                │
                ▼
         [API] POST /api/v1/research
                │
         [Jobs] create_job() → job_id returned to user
                │
         [Worker] process_research_job() (background thread)
                │
         [Orchestrator] run_workflow(topic, user_id, language)
                │ initial state: { topic, language, session_id, status=START }
                │
    ┌───────────▼────────────────────────────────────────┐
    │ Node 1: research_node                              │
    │  • get_relevant_context(topic)  ← ChromaDB RAG     │
    │  • semantic_memory.recall(topic) ← past reports    │
    │  • CrewAI: Researcher → web search (DuckDuckGo)    │
    │  • CrewAI: Writer → structures markdown report     │
    │  • semantic_memory.remember(session_id, ...)       │
    │  state["draft_report"] = <markdown>               │
    └───────────┬────────────────────────────────────────┘
                │
    ┌───────────▼────────────────────────────────────────┐
    │ Node 2: analysis_node  (optional — skips on error) │
    │  • AutoGen: Analyst finds patterns, weak sections  │
    │  state["analysis_output"] = <feedback text>       │
    └───────────┬────────────────────────────────────────┘
                │
    ┌───────────▼────────────────────────────────────────┐
    │ Node 3: review_node                                │
    │  • Combine draft + analysis output                 │
    │  • AutoGen: Critic provides detailed review        │
    │  state["reviewed_report"] = draft + "## Review"   │
    └───────────┬────────────────────────────────────────┘
                │
    ┌───────────▼────────────────────────────────────────┐
    │ Node 4: citation_node  (optional — skips on error) │
    │  • AutoGen: Adds [Source needed] inline tags       │
    │  • Generates ## References section                 │
    │  state["reviewed_report"] = cited version         │
    └───────────┬────────────────────────────────────────┘
                │
    ┌───────────▼────────────────────────────────────────┐
    │ Node 5: translation_node                           │
    │  • If language == "English" → no-op (skip)        │
    │  • Else PhiData: translate preserving markdown    │
    │  state["reviewed_report"] = translated version    │
    └───────────┬────────────────────────────────────────┘
                │
    ┌───────────▼────────────────────────────────────────┐
    │ Node 6: output_node                                │
    │  • PhiData: polish formatting, remove redundancy   │
    │  • Save to outputs/report_{topic}_{date}.md        │
    │  • semantic_memory.remember(session_id, ...)       │
    │  state["final_report"] = polished markdown        │
    └───────────┬────────────────────────────────────────┘
                │
    ┌───────────▼────────────────────────────────────────┐
    │ Node 7: evaluator_node                             │
    │  • AutoGen: scores on 5 dimensions (1–10 each)    │
    │  state["evaluation_scores"] = {                   │
    │    accuracy, completeness, clarity,               │
    │    structure, relevance, overall, summary         │
    │  }                                                 │
    └───────────┬────────────────────────────────────────┘
                │
         [Worker] update_job(status=COMPLETED, result=state)
                │
         [API] GET /api/v1/research/status/{job_id}
                │ → returns result with final_report + scores
                │
         [Streamlit] displays report + metrics
```

---

## 7. Frameworks & Libraries

### Agent Frameworks

| Framework | Version | Used For |
|---|---|---|
| **CrewAI** | ~0.30 | Research node: multi-agent collaboration with Tasks |
| **AutoGen** | ~0.2.35 | Analysis, review, citation, fact-checking, evaluation |
| **PhiData** | ~2.4 | Writing/polishing and translation |

### Orchestration & LLM

| Library | Purpose |
|---|---|
| **LangGraph** | State machine DAG engine — `StateGraph`, `MemorySaver` |
| **LangChain** | LLM abstraction, text splitters, embeddings |
| **Groq API** | Primary LLM provider (OpenAI-compatible endpoint) |
| **HuggingFace** | Local embeddings: `all-MiniLM-L6-v2` |

### Storage & Search

| Library | Purpose |
|---|---|
| **ChromaDB** | Vector DB for RAG docs + semantic memory |
| **Redis** | Job state + session memory (optional, falls back to dict) |
| **SQLAlchemy** | SQLite ORM for Report archival |
| **DuckDuckGo Search** | Web search in SearchTool |

### API & Web

| Library | Purpose |
|---|---|
| **FastAPI** | REST API framework |
| **Uvicorn** | ASGI server |
| **Streamlit** | Frontend UI |
| **slowapi** | Rate limiting (5 req/min) |
| **prometheus-fastapi-instrumentator** | Auto HTTP metrics |

---

## 8. Deployment

### Local Development

```bash
# 1. Install dependencies
cd enterprise_ai
pip install -r requirements.txt

# 2. Set environment
cp .env.example .env
# Edit .env: set GROQ_API_KEY=gsk_...

# 3. (Optional) Start Redis
redis-server

# 4a. Run as API server
python main.py
# → http://localhost:8000/docs

# 4b. Run Streamlit frontend
streamlit run frontend/app.py

# 4c. Run via CLI
python cli.py "LangGraph"
```

### Docker

```bash
cd enterprise_ai
docker-compose up --build
```

`docker-compose.yml` orchestrates:
- `api` service — FastAPI on port 8000 (`Dockerfile`)
- `frontend` service — Streamlit on port 8501 (`Dockerfile.streamlit`)
- `redis` service — Redis 7 on port 6379

---

## 9. Known Bugs & Issues

### Critical (will crash)

| Location | Issue |
|---|---|
| `api/routes/research.py:94` | `/research/compare` imports `services.database.models` (should be `.model`) and references `settings.fast_model` which doesn't exist |
| `api/schemas.py:29-33` | `ResearchRequest` is defined 3 times; the last definition (which wins) is missing the `language` field |
| `jobs/worker.py:4-5` | Imports `final_report, topic` from `frontend/app.py` — these are Streamlit UI vars, not module exports; breaks if worker is imported directly |

### Medium (silent failures)

| Location | Issue |
|---|---|
| `agents/research/agent.py:40-56` | `semantic_memory.recall()` called twice without using the first result |
| `agents/writer/agent.py:50-56` | PhiData response handling silently falls back to unpolished report |
| `jobs/worker.py:45-59` | `notify_webhook()` defined but never called; references undefined variables |
| `orchestrator/checkpointer.py` | `MemorySaver` is in-memory only — state lost on server restart |

### Minor

| Location | Issue |
|---|---|
| `services/rag/loader.py` | `docs/` path hard-coded, should read from `settings.rag_docs_dir` |
| `services/memory/semantic_memory.py:38-44` | Recall returns only first 500 chars despite storing 2000 |
| `services/message_bus/bus.py` | Defined but never used — dead code |
| `services/database/model.py` | Defined but never written to — dead code |
| `research_assistant/config.py` | Still references GPT-4o instead of Groq |

---

## 10. Quick-Reference Cheatsheet

### Run the app
```bash
python main.py                          # FastAPI server → :8000
streamlit run frontend/app.py           # UI → :8501
python cli.py "your topic"              # One-shot CLI
docker-compose up --build               # Full stack
```

### Key files to edit

| Want to change | File |
|---|---|
| LLM model or API key | `config/settings.py` + `.env` |
| Pipeline stages/order | `orchestrator/graph.py` |
| Agent behavior/prompts | `agents/<name>/agent.py` |
| RAG documents | Drop PDFs into `docs/`, rebuild vectorstore |
| API endpoints | `api/routes/research.py` |
| Request schema | `api/schemas.py` |
| UI layout | `frontend/app.py` |

### State flow shorthand
```
topic → draft_report → analysis_output → reviewed_report → final_report → evaluation_scores
```

### Agent framework per stage
```
research    → CrewAI
analysis    → AutoGen
review      → AutoGen
citation    → AutoGen
translation → PhiData
writing     → PhiData
evaluation  → AutoGen
```

### Available API routes
```
GET  /docs                              Swagger UI
GET  /api/v1/health                     Health check
POST /api/v1/research                   Start job (requires X-API-Key)
GET  /api/v1/research/status/{job_id}   Poll job status
GET  /api/v1/research/jobs              List all jobs
GET  /api/v1/research/stream/{job_id}   SSE streaming status
GET  /metrics                           Prometheus metrics
```
