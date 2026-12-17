"""Anthropic Claude implementation of BaseAIProvider."""

import logging
import time
from collections.abc import Iterator

import anthropic

from apps.ai_providers.base import BaseAIProvider, merge_models
from apps.ai_providers.dto import AIRequest, AIResponse, AIStreamChunk, AIUsage, ModelSpec
from apps.ai_providers.exceptions import (
    AIProviderAuthError,
    AIProviderConfigurationError,
    AIProviderContextLengthError,
    AIProviderError,
    AIProviderRateLimitError,
    AIProviderTimeoutError,
    AIProviderUnavailableError,
)

logger = logging.getLogger(__name__)

SUPPORTED_ANTHROPIC_MODELS = [
    ModelSpec(
        id="claude-sonnet-4-20250514",
        label="Claude Sonnet 4",
        provider="anthropic",
        max_output_tokens=16384,
        context_window_tokens=200000,
    ),
    ModelSpec(
        id="claude-3-5-haiku-20241022",
        label="Claude 3.5 Haiku",
        provider="anthropic",
        max_output_tokens=8192,
        context_window_tokens=200000,
    ),
]


class AnthropicProvider(BaseAIProvider):
    """Adapter wrapping the official Anthropic Python SDK."""

    provider_name = "anthropic"

    def __init__(
        self,
        *,
        api_key: str,
        timeout_seconds: float = 60.0,
        max_retries: int = 2,
        extra_models: list[ModelSpec] | None = None,
    ):
        self._api_key = (api_key or "").strip()
        self._timeout_seconds = timeout_seconds
        self._max_retries = max_retries
        self._models = merge_models(SUPPORTED_ANTHROPIC_MODELS, extra_models)
        self._client: anthropic.Anthropic | None = None

    def _get_client(self) -> anthropic.Anthropic:
        """Lazily construct the Anthropic SDK client after validating configuration."""
        if not self._api_key:
            raise AIProviderConfigurationError(
                message="Anthropic API key is not configured on the server."
            )
        if self._client is None:
            self._client = anthropic.Anthropic(
                api_key=self._api_key,
                timeout=self._timeout_seconds,
                max_retries=self._max_retries,
            )
        return self._client

    def list_models(self) -> list[ModelSpec]:
        """Return supported Anthropic Claude model specs."""
        return list(self._models)

    def _build_create_kwargs(self, request: AIRequest) -> dict:
        """Translate vendor-neutral AIRequest into Anthropic messages API arguments."""
        kwargs: dict = {
            "model": request.model,
            "max_tokens": request.max_tokens,
            "temperature": request.temperature,
            "messages": [{"role": msg.role, "content": msg.content} for msg in request.messages],
        }
        if request.system_prompt and request.system_prompt.strip():
            kwargs["system"] = request.system_prompt.strip()
        return kwargs

    def _translate_exception(self, exc: Exception) -> AIProviderError:
        """Map Anthropic SDK exceptions to sanitized internal AIProviderError subclasses."""
        if isinstance(exc, AIProviderError):
            return exc
        if isinstance(exc, anthropic.AuthenticationError):
            logger.error(
                "Anthropic authentication failed (status=%s)", getattr(exc, "status_code", None)
            )
            return AIProviderAuthError()
        if isinstance(exc, anthropic.RateLimitError):
            logger.warning("Anthropic rate limit exceeded")
            return AIProviderRateLimitError()
        if isinstance(exc, anthropic.APITimeoutError):
            logger.warning("Anthropic request timed out")
            return AIProviderTimeoutError()
        if isinstance(exc, anthropic.APIConnectionError):
            logger.warning("Anthropic connection failure")
            return AIProviderUnavailableError()
        if isinstance(exc, anthropic.BadRequestError):
            msg = str(exc).lower()
            if "prompt is too long" in msg or "context" in msg or "token" in msg:
                return AIProviderContextLengthError()
            return AIProviderError(message="Invalid request parameters for AI model.")
        if isinstance(exc, anthropic.APIStatusError):
            status_code = getattr(exc, "status_code", 502)
            if status_code >= 500 or status_code == 529:
                return AIProviderUnavailableError()
            return AIProviderError()
        logger.exception("Unexpected error in AnthropicProvider")
        return AIProviderError()

    def generate(self, request: AIRequest) -> AIResponse:
        """Execute a non-streaming Anthropic Messages API request."""
        client = self._get_client()
        kwargs = self._build_create_kwargs(request)
        started = time.monotonic()

        try:
            response = client.messages.create(**kwargs)
        except Exception as exc:
            raise self._translate_exception(exc) from exc

        latency_ms = int((time.monotonic() - started) * 1000)
        text_parts = [
            block.text
            for block in getattr(response, "content", [])
            if getattr(block, "type", None) == "text"
        ]
        usage_obj = getattr(response, "usage", None)
        usage = AIUsage(
            input_tokens=int(getattr(usage_obj, "input_tokens", 0) or 0),
            output_tokens=int(getattr(usage_obj, "output_tokens", 0) or 0),
        )

        return AIResponse(
            content="".join(text_parts),
            model=getattr(response, "model", request.model),
            provider=self.provider_name,
            stop_reason=getattr(response, "stop_reason", None),
            usage=usage,
            latency_ms=latency_ms,
        )

    def stream(self, request: AIRequest) -> Iterator[AIStreamChunk]:
        """Stream incremental text chunks and final usage metrics from Anthropic."""
        client = self._get_client()
        kwargs = self._build_create_kwargs(request)

        try:
            with client.messages.stream(**kwargs) as stream_mgr:
                for delta_text in stream_mgr.text_stream:
                    if delta_text:
                        yield AIStreamChunk(delta_text=delta_text, is_final=False)

                final_message = stream_mgr.get_final_message()
                usage_obj = getattr(final_message, "usage", None)
                yield AIStreamChunk(
                    delta_text="",
                    is_final=True,
                    model=getattr(final_message, "model", request.model),
                    stop_reason=getattr(final_message, "stop_reason", None),
                    usage=AIUsage(
                        input_tokens=int(getattr(usage_obj, "input_tokens", 0) or 0),
                        output_tokens=int(getattr(usage_obj, "output_tokens", 0) or 0),
                    ),
                )
        except GeneratorExit:
            # Client disconnected / cancelled stream; allow context manager to close cleanly.
            raise
        except Exception as exc:
            raise self._translate_exception(exc) from exc
