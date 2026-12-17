"""Google Gemini implementation of BaseAIProvider."""

import logging
import time
from collections.abc import Iterator

import httpx
from google import genai
from google.genai import errors as genai_errors
from google.genai import types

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

SUPPORTED_GEMINI_MODELS = [
    ModelSpec(
        id="gemini-3.5-flash-lite",
        label="Gemini 3.5 Flash Lite",
        provider="gemini",
        max_output_tokens=8192,
        context_window_tokens=1048576,
    ),
    ModelSpec(
        id="gemini-3.5-flash",
        label="Gemini 3.5 Flash",
        provider="gemini",
        max_output_tokens=8192,
        context_window_tokens=1048576,
    ),
    ModelSpec(
        id="gemini-flash-latest",
        label="Gemini Flash Latest",
        provider="gemini",
        max_output_tokens=8192,
        context_window_tokens=1048576,
    ),
    ModelSpec(
        id="gemini-2.5-pro",
        label="Gemini 2.5 Pro",
        provider="gemini",
        max_output_tokens=8192,
        context_window_tokens=1048576,
    ),
]


def _extract_response_text(response) -> str:
    """Safely extract concatenated non-thought text parts from a Google GenAI response."""
    candidates = getattr(response, "candidates", None) or []
    parts_text: list[str] = []
    for candidate in candidates:
        content = getattr(candidate, "content", None)
        for part in getattr(content, "parts", None) or []:
            if getattr(part, "thought", False):
                continue
            text = getattr(part, "text", None)
            if isinstance(text, str) and text:
                parts_text.append(text)
    if parts_text:
        return "".join(parts_text)
    if candidates and getattr(getattr(candidates[0], "content", None), "parts", None):
        return ""

    try:
        fallback_text = getattr(response, "text", None)
        return fallback_text if isinstance(fallback_text, str) else ""
    except (ValueError, AttributeError):
        return ""


def _extract_finish_reason(response) -> str | None:
    """Extract normalized finish_reason string from the primary candidate if available."""
    candidates = getattr(response, "candidates", None) or []
    if not candidates:
        return None
    reason = getattr(candidates[0], "finish_reason", None)
    if reason is None:
        return None
    return str(getattr(reason, "value", reason))


def _extract_usage(response) -> AIUsage:
    """Extract prompt and candidate output token counts into AIUsage."""
    usage_meta = getattr(response, "usage_metadata", None)
    input_tokens = int(getattr(usage_meta, "prompt_token_count", 0) or 0)
    output_tokens = int(getattr(usage_meta, "candidates_token_count", 0) or 0) + int(
        getattr(usage_meta, "thoughts_token_count", 0) or 0
    )
    return AIUsage(input_tokens=input_tokens, output_tokens=output_tokens)


