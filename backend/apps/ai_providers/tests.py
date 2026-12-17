"""Unit tests for the vendor-neutral AI provider layer and AnthropicProvider."""

from types import SimpleNamespace
from unittest.mock import MagicMock, patch

import anthropic
import httpx
from django.test import SimpleTestCase, override_settings
from google.genai import errors as genai_errors

from apps.ai_providers.dto import AIMessage, AIRequest
from apps.ai_providers.exceptions import (
    AIProviderAuthError,
    AIProviderConfigurationError,
    AIProviderContextLengthError,
    AIProviderRateLimitError,
    AIProviderTimeoutError,
    AIProviderUnavailableError,
)
from apps.ai_providers.providers.anthropic_provider import AnthropicProvider
from apps.ai_providers.providers.gemini_provider import GeminiProvider
from apps.ai_providers.registry import get_default_ai_model, get_provider_registry


def _make_dummy_response(status_code: int) -> httpx.Response:
    return httpx.Response(
        status_code=status_code,
        request=httpx.Request("POST", "https://api.anthropic.com/v1/messages"),
    )


class AnthropicProviderTests(SimpleTestCase):
    """Verify AnthropicProvider request translation, streaming, and error mapping."""

    def _sample_request(self) -> AIRequest:
        return AIRequest(
            model="claude-sonnet-4-20250514",
            messages=[AIMessage(role="user", content="Hello Claude")],
            system_prompt="Be concise.",
            temperature=0.5,
            max_tokens=1024,
        )

    def test_missing_api_key_raises_configuration_error(self):
        provider = AnthropicProvider(api_key="")
        with self.assertRaises(AIProviderConfigurationError):
            provider.generate(self._sample_request())

    @patch("apps.ai_providers.providers.anthropic_provider.anthropic.Anthropic")
    def test_successful_generate_returns_normalized_response(self, mock_anthropic_cls):
        mock_client = mock_anthropic_cls.return_value
        mock_client.messages.create.return_value = SimpleNamespace(
            content=[
                SimpleNamespace(type="text", text="Hello! "),
                SimpleNamespace(type="text", text="World."),
            ],
            model="claude-sonnet-4-20250514",
            stop_reason="end_turn",
            usage=SimpleNamespace(input_tokens=12, output_tokens=8),
        )

        provider = AnthropicProvider(
            api_key="sk-ant-test-secret", timeout_seconds=30.0, max_retries=2
        )
        result = provider.generate(self._sample_request())

        self.assertEqual(result.content, "Hello! World.")
        self.assertEqual(result.provider, "anthropic")
        self.assertEqual(result.usage.input_tokens, 12)
        self.assertEqual(result.usage.output_tokens, 8)
        self.assertEqual(result.usage.total_tokens, 20)

        mock_anthropic_cls.assert_called_once_with(
            api_key="sk-ant-test-secret",
            timeout=30.0,
            max_retries=2,
        )
        call_kwargs = mock_client.messages.create.call_args.kwargs
        self.assertEqual(call_kwargs["system"], "Be concise.")
        self.assertEqual(call_kwargs["messages"], [{"role": "user", "content": "Hello Claude"}])

    @patch("apps.ai_providers.providers.anthropic_provider.anthropic.Anthropic")
    def test_streaming_yields_deltas_and_final_usage(self, mock_anthropic_cls):
        mock_stream_mgr = MagicMock()
        mock_stream_mgr.text_stream = iter(["Hello ", "from ", "Claude"])
        mock_stream_mgr.get_final_message.return_value = SimpleNamespace(
            model="claude-sonnet-4-20250514",
            stop_reason="end_turn",
            usage=SimpleNamespace(input_tokens=15, output_tokens=6),
        )
        mock_cm = MagicMock()
        mock_cm.__enter__.return_value = mock_stream_mgr
        mock_cm.__exit__.return_value = False
        mock_anthropic_cls.return_value.messages.stream.return_value = mock_cm

        provider = AnthropicProvider(api_key="sk-ant-test-secret")
        chunks = list(provider.stream(self._sample_request()))

        self.assertEqual([c.delta_text for c in chunks[:-1]], ["Hello ", "from ", "Claude"])
        self.assertTrue(chunks[-1].is_final)
        self.assertEqual(chunks[-1].usage.total_tokens, 21)

    @patch("apps.ai_providers.providers.anthropic_provider.anthropic.Anthropic")
    def test_error_mapping_never_leaks_api_key(self, mock_anthropic_cls):
        mock_client = mock_anthropic_cls.return_value
        provider = AnthropicProvider(api_key="sk-ant-super-secret-value")

        mock_client.messages.create.side_effect = anthropic.AuthenticationError(
            message="invalid x-api-key sk-ant-super-secret-value",
            response=_make_dummy_response(401),
            body=None,
        )
        with self.assertRaises(AIProviderAuthError) as auth_ctx:
            provider.generate(self._sample_request())
        self.assertNotIn("sk-ant-super-secret-value", auth_ctx.exception.message)

        mock_client.messages.create.side_effect = anthropic.RateLimitError(
            message="rate limited",
            response=_make_dummy_response(429),
            body=None,
        )
        with self.assertRaises(AIProviderRateLimitError):
            provider.generate(self._sample_request())

        mock_client.messages.create.side_effect = anthropic.APITimeoutError(
            request=httpx.Request("POST", "https://api.anthropic.com/v1/messages")
        )
        with self.assertRaises(AIProviderTimeoutError):
            provider.generate(self._sample_request())

        mock_client.messages.create.side_effect = anthropic.APIConnectionError(
            request=httpx.Request("POST", "https://api.anthropic.com/v1/messages")
        )
        with self.assertRaises(AIProviderUnavailableError):
            provider.generate(self._sample_request())

        mock_client.messages.create.side_effect = anthropic.BadRequestError(
            message="prompt is too long",
            response=_make_dummy_response(400),
            body=None,
        )
        with self.assertRaises(AIProviderContextLengthError):
            provider.generate(self._sample_request())


