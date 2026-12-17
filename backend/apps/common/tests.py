"""Security, AI safety, throttling, sanitization, and pagination audit tests."""

from unittest.mock import patch

from django.core.cache import cache
from django.test import SimpleTestCase, override_settings
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase
from rest_framework.throttling import ScopedRateThrottle

from apps.common.logging import redact_sensitive_text
from apps.common.validators import strip_nul_bytes
from apps.conversations.models import Conversation
from apps.messages.context_service import ContextManagementService
from apps.messages.models import Message
from apps.usage.models import UsageRecord
from apps.users.models import CustomUser
from apps.users.services import get_or_create_user_settings


class SecurityHelperTests(SimpleTestCase):
    """Verify log redaction and NUL-byte sanitization utilities."""

    def test_redact_sensitive_text_masks_keys_tokens_and_cookies(self):
        raw = (
            "Failed with key sk-ant-api03-abcdef123456 "
            "or gemini AQ.Ab8RN6TestSecret123 "
            "or google AIzaSyTestKey123456 "
            "Authorization: Bearer eyJhbGciOi.payload.sig "
            "Cookie: lumo_access_token=secretjwt; lumo_refresh_token=secretref"
        )
        redacted = redact_sensitive_text(raw)
        self.assertNotIn("sk-ant-api03-abcdef123456", redacted)
        self.assertNotIn("AQ.Ab8RN6TestSecret123", redacted)
        self.assertNotIn("AIzaSyTestKey123456", redacted)
        self.assertNotIn("eyJhbGciOi.payload.sig", redacted)
        self.assertNotIn("secretjwt", redacted)
        self.assertNotIn("secretref", redacted)
        self.assertIn("sk-ant-[REDACTED]", redacted)
        self.assertIn("AQ.[REDACTED]", redacted)
        self.assertIn("AIza[REDACTED]", redacted)

    def test_strip_nul_bytes(self):
        self.assertEqual(strip_nul_bytes("hello\x00world\x00!"), "helloworld!")


class SecurityAndPerformanceIntegrationTests(APITestCase):
    """Verify throttling, daily quotas, model max_tokens clamping, and message pagination."""

    def setUp(self):
        cache.clear()
        self.user = CustomUser.objects.create_user(
            email="sec@example.com",
            password="StrongPassword123!",
            full_name="Security User",
        )
        self.client.post(
            reverse("v1:auth-login"),
            {"email": "sec@example.com", "password": "StrongPassword123!"},
            format="json",
        )
        self.conversation = Conversation.objects.create(
            user=self.user,
            title="Audit Thread",
            model="claude-3-5-haiku-20241022",
        )

    def tearDown(self):
        cache.clear()

    def test_context_service_clamps_max_tokens_to_model_limit(self):
        user_settings = get_or_create_user_settings(self.user)
        user_settings.max_tokens = 32768
        user_settings.save()

        Message.objects.create(
            conversation=self.conversation,
            sequence_number=1,
            role=Message.Role.USER,
            content="Hello",
            status=Message.Status.COMPLETED,
        )

        ai_req = ContextManagementService.build_ai_request(
            conversation=self.conversation,
            user_settings=user_settings,
        )
        # claude-3-5-haiku-20241022 has max_output_tokens=8192
        self.assertEqual(ai_req.max_tokens, 8192)

    @override_settings(CHAT_DAILY_MAX_REQUESTS=1)
    def test_daily_usage_quota_blocks_excessive_generation(self):
        UsageRecord.objects.create(
            user=self.user,
            conversation=self.conversation,
            provider=UsageRecord.Provider.ANTHROPIC,
            model="claude-3-5-haiku-20241022",
            input_tokens=10,
            output_tokens=5,
            total_tokens=15,
        )

        url = reverse("v1:conversation-messages", kwargs={"conversation_id": self.conversation.id})
        resp = self.client.post(url, {"content": "Should be quota-blocked"}, format="json")
        self.assertEqual(resp.status_code, status.HTTP_429_TOO_MANY_REQUESTS)
        self.assertEqual(resp.data["error"]["code"], "RATE_LIMIT_EXCEEDED")

    def test_message_list_pagination(self):
        for i in range(1, 5):
            Message.objects.create(
                conversation=self.conversation,
                sequence_number=i,
                role=Message.Role.USER if i % 2 == 1 else Message.Role.ASSISTANT,
                content=f"Msg {i}",
                status=Message.Status.COMPLETED,
            )

        url = reverse("v1:conversation-messages", kwargs={"conversation_id": self.conversation.id})
        resp = self.client.get(url, {"page": 1, "page_size": 2})
        self.assertEqual(resp.status_code, status.HTTP_200_OK)
        self.assertEqual(len(resp.data["data"]), 2)
        self.assertEqual(resp.data["meta"]["pagination"]["count"], 4)
        self.assertEqual(resp.data["meta"]["pagination"]["total_pages"], 2)

    def test_scoped_rate_throttle_blocks_auth_bursts(self):
        login_url = reverse("v1:auth-login")
        with patch.dict(ScopedRateThrottle.THROTTLE_RATES, {"auth_sensitive": "2/minute"}):
            self.client.post(
                login_url, {"email": "sec@example.com", "password": "wrong"}, format="json"
            )
            self.client.post(
                login_url, {"email": "sec@example.com", "password": "wrong"}, format="json"
            )
            throttled = self.client.post(
                login_url, {"email": "sec@example.com", "password": "wrong"}, format="json"
            )
        self.assertEqual(throttled.status_code, status.HTTP_429_TOO_MANY_REQUESTS)
        self.assertEqual(throttled.data["error"]["code"], "RATE_LIMIT_EXCEEDED")
