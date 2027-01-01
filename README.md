# DeepThread

**Multi-agent research workflows, hybrid retrieval, and evidence-focused review.**

[Live research studio](https://multithreadai.vercel.app) · [API documentation](https://deepthread.onrender.com/docs) · [Service health](https://deepthread.onrender.com/health)

[![DeepThread CI](https://github.com/PreethamGowda-B/DeepThread/actions/workflows/ci.yml/badge.svg)](https://github.com/PreethamGowda-B/DeepThread/actions/workflows/ci.yml)

DeepThread is a full-stack AI research application for investigating complex technical questions. Instead of relying on one model response, it decomposes a question into specialist research tasks, synthesizes independent analyses, retrieves relevant passages from its generated report, and runs a bounded critic–defender debate. The Next.js studio exposes the stages, evidence, debate rounds, and report to make generated research easier to inspect.

**Project status:** deployed research application and engineering demonstration. The repository supports local, deterministic mock execution; live results depend on configured providers, available sources, and deployment resources. It is not an independently verified fact-checking service or an authenticated multi-user research workspace.

## Capabilities

| Area | Implementation |
| --- | --- |
| Planning | LangGraph orchestration, refusal or clarification for unsuitable inputs, dynamic specialist task dispatch |
| Research | DuckDuckGo, Tavily, or mock search; independent analysis agents; preserved original question |
| Retrieval | Markdown parsing and overlapping chunks; Qdrant cosine search, BM25 lexical search, reciprocal rank fusion, and evidence passage expansion |
| Review | Critic and defender agents, conditional additional retrieval, bounded debate rounds, final orchestrator review |
| Streaming | FastAPI SSE progress events, completion and error events; synchronous API fallback when the streaming endpoint is unavailable (404/405) |
| Interface | Next.js App Router, TypeScript, research controls, 3D agent graph, evidence, debate, analysis, report, and history views |
| Storage | Run-specific report/review Markdown and JSON artifacts, server history cache, Qdrant collections, browser localStorage |

## Architecture

```mermaid
flowchart TD
    U[Research studio or API client] --> A[FastAPI research endpoint]
    A --> O[LangGraph problem decomposition]
    O -->|Unsuitable input| RF[Refusal or clarification]
    O -->|Dynamic Send fan-out| RS[Parallel research specialists]
    RS --> SS[Validate and synchronize findings]
    SS --> AA[Analysis agent A]
    SS --> AB[Analysis agent B]
    AA --> C[Consolidate report]
    AB --> C
    C --> MD[Generate Markdown report]
    MD --> IDX[Report-focused hybrid index]
    IDX --> RET[Initial evidence retrieval]
    RET --> DA[Critic agent]
    DA --> DB[Defender agent]
    DB -->|Additional evidence needed| EXTRA[Targeted retrieval]
    EXTRA --> DB
    DB -->|Next round| ROUND[Advance debate round]
    ROUND --> DA
    DB -->|Converged or limit reached| FR[Orchestrator final review]
    FR --> OUT[Separate report and review artifacts]
    A -. SSE progress and result .-> U
```

### Hybrid retrieval pipeline

The search provider supplies initial research material. The RAG index is built **after synthesis**, over the generated Markdown report; it is not a general-purpose web index or a separately curated ground-truth corpus. Each run uses a report-specific Qdrant collection, and the search filters payloads by `report_id`. BM25 indices and context-expansion metadata live in memory for that pipeline instance.

```mermaid
flowchart LR
    M[Generated Markdown] --> P[Parse sections and chunk]
    P --> Q[Embeddings and Qdrant]
    P --> B[BM25 lexical index]
    X[Debate retrieval query] --> Q
    X --> B
    Q --> R[Reciprocal rank fusion]
    B --> R
    R --> E[Bounded contextual expansion]
    E --> D[Evidence package for debate]
```

Retrieval combines semantic and lexical rankings without requiring the underlying similarity scores to be comparable. Context expansion supplies relevant nearby passages while respecting configured limits. The critic–defender loop can request additional evidence before continuing; the final review records conclusions and critique separately from the synthesized report. This improves traceability but does not guarantee factual correctness.

## Technology stack

| Layer | Technologies |
| --- | --- |
| Frontend | Next.js 14, React 18, TypeScript, Tailwind CSS, Framer Motion, Three.js, React Three Fiber |
| Backend | Python 3.10+, FastAPI, Uvicorn, Pydantic, HTTPX |
| Orchestration | LangGraph, LangChain Core |
| AI providers | Groq (primary text generation), Ollama Cloud (alternative text/embedding provider), deterministic mock clients |
| Retrieval | Qdrant client, rank-bm25, NumPy, reciprocal rank fusion |
| Search | DuckDuckGo (`ddgs`), optional Tavily |
| Delivery and verification | Docker, Docker Compose, GitHub Actions, pytest, Vitest, ESLint, TypeScript |

## Repository map

```text
.
├── Backend/
│   ├── src/multi_agent_research/
│   │   ├── agents/       # Orchestrator, researchers, analysts, debate and retrieval
│   │   ├── graph/        # State, LangGraph edges, execution and progress events
│   │   ├── llm/          # Provider interfaces, factories and adapters
│   │   ├── search/       # Search provider adapters
│   │   ├── rag/          # Chunking, storage, ranking and context expansion
│   │   ├── server.py     # REST and SSE endpoints
│   │   └── cli.py        # Command-line interface
│   ├── tests/
│   ├── .env.example
│   ├── run_server.py
│   └── Dockerfile
├── Frontend/
│   ├── src/app/          # App Router pages
│   ├── src/components/   # Research graph, controls and shared UI
│   ├── src/context/      # ResearchContext and local history
│   ├── src/services/     # Typed API client and SSE parser
│   ├── test/
│   └── Dockerfile
├── .github/workflows/ci.yml
└── docker-compose.yml
```

See [backend architecture and CLI documentation](Backend/README.md) and [frontend development notes](Frontend/README.md) for further detail. The repository includes a [sample report](Backend/sample_report.md) and its [JSON representation](Backend/sample_report.json) as examples of the generated artifacts, not as a benchmark of model accuracy.

## Quick start

Use mock mode first to exercise the workflow without external AI credentials. The CI configuration uses Python 3.12 and Node.js 20; the Python package requires 3.10 or later. Install a compatible Node.js 20 release (or later).

### Option A — Docker Compose

From a fresh checkout, copy `Backend/.env.example` to `Backend/.env` (do not overwrite an existing configuration). Set `USE_MOCK_LLM=true` and `SEARCH_PROVIDER=mock` in that file, then run:

```bash
docker compose up --build
```

The frontend is available at `http://localhost:3000` and the backend OpenAPI UI at `http://localhost:8000/docs`. Compose waits for the backend health check before starting the frontend.

### Option B — Local development

Backend (macOS/Linux):

```bash
cd Backend
python -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m pip install -e . --no-deps
cp .env.example .env
# Set USE_MOCK_LLM=true and SEARCH_PROVIDER=mock in .env
python run_server.py
```

On Windows PowerShell, activate the virtual environment with `.\.venv\Scripts\Activate.ps1` and copy the template with `Copy-Item .env.example .env` instead. In either shell, keep an existing `.env` intact.

Frontend (new terminal, from repository root):

```bash
cd Frontend
npm ci
cp .env.example .env.local
npm run dev
```

On PowerShell use `Copy-Item .env.example .env.local` for a fresh configuration. Browse `http://localhost:3000`. Ensure the backend is running; `NEXT_PUBLIC_API_URL` must match its address.

Once the Python package is installed, a mock CLI run from `Backend/` is also available:

```bash
multi-agent-research --mock --question "How do vector and lexical retrieval complement one another in research systems?"
```

## Environment configuration

Use [Backend/.env.example](Backend/.env.example) and [Frontend/.env.example](Frontend/.env.example) for the supported variables. Store provider keys on the server only; never put secrets in a `NEXT_PUBLIC_*` value, a README, or a committed `.env`.

| Variables | Purpose |
| --- | --- |
| `USE_MOCK_LLM`, `SEARCH_PROVIDER` | Deterministic mock execution, or live `duckduckgo` / `tavily` search |
| `GROQ_API_KEY`, `GROQ_BASE_URL`, `GROQ_MODEL` | Groq text generation; preferred when configured |
| `OLLAMA_API_KEY`, `OLLAMA_BASE_URL`, `OLLAMA_MODEL`, `OLLAMA_EMBEDDING_MODEL` | Alternative text model and preferred embedding provider when configured |
| `TAVILY_API_KEY` | Optional Tavily credential |
| `QDRANT_LOCATION`, `QDRANT_URL`, `QDRANT_API_KEY` | Local/in-memory Qdrant or remote vector service; in-memory is the default |
| `RAG_CHUNK_SIZE`, `RAG_CHUNK_OVERLAP`, `RAG_SEMANTIC_TOP_K`, `RAG_KEYWORD_TOP_K`, `RAG_FUSED_TOP_K`, `RRF_K` | Retrieval granularity and ranking limits |
| `MAX_DEBATE_ROUNDS`, `MAX_ADDITIONAL_RETRIEVAL_PER_ROUND`, `MAX_RESEARCH_TASKS`, `MAX_SEARCH_RESULTS_PER_TASK` | Workflow bounds |
| `REPORTS_DIR` | Backend directory for run artifacts |
| `API_HOST`, `API_PORT`, `FRONTEND_ORIGIN`, `FRONTEND_ORIGINS` | Local server binding and allowed frontend origins |
| `NEXT_PUBLIC_API_URL` | Public frontend API base URL |

To enable live mode, set `USE_MOCK_LLM=false` and at least one of `GROQ_API_KEY` or `OLLAMA_API_KEY`, then choose the search provider and configure its credentials as needed. The factory prefers Groq for text generation and Ollama Cloud for embeddings when both are configured. Some search and embedding failures can fall back to deterministic mock data or vectors; treat such results as demonstration output rather than verified evidence.

## API reference

Full request and response schemas are in the running FastAPI Swagger UI (`/docs`). The following routes are implemented in [server.py](Backend/src/multi_agent_research/server.py).

| Method | Endpoint | Purpose |
| --- | --- | --- |
| `GET` | `/health` | Service status, provider and mock-mode information |
| `POST` | `/api/research` | Execute research and return a structured run |
| `POST` | `/api/research/stream` | SSE progress, error and completed run events |
| `GET` | `/api/research` | List saved research runs |
| `GET` | `/api/research/{run_id}` | Retrieve a run with evidence and debate information |
| `GET` | `/api/research/{run_id}/report.md` | Retrieve original synthesized Markdown |
| `GET` | `/api/research/{run_id}/review.md` | Retrieve the post-debate review Markdown |

Example **against a local mock backend**, not the hosted service:

```bash
curl -N http://localhost:8000/api/research/stream \
  -H 'Content-Type: application/json' \
  -H 'Accept: text/event-stream' \
  -d '{"question":"How do vector and lexical retrieval differ?","use_mock":true}'
```

The client consumes named `progress`, `complete`, and `error` events. A completed stream includes the structured run; if the stream route is not present (404/405), the frontend can use the synchronous endpoint.

## Verification

GitHub Actions defines separate backend and frontend jobs in [ci.yml](.github/workflows/ci.yml). Run the relevant checks from separate terminals:

```bash
# Backend, with the virtual environment activated
cd Backend
python -m pip install pytest
python -m pytest tests
```

```bash
# Frontend, from repository root
cd Frontend
npm ci
npm run typecheck
npm run lint
npm test
npm run build
```

Backend tests cover agent behavior, configuration, provider clients, retrieval, debate, graph execution, and API/SSE handling. Frontend Vitest files cover API behavior and response mapping. The CI badge is linked to actual workflow results; provider credentials and live deployment behavior are outside the guarantees of mock tests.

## Deployment

The project separates frontend and backend deployment: a Next.js application on Vercel and a FastAPI service on Render. Dockerfiles are available for containerized deployments. Set the frontend's `NEXT_PUBLIC_API_URL` at build time and configure `FRONTEND_ORIGIN` / `FRONTEND_ORIGINS` on the backend to permit the actual frontend origin. Configure backend provider keys through the host's environment settings.

Before promoting a deployment, confirm `/health`, the frontend API URL, provider configuration, and a non-sensitive research workflow in a controlled environment. Persist run artifacts intentionally if they must survive restarts; the existing Compose configuration does not mount a persistent reports volume.

## Limitations and next engineering priorities

- Research quality depends on model behavior and source quality. Debate and citations should be checked by a human; mock data and deterministic fallback embeddings do not validate real claims.
- Report-specific vector separation is not account-level access control. The repository does not implement application-level authentication, per-user authorization, or rate limiting for research/history endpoints. Restrict access and add appropriate controls before handling private prompts or opening a paid-provider deployment broadly.
- Reports are persisted as files, BM25 is in-memory, and the UI retains browser-local history. A durable multi-user service would require explicit retention, isolation, and deployment persistence policies.
- Live model calls may incur cost or encounter throttling; the existing bounded graph and provider timeout/retry settings are not a production usage quota.
- Future work: provider provenance labels, retrieval-quality benchmarks against curated datasets, full browser-based workflow tests, authenticated history, and distributed execution controls. These are not current feature claims.

## Author

Built by [Preetham Gowda B](https://github.com/PreethamGowda-B). Explore the [live research studio](https://multithreadai.vercel.app) or review its [OpenAPI documentation](https://deepthread.onrender.com/docs).