class GeminiProviderTests(SimpleTestCase):
    """Verify GeminiProvider request translation, streaming, registry, and error mapping."""

    def _sample_request(self) -> AIRequest:
        return AIRequest(
            model="gemini-3.5-flash-lite",
            messages=[
                AIMessage(role="user", content="Hi"),
                AIMessage(role="assistant", content="Hello!"),
                AIMessage(role="user", content="Explain indexes."),
            ],
            system_prompt="Be concise.",
            temperature=0.4,
            max_tokens=1024,
        )

    def test_missing_api_key_raises_configuration_error(self):
        provider = GeminiProvider(api_key="")
        with self.assertRaises(AIProviderConfigurationError):
            provider.generate(self._sample_request())

    @patch("apps.ai_providers.providers.gemini_provider.genai.Client")
    def test_successful_generate_returns_normalized_response(self, mock_client_cls):
        mock_client = mock_client_cls.return_value
        mock_client.models.generate_content.return_value = SimpleNamespace(
            candidates=[
                SimpleNamespace(
                    content=SimpleNamespace(
                        parts=[
                            SimpleNamespace(text="internal reasoning", thought=True),
                            SimpleNamespace(text="Indexes speed lookups."),
                        ]
                    ),
                    finish_reason="STOP",
                )
            ],
            usage_metadata=SimpleNamespace(prompt_token_count=18, candidates_token_count=9),
        )

        provider = GeminiProvider(api_key="AIzaTestSecret", timeout_seconds=30.0)
        result = provider.generate(self._sample_request())

        self.assertEqual(result.content, "Indexes speed lookups.")
        self.assertEqual(result.provider, "gemini")
        self.assertEqual(result.stop_reason, "STOP")
        self.assertEqual(result.usage.input_tokens, 18)
        self.assertEqual(result.usage.output_tokens, 9)
        self.assertEqual(result.usage.total_tokens, 27)

        call_kwargs = mock_client.models.generate_content.call_args.kwargs
        self.assertEqual(call_kwargs["model"], "gemini-3.5-flash-lite")
        self.assertEqual(
            [c.role for c in call_kwargs["contents"]],
            ["user", "model", "user"],
        )
        self.assertEqual(call_kwargs["config"].system_instruction, "Be concise.")

    @patch("apps.ai_providers.providers.gemini_provider.genai.Client")
    def test_streaming_yields_deltas_and_final_usage(self, mock_client_cls):
        mock_client = mock_client_cls.return_value
        mock_client.models.generate_content_stream.return_value = iter(
            [
                SimpleNamespace(
                    candidates=[
                        SimpleNamespace(
                            content=SimpleNamespace(parts=[SimpleNamespace(text="Hello ")]),
                            finish_reason=None,
                        )
                    ],
                    usage_metadata=SimpleNamespace(prompt_token_count=10, candidates_token_count=2),
                ),
                SimpleNamespace(
                    candidates=[
                        SimpleNamespace(
                            content=SimpleNamespace(parts=[SimpleNamespace(text="Gemini")]),
                            finish_reason="STOP",
                        )
                    ],
                    usage_metadata=SimpleNamespace(prompt_token_count=10, candidates_token_count=5),
                ),
            ]
        )

        provider = GeminiProvider(api_key="AIzaTestSecret")
        chunks = list(provider.stream(self._sample_request()))

        self.assertEqual([c.delta_text for c in chunks[:-1]], ["Hello ", "Gemini"])
        self.assertTrue(chunks[-1].is_final)
        self.assertEqual(chunks[-1].stop_reason, "STOP")
        self.assertEqual(chunks[-1].usage.total_tokens, 15)

    @patch("apps.ai_providers.providers.gemini_provider.genai.Client")
    def test_error_mapping_never_leaks_api_key(self, mock_client_cls):
        mock_client = mock_client_cls.return_value
        provider = GeminiProvider(api_key="AQ.SuperSecretGeminiKey")

        mock_client.models.generate_content.side_effect = genai_errors.APIError(
            401,
            {"error": {"message": "API key AQ.SuperSecretGeminiKey invalid"}},
        )
        with self.assertRaises(AIProviderAuthError) as auth_ctx:
            provider.generate(self._sample_request())
        self.assertNotIn("AQ.SuperSecretGeminiKey", auth_ctx.exception.message)

        mock_client.models.generate_content.side_effect = genai_errors.APIError(
            429,
            {"error": {"message": "quota exceeded"}},
        )
        with self.assertRaises(AIProviderRateLimitError):
            provider.generate(self._sample_request())

        mock_client.models.generate_content.side_effect = TimeoutError("timed out")
        with self.assertRaises(AIProviderTimeoutError):
            provider.generate(self._sample_request())

        mock_client.models.generate_content.side_effect = ConnectionError("network down")
        with self.assertRaises(AIProviderUnavailableError):
            provider.generate(self._sample_request())

    @override_settings(
        DEFAULT_AI_MODEL="gemini-3.5-flash-lite",
        GEMINI_API_KEY="AIzaTest",
        GEMINI_FALLBACK_API_KEYS=["AIzaBackup1", "AIzaBackup2"],
        ANTHROPIC_API_KEY="",
    )
    def test_registry_resolves_gemini_models_and_default(self):
        self.assertEqual(get_default_ai_model(), "gemini-3.5-flash-lite")
        registry = get_provider_registry()
        gemini = registry.get_provider_for_model("gemini-3.5-flash-lite")
        self.assertEqual(gemini.provider_name, "gemini")
        self.assertEqual(gemini._api_keys, ["AIzaTest", "AIzaBackup1", "AIzaBackup2"])
        self.assertEqual(
            registry.get_provider_for_model("claude-sonnet-4-20250514").provider_name,
            "anthropic",
        )

    @patch("apps.ai_providers.providers.gemini_provider.genai.Client")
    def test_generate_and_stream_fail_over_to_backup_key_on_rate_limit(self, mock_client_cls):
        primary_client = MagicMock()
        backup_client = MagicMock()
        mock_client_cls.side_effect = [primary_client, backup_client]

        primary_client.models.generate_content.side_effect = genai_errors.APIError(
            429,
            {"error": {"message": "quota exceeded"}},
        )
        backup_client.models.generate_content.return_value = SimpleNamespace(
            candidates=[
                SimpleNamespace(
                    content=SimpleNamespace(parts=[SimpleNamespace(text="Backup response")]),
                    finish_reason="STOP",
                )
            ],
            usage_metadata=SimpleNamespace(prompt_token_count=5, candidates_token_count=3),
        )

        provider = GeminiProvider(api_key="AIzaPrimary", api_keys=["AIzaBackup"])
        result = provider.generate(self._sample_request())
        self.assertEqual(result.content, "Backup response")
        self.assertEqual(provider._active_key_index, 1)

        # Next stream rotates back if key #2 fails and key #1 succeeds
        backup_client.models.generate_content_stream.side_effect = genai_errors.APIError(
            429,
            {"error": {"message": "quota exceeded"}},
        )
        primary_client.models.generate_content_stream.return_value = iter(
            [
                SimpleNamespace(
                    candidates=[
                        SimpleNamespace(
                            content=SimpleNamespace(parts=[SimpleNamespace(text="Recovered")]),
                            finish_reason="STOP",
                        )
                    ],
                    usage_metadata=SimpleNamespace(prompt_token_count=4, candidates_token_count=2),
                )
            ]
        )
        chunks = list(provider.stream(self._sample_request()))
        self.assertEqual([c.delta_text for c in chunks[:-1]], ["Recovered"])
        self.assertEqual(provider._active_key_index, 0)

        # Exhausting all keys raises AIProviderRateLimitError
        primary_client.models.generate_content.side_effect = genai_errors.APIError(
            429, {"error": {"message": "quota exceeded"}}
        )
        backup_client.models.generate_content.side_effect = genai_errors.APIError(
            429, {"error": {"message": "quota exceeded"}}
        )
        with self.assertRaises(AIProviderRateLimitError):
            provider.generate(self._sample_request())