class GeminiProvider(BaseAIProvider):
    """Adapter wrapping the official Google GenAI Python SDK (`google-genai`)."""

    provider_name = "gemini"

    def __init__(
        self,
        *,
        api_key: str = "",
        api_keys: list[str] | None = None,
        timeout_seconds: float = 60.0,
        extra_models: list[ModelSpec] | None = None,
    ):
        candidates = [api_key, *(api_keys or [])]
        self._api_keys: list[str] = list(
            dict.fromkeys(k.strip() for k in candidates if k and k.strip())
        )
        self._api_key = self._api_keys[0] if self._api_keys else ""
        self._timeout_seconds = timeout_seconds
        self._models = merge_models(SUPPORTED_GEMINI_MODELS, extra_models)
        self._clients: dict[str, genai.Client] = {}
        self._active_key_index = 0

    def _get_client_for_key(self, key: str) -> genai.Client:
        """Lazily construct and cache the Google GenAI client for a specific API key."""
        client = self._clients.get(key)
        if client is None:
            timeout_ms = max(1000, int(self._timeout_seconds * 1000))
            client = genai.Client(
                api_key=key,
                http_options=types.HttpOptions(timeout=timeout_ms),
            )
            self._clients[key] = client
        return client

    def _iter_candidate_keys(self) -> Iterator[tuple[int, str]]:
        """Yield configured (index, api_key) pairs starting from active key."""
        if not self._api_keys:
            raise AIProviderConfigurationError(
                message="Gemini API key is not configured on the server."
            )
        total = len(self._api_keys)
        start = self._active_key_index % total
        for offset in range(total):
            idx = (start + offset) % total
            yield idx, self._api_keys[idx]

    @staticmethod
    def _is_failover_error(error: AIProviderError) -> bool:
        """Return True when the error indicates key quota/auth exhaustion worth failing over."""
        return isinstance(error, (AIProviderRateLimitError, AIProviderAuthError))

    def list_models(self) -> list[ModelSpec]:
        """Return supported Google Gemini model specs."""
        return list(self._models)

    def _build_request_payload(
        self, request: AIRequest
    ) -> tuple[list[types.Content], types.GenerateContentConfig]:
        """Translate vendor-neutral AIRequest into Gemini contents and GenerateContentConfig."""
        contents = [
            types.Content(
                role="model" if msg.role == "assistant" else "user",
                parts=[types.Part.from_text(text=msg.content)],
            )
            for msg in request.messages
        ]
        config_kwargs: dict = {
            "temperature": request.temperature,
            "max_output_tokens": request.max_tokens,
        }
        if request.system_prompt and request.system_prompt.strip():
            config_kwargs["system_instruction"] = request.system_prompt.strip()
        return contents, types.GenerateContentConfig(**config_kwargs)

    def _translate_exception(self, exc: Exception) -> AIProviderError:
        """Map Google GenAI SDK and transport exceptions into sanitized AIProviderError."""
        if isinstance(exc, AIProviderError):
            return exc
        if isinstance(exc, genai_errors.APIError):
            status_code = getattr(exc, "code", None)
            if status_code in (401, 403):
                logger.error("Gemini authentication failed (status=%s)", status_code)
                return AIProviderAuthError()
            if status_code == 429:
                logger.warning("Gemini rate limit exceeded")
                return AIProviderRateLimitError()
            if status_code in (408, 504):
                logger.warning("Gemini request timed out (status=%s)", status_code)
                return AIProviderTimeoutError()
            if status_code == 400:
                msg = str(exc).lower()
                if "token" in msg or "context" in msg or "length" in msg:
                    return AIProviderContextLengthError()
                return AIProviderError(message="Invalid request parameters for AI model.")
            if isinstance(status_code, int) and status_code >= 500:
                logger.warning("Gemini upstream server error (status=%s)", status_code)
                return AIProviderUnavailableError()
            logger.warning("Gemini API error (status=%s)", status_code)
            return AIProviderError()
        if isinstance(exc, (TimeoutError, httpx.TimeoutException)):
            logger.warning("Gemini request timed out")
            return AIProviderTimeoutError()
        if isinstance(exc, (ConnectionError, OSError, httpx.ConnectError)):
            logger.warning("Gemini connection failure")
            return AIProviderUnavailableError()
        logger.exception("Unexpected error in GeminiProvider")
        return AIProviderError()

    def generate(self, request: AIRequest) -> AIResponse:
        """Execute a synchronous Gemini generate_content call with backup key failover."""
        contents, config = self._build_request_payload(request)
        started = time.monotonic()
        candidates = list(self._iter_candidate_keys())

        response = None
        for pos, (key_idx, api_key) in enumerate(candidates):
            client = self._get_client_for_key(api_key)
            try:
                response = client.models.generate_content(
                    model=request.model,
                    contents=contents,
                    config=config,
                )
                self._active_key_index = key_idx
                break
            except Exception as exc:
                translated = self._translate_exception(exc)
                has_backup = pos < len(candidates) - 1
                if has_backup and self._is_failover_error(translated):
                    logger.warning(
                        "Gemini key failed (%s); failing over to backup key (%d/%d)",
                        translated.code,
                        pos + 2,
                        len(candidates),
                    )
                    continue
                raise translated from exc

        latency_ms = int((time.monotonic() - started) * 1000)
        return AIResponse(
            content=_extract_response_text(response),
            model=request.model,
            provider=self.provider_name,
            stop_reason=_extract_finish_reason(response),
            usage=_extract_usage(response),
            latency_ms=latency_ms,
        )

    def stream(self, request: AIRequest) -> Iterator[AIStreamChunk]:
        """Stream incremental text chunks with automatic backup key failover on quota errors."""
        contents, config = self._build_request_payload(request)
        candidates = list(self._iter_candidate_keys())

        for pos, (key_idx, api_key) in enumerate(candidates):
            client = self._get_client_for_key(api_key)
            latest_usage = AIUsage()
            latest_reason: str | None = None
            emitted_any_delta = False

            try:
                stream_iter = client.models.generate_content_stream(
                    model=request.model,
                    contents=contents,
                    config=config,
                )
                for chunk in stream_iter:
                    chunk_text = _extract_response_text(chunk)
                    if getattr(chunk, "usage_metadata", None) is not None:
                        latest_usage = _extract_usage(chunk)
                    reason = _extract_finish_reason(chunk)
                    if reason is not None:
                        latest_reason = reason
                    if chunk_text:
                        emitted_any_delta = True
                        yield AIStreamChunk(delta_text=chunk_text, is_final=False)

                self._active_key_index = key_idx
                yield AIStreamChunk(
                    delta_text="",
                    is_final=True,
                    model=request.model,
                    stop_reason=latest_reason,
                    usage=latest_usage,
                )
                return
            except GeneratorExit:
                raise
            except Exception as exc:
                translated = self._translate_exception(exc)
                has_backup = pos < len(candidates) - 1
                if not emitted_any_delta and has_backup and self._is_failover_error(translated):
                    logger.warning(
                        "Gemini stream failed (%s); failing over to backup key (%d/%d)",
                        translated.code,
                        pos + 2,
                        len(candidates),
                    )
                    continue
                raise translated from exc
