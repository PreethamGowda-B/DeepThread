"""Tests for configuration and credential security for Groq and multi-agent setup."""

import pytest
from multi_agent_research.config import AppConfig, ConfigurationError


def test_config_defaults(monkeypatch):
    """Verifies default values when no environment variables are set."""
    monkeypatch.delenv("GROQ_API_KEY", raising=False)
    monkeypatch.delenv("GROK_API_KEY", raising=False)
    monkeypatch.delenv("GROQ_BASE_URL", raising=False)
    monkeypatch.delenv("GROQ_MODEL", raising=False)
    monkeypatch.delenv("OLLAMA_API_KEY", raising=False)
    monkeypatch.delenv("USE_MOCK_LLM", raising=False)

    config = AppConfig.from_env()
    assert config.groq_api_key is None
    assert config.groq_base_url == "https://api.groq.com/openai/v1"
    assert config.groq_model == "openai/gpt-oss-20b"
    assert config.use_mock_llm is False
    assert config.search_provider == "duckduckgo"


def test_config_masking():
    """Ensures secret credentials are never exposed in string representations."""
    config = AppConfig(
        groq_api_key="gsk_SecretToken12345",
        groq_base_url="https://api.groq.com/openai/v1",
        groq_model="llama-3.3-70b-versatile",
        groq_timeout=60.0,
        groq_max_retries=3,
        search_provider="duckduckgo",
        tavily_api_key="tvly-secret-9999",
        max_research_tasks=3,
        max_search_results_per_task=5,
        use_mock_llm=False,
    )
    rep = repr(config)
    assert "gsk_SecretToken12345" not in rep
    assert "tvly-secret-9999" not in rep
    assert "***2345" in rep
    assert "***9999" in rep


def test_config_validation_requires_key_in_real_mode():
    """Verifies that missing GROQ_API_KEY raises ConfigurationError when not in mock mode."""
    config = AppConfig(
        groq_api_key=None,
        ollama_api_key=None,
        use_mock_llm=False,
    )
    with pytest.raises(ConfigurationError) as exc_info:
        config.validate_for_execution()
    assert "Missing GROQ_API_KEY" in str(exc_info.value)


def test_config_validation_allows_mock_mode_without_key():
    """Verifies that mock mode does not require an API key."""
    config = AppConfig(
        groq_api_key=None,
        ollama_api_key=None,
        use_mock_llm=True,
    )
    # Should not raise
    config.validate_for_execution()
