# Multi-Agent Research System with Debate-Focused Hybrid RAG

A production-grade **Multi-Agent Research System** built with **Python**, **LangGraph**, **Groq API** (https://console.groq.com/keys, with Ollama Cloud support), and **Hybrid RAG** (Qdrant semantic vector search + BM25 keyword search + Reciprocal Rank Fusion + Contextual Expansion).

The system accepts a user research problem statement, decomposes it into parallel research tasks, collects external evidence, independently analyzes findings from two distinct viewpoints, synthesizes a consolidated Markdown report, indexes the report into an isolated hybrid RAG pipeline, and subjects the report to a retrieval-grounded debate between two adversarial agents (Critical Examiner vs Independent Challenger) before producing an authoritative Post-Debate Final Review Report.

---

## 1. System Architecture

```
                    +-----------------------------+
                    |    USER RESEARCH PROBLEM    |
                    +--------------+--------------+
                                   |
                                   v
                    +-----------------------------+
                    |     ORCHESTRATOR AGENT      |
                    | (Strict Refusal / Decompose)|
                    +--------------+--------------+
                                   |
                                   | (LangGraph Send - Fan-out)
        +--------------------------+--------------------------+
        |                          |                          |
        v                          v                          v
+-----------------------+  +-----------------------+  +-----------------------+
|   Research Agent 1    |  |   Research Agent 2    |  |   Research Agent 3    |
| (Queries Ext. Search) |  | (Queries Ext. Search) |  | (Queries Ext. Search) |
+-----------+-----------+  +-----------+-----------+  +-----------+-----------+
        |                          |                          |
        +--------------------------+--------------------------+
                                   |
                                   v (LangGraph Fan-in)
                    +-----------------------------+
                    |    VALIDATE & SYNC FINDINGS |
                    +--------------+--------------+
                                   |
                  +----------------+----------------+
                  |                                 |
                  v                                 v
    +----------------------------+    +----------------------------+
    |      Analysis Agent A      |    |      Analysis Agent B      |
    | (Technical & Methodology)  |    | (Operational & Feasibility)|
    +-------------+--------------+    +-------------+--------------+
                  |                                 |
                  +----------------+----------------+
                                   |
                                   v
                    +-----------------------------+
                    |    ORCHESTRATOR SYNTHESIS   |
                    +--------------+--------------+
                                   |
                                   v
                    +-----------------------------+
                    | CONSOLIDATED MARKDOWN REPORT|
                    |  (reports/report_{run_id}.md)|
                    +--------------+--------------+
                                   |
                                   v
                    +-----------------------------+
                    | REPORT INGESTION & INDEXING |
                    | (Qdrant Vectors + BM25 BM)  |
                    +--------------+--------------+
                                   |
                                   +------------------------------------+
                                   |                                    |
                                   v                                    v
                     +----------------------------+       +----------------------------+
                     | ORIGINAL PROBLEM STATEMENT |       |    RETRIEVAL AGENT (RAG)   |
                     |  (Preserved Context Guide) |       |  (Hybrid RRF + Context Exp)|
                     +--------------+-------------+       +-------------+--------------+
                                    |                                   |
                                    +-----------------+-----------------+
                                                      |
                                                      v
                                        +----------------------------+
                                        |   DEBATE AGENT A (Examiner)|
                                        | (Identifies Flaws & Gaps)  |
                                        +--------------+-------------+
                                                       |
                                                       v
                                        +----------------------------+
                                        |  DEBATE AGENT B (Challenger|
                                        | (Evaluates & Rebuts Flaws) |
                                        +--------------+-------------+
                                                       |
                                                       | (Bounded Rounds & Additional Retrieval)
                                                       v
                                        +----------------------------+
                                        |   ORCHESTRATOR REVIEW      |
                                        | (Sections A-H Consolidation|
                                        |  reports/review_{run_id}.md|
                                        +--------------+-------------+
```

---

## 2. Key Architecture Pillars

### Strict Problem Refusal
Before initiating any web search or decomposing tasks, the Orchestrator evaluates the problem statement. If the statement is too vague, ambiguous, or lacks context (e.g. `"asdf"`, `"can we improve it faster"`, `"do random stuff"`), the system **strictly refuses to initiate research**, halts execution, and requests specific background information.

### Preserved Original Problem Statement Invariant
The original user research inquiry (`original_problem_statement`) is preserved across every node of the LangGraph state. All subsequent search operations, chunk rankings, debate challenges, and final review evaluations are anchored to the user's original objective.

### Report-Focused Hybrid RAG Pipeline
Rather than retrieving raw internet noise during debate, the RAG index directly indexes the consolidated Markdown report:
- **Hierarchical Markdown Parser**: Preserves section headings (`#`, `##`, `###`), boundaries, and line spans.
- **Structure-Aware Chunker**: Generates stable chunk IDs (`{report_id}_chunk_{i}`) with configurable chunk size and overlap.
- **Qdrant Vector Store**: Dedicated collection per run (`research_report_{run_id}`) ensuring strict cross-run isolation.
- **BM25 Keyword Search**: Exact term and token matching using `rank-bm25`.
- **Reciprocal Rank Fusion (RRF)**: Merges semantic and keyword rankings with smoothing parameter $k=60$:
  $$RRF\_score(d) = \sum_{m \in \{\text{semantic}, \text{keyword}\}} \frac{1}{k + rank_m(d)}$$
- **Contextual Expansion**: Expands retrieved passages with parent section headings and adjacent neighboring chunks without whole-document dumping.

### Retrieval-Grounded Adversarial Debate
- **Debate Agent A (Critical Examiner)**: Scrutinizes the report and retrieved passages for unsupported claims, contradictions, logical gaps, unstated assumptions, and overgeneralizations, citing specific chunk IDs.
- **Debate Agent B (Independent Challenger)**: Rigorously tests Agent A's critique against retrieved passages. Consensus is never manufactured: Agent B agrees with valid points, attacks flawed criticisms, and flags `additional_retrieval_needed=True` if evidence is incomplete.
- **Bounded Debate Control**: Supports configurable rounds (`max_debate_rounds`) and bounded additional retrieval queries.

### Document Separation & Post-Debate Review
The original Markdown report (`reports/report_{run_id}.md`) is preserved unchanged. The orchestrator produces a separate Post-Debate Final Review (`reports/review_{run_id}.md` and `.json`) with mandatory sections:
- **Section A**: Supported Criticisms (proven weaknesses)
- **Section B**: Partially Supported Criticisms (plausible concerns)
- **Section C**: Rejected or Weakened Criticisms (refuted criticisms)
- **Section D**: Unresolved Disagreements (genuine ongoing controversies)
- **Section E**: Missing Information and Research Gaps
- **Section F**: Recommended Report Improvements
- **Section G**: Final Orchestrator Assessment
- **Section H**: Review Trace & Metadata

---

## 3. Technology Stack

- **Language**: Python >= 3.10 (tested on Python 3.12)
- **Orchestration**: LangGraph (`StateGraph`, `Send`, State Reducers, Conditional Edges)
- **Primary LLM**: [Groq API](https://console.groq.com/keys) (`GROQ_API_KEY`)
- **Alternative LLM**: [Ollama Cloud API](https://ollama.com/settings/keys) (`OLLAMA_API_KEY`)
- **Vector Retrieval**: [Qdrant](https://qdrant.tech/) (`qdrant-client` with fast `:memory:` default or remote cluster)
- **Keyword Retrieval**: `rank-bm25` (BM25Okapi)
- **External Search**: DuckDuckGo (`ddgs`), Tavily API, and deterministic Mock
- **Data Validation**: Pydantic v2
- **Testing**: Pytest (35 automated tests)

---

## 4. Configuration

Create a `.env` file in the project root based on `.env.example`:

```bash
# ------------------------------------------------------------------------------
# 1. Primary LLM: Groq API (https://console.groq.com/keys)
# ------------------------------------------------------------------------------
GROQ_API_KEY=your_groq_api_key_here
GROQ_BASE_URL=https://api.groq.com/openai/v1
GROQ_MODEL=llama-3.3-70b-versatile
GROQ_TIMEOUT=60
GROQ_MAX_RETRIES=3

# ------------------------------------------------------------------------------
# 2. Alternative LLM: Ollama Cloud API (https://ollama.com/settings/keys)
# ------------------------------------------------------------------------------
OLLAMA_API_KEY=
OLLAMA_BASE_URL=https://ollama.com
OLLAMA_MODEL=mistral-large-4
OLLAMA_EMBEDDING_MODEL=all-minilm

# ------------------------------------------------------------------------------
# 3. Vector Database (Qdrant)
# ------------------------------------------------------------------------------
# Default ":memory:" requires zero external installation
QDRANT_LOCATION=:memory:
QDRANT_COLLECTION_PREFIX=research_report_

# ------------------------------------------------------------------------------
# 4. Hybrid RAG Settings
# ------------------------------------------------------------------------------
RAG_CHUNK_SIZE=600
RAG_CHUNK_OVERLAP=100
RAG_SEMANTIC_TOP_K=5
RAG_KEYWORD_TOP_K=5
RAG_FUSED_TOP_K=5
RRF_K=60
MAX_EXPANDED_PASSAGES=3
MAX_CONTEXT_SIZE_TOKENS=3000

# ------------------------------------------------------------------------------
# 5. Debate Settings
# ------------------------------------------------------------------------------
MAX_DEBATE_ROUNDS=2
MAX_ADDITIONAL_RETRIEVAL_PER_ROUND=1

# ------------------------------------------------------------------------------
# 6. Search Integration
# ------------------------------------------------------------------------------
SEARCH_PROVIDER=duckduckgo  # "duckduckgo", "tavily", or "mock"
MAX_RESEARCH_TASKS=3
MAX_SEARCH_RESULTS_PER_TASK=5
```

---

## 5. Usage & Commands

### Running with Real APIs
```bash
# Run research with active configured provider (Groq or Ollama)
python -m multi_agent_research.cli -q "How can artificial intelligence improve crop disease detection?"

# Specify debate rounds
python -m multi_agent_research.cli -q "How can artificial intelligence improve crop disease detection?" --rounds 3
```

### Running in Offline / Mock Mode (Zero API Keys Needed)
```bash
python -m multi_agent_research.cli --mock -q "How can artificial intelligence improve crop disease detection?"
```

### Validating Configuration & Connectivity
```bash
python -m multi_agent_research.cli --check-config
```

### Running the Complete Automated Verification Suite
```bash
python run_verification.py
```

### Running the Pytest Suite
```bash
pytest -v
```

---

## 6. Project Layout

```
multi_agent/
├── .env.example                               # Environment template
├── pyproject.toml                             # Packaging and dependencies
├── README.md                                  # Complete system documentation
├── run_verification.py                        # Automated 5-suite verification script
├── reports/                                   # Generated reports and reviews
│   ├── report_run_f1c8769d.md                 # Consolidated unchanged Markdown report
│   ├── review_run_f1c8769d.md                 # Separate post-debate review (Sections A-H)
│   └── review_run_f1c8769d.json               # Structured post-debate review JSON
├── src/
│   └── multi_agent_research/
│       ├── config.py                          # Immutable AppConfig with secure credential masking
│       ├── models.py                          # Pydantic schemas (Tasks, RAG chunks, Debate, Review)
│       ├── cli.py                             # Rich terminal interface
│       ├── llm/
│       │   ├── base.py                        # LLMClient & EmbeddingClient abstract bases
│       │   ├── groq.py                        # Groq API chat & embedding client
│       │   ├── ollama_cloud.py                # Ollama Cloud chat & embedding client
│       │   ├── mock_client.py                 # Deterministic mock LLM & mock embeddings
│       │   └── factory.py                     # Provider instantiation factory
│       ├── search/
│       │   ├── base.py                        # ResearchSource ABC
│       │   ├── duckduckgo.py                  # Live web search via ddgs
│       │   ├── tavily.py                      # Tavily search API client
│       │   ├── mock.py                        # Deterministic mock search engine
│       │   └── factory.py                     # Search source factory
│       ├── rag/
│       │   ├── markdown_parser.py             # Heading hierarchy and section boundary parser
│       │   ├── chunker.py                     # Structure-aware chunking with stable IDs
│       │   ├── vector_store.py                # Qdrant client with run-isolated collections
│       │   ├── keyword_search.py              # BM25Okapi keyword search engine
│       │   ├── rrf.py                         # Reciprocal Rank Fusion implementation
│       │   ├── context_expander.py            # Parent section & neighbor chunk expansion
│       │   └── pipeline.py                    # Unified ReportRAGPipeline
│       ├── agents/
│       │   ├── orchestrator.py                # Strict refusal, synthesis, & review consolidation
│       │   ├── researcher.py                  # Parallel research agent with source attribution
│       │   ├── analyst.py                     # Independent Analysis Agents A and B
│       │   ├── retrieval_agent.py             # Problem-grounded retrieval agent
│       │   └── debate_agents.py               # DebateAgentA (Examiner) & DebateAgentB (Challenger)
│       └── graph/
│           ├── state.py                       # OverallState with preserved problem statement
│           └── workflow.py                    # Full LangGraph StateGraph definition
└── tests/
    ├── test_agents.py                         # Orchestrator refusal & analysis tests
    ├── test_config.py                         # Masking and validation tests
    ├── test_debate.py                         # Debate agents, retrieval agent, review tests
    ├── test_llm_client.py                     # Groq & Mock client tests
    ├── test_ollama.py                         # Ollama Cloud auth, chat, & embeddings tests
    ├── test_rag.py                            # Parser, chunker, BM25, Qdrant, RRF, expansion tests
    ├── test_search.py                         # Web search integration tests
    └── test_workflow.py                       # Full end-to-end LangGraph workflow tests
```
