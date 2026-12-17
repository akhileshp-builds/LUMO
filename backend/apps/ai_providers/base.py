"""Abstract base interface for all AI provider adapters."""

from abc import ABC, abstractmethod
from collections.abc import Iterator

from apps.ai_providers.dto import AIRequest, AIResponse, AIStreamChunk, ModelSpec


class BaseAIProvider(ABC):
    """Contract that every AI provider implementation must satisfy."""

    provider_name: str

    @abstractmethod
    def generate(self, request: AIRequest) -> AIResponse:
        """Execute a synchronous completion request and return normalized response."""

    @abstractmethod
    def stream(self, request: AIRequest) -> Iterator[AIStreamChunk]:
        """Execute a streaming completion request yielding normalized stream chunks."""

    @abstractmethod
    def list_models(self) -> list[ModelSpec]:
        """Return model specifications supported by this provider."""

    def validate_model(self, model_id: str) -> bool:
        """Return True if model_id is supported by this provider."""
        return any(spec.id == model_id for spec in self.list_models())


def merge_models(
    base_models: list[ModelSpec],
    extra_models: list[ModelSpec] | None = None,
) -> list[ModelSpec]:
    """Merge default provider ModelSpecs with optional configured overrides without duplicates."""
    merged = list(base_models)
    if extra_models:
        existing_ids = {spec.id for spec in merged}
        for spec in extra_models:
            if spec.id not in existing_ids:
                merged.append(spec)
                existing_ids.add(spec.id)
    return merged
