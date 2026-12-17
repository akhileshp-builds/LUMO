"""End-to-end 18-step user journey and cross-user security integration tests."""

import json
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

from django.core.cache import cache
from django.test import override_settings
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APIClient, APITestCase

from apps.users.models import CustomUser


def _parse_sse(raw_bytes: bytes) -> list[dict]:
    frames = []
    for block in raw_bytes.decode("utf-8").strip().split("\n\n"):
        if not block.strip():
            continue
        event_name = None
        data_line = None
        for line in block.split("\n"):
            if line.startswith("event:"):
                event_name = line[6:].strip()
            elif line.startswith("data:"):
                data_line = line[5:].strip()
        if event_name and data_line is not None:
            frames.append({"event": event_name, "data": json.loads(data_line)})
    return frames


@override_settings(
    DEFAULT_AI_MODEL="claude-sonnet-4-20250514",
    ANTHROPIC_API_KEY="sk-ant-test-e2e",
    ANTHROPIC_MODEL="claude-sonnet-4-20250514",
)
class EndToEndJourneyAndSecurityTests(APITestCase):
    """Verify full user lifecycle and strict two-user isolation across all endpoints."""

    def setUp(self):
        cache.clear()

    def tearDown(self):
        cache.clear()

    @patch("apps.ai_providers.providers.anthropic_provider.anthropic.Anthropic")
    def test_complete_18_step_user_journey_and_cross_user_isolation(self, mock_anthropic_cls):
        mock_stream_mgr = MagicMock()
        mock_stream_mgr.text_stream = iter(["Claude ", "streaming ", "response."])
        mock_stream_mgr.get_final_message.return_value = SimpleNamespace(
            model="claude-sonnet-4-20250514",
            stop_reason="end_turn",
            usage=SimpleNamespace(input_tokens=24, output_tokens=12),
        )
        mock_cm = MagicMock()
        mock_cm.__enter__.return_value = mock_stream_mgr
        mock_cm.__exit__.return_value = False
        mock_anthropic_cls.return_value.messages.stream.return_value = mock_cm

        client_a = APIClient(enforce_csrf_checks=True)

        # 1. Obtain CSRF token & verify health
        health_resp = client_a.get(reverse("v1:health-check"))
        self.assertEqual(health_resp.status_code, status.HTTP_200_OK)
        self.assertEqual(health_resp.data["data"]["database"], "connected")

        csrf_resp = client_a.get(reverse("v1:auth-csrf"))
        csrf_token = csrf_resp.data["data"]["csrf_token"]

        # 2. Register User A
        reg_resp = client_a.post(
            reverse("v1:auth-register"),
            {
                "full_name": "Alice User",
                "email": "alice@example.com",
                "password": "StrongPassword123!",
                "confirm_password": "StrongPassword123!",
            },
            format="json",
            HTTP_X_CSRFTOKEN=csrf_token,
        )
        self.assertEqual(reg_resp.status_code, status.HTTP_201_CREATED)

        # 3. Logout & Login User A
        logout_resp = client_a.post(reverse("v1:auth-logout"), HTTP_X_CSRFTOKEN=csrf_token)
        self.assertEqual(logout_resp.status_code, status.HTTP_200_OK)

        csrf_token = client_a.get(reverse("v1:auth-csrf")).data["data"]["csrf_token"]
        login_resp = client_a.post(
            reverse("v1:auth-login"),
            {"email": "alice@example.com", "password": "StrongPassword123!"},
            format="json",
            HTTP_X_CSRFTOKEN=csrf_token,
        )
        self.assertEqual(login_resp.status_code, status.HTTP_200_OK)

        # 4. Start a new conversation
        conv_resp = client_a.post(
            reverse("v1:conversation-list-create"),
            {},
            format="json",
            HTTP_X_CSRFTOKEN=csrf_token,
        )
        self.assertEqual(conv_resp.status_code, status.HTTP_201_CREATED)
        conv_id = conv_resp.data["data"]["id"]

        # 5-6. Send a message & receive Claude SSE streaming response
        stream_url = reverse("v1:conversation-messages-stream", kwargs={"conversation_id": conv_id})
        stream_resp = client_a.post(
            stream_url,
            {"content": "Explain PostgreSQL indexing"},
            format="json",
            HTTP_X_CSRFTOKEN=csrf_token,
        )
        self.assertEqual(stream_resp.status_code, status.HTTP_200_OK)
        frames = _parse_sse(b"".join(stream_resp.streaming_content))
        self.assertEqual(frames[0]["event"], "message.start")
        self.assertEqual(frames[-1]["event"], "message.completed")
        self.assertEqual(
            frames[-1]["data"]["assistant_message"]["content"],
            "Claude streaming response.",
        )

        # 7. Continue the conversation
        mock_stream_mgr.text_stream = iter(["Follow-up ", "details."])
        cont_resp = client_a.post(
            stream_url,
            {"content": "Compare B-tree vs GIN"},
            format="json",
            HTTP_X_CSRFTOKEN=csrf_token,
        )
        cont_frames = _parse_sse(b"".join(cont_resp.streaming_content))
        self.assertEqual(cont_frames[-1]["data"]["assistant_message"]["sequence_number"], 4)

        # 8-9. Simulate refresh: verify session & persisted conversation/messages
        me_resp = client_a.get(reverse("v1:auth-me"))
        self.assertEqual(me_resp.status_code, status.HTTP_200_OK)
        msgs_resp = client_a.get(
            reverse("v1:conversation-messages", kwargs={"conversation_id": conv_id})
        )
        self.assertEqual(msgs_resp.status_code, status.HTTP_200_OK)
        self.assertEqual(len(msgs_resp.data["data"]), 4)
        first_msg_id = msgs_resp.data["data"][0]["id"]

        # 10-11. Open history & search conversations
        history_resp = client_a.get(
            reverse("v1:conversation-list-create"),
            {"archived": "all", "search": "postgresql"},
        )
        self.assertEqual(history_resp.status_code, status.HTTP_200_OK)
        self.assertEqual(len(history_resp.data["data"]), 1)

        # 12. Rename conversation
        detail_url = reverse("v1:conversation-detail", kwargs={"conversation_id": conv_id})
        rename_resp = client_a.patch(
            detail_url,
            {"title": "PostgreSQL Deep Dive"},
            format="json",
            HTTP_X_CSRFTOKEN=csrf_token,
        )
        self.assertEqual(rename_resp.status_code, status.HTTP_200_OK)
        self.assertEqual(rename_resp.data["data"]["title"], "PostgreSQL Deep Dive")

        # 13. Archive and restore
        arch_resp = client_a.patch(
            detail_url,
            {"is_archived": True},
            format="json",
            HTTP_X_CSRFTOKEN=csrf_token,
        )
        self.assertTrue(arch_resp.data["data"]["is_archived"])

        restore_resp = client_a.patch(
            detail_url,
            {"is_archived": False},
            format="json",
            HTTP_X_CSRFTOKEN=csrf_token,
        )
        self.assertFalse(restore_resp.data["data"]["is_archived"])

        # Cross-User Security Verification: User B cannot read/modify/delete Alice's resources
        CustomUser.objects.create_user(
            email="bob@example.com",
            password="StrongPassword123!",
            full_name="Bob User",
        )
        client_b = APIClient(enforce_csrf_checks=True)
        bob_csrf = client_b.get(reverse("v1:auth-csrf")).data["data"]["csrf_token"]
        bob_login = client_b.post(
            reverse("v1:auth-login"),
            {"email": "bob@example.com", "password": "StrongPassword123!"},
            format="json",
            HTTP_X_CSRFTOKEN=bob_csrf,
        )
        self.assertEqual(bob_login.status_code, status.HTTP_200_OK)

        # Bob cannot read Alice's profile (only sees his own profile)
        bob_me = client_b.get(reverse("v1:user-me"))
        self.assertEqual(bob_me.data["data"]["email"], "bob@example.com")

        # Bob cannot read, rename, delete, or edit Alice's conversation/messages
        self.assertEqual(client_b.get(detail_url).status_code, status.HTTP_404_NOT_FOUND)
        self.assertEqual(
            client_b.patch(
                detail_url,
                {"title": "Bob Hijack"},
                format="json",
                HTTP_X_CSRFTOKEN=bob_csrf,
            ).status_code,
            status.HTTP_404_NOT_FOUND,
        )
        self.assertEqual(
            client_b.delete(detail_url, HTTP_X_CSRFTOKEN=bob_csrf).status_code,
            status.HTTP_404_NOT_FOUND,
        )
        self.assertEqual(
            client_b.get(
                reverse("v1:conversation-messages", kwargs={"conversation_id": conv_id})
            ).status_code,
            status.HTTP_404_NOT_FOUND,
        )
        self.assertEqual(
            client_b.post(
                reverse(
                    "v1:conversation-message-edit",
                    kwargs={"conversation_id": conv_id, "message_id": first_msg_id},
                ),
                {"content": "Bob edit"},
                format="json",
                HTTP_X_CSRFTOKEN=bob_csrf,
            ).status_code,
            status.HTTP_404_NOT_FOUND,
        )

        # 14. Alice deletes conversation
        del_resp = client_a.delete(detail_url, HTTP_X_CSRFTOKEN=csrf_token)
        self.assertEqual(del_resp.status_code, status.HTTP_200_OK)
        self.assertEqual(client_a.get(detail_url).status_code, status.HTTP_404_NOT_FOUND)

        # 15. Alice updates profile
        prof_resp = client_a.patch(
            reverse("v1:user-me"),
            {"full_name": "Alice Updated"},
            format="json",
            HTTP_X_CSRFTOKEN=csrf_token,
        )
        self.assertEqual(prof_resp.status_code, status.HTTP_200_OK)
        self.assertEqual(prof_resp.data["data"]["full_name"], "Alice Updated")

        # 16. Alice changes theme
        theme_resp = client_a.patch(
            reverse("v1:user-settings"),
            {"theme": "dark"},
            format="json",
            HTTP_X_CSRFTOKEN=csrf_token,
        )
        self.assertEqual(theme_resp.status_code, status.HTTP_200_OK)
        self.assertEqual(theme_resp.data["data"]["theme"], "dark")

        # 17-18. Alice logs out & protected routes reject unauthenticated access
        final_logout = client_a.post(reverse("v1:auth-logout"), HTTP_X_CSRFTOKEN=csrf_token)
        self.assertEqual(final_logout.status_code, status.HTTP_200_OK)
        self.assertEqual(
            client_a.get(reverse("v1:auth-me")).status_code,
            status.HTTP_401_UNAUTHORIZED,
        )
        self.assertEqual(
            client_a.get(reverse("v1:conversation-list-create")).status_code,
            status.HTTP_401_UNAUTHORIZED,
        )
