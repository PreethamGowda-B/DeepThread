"""Configuration management for the Multi-Agent Research System.

Loads and validates settings securely from environment variables and .env files.
Never hardcodes or logs secrets.
"""

from __future__ import annotations

import os
from dataclasses import dataclass
from typing import Optional
from dotenv import load_dotenv

# Load variables from .env file if present
load_dotenv()


class ConfigurationError(Exception):
    """Raised when configuration is missing or invalid."""
    pass


@dataclass(frozen=True)
class AppConfig:
    """Immutable application configuration."""

    # 1. Groq LLM configuration (primary: https://console.groq.com/keys)
    groq_api_key: Optional[str] = None
    groq_base_url: str = "https://api.groq.com/openai/v1"
    groq_model: str = "openai/gpt-oss-20b"
    groq_timeout: float = 60.0
    groq_max_retries: int = 5

    # 2. Ollama Cloud LLM configuration (alternative)
    ollama_api_key: Optional[str] = None
    ollama_base_url: str = "https://ollama.com"
    ollama_model: str = "mistral-large-4"
    ollama_embedding_model: str = "all-minilm"
    ollama_timeout: float = 60.0
    ollama_max_retries: int = 3

    # 3. Vector DB (Qdrant) configuration
    qdrant_location: str = ":memory:"
    qdrant_url: Optional[str] = None
    qdrant_api_key: Optional[str] = None
    qdrant_collection_prefix: str = "research_report_"

    # 4. RAG & Retrieval limits
    rag_chunk_size: int = 600
    rag_chunk_overlap: int = 100
    rag_semantic_top_k: int = 5
    rag_keyword_top_k: int = 5
    rag_fused_top_k: int = 5
    rrf_k: int = 60
    max_expanded_passages: int = 3
    max_context_size_tokens: int = 3000

    # 5. Debate limits
    max_debate_rounds: int = 2
    max_additional_retrieval_per_round: int = 1

    # 6. Search provider configuration
    search_provider: str = "duckduckgo"
    tavily_api_key: Optional[str] = None

    # 7. Execution limits
    max_research_tasks: int = 3
    max_search_results_per_task: int = 5

    # 8. Output directory & mock mode
    reports_dir: str = "./reports"
    use_mock_llm: bool = False

    @classmethod
    def from_env(cls) -> "AppConfig":
        """Loads configuration from environment variables with safe defaults."""
        groq_key = (
            os.getenv("GROQ_API_KEY", "").strip()
            or os.getenv("GROK_API_KEY", "").strip()
            or None
        )
        groq_base = (
            os.getenv("GROQ_BASE_URL", "https://api.groq.com/openai/v1").strip()
            or "https://api.groq.com/openai/v1"
        ).rstrip("/")
        groq_model = (
            os.getenv("GROQ_MODEL", "openai/gpt-oss-20b").strip()
            or "openai/gpt-oss-20b"
        )

        ollama_key = os.getenv("OLLAMA_API_KEY", "").strip() or None
        ollama_base = (os.getenv("OLLAMA_BASE_URL", "https://ollama.com").strip() or "https://ollama.com").rstrip("/")
        ollama_model = os.getenv("OLLAMA_MODEL", "mistral-large-4").strip() or "mistral-large-4"
        ollama_embed = os.getenv("OLLAMA_EMBEDDING_MODEL", "all-minilm").strip() or "all-minilm"

        try:
            timeout = float(os.getenv("GROQ_TIMEOUT") or os.getenv("OLLAMA_TIMEOUT") or "60.0")
        except ValueError:
            timeout = 60.0

        try:
            max_retries = int(os.getenv("GROQ_MAX_RETRIES") or os.getenv("OLLAMA_MAX_RETRIES") or "3")
        except ValueError:
            max_retries = 3

        qdrant_loc = os.getenv("QDRANT_LOCATION", ":memory:").strip() or ":memory:"
        qdrant_url = os.getenv("QDRANT_URL", "").strip() or None
        qdrant_key = os.getenv("QDRANT_API_KEY", "").strip() or None
        qdrant_prefix = os.getenv("QDRANT_COLLECTION_PREFIX", "research_report_").strip()

        try:
            chunk_size = int(os.getenv("RAG_CHUNK_SIZE", "600"))
        except ValueError:
            chunk_size = 600

        try:
            chunk_overlap = int(os.getenv("RAG_CHUNK_OVERLAP", "100"))
        except ValueError:
            chunk_overlap = 100

        try:
            semantic_top_k = int(os.getenv("RAG_SEMANTIC_TOP_K", "5"))
        except ValueError:
            semantic_top_k = 5

        try:
            keyword_top_k = int(os.getenv("RAG_KEYWORD_TOP_K", "5"))
        except ValueError:
            keyword_top_k = 5

        try:
            fused_top_k = int(os.getenv("RAG_FUSED_TOP_K", "5"))
        except ValueError:
            fused_top_k = 5

        try:
            rrf_k = int(os.getenv("RRF_K", "60"))
        except ValueError:
            rrf_k = 60

        try:
            max_expanded = int(os.getenv("MAX_EXPANDED_PASSAGES", "3"))
        except ValueError:
            max_expanded = 3

        try:
            max_context_tokens = int(os.getenv("MAX_CONTEXT_SIZE_TOKENS", "3000"))
        except ValueError:
            max_context_tokens = 3000

        try:
            debate_rounds = int(os.getenv("MAX_DEBATE_ROUNDS", "2"))
        except ValueError:
            debate_rounds = 2

        try:
            max_add_retrieval = int(os.getenv("MAX_ADDITIONAL_RETRIEVAL_PER_ROUND", "1"))
        except ValueError:
            max_add_retrieval = 1

        search_provider = os.getenv("SEARCH_PROVIDER", "duckduckgo").strip().lower()
        tavily_key = os.getenv("TAVILY_API_KEY", "").strip() or None

        try:
            max_tasks = int(os.getenv("MAX_RESEARCH_TASKS", "3"))
        except ValueError:
            max_tasks = 3

        try:
            max_results = int(os.getenv("MAX_SEARCH_RESULTS_PER_TASK", "5"))
        except ValueError:
            max_results = 5

        reports_dir = os.getenv("REPORTS_DIR", "./reports").strip()
        use_mock = os.getenv("USE_MOCK_LLM", "false").strip().lower() in ("true", "1", "yes")

        return cls(
            groq_api_key=groq_key,
            groq_base_url=groq_base,
            groq_model=groq_model,
            groq_timeout=timeout,
            groq_max_retries=max_retries,
            ollama_api_key=ollama_key,
            ollama_base_url=ollama_base,
            ollama_model=ollama_model,
            ollama_embedding_model=ollama_embed,
            ollama_timeout=timeout,
            ollama_max_retries=max_retries,
            qdrant_location=qdrant_loc,
            qdrant_url=qdrant_url,
            qdrant_api_key=qdrant_key,
            qdrant_collection_prefix=qdrant_prefix,
            rag_chunk_size=chunk_size,
            rag_chunk_overlap=chunk_overlap,
            rag_semantic_top_k=semantic_top_k,
            rag_keyword_top_k=keyword_top_k,
            rag_fused_top_k=fused_top_k,
            rrf_k=rrf_k,
            max_expanded_passages=max_expanded,
            max_context_size_tokens=max_context_tokens,
            max_debate_rounds=debate_rounds,
            max_additional_retrieval_per_round=max_add_retrieval,
            search_provider=search_provider,
            tavily_api_key=tavily_key,
            max_research_tasks=max_tasks,
            max_search_results_per_task=max_results,
            reports_dir=reports_dir,
            use_mock_llm=use_mock,
        )

    def validate_for_execution(self) -> None:
        """Validates that necessary configuration is present for execution.
        
        Raises ConfigurationError with actionable instructions if requirements fail.
        """
        if self.use_mock_llm:
            return  # Mock mode does not require external credentials

        # Check for either Groq API key or Ollama Cloud API key
        if not self.groq_api_key and not self.ollama_api_key:
            raise ConfigurationError(
                "Missing LLM API credentials (Missing GROQ_API_KEY or OLLAMA_API_KEY).\n"
                "To use the Groq API (recommended):\n"
                "  1. Obtain an API key from https://console.groq.com/keys\n"
                "  2. Add 'GROQ_API_KEY=your_key_here' to your .env file or export it.\n\n"
                "Alternatively, configure 'OLLAMA_API_KEY' for Ollama Cloud.\n"
                "(Or set USE_MOCK_LLM=true for offline testing / dry runs)"
            )

        if self.search_provider == "tavily" and not self.tavily_api_key:
            raise ConfigurationError(
                "SEARCH_PROVIDER is set to 'tavily' but TAVILY_API_KEY is not set.\n"
                "Either provide TAVILY_API_KEY or set SEARCH_PROVIDER=duckduckgo."
            )

    @property
    def active_provider_name(self) -> str:
        if self.use_mock_llm:
            return "Mock LLM"
        if self.groq_api_key:
            return "Groq API"
        if self.ollama_api_key:
            return "Ollama Cloud API"
        return "None"

    def __repr__(self) -> str:
        """Safe representation masking sensitive credentials."""
        masked_groq = f"***{self.groq_api_key[-4:]}" if self.groq_api_key and len(self.groq_api_key) > 4 else ("Set" if self.groq_api_key else "None")
        masked_ollama = f"***{self.ollama_api_key[-4:]}" if self.ollama_api_key and len(self.ollama_api_key) > 4 else ("Set" if self.ollama_api_key else "None")
        masked_tavily = f"***{self.tavily_api_key[-4:]}" if self.tavily_api_key and len(self.tavily_api_key) > 4 else ("Set" if self.tavily_api_key else "None")
        masked_qdrant = f"***{self.qdrant_api_key[-4:]}" if self.qdrant_api_key and len(self.qdrant_api_key) > 4 else ("Set" if self.qdrant_api_key else "None")
        return (
            f"AppConfig("
            f"active_provider='{self.active_provider_name}', "
            f"groq_model='{self.groq_model}', "
            f"groq_api_key='{masked_groq}', "
            f"ollama_model='{self.ollama_model}', "
            f"ollama_api_key='{masked_ollama}', "
            f"qdrant_location='{self.qdrant_location}', "
            f"qdrant_api_key='{masked_qdrant}', "
            f"search_provider='{self.search_provider}', "
            f"tavily_api_key='{masked_tavily}', "
            f"max_debate_rounds={self.max_debate_rounds}, "
            f"use_mock_llm={self.use_mock_llm})"
        )
