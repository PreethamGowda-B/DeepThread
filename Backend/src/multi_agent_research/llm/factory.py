"""Factory for instantiating LLM and Embedding clients."""

from __future__ import annotations

import logging
from multi_agent_research.config import AppConfig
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

logger = logging.getLogger(__name__)


def get_llm_client(config: AppConfig) -> LLMClient:
    """Creates and returns the appropriate LLM client according to configuration."""
    if config.use_mock_llm:
        logger.info("Initializing MockLLMClient (USE_MOCK_LLM=true).")
        return MockLLMClient()

    # 1. Groq API (Primary: https://console.groq.com/keys)
    if config.groq_api_key:
        logger.info(
            "Initializing GroqClient at %s with model '%s'",
            config.groq_base_url,
            config.groq_model,
        )
        client = GroqClient(config)
        client.verify_model_availability()
        return client

    # 2. Ollama Cloud (Alternative)
    if config.ollama_api_key:
        logger.info(
            "Initializing OllamaCloudLLMClient at %s with model '%s'",
            config.ollama_base_url,
            config.ollama_model,
        )
        client = OllamaCloudLLMClient(config)
        client.verify_model_availability()
        return client

    # If neither mock mode nor API key is set, raise actionable configuration error
    config.validate_for_execution()
    raise AuthenticationError("Missing LLM API credentials (GROQ_API_KEY or OLLAMA_API_KEY required).")


def get_embedding_client(config: AppConfig) -> EmbeddingClient:
    """Creates and returns the appropriate Embedding client according to configuration."""
    if config.use_mock_llm:
        logger.info("Initializing MockEmbeddingClient (USE_MOCK_LLM=true).")
        return MockEmbeddingClient()

    # 1. Ollama Cloud Embedding if configured
    if config.ollama_api_key:
        logger.info(
            "Initializing OllamaCloudEmbeddingClient with model '%s'",
            config.ollama_embedding_model,
        )
        return OllamaCloudEmbeddingClient(config)

    # 2. Groq Embedding Client
    if config.groq_api_key:
        logger.info("Initializing GroqEmbeddingClient at %s", config.groq_base_url)
        return GroqEmbeddingClient(config)

    return MockEmbeddingClient()
