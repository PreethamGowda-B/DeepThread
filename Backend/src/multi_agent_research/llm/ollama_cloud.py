"""Ollama Cloud API client for LLM generation and text embeddings.

Communicates with Ollama Cloud API (https://ollama.com/api or configured OLLAMA_BASE_URL)
using Bearer token authentication via OLLAMA_API_KEY.
Never logs secrets or sensitive keys.
"""

from __future__ import annotations

import json
import logging
import re
import time
from typing import Any, Dict, List, Optional, Type, TypeVar
import httpx
from pydantic import BaseModel, ValidationError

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

logger = logging.getLogger(__name__)

T = TypeVar("T", bound=BaseModel)


def _extract_json_string(text: str) -> str:
    """Extracts JSON substring from text, removing markdown code blocks if present."""
    text = text.strip()
    match = re.search(r"```(?:json)?\s*([\s\S]*?)\s*```", text, re.IGNORECASE)
    if match:
        return match.group(1).strip()
    start = text.find("{")
    end = text.rfind("}")
    if start != -1 and end != -1 and end > start:
        return text[start : end + 1]
    return text


class OllamaCloudLLMClient(LLMClient):
    """Client for Ollama Cloud API chat completion."""

    def __init__(self, config: AppConfig):
        if not config.ollama_api_key:
            raise AuthenticationError(
                "Ollama Cloud API key is required. Set OLLAMA_API_KEY in your environment or .env file."
            )
        self.api_key = config.ollama_api_key
        self.base_url = config.ollama_base_url.rstrip("/")
        self.model = config.ollama_model
        self.timeout = config.ollama_timeout
        self.max_retries = config.ollama_max_retries

    def _get_headers(self) -> Dict[str, str]:
        return {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
            "User-Agent": "MultiAgentResearchSystem-Ollama/1.0",
        }

    def list_available_models(self) -> List[str]:
        """Queries /api/tags to list available models on Ollama."""
        url = f"{self.base_url}/api/tags"
        try:
            with httpx.Client(timeout=self.timeout) as client:
                resp = client.get(url, headers=self._get_headers())
                if resp.status_code in (401, 403):
                    raise AuthenticationError(
                        "Ollama Cloud API authentication failed. Check OLLAMA_API_KEY."
                    )
                resp.raise_for_status()
                data = resp.json()
                models = [m.get("name", "") for m in data.get("models", []) if m.get("name")]
                return models
        except httpx.HTTPStatusError as e:
            if e.response.status_code in (401, 403):
                raise AuthenticationError(f"Ollama API auth failed: {e}")
            logger.warning("Failed to list Ollama models: %s", e)
            return []
        except Exception as e:
            logger.warning("Could not connect to Ollama /api/tags: %s", e)
            return []

    def verify_model_availability(self, model_name: Optional[str] = None) -> bool:
        """Verifies that the target model is available."""
        target = model_name or self.model
        available = self.list_available_models()
        if not available:
            # If tags endpoint fails or is restricted, assume model is configured
            return True
        for m in available:
            if m == target or m.startswith(f"{target}:") or target.startswith(f"{m}:"):
                return True
        logger.warning(
            "Model '%s' not explicitly listed in Ollama tags. Available: %s",
            target,
            available[:5],
        )
        return False

    def generate(
        self,
        messages: List[Dict[str, str]],
        temperature: float = 0.2,
        json_mode: bool = False,
    ) -> str:
        """Sends chat messages to Ollama /api/chat."""
        url = f"{self.base_url}/api/chat"
        payload: Dict[str, Any] = {
            "model": self.model,
            "messages": messages,
            "stream": False,
            "options": {
                "temperature": temperature,
            },
        }
        if json_mode:
            payload["format"] = "json"

        last_error: Optional[Exception] = None
        for attempt in range(self.max_retries + 1):
            try:
                with httpx.Client(timeout=self.timeout) as client:
                    resp = client.post(url, headers=self._get_headers(), json=payload)

                    if resp.status_code in (401, 403):
                        raise AuthenticationError(
                            f"Ollama authentication failed ({resp.status_code}): {resp.text}"
                        )
                    if resp.status_code == 404:
                        raise ModelNotFoundError(
                            f"Model '{self.model}' not found on Ollama API (HTTP 404)."
                        )
                    if resp.status_code == 429:
                        wait_sec = 2.0 ** attempt
                        logger.warning("Ollama rate limited (429). Retrying in %.1fs...", wait_sec)
                        time.sleep(wait_sec)
                        continue

                    resp.raise_for_status()
                    data = resp.json()
                    message = data.get("message", {})
                    content = message.get("content", "")
                    return content.strip()

            except (httpx.TimeoutException, httpx.ConnectTimeout) as e:
                last_error = RequestTimeoutError(f"Ollama request timed out after {self.timeout}s: {e}")
                logger.warning("Ollama timeout on attempt %d: %s", attempt + 1, e)
                if attempt < self.max_retries:
                    time.sleep(1.0 * (attempt + 1))
            except httpx.ConnectError as e:
                last_error = LLMError(f"Cannot connect to Ollama at {self.base_url}: {e}")
                if attempt < self.max_retries:
                    time.sleep(1.0 * (attempt + 1))
            except (AuthenticationError, ModelNotFoundError):
                raise
            except Exception as e:
                last_error = LLMError(f"Ollama API request failed: {e}")
                if attempt < self.max_retries:
                    time.sleep(1.0 * (attempt + 1))

        if last_error:
            raise last_error
        raise LLMError("Exhausted retries calling Ollama Cloud API.")

    def generate_structured(
        self,
        messages: List[Dict[str, str]],
        schema: Type[T],
        temperature: float = 0.2,
    ) -> T:
        """Prompts Ollama for valid JSON and parses into Pydantic schema."""
        schema_json = json.dumps(schema.model_json_schema(), indent=2)
        instruction = (
            f"\n\nCRITICAL REQUIREMENT: You MUST respond ONLY with a single valid JSON object "
            f"that strictly adheres to this JSON schema:\n{schema_json}\n"
            f"Do not include explanation, greetings, markdown formatting outside JSON, or text before or after the JSON."
        )

        formatted_messages = [dict(m) for m in messages]
        # Append instruction to last message or system message
        if formatted_messages and formatted_messages[0].get("role") == "system":
            formatted_messages[0]["content"] += instruction
        else:
            formatted_messages.append({"role": "user", "content": instruction})

        last_val_err: Optional[Exception] = None
        for attempt in range(2):
            raw_response = self.generate(
                formatted_messages,
                temperature=temperature,
                json_mode=True,
            )
            cleaned = _extract_json_string(raw_response)
            try:
                return schema.model_validate_json(cleaned)
            except ValidationError as e:
                last_val_err = e
                logger.warning("Structured parsing failed on attempt %d: %s. Retrying...", attempt + 1, e)
                formatted_messages.append({"role": "assistant", "content": raw_response})
                formatted_messages.append({
                    "role": "user",
                    "content": f"Your previous response caused validation error: {e}. Provide ONLY valid JSON adhering to the schema.",
                })

        raise LLMError(f"Failed to generate structured data for {schema.__name__}: {last_val_err}")


