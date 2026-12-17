"""Normalized AI provider exception hierarchy."""

from apps.common.exceptions import AppException


class AIProviderError(AppException):
    """Base exception for normalized upstream AI provider failures."""

    status_code = 502
    default_code = "AI_PROVIDER_ERROR"
    default_message = "The AI provider encountered an error processing your request."


class AIProviderConfigurationError(AIProviderError):
    """Raised when provider credentials or model configuration are missing/invalid."""

    status_code = 503
    default_code = "AI_PROVIDER_NOT_CONFIGURED"
    default_message = "AI provider is not properly configured on the server."


class AIProviderAuthError(AIProviderError):
    """Raised when the upstream AI provider rejects server credentials."""

    status_code = 502
    default_code = "AI_PROVIDER_AUTH_ERROR"
    default_message = "AI service authentication failed. Please contact support."


class AIProviderRateLimitError(AIProviderError):
    """Raised when the upstream AI provider rate limit is exceeded."""

    status_code = 429
    default_code = "RATE_LIMIT_EXCEEDED"
    default_message = "AI service rate limit reached. Please wait a moment and try again."


class AIProviderTimeoutError(AIProviderError):
    """Raised when an AI provider call exceeds the configured timeout."""

    status_code = 504
    default_code = "AI_PROVIDER_TIMEOUT"
    default_message = "The AI service timed out while generating a response."


class AIProviderContextLengthError(AIProviderError):
    """Raised when input exceeds the model's context window."""

    status_code = 400
    default_code = "CONTEXT_LENGTH_EXCEEDED"
    default_message = "The conversation exceeds the model context limit."


class AIProviderUnavailableError(AIProviderError):
    """Raised when the upstream AI provider is unreachable or experiencing an outage."""

    status_code = 503
    default_code = "AI_PROVIDER_UNAVAILABLE"
    default_message = "The AI service is temporarily unavailable. Please try again."
