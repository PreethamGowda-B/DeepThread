"""Unit tests for Ollama Cloud API client and embedding integration."""

import pytest
import httpx
from multi_agent_research.config import AppConfig
from multi_agent_research.llm.base import AuthenticationError, ModelNotFoundError
from multi_agent_research.llm.ollama_cloud import OllamaCloudEmbeddingClient, OllamaCloudLLMClient
from multi_agent_research.models import ResearchTask


def test_ollama_client_headers_and_auth():
    """Verifies that OllamaCloudLLMClient sends Authorization Bearer headers."""
    config = AppConfig(
        ollama_api_key="ollama_secret_key_12345",
        ollama_base_url="https://ollama.com",
        ollama_model="mistral-large-4",
    )
    client = OllamaCloudLLMClient(config)
    headers = client._get_headers()
    assert headers["Authorization"] == "Bearer ollama_secret_key_12345"
    assert headers["Content-Type"] == "application/json"


def test_ollama_client_missing_key_raises_auth_error():
    """Verifies that instantiating Ollama client without an API key raises AuthenticationError."""
    config = AppConfig(ollama_api_key=None)
    with pytest.raises(AuthenticationError):
        OllamaCloudLLMClient(config)


def test_ollama_client_generate(monkeypatch):
    """Verifies chat completion request and response parsing."""
    config = AppConfig(
        ollama_api_key="ollama_test_key",
        ollama_base_url="https://ollama.com",
        ollama_model="mistral-large-4",
    )
    client = OllamaCloudLLMClient(config)

    def mock_post(url, headers, json):
        assert "api/chat" in url
        assert json["model"] == "mistral-large-4"
        assert headers["Authorization"] == "Bearer ollama_test_key"
        req = httpx.Request("POST", url)
        return httpx.Response(
            status_code=200,
            json={"message": {"role": "assistant", "content": "Simulated Ollama response."}},
            request=req,
        )

    monkeypatch.setattr(httpx.Client, "post", lambda self, url, headers, json: mock_post(url, headers, json))

    resp = client.generate([{"role": "user", "content": "Hello"}])
    assert resp == "Simulated Ollama response."


def test_ollama_embedding_client(monkeypatch):
    """Verifies embedding client calls /api/embed and returns vector."""
    config = AppConfig(
        ollama_api_key="ollama_test_key",
        ollama_base_url="https://ollama.com",
        ollama_embedding_model="all-minilm",
    )
    client = OllamaCloudEmbeddingClient(config)

    fake_vector = [0.1, 0.2, 0.3, 0.4]

    def mock_post(url, headers, json):
        assert "api/embed" in url
        req = httpx.Request("POST", url)
        return httpx.Response(
            status_code=200,
            json={"model": "all-minilm", "embeddings": [fake_vector]},
            request=req,
        )

    monkeypatch.setattr(httpx.Client, "post", lambda self, url, headers, json: mock_post(url, headers, json))

    res = client.get_embeddings(["test text"])
    assert len(res) == 1
    assert res[0] == fake_vector
    assert client.embedding_dimension == 4
