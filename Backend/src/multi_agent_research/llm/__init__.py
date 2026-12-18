"""LLM and Embedding client package."""

from multi_agent_research.llm.base import (
    AuthenticationError,
    EmbeddingClient,
    LLMClient,
    LLMError,
    ModelNotFoundError,
    RateLimitError,
    RequestTimeoutError,
)
from multi_agent_research.llm.groq import GroqClient, GroqEmbeddingClient
from multi_agent_research.llm.mock_client import MockEmbeddingClient, MockLLMClient
from multi_agent_research.llm.ollama_cloud import (
    OllamaCloudEmbeddingClient,
    OllamaCloudLLMClient,
)
from multi_agent_research.llm.factory import get_embedding_client, get_llm_client

__all__ = [
    "LLMClient",
    "EmbeddingClient",
    "GroqClient",
    "GroqEmbeddingClient",
    "OllamaCloudLLMClient",
    "OllamaCloudEmbeddingClient",
    "MockLLMClient",
    "MockEmbeddingClient",
    "get_llm_client",
    "get_embedding_client",
    "LLMError",
    "AuthenticationError",
    "ModelNotFoundError",
    "RateLimitError",
    "RequestTimeoutError",
]
