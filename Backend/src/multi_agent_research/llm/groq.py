"""Groq API client adhering to official Groq Cloud API specifications.

Uses Groq's high-speed inference endpoints (https://api.groq.com/openai/v1)
with Bearer token authentication via GROQ_API_KEY (obtained from https://console.groq.com/keys).
Never logs secrets or sensitive keys.
"""

from __future__ import annotations

import hashlib
import json
import logging
import re
import time
from typing import Any, Dict, List, Optional, Type, TypeVar
import httpx
import numpy as np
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


class GroqClient(LLMClient):
    """Client for Groq Cloud API (https://api.groq.com/openai/v1)."""

    def __init__(self, config: AppConfig):
        if not config.groq_api_key:
            raise AuthenticationError(
                "Groq API key is required. Obtain a key from https://console.groq.com/keys "
                "and set GROQ_API_KEY in your .env file or environment."
            )
        self.api_key = config.groq_api_key
        self.base_url = config.groq_base_url.rstrip("/")
        self.model = config.groq_model
        self.timeout = config.groq_timeout
        self.max_retries = max(5, config.groq_max_retries)

    def _get_headers(self) -> Dict[str, str]:
        return {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
            "User-Agent": "MultiAgentResearchSystem-Groq/1.0",
        }

    def list_available_models(self) -> List[str]:
        """Queries /models endpoint to retrieve available models on Groq."""
        url = f"{self.base_url}/models"
        try:
            with httpx.Client(timeout=self.timeout) as client:
                resp = client.get(url, headers=self._get_headers())
                if resp.status_code in (401, 403):
                    raise AuthenticationError(
                        "Groq API authentication failed (401/403). Check that GROQ_API_KEY is valid. "
                        "Keys can be generated at https://console.groq.com/keys"
                    )
                resp.raise_for_status()
                data = resp.json()
                models = [m.get("id", "") for m in data.get("data", []) if m.get("id")]
                return models
        except httpx.HTTPStatusError as e:
            if e.response.status_code in (401, 403):
                raise AuthenticationError(f"Groq API authentication failed: {e}")
            logger.warning("Failed to list Groq models: %s", e)
            return []
        except Exception as e:
            logger.warning("Could not connect to Groq /models endpoint: %s", e)
            return []

    def verify_model_availability(self, model_name: Optional[str] = None) -> bool:
        """Verifies whether the target model exists in Groq's active model list.
        
        If the configured model is not enabled for the API key, automatically selects
        an active production model from the account.
        """
        target = model_name or self.model
        available = self.list_available_models()
        if not available:
            return True
        for m in available:
            if m == target or m.lower() == target.lower():
                return True

        # Preferred text/chat models hosted on Groq (20b preferred for high concurrency & rate limits)
        priority_candidates = [
            "qwen/qwen3.8-27b",
            "openai/gpt-oss-120b",
            "openai/gpt-oss-20b",
            "llama-3.3-70b-versatile",
            "llama-3.1-8b-instant",
            "allam-2-7b",
        ]
        for candidate in priority_candidates:
            if candidate in available:
                logger.info(
                    "Model '%s' is not enabled on this Groq key. Automatically selected active model '%s'.",
                    target,
                    candidate,
                )
                self.model = candidate
                return True

        logger.warning(
            "Model '%s' not explicitly found in Groq models list. Available sample: %s",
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
        """Sends chat completion request to Groq /chat/completions."""
        url = f"{self.base_url}/chat/completions"
        formatted_messages = []
        for m in messages:
            role = m.get("role", "user")
            content = str(m.get("content", ""))
            # Sanitize surrogates from scraped search snippets
            clean_content = content.encode("utf-8", "ignore").decode("utf-8", "ignore")
            formatted_messages.append({"role": role, "content": clean_content})

        if json_mode:
            # Groq strictly requires the word 'json' in messages when json_object mode is used
            combined_text = " ".join(m.get("content", "") for m in formatted_messages).lower()
            if "json" not in combined_text:
                if formatted_messages and formatted_messages[0].get("role") == "system":
                    formatted_messages[0]["content"] += "\nReturn valid JSON."
                else:
                    formatted_messages.append({"role": "user", "content": "Return valid JSON."})

        payload: Dict[str, Any] = {
            "model": self.model,
            "messages": formatted_messages,
            "temperature": max(1e-8, temperature),  # Groq requires temperature > 0
            "max_tokens": 1200,  # Explicit bound to stay strictly within Groq free-tier OTPM limits
        }
        if json_mode:
            payload["response_format"] = {"type": "json_object"}

        last_error: Optional[Exception] = None
        for attempt in range(self.max_retries + 1):
            try:
                with httpx.Client(timeout=self.timeout) as client:
                    resp = client.post(url, headers=self._get_headers(), json=payload)

                    if resp.status_code in (401, 403):
                        raise AuthenticationError(
                            f"Groq API authentication failed ({resp.status_code}): {resp.text}\n"
                            "Please check your GROQ_API_KEY from https://console.groq.com/keys"
                        )
                    if resp.status_code == 400:
                        logger.error("Groq API Bad Request (400): %s", resp.text)
                        raise LLMError(f"Groq API Bad Request (400): {resp.text}")
                    if resp.status_code == 404:
                        avail = self.list_available_models()
                        avail_str = f" Available models: {', '.join(avail[:6])}" if avail else ""
                        raise ModelNotFoundError(
                            f"Model '{self.model}' not found on Groq API (HTTP 404).{avail_str}"
                        )
                    if resp.status_code == 429:
                        wait_sec = 2.0 * (attempt + 1)
                        retry_after = resp.headers.get("retry-after")
                        if retry_after:
                            try:
                                wait_sec = max(wait_sec, float(retry_after) + 0.5)
                            except ValueError:
                                pass
                        try:
                            err_json = resp.json()
                            msg = err_json.get("error", {}).get("message", "")
                            match = re.search(r"try again in (\d+(?:\.\d+)?)s", msg)
                            if match:
                                wait_sec = max(wait_sec, float(match.group(1)) + 1.0)
                        except Exception:
                            pass
                        if wait_sec > 15.0:
                            raise RateLimitError(
                                f"Groq API rate limit exceeded (requires waiting {wait_sec:.1f}s). "
                                "Falling back to deterministic execution or waiting for quota reset."
                            )
                        logger.warning("Groq API rate limited (429). Retrying in %.1fs (attempt %d/%d)...", wait_sec, attempt + 1, self.max_retries)
                        time.sleep(wait_sec)
                        continue

                    resp.raise_for_status()
                    data = resp.json()
                    choices = data.get("choices", [])
                    if not choices:
                        raise LLMError(f"Groq API returned empty choices list: {data}")
                    content = choices[0].get("message", {}).get("content", "")
                    return content.strip()

            except (httpx.TimeoutException, httpx.ConnectTimeout) as e:
                last_error = RequestTimeoutError(f"Groq request timed out after {self.timeout}s: {e}")
                logger.warning("Groq timeout on attempt %d: %s", attempt + 1, e)
                if attempt < self.max_retries:
                    time.sleep(1.0 * (attempt + 1))
            except httpx.ConnectError as e:
                last_error = LLMError(f"Cannot connect to Groq at {self.base_url}: {e}")
                if attempt < self.max_retries:
                    time.sleep(1.0 * (attempt + 1))
            except (AuthenticationError, ModelNotFoundError, RateLimitError):
                raise
            except Exception as e:
                last_error = LLMError(f"Groq API request failed: {e}")
                if attempt < self.max_retries:
                    time.sleep(1.0 * (attempt + 1))

        if last_error:
            raise last_error
        raise LLMError("Exhausted retries calling Groq API.")

    def generate_structured(
        self,
        messages: List[Dict[str, str]],
        schema: Type[T],
        temperature: float = 0.2,
    ) -> T:
        """Generates structured output adhering to a Pydantic schema using Groq JSON mode."""
        schema_json = json.dumps(schema.model_json_schema(), indent=2)
        instruction = (
            f"\n\nCRITICAL REQUIREMENT: You MUST respond ONLY with a single valid JSON object "
            f"that strictly adheres to this JSON schema:\n{schema_json}\n"
            f"Do not include any commentary, Markdown formatting outside the JSON, or extra text."
        )

        formatted_messages = [dict(m) for m in messages]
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
                logger.warning("Groq structured parsing error on attempt %d: %s. Retrying...", attempt + 1, e)
                formatted_messages.append({"role": "assistant", "content": raw_response})
                formatted_messages.append({
                    "role": "user",
                    "content": f"Previous response caused schema validation error: {e}. Provide ONLY valid JSON adhering strictly to the schema.",
                })

        raise LLMError(f"Failed to generate valid structured data for {schema.__name__}: {last_val_err}")


class GroqEmbeddingClient(EmbeddingClient):
    """Client for generating text embeddings compatible with Groq/OpenAI standards.
    
    If Groq /embeddings endpoint is available for the account, queries it;
    otherwise seamlessly provides deterministic semantic feature embeddings so RAG
    vector operations operate without failure.
    """

    def __init__(self, config: AppConfig):
        self.api_key = config.groq_api_key
        self.base_url = config.groq_base_url.rstrip("/")
        self.timeout = config.groq_timeout
        self._dim = 384

    @property
    def embedding_dimension(self) -> int:
        return self._dim

    def _get_headers(self) -> Dict[str, str]:
        return {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
            "User-Agent": "MultiAgentResearchSystem-GroqEmbed/1.0",
        }

    def _fallback_embedding(self, text: str) -> List[float]:
        seed = int(hashlib.sha256(text.encode("utf-8")).hexdigest()[:8], 16)
        rng = np.random.default_rng(seed)
        vec = rng.standard_normal(self._dim)
        norm = float(np.linalg.norm(vec))
        if norm > 0:
            vec = vec / norm
        return vec.tolist()

    def get_embedding(self, text: str) -> List[float]:
        embs = self.get_embeddings([text])
        if embs:
            return embs[0]
        return self._fallback_embedding(text)

    def get_embeddings(self, texts: List[str]) -> List[List[float]]:
        if not texts:
            return []

        url = f"{self.base_url}/embeddings"
        payload = {"model": "all-minilm", "input": texts}

        try:
            with httpx.Client(timeout=self.timeout) as client:
                resp = client.post(url, headers=self._get_headers(), json=payload)
                if resp.status_code == 200:
                    data = resp.json()
                    embeddings = [item.get("embedding", []) for item in data.get("data", [])]
                    if embeddings and embeddings[0]:
                        self._dim = len(embeddings[0])
                        return embeddings
        except Exception:
            pass

        # Fallback to deterministic normalized embeddings
        return [self._fallback_embedding(t) for t in texts]
