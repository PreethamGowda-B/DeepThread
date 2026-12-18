"""Tests for DeepThread FastAPI HTTP REST API server."""

import pytest
from fastapi.testclient import TestClient
from multi_agent_research.server import app

client = TestClient(app)


def test_health_endpoint():
    response = client.get("/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "ok"
    assert data["service"] == "deepthread-multi-agent-research"
    assert "provider" in data
    assert "search_provider" in data


def test_list_saved_runs_endpoint():
    response = client.get("/api/research")
    assert response.status_code == 200
    data = response.json()
    assert isinstance(data, list)


def test_validation_error_on_short_question():
    response = client.post("/api/research", json={"question": "too short"})
    assert response.status_code == 422


def test_strict_refusal_on_ambiguous_question():
    response = client.post(
        "/api/research",
        json={
            "question": "can we improve it faster somehow",
            "use_mock": True,
        },
    )
    assert response.status_code == 400
    assert "Refused by Orchestrator" in response.json()["detail"]


def test_successful_research_run_mock():
    response = client.post(
        "/api/research",
        json={
            "question": "How can artificial intelligence improve crop disease detection?",
            "target_domain": "Agricultural AI",
            "use_mock": True,
        },
    )
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "completed"
    assert "run_" in data["id"]
    assert len(data["agents"]) >= 5
    assert len(data["evidence"]) >= 1
    assert data["finalReport"] is not None
    assert data["finalReport"]["executiveSummary"] != ""
    assert len(data["eventLogs"]) >= 3


def test_research_stream_endpoint_mock():
    with client.stream(
        "POST",
        "/api/research/stream",
        json={
            "question": "How does hybrid BM25 and vector search improve multi-agent RAG accuracy?",
            "target_domain": "Computer Science & AI",
            "use_mock": True,
        },
    ) as resp:
        assert resp.status_code == 200
        assert resp.headers["content-type"].startswith("text/event-stream")
        body = "".join(resp.iter_text())

    assert "event: progress" in body
    assert "event: complete" in body
    assert '"status": "completed"' in body


def test_no_silent_mock_fallback_when_use_mock_false(monkeypatch):
    monkeypatch.setenv("USE_MOCK_LLM", "false")
    monkeypatch.delenv("GROQ_API_KEY", raising=False)
    monkeypatch.delenv("GROK_API_KEY", raising=False)
    monkeypatch.delenv("OLLAMA_API_KEY", raising=False)

    response = client.post(
        "/api/research",
        json={
            "question": "How does hybrid BM25 and vector search improve multi-agent RAG accuracy?",
            "target_domain": "Computer Science & AI",
        },
    )
    assert response.status_code == 503
    assert "Server Configuration Error" in response.json()["detail"]


def test_distinct_analysis_and_reference_titles():
    response = client.post(
        "/api/research",
        json={
            "question": "How can artificial intelligence improve crop disease detection?",
            "target_domain": "Agricultural AI",
            "use_mock": True,
        },
    )
    assert response.status_code == 200
    data = response.json()
    findings = data["finalReport"]["keyFindings"]
    tech = next(f for f in findings if "Technical" in f["heading"])
    ops = next(f for f in findings if "Operational" in f["heading"])
    assert tech["content"] != ops["content"]
    assert len(ops["evidenceIds"]) > 0

    refs = data["finalReport"]["references"]
    titles = [r["citation"] for r in refs]
    assert len(titles) == len(set(titles))
