"""Provider registry and model catalog resolver."""

from django.conf import settings

from apps.ai_providers.base import BaseAIProvider
from apps.ai_providers.dto import ModelSpec
from apps.ai_providers.exceptions import AIProviderConfigurationError
from apps.ai_providers.providers.anthropic_provider import AnthropicProvider
from apps.ai_providers.providers.gemini_provider import GeminiProvider


def _extra_model_specs(
    configured_model: str, *, provider: str, max_tokens: int, context_window: int
) -> list[ModelSpec]:
    cleaned = (configured_model or "").strip()
    if not cleaned:
        return []
    return [
        ModelSpec(
            id=cleaned,
            label=cleaned,
            provider=provider,
            max_output_tokens=max_tokens,
            context_window_tokens=context_window,
        )
    ]


def get_configured_gemini_api_keys() -> list[str]:
    """Return ordered, deduplicated Gemini API keys from primary and fallback settings."""
    raw_keys = [
        getattr(settings, "GEMINI_API_KEY", ""),
        *getattr(settings, "GEMINI_FALLBACK_API_KEYS", []),
    ]
    return list(dict.fromkeys(key.strip() for key in raw_keys if key and key.strip()))


def get_default_ai_model() -> str:
    """Resolve the active default AI model identifier from Django settings."""
    explicit_default = (getattr(settings, "DEFAULT_AI_MODEL", "") or "").strip()
    if explicit_default:
        return explicit_default
    gemini_keys = get_configured_gemini_api_keys()
    anthropic_key = (getattr(settings, "ANTHROPIC_API_KEY", "") or "").strip()
    if gemini_keys and not anthropic_key:
        return (getattr(settings, "GEMINI_MODEL", "") or "gemini-3.5-flash-lite").strip()
    return (getattr(settings, "ANTHROPIC_MODEL", "") or "claude-sonnet-4-20250514").strip()


def get_default_generation_settings() -> dict:
    """Return initial UserSettings defaults (model, temperature, max_tokens)."""
    default_model = get_default_ai_model()
    if default_model.startswith("gemini"):
        return {
            "preferred_model": default_model,
            "temperature": getattr(settings, "GEMINI_TEMPERATURE", 0.7),
            "max_tokens": getattr(settings, "GEMINI_MAX_TOKENS", 4096),
        }
    return {
        "preferred_model": default_model,
        "temperature": settings.ANTHROPIC_TEMPERATURE,
        "max_tokens": settings.ANTHROPIC_MAX_TOKENS,
    }


class ProviderRegistry:
    """Central registry mapping model identifiers to configured BaseAIProvider instances."""

    def __init__(self, providers: list[BaseAIProvider] | None = None):
        if providers is None:
            gemini_keys = get_configured_gemini_api_keys()
            gemini_provider = GeminiProvider(
                api_key=gemini_keys[0] if gemini_keys else "",
                api_keys=gemini_keys[1:] if len(gemini_keys) > 1 else None,
                timeout_seconds=float(getattr(settings, "GEMINI_TIMEOUT_SECONDS", 60.0)),
                extra_models=_extra_model_specs(
                    getattr(settings, "GEMINI_MODEL", ""),
                    provider="gemini",
                    max_tokens=int(getattr(settings, "GEMINI_MAX_TOKENS", 4096)),
                    context_window=1048576,
                ),
            )
            anthropic_provider = AnthropicProvider(
                api_key=settings.ANTHROPIC_API_KEY,
                timeout_seconds=float(getattr(settings, "ANTHROPIC_TIMEOUT_SECONDS", 60.0)),
                max_retries=int(getattr(settings, "ANTHROPIC_MAX_RETRIES", 2)),
                extra_models=_extra_model_specs(
                    getattr(settings, "ANTHROPIC_MODEL", ""),
                    provider="anthropic",
                    max_tokens=int(getattr(settings, "ANTHROPIC_MAX_TOKENS", 4096)),
                    context_window=200000,
                ),
            )
            if get_default_ai_model().startswith("gemini"):
                providers = [gemini_provider, anthropic_provider]
            else:
                providers = [anthropic_provider, gemini_provider]

        self._providers: dict[str, BaseAIProvider] = {
            provider.provider_name: provider for provider in providers
        }
        self._model_to_provider: dict[str, BaseAIProvider] = {}
        self._models: list[ModelSpec] = []

        for provider in providers:
            for spec in provider.list_models():
                self._model_to_provider[spec.id] = provider
                self._models.append(spec)

    def get_provider_for_model(self, model_id: str) -> BaseAIProvider:
        """Resolve the provider handling model_id or raise AIProviderConfigurationError."""
        provider = self._model_to_provider.get(model_id)
        if provider is None:
            raise AIProviderConfigurationError(message=f"Unsupported AI model '{model_id}'.")
        return provider

    def list_models(self) -> list[ModelSpec]:
        """Return all registered ModelSpec entries."""
        return list(self._models)

    def is_supported_model(self, model_id: str) -> bool:
        """Return True if model_id exists in the catalog."""
        return model_id in self._model_to_provider

    def get_model_spec(self, model_id: str) -> ModelSpec | None:
        """Return ModelSpec for model_id if registered."""
        for spec in self._models:
            if spec.id == model_id:
                return spec
        return None


def get_provider_registry() -> ProviderRegistry:
    """Build a ProviderRegistry using current Django settings."""
    return ProviderRegistry()
