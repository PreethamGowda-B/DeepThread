"""Tests for the LLM client, parsing, and Groq API integration."""

import json
import httpx
import pytest
from pydantic import BaseModel

from multi_agent_research.config import AppConfig
from multi_agent_research.llm.base import (
    AuthenticationError,
    LLMError,
    ModelNotFoundError,
)
from multi_agent_research.llm.groq import GroqClient, _extract_json_string
from multi_agent_research.llm.mock_client import MockLLMClient
from multi_agent_research.models import (
    AnalysisReport,
    FinalReport,
    ResearchResult,
    TaskDecomposition,
)


class SampleSchema(BaseModel):
    message: str
    code: int


def test_mock_llm_client_generates_all_schemas():
    client = MockLLMClient()

    # 1. TaskDecomposition
    decomp = client.generate_structured([{"role": "user", "content": "Decompose"}], TaskDecomposition)
    assert isinstance(decomp, TaskDecomposition)
    assert len(decomp.tasks) > 0

    # 2. ResearchResult
    res = client.generate_structured([{"role": "user", "content": "task_1"}], ResearchResult)
    assert isinstance(res, ResearchResult)
    assert res.task_id == "task_1"
    assert len(res.key_findings) > 0

    # 3. AnalysisReport (Agent A and Agent B)
    rep_a = client.generate_structured([{"role": "user", "content": "perspective A"}], AnalysisReport)
    assert rep_a.analyst_id == "Analysis Agent A"
    assert len(rep_a.main_findings) > 0

    rep_b = client.generate_structured([{"role": "user", "content": "perspective B systemic"}], AnalysisReport)
    assert rep_b.analyst_id == "Analysis Agent B"
    assert len(rep_b.main_findings) > 0

    # 4. FinalReport
    final = client.generate_structured([{"role": "user", "content": "Final report"}], FinalReport)
    assert isinstance(final, FinalReport)
    assert len(final.areas_of_agreement) > 0


def test_groq_client_headers():
    config = AppConfig(
        groq_api_key="gsk-my-groq-key-1234",
        groq_base_url="https://api.groq.com/openai/v1",
        groq_model="llama-3.3-70b-versatile",
        groq_timeout=30.0,
        groq_max_retries=1,
        use_mock_llm=False,
    )
    client = GroqClient(config)
    headers = client._get_headers()
    assert headers["Authorization"] == "Bearer gsk-my-groq-key-1234"
    assert headers["Content-Type"] == "application/json"


def test_groq_json_parsing_clean():
    raw_json = json.dumps({"message": "success", "code": 200})
    extracted = _extract_json_string(raw_json)
    parsed = SampleSchema.model_validate_json(extracted)
    assert parsed.message == "success"
    assert parsed.code == 200


def test_groq_json_parsing_with_markdown_fences():
    fenced = "```json\n{\"message\": \"inside block\", \"code\": 10}\n```"
    extracted = _extract_json_string(fenced)
    parsed = SampleSchema.model_validate_json(extracted)
    assert parsed.message == "inside block"
    assert parsed.code == 10


def test_groq_json_parsing_with_surrounding_commentary():
    text = "Here is the resulting JSON:\n\n{\"message\": \"with commentary\", \"code\": 42}\nHope this helps!"
    extracted = _extract_json_string(text)
    parsed = SampleSchema.model_validate_json(extracted)
    assert parsed.message == "with commentary"
    assert parsed.code == 42


def test_groq_client_auth_failure(monkeypatch):
    """Simulates HTTP 401 Unauthorized from Groq API."""
    config = AppConfig(
        groq_api_key="invalid-groq-key",
        groq_base_url="https://api.groq.com/openai/v1",
        groq_model="llama-3.3-70b-versatile",
        groq_timeout=5.0,
        groq_max_retries=1,
        use_mock_llm=False,
    )

    def mock_post(url, headers, json):
        req = httpx.Request("POST", url)
        return httpx.Response(status_code=401, text='{"error": {"message": "Invalid API Key"}}', request=req)

    monkeypatch.setattr(httpx.Client, "post", lambda self, url, headers, json: mock_post(url, headers, json))

    client = GroqClient(config)
    with pytest.raises(AuthenticationError):
        client.generate([{"role": "user", "content": "hi"}])