class OllamaCloudEmbeddingClient(EmbeddingClient):
    """Client for generating text embeddings using Ollama Cloud API."""

    def __init__(self, config: AppConfig):
        if not config.ollama_api_key:
            raise AuthenticationError("Ollama Cloud API key is required for embeddings.")
        self.api_key = config.ollama_api_key
        self.base_url = config.ollama_base_url.rstrip("/")
        self.model = config.ollama_embedding_model
        self.timeout = config.ollama_timeout
        self._dimension: int = 384  # Default for all-minilm, updated dynamically

    def _get_headers(self) -> Dict[str, str]:
        return {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
            "User-Agent": "MultiAgentResearchSystem-OllamaEmbed/1.0",
        }

    @property
    def embedding_dimension(self) -> int:
        return self._dimension

    def get_embeddings(self, texts: List[str]) -> List[List[float]]:
        if not texts:
            return []

        # Try /api/embed first (modern Ollama endpoint for batch embeddings)
        url = f"{self.base_url}/api/embed"
        payload = {"model": self.model, "input": texts}

        try:
            with httpx.Client(timeout=self.timeout) as client:
                resp = client.post(url, headers=self._get_headers(), json=payload)
                if resp.status_code == 200:
                    data = resp.json()
                    embeddings = data.get("embeddings", [])
                    if embeddings:
                        self._dimension = len(embeddings[0])
                        return embeddings
                elif resp.status_code in (401, 403):
                    raise AuthenticationError("Ollama API authentication failed during embedding generation.")
        except AuthenticationError:
            raise
        except Exception as e:
            logger.debug("/api/embed endpoint error (%s), trying /api/embeddings fallback", e)

        # Fallback to single /api/embeddings sequentially
        fallback_url = f"{self.base_url}/api/embeddings"
        results: List[List[float]] = []
        for text in texts:
            with httpx.Client(timeout=self.timeout) as client:
                resp = client.post(fallback_url, headers=self._get_headers(), json={"model": self.model, "prompt": text})
                resp.raise_for_status()
                emb = resp.json().get("embedding", [])
                if emb:
                    self._dimension = len(emb)
                results.append(emb)

        return results

    def get_embedding(self, text: str) -> List[float]:
        res = self.get_embeddings([text])
        if res:
            return res[0]
        return [0.0] * self._dimension
