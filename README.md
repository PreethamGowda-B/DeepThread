# DeepThread — Multi-Agent Research System with Debate-Focused Hybrid RAG

**Live App:** [multithreadai.vercel.app](https://multithreadai.vercel.app) · **Backend API:** [deepthread.onrender.com/docs](https://deepthread.onrender.com/docs)

**DeepThread** is a full-stack autonomous research platform that decomposes complex questions into parallel specialist investigations, indexes findings into a **Hybrid RAG** store (Qdrant semantic vectors + BM25 lexical search fused via Reciprocal Rank Fusion), runs a **multi-round adversarial debate** to challenge unsupported claims, and streams live execution progress to an interactive Next.js + Three.js control room.

---

## System Architecture

```mermaid
flowchart TD
    U[User Query] --> O[Orchestrator: Problem Decomposition & Refusal Guard]
    O -->|Refused| R[Refusal Handler]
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

- **LangGraph Multi-Agent DAG**: Dynamic `Send()` fan-out/fan-in for parallel web research, dual independent analysts (`AnalysisAgentA` & `AnalysisAgentB`), and conditional adversarial debate loops.
- **Debate-Focused Hybrid RAG**: Combines dense vector retrieval (`qdrant-client`) with lexical search (`rank-bm25`) and Reciprocal Rank Fusion (RRF) over synthesized report sections to ground every debate claim in verifiable passages.
- **Real-Time SSE Streaming (`POST /api/research/stream`)**: Streams LangGraph node-level updates (`planning`, `parallel_research`, `analysis`, `synthesis`, `rag_indexing`, `debate`, `final_review`) to the frontend with automatic fallback to synchronous `POST /api/research`.
- **Interactive 3D Control Room**: Built with Next.js 14 (App Router), TypeScript, Tailwind CSS, Framer Motion, and Three.js / React Three Fiber (`/control-room`, `/debate`, `/evidence`, `/analysis`, `/report`, `/history`).
- **Deterministic Offline Mock Mode (`USE_MOCK_LLM=true`)**: Enables full-pipeline CI testing and zero-cost local demos without external API keys.
- **Production Containerization & CI**: Multi-stage Dockerfiles, `docker-compose.yml` with backend healthchecks, and GitHub Actions CI (`.github/workflows/ci.yml`).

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
│   ├── tests/               # Pytest unit & API integration suite
│   ├── Dockerfile
│   ├── pyproject.toml
│   └── requirements.txt
├── Frontend/                # Next.js 14 + TypeScript + Three.js frontend
│   ├── src/
│   │   ├── app/             # App Router pages (/new, /control-room, /debate, /evidence, etc.)
│   │   ├── components/      # 3D ResearchGraph3D, PipelineVisualizer, AgentInspectorModal
│   │   ├── context/         # ResearchContext with SSE progress & localStorage persistence
│   │   └── services/        # Typed API client with SSE streaming + fallback
│   ├── test/                # Vitest unit tests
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

### Option 1: Docker Compose (Recommended for Production)

```powershell
Copy-Item Backend\.env.example Backend\.env
# Add GROQ_API_KEY (or set USE_MOCK_LLM=true for offline demo)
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
# Backend (Pytest)
cd Backend
.\.venv\Scripts\python.exe -m pytest tests

# Frontend (Typecheck, Lint, Unit Tests, Production Build)
cd Frontend
npm run typecheck
npm run lint
npm test
npm run build
```
