# DeepThread — Multi-Agent Research Platform with Debate-Focused Hybrid RAG

[![Live App](https://img.shields.io/badge/Live_App-multithreadai.vercel.app-4f46e5?style=flat-square)](https://multithreadai.vercel.app)
[![Backend API](https://img.shields.io/badge/API_Docs-deepthread.onrender.com-0d9488?style=flat-square)](https://deepthread.onrender.com/docs)
[![CI](https://github.com/PreethamGowda-B/DeepThread/actions/workflows/ci.yml/badge.svg)](https://github.com/PreethamGowda-B/DeepThread/actions/workflows/ci.yml)

**DeepThread** is a production-deployed, full-stack autonomous AI research platform. It decomposes complex questions into parallel specialist investigations via **LangGraph**, indexes findings into an isolated **Hybrid RAG** store (**Qdrant** semantic vectors + **BM25** lexical search fused with Reciprocal Rank Fusion), runs a **multi-round adversarial debate** to challenge unsupported claims, and streams real-time stage progress over **Server-Sent Events (SSE)** into an **Obsidian & Indigo** Next.js + Three.js research studio.

---

## Live Deployment

- **Frontend (Vercel):** [https://multithreadai.vercel.app](https://multithreadai.vercel.app)
- **Backend API & Swagger Docs (Render):** [https://deepthread.onrender.com/docs](https://deepthread.onrender.com/docs)
- **Health Check:** [https://deepthread.onrender.com/health](https://deepthread.onrender.com/health)

---

## System Architecture

```mermaid
flowchart TD
    U[User Research Prompt] --> O[Orchestrator: Problem Decomposition & Refusal Guard]
    O -->|Out of Scope| R[Refusal Handler]
    O -->|Fan-out via LangGraph Send| S1[Research Specialist 1]
    O -->|Fan-out via LangGraph Send| S2[Research Specialist 2]
    O -->|Fan-out via LangGraph Send| S3[Research Specialist 3]
    S1 & S2 & S3 --> V[Validate & Sync Research]
    V --> AA[Analysis Agent A]
    V --> AB[Analysis Agent B]
    AA & AB --> C[Consolidate & Synthesize Markdown Report]
    C --> IDX["Hybrid RAG Index (Qdrant + BM25)"]
    IDX --> RET[Initial Evidence Retrieval via RRF]
    RET --> DA[Debate Agent A: Critic]
    DA --> DB[Debate Agent B: Defender]
    DB -->|Needs Evidence| ADD[Additional Targeted Retrieval]
    ADD --> DB
    DB -->|Next Round| ADV[Advance Debate Round]
    ADV --> DA
    DB -->|Converged / Max Rounds| FR[Orchestrator Final Review & Cited Report]
```

---

## Key Engineering Highlights

- **LangGraph Multi-Agent Orchestration**: Dynamic `Send()` fan-out/fan-in for parallel web research, dual independent analysts (`AnalysisAgentA` & `AnalysisAgentB`), and conditional adversarial debate loops.
- **Debate-Focused Hybrid RAG**: Combines dense vector retrieval (`qdrant-client`) with lexical search (`rank-bm25`), Reciprocal Rank Fusion (RRF), and contextual passage expansion so every debate claim is grounded in verifiable evidence.
- **Real-Time SSE Streaming (`POST /api/research/stream`)**: Streams LangGraph node-level updates (`planning`, `parallel_research`, `analysis`, `synthesis`, `rag_indexing`, `rag_retrieval`, `debate`, `final_review`) to the frontend with automatic fallback to synchronous `POST /api/research`.
- **Executive Obsidian & Indigo Research Studio**: Built with Next.js 14 (App Router), TypeScript, Tailwind CSS, `next/font` (`Inter`, `Newsreader`, `JetBrains Mono`), Framer Motion, and Three.js / React Three Fiber (`/control-room`, `/debate`, `/evidence`, `/analysis`, `/report`, `/history`) with live backend health telemetry.
- **Deterministic Offline Mock Mode (`USE_MOCK_LLM=true`)**: Enables full-pipeline CI testing and zero-cost offline demos without external API keys.
- **Containerization & Automated CI**: Multi-stage Dockerfiles, `docker-compose.yml` with healthchecks, and GitHub Actions CI (`.github/workflows/ci.yml`).

---

## Repository Structure

```text
.
├── Backend/                 # Python FastAPI + LangGraph + Hybrid RAG backend
│   ├── src/multi_agent_research/
│   │   ├── agents/          # Orchestrator, Researchers, Analysts, Retrieval, Debate agents
│   │   ├── graph/           # LangGraph state & workflow (run_research, stream_research)
│   │   ├── llm/             # Groq, Ollama Cloud, and deterministic Mock LLM clients
│   │   ├── rag/             # Markdown parser, chunker, Qdrant, BM25, RRF, context expander
│   │   ├── search/          # DuckDuckGo, Tavily, and Mock search providers
│   │   └── server.py        # FastAPI REST & SSE server
│   ├── tests/               # Pytest unit & API integration suite (41 tests)
│   ├── Dockerfile
│   ├── pyproject.toml
│   └── requirements.txt
├── Frontend/                # Next.js 14 + TypeScript + Three.js frontend
│   ├── src/
│   │   ├── app/             # App Router pages (/, /new, /control-room, /debate, /evidence, /analysis, /report, /history)
│   │   ├── components/      # 3D ResearchGraph3D, PipelineVisualizer, Obsidian Sidebar & Header
│   │   ├── context/         # ResearchContext with SSE progress & localStorage persistence
│   │   └── services/        # Typed API client with SSE streaming + fallback
│   ├── test/                # Vitest unit tests (4 tests)
│   └── Dockerfile
├── .github/workflows/ci.yml # Automated CI for Backend & Frontend
└── docker-compose.yml       # Full-stack containerized deployment
```

---

## API Reference

| Method | Endpoint | Description |
| :--- | :--- | :--- |
| `GET` | `/health` | Service health, active LLM provider, search provider, and mock mode status |
| `POST` | `/api/research` | Execute full multi-agent research synchronously and return `ResearchRun` |
| `POST` | `/api/research/stream` | Stream real-time LangGraph stage progress via **Server-Sent Events (SSE)** |
| `GET` | `/api/research` | List saved historical research runs |
| `GET` | `/api/research/{run_id}` | Retrieve full `ResearchRun` details, agents, debate rounds, and evidence |
| `GET` | `/api/research/{run_id}/report.md` | Download raw synthesized Markdown report |
| `GET` | `/api/research/{run_id}/review.md` | Download raw post-debate critic review Markdown |

---

## Quickstart

### Option 1: Docker Compose

```powershell
Copy-Item Backend\.env.example Backend\.env
# Configure GROQ_API_KEY (or set USE_MOCK_LLM=true for offline demo)
docker compose up --build
```

- Frontend: `http://localhost:3000`
- Backend API & Docs: `http://localhost:8000/docs`

### Option 2: Local Development

#### 1. Backend
```powershell
cd Backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m pip install -e . --no-deps
Copy-Item .env.example .env
python run_server.py
```

#### 2. Frontend
```powershell
cd Frontend
npm install
Copy-Item .env.example .env.local
npm run dev
```

---

## Automated Verification

```powershell
# Backend (41 Pytest unit & API integration tests)
cd Backend
pytest tests

# Frontend (TypeScript, ESLint, 4 Vitest tests, Next.js Production Build)
cd Frontend
npm run typecheck
npm run lint
npm test
npm run build
```
