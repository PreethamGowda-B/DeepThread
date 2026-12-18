"""Base interfaces and exceptions for LLM and Embedding clients."""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any, Dict, List, Optional, Type, TypeVar
from pydantic import BaseModel

T = TypeVar("T", bound=BaseModel)


class LLMError(Exception):
    """Base exception for LLM and embedding operations."""
    pass


class EmbeddingError(LLMError):
    """Raised when embedding generation fails or returns invalid vectors."""
    pass



class AuthenticationError(LLMError):
    """Raised when API key is missing, invalid, or unauthorized."""
    pass


class ModelNotFoundError(LLMError):
    """Raised when the requested model is not found on the provider."""
    pass


class RateLimitError(LLMError):
    """Raised when the API returns 429 or quota exhaustion."""
    pass


class RequestTimeoutError(LLMError):
    """Raised when the API call times out."""
    pass


class LLMClient(ABC):
    """Abstract interface for LLM operations."""

    @abstractmethod
    def generate(
        self,
        messages: List[Dict[str, str]],
        temperature: float = 0.2,
        json_mode: bool = False,
    ) -> str:
        """Generates raw text from the model."""
        pass

    @abstractmethod
    def generate_structured(
        self,
        messages: List[Dict[str, str]],
        schema: Type[T],
        temperature: float = 0.2,
    ) -> T:
        """Generates and validates structured output adhering to a Pydantic schema."""
        pass

    @abstractmethod
    def list_available_models(self) -> List[str]:
        """Lists models currently available on the endpoint."""
        pass

    @abstractmethod
    def verify_model_availability(self, model_name: Optional[str] = None) -> bool:
        """Checks whether the configured model is available."""
        pass


class EmbeddingClient(ABC):
    """Abstract interface for text embedding generation."""

    @abstractmethod
    def get_embeddings(self, texts: List[str]) -> List[List[float]]:
        """Generates embedding vectors for a batch of input texts."""
        pass

    @abstractmethod
    def get_embedding(self, text: str) -> List[float]:
        """Generates an embedding vector for a single input text."""
        pass

    @property
    @abstractmethod
    def embedding_dimension(self) -> int:
        """Returns the dimensionality of the generated vectors."""
        pass
