"""Integration tests for chat, streaming SSE, context limits, cancellation, and usage."""

import json
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

import anthropic
import httpx
from django.test import override_settings
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from apps.ai_providers.dto import AIStreamChunk, AIUsage
from apps.ai_providers.exceptions import AIProviderTimeoutError
from apps.conversations.models import Conversation
from apps.messages.context_service import ContextManagementService
from apps.messages.models import Message
from apps.messages.streaming_service import StreamingService
from apps.usage.models import UsageRecord
from apps.users.models import CustomUser
from apps.users.services import get_or_create_user_settings


def _parse_sse_frames(raw_bytes: bytes) -> list[dict]:
    text = raw_bytes.decode("utf-8")
    frames = []
    for block in text.strip().split("\n\n"):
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
    ANTHROPIC_API_KEY="sk-ant-test-key",
    ANTHROPIC_MODEL="claude-sonnet-4-20250514",
)
class ChatAndClaudeIntegrationTests(APITestCase):
    """End-to-end API tests using mocked Anthropic SDK responses."""

    def setUp(self):
        self.user = CustomUser.objects.create_user(
            email="chat@example.com",
            password="StrongPassword123!",
            full_name="Chat User",
        )
        self.other_user = CustomUser.objects.create_user(
            email="other@example.com",
            password="StrongPassword123!",
            full_name="Other User",
        )
        self.client.post(
            reverse("v1:auth-login"),
            {"email": "chat@example.com", "password": "StrongPassword123!"},
            format="json",
        )
        self.conversation = Conversation.objects.create(
            user=self.user,
            title="New Chat",
            model="claude-sonnet-4-20250514",
        )

    @patch("apps.ai_providers.providers.anthropic_provider.anthropic.Anthropic")
    def test_sync_message_persists_turns_and_tracks_usage(self, mock_anthropic_cls):
        mock_anthropic_cls.return_value.messages.create.return_value = SimpleNamespace(
            content=[SimpleNamespace(type="text", text="PostgreSQL B-tree index works well here.")],
            model="claude-sonnet-4-20250514",
            stop_reason="end_turn",
            usage=SimpleNamespace(input_tokens=40, output_tokens=25),
        )

        url = reverse("v1:conversation-messages", kwargs={"conversation_id": self.conversation.id})
        resp = self.client.post(url, {"content": "How do B-tree indexes work?"}, format="json")

        self.assertEqual(resp.status_code, status.HTTP_201_CREATED)
        self.assertEqual(resp.data["data"]["user_message"]["sequence_number"], 1)
        self.assertEqual(resp.data["data"]["assistant_message"]["sequence_number"], 2)
        self.assertEqual(resp.data["data"]["assistant_message"]["status"], "completed")
        self.assertEqual(resp.data["data"]["usage"]["total_tokens"], 65)

        self.conversation.refresh_from_db()
        self.assertEqual(self.conversation.title, "How do B-tree indexes work?")

        usage = UsageRecord.objects.get(user=self.user)
        self.assertEqual(usage.input_tokens, 40)
        self.assertEqual(usage.output_tokens, 25)
        self.assertEqual(usage.status, UsageRecord.Status.SUCCESS)

        summary_resp = self.client.get(reverse("v1:usage-summary"))
        self.assertEqual(summary_resp.status_code, status.HTTP_200_OK)
        self.assertEqual(summary_resp.data["data"]["total_tokens"], 65)

    @patch("apps.ai_providers.providers.anthropic_provider.anthropic.Anthropic")
    def test_streaming_sse_emits_events_headers_and_persists_completed_message(
        self, mock_anthropic_cls
    ):
        mock_stream_mgr = MagicMock()
        mock_stream_mgr.text_stream = iter(["Chunk 1 ", "Chunk 2"])
        mock_stream_mgr.get_final_message.return_value = SimpleNamespace(
            model="claude-sonnet-4-20250514",
            stop_reason="end_turn",
            usage=SimpleNamespace(input_tokens=20, output_tokens=10),
        )
        mock_cm = MagicMock()
        mock_cm.__enter__.return_value = mock_stream_mgr
        mock_cm.__exit__.return_value = False
        mock_anthropic_cls.return_value.messages.stream.return_value = mock_cm

        url = reverse(
            "v1:conversation-messages-stream", kwargs={"conversation_id": self.conversation.id}
        )
        resp = self.client.post(
            url,
            {"content": "Stream test"},
            format="json",
            HTTP_ACCEPT="text/event-stream",
        )

        self.assertEqual(resp.status_code, status.HTTP_200_OK)
        self.assertEqual(resp["Content-Type"], "text/event-stream")
        self.assertEqual(resp["Cache-Control"], "no-cache")
        self.assertEqual(resp["X-Accel-Buffering"], "no")

        frames = _parse_sse_frames(b"".join(resp.streaming_content))
        events = [f["event"] for f in frames]
        self.assertEqual(
            events, ["message.start", "message.delta", "message.delta", "message.completed"]
        )
        self.assertEqual(frames[-1]["data"]["assistant_message"]["content"], "Chunk 1 Chunk 2")

        # Verify Accept: text/event-stream returns JSON error on 400 (never 406)
        bad_resp = self.client.post(
            url,
            {"content": "   "},
            format="json",
            HTTP_ACCEPT="text/event-stream",
        )
        self.assertEqual(bad_resp.status_code, status.HTTP_400_BAD_REQUEST)

        assistant_msg = Message.objects.get(
            conversation=self.conversation, role=Message.Role.ASSISTANT
        )
        self.assertEqual(assistant_msg.status, Message.Status.COMPLETED)
        self.assertEqual(assistant_msg.content, "Chunk 1 Chunk 2")

        usage = UsageRecord.objects.get(message=assistant_msg)
        self.assertEqual(usage.total_tokens, 30)

    @patch("apps.ai_providers.providers.anthropic_provider.anthropic.Anthropic")
    def test_rate_limit_and_timeout_errors_persist_failed_status(self, mock_anthropic_cls):
        mock_anthropic_cls.return_value.messages.create.side_effect = anthropic.RateLimitError(
            message="429",
            response=httpx.Response(
                429, request=httpx.Request("POST", "https://api.anthropic.com")
            ),
            body=None,
        )

        url = reverse("v1:conversation-messages", kwargs={"conversation_id": self.conversation.id})
        resp = self.client.post(url, {"content": "Trigger rate limit"}, format="json")
        self.assertEqual(resp.status_code, status.HTTP_429_TOO_MANY_REQUESTS)
        self.assertEqual(resp.data["error"]["code"], "RATE_LIMIT_EXCEEDED")

        failed_msg = Message.objects.get(
            conversation=self.conversation, role=Message.Role.ASSISTANT
        )
        self.assertEqual(failed_msg.status, Message.Status.FAILED)

        usage = UsageRecord.objects.get(message=failed_msg)
        self.assertEqual(usage.status, UsageRecord.Status.ERROR)

    @patch("apps.ai_providers.providers.anthropic_provider.AnthropicProvider.stream")
    def test_interrupted_stream_is_marked_failed_never_completed(self, mock_stream):
        def failing_stream(_req):
            yield AIStreamChunk(delta_text="Partial answer ", is_final=False)
            raise AIProviderTimeoutError()

        mock_stream.side_effect = failing_stream

        url = reverse(
            "v1:conversation-messages-stream", kwargs={"conversation_id": self.conversation.id}
        )
        resp = self.client.post(url, {"content": "Trigger timeout mid-stream"}, format="json")
        frames = _parse_sse_frames(b"".join(resp.streaming_content))

        self.assertEqual(frames[-1]["event"], "error")
        self.assertEqual(frames[-1]["data"]["code"], "AI_PROVIDER_TIMEOUT")

        assistant_msg = Message.objects.get(
            conversation=self.conversation, role=Message.Role.ASSISTANT
        )
        self.assertEqual(assistant_msg.status, Message.Status.FAILED)
        self.assertEqual(assistant_msg.content, "Partial answer ")

    @patch("apps.ai_providers.providers.anthropic_provider.AnthropicProvider.stream")
    def test_client_cancellation_marks_partial_message_cancelled(self, mock_stream):
        def slow_stream(_req):
            yield AIStreamChunk(delta_text="First part ", is_final=False)
            yield AIStreamChunk(delta_text="Second part", is_final=False)
            yield AIStreamChunk(is_final=True, usage=AIUsage(10, 5))

        mock_stream.side_effect = slow_stream

        gen = StreamingService.stream_new_message(
            user=self.user,
            conversation_id=self.conversation.id,
            content="Cancel me",
        )
        first_frame = next(gen)
        second_frame = next(gen)
        self.assertIn("message.start", first_frame)
        self.assertIn("First part ", second_frame)
        gen.close()  # Simulate client aborting SSE connection

        assistant_msg = Message.objects.get(
            conversation=self.conversation, role=Message.Role.ASSISTANT
        )
        self.assertEqual(assistant_msg.status, Message.Status.CANCELLED)
        self.assertEqual(assistant_msg.content, "First part ")
        usage = UsageRecord.objects.get(message=assistant_msg)
        self.assertEqual(usage.status, UsageRecord.Status.CANCELLED)

    @patch("apps.ai_providers.providers.anthropic_provider.anthropic.Anthropic")
    def test_regenerate_and_edit_message_flows(self, mock_anthropic_cls):
        mock_stream_mgr = MagicMock()
        mock_stream_mgr.text_stream = iter(["Regenerated reply"])
        mock_stream_mgr.get_final_message.return_value = SimpleNamespace(
            model="claude-sonnet-4-20250514",
            stop_reason="end_turn",
            usage=SimpleNamespace(input_tokens=10, output_tokens=4),
        )
        mock_cm = MagicMock()
        mock_cm.__enter__.return_value = mock_stream_mgr
        mock_cm.__exit__.return_value = False
        mock_anthropic_cls.return_value.messages.stream.return_value = mock_cm

        user_msg = Message.objects.create(
            conversation=self.conversation,
            sequence_number=1,
            role=Message.Role.USER,
            content="Original question",
            status=Message.Status.COMPLETED,
        )
        old_assistant = Message.objects.create(
            conversation=self.conversation,
            sequence_number=2,
            role=Message.Role.ASSISTANT,
            content="Old answer",
            status=Message.Status.COMPLETED,
        )

        regen_url = reverse(
            "v1:conversation-messages-regenerate",
            kwargs={"conversation_id": self.conversation.id},
        )
        regen_resp = self.client.post(
            regen_url,
            {"assistant_message_id": str(old_assistant.id)},
            format="json",
        )
        frames = _parse_sse_frames(b"".join(regen_resp.streaming_content))
        self.assertEqual(frames[-1]["event"], "message.completed")
        self.assertFalse(Message.objects.filter(id=old_assistant.id).exists())

        # Edit user message and resend
        mock_stream_mgr.text_stream = iter(["Edited reply"])
        edit_url = reverse(
            "v1:conversation-message-edit",
            kwargs={"conversation_id": self.conversation.id, "message_id": user_msg.id},
        )
        edit_resp = self.client.post(edit_url, {"content": "Updated question"}, format="json")
        edit_frames = _parse_sse_frames(b"".join(edit_resp.streaming_content))
        self.assertEqual(edit_frames[-1]["data"]["assistant_message"]["content"], "Edited reply")

        user_msg.refresh_from_db()
        self.assertEqual(user_msg.content, "Updated question")

    def test_context_management_limits_and_user_isolation(self):
        user_settings = get_or_create_user_settings(self.user)
        user_settings.system_prompt = "Default system instruction"
        user_settings.save()

        # Populate 6 turns
        for idx in range(1, 7):
            role = Message.Role.USER if idx % 2 == 1 else Message.Role.ASSISTANT
            Message.objects.create(
                conversation=self.conversation,
                sequence_number=idx,
                role=role,
                content=f"Turn {idx}",
                status=Message.Status.COMPLETED,
            )

        ai_req = ContextManagementService.build_ai_request(
            conversation=self.conversation,
            user_settings=user_settings,
            max_messages=4,
        )
        # Starts with user turn and obeys max_messages
        self.assertEqual(ai_req.system_prompt, "Default system instruction")
        self.assertEqual(ai_req.messages[0].role, "user")
        self.assertLessEqual(len(ai_req.messages), 4)

        # User isolation: other_user cannot access self.conversation
        self.client.post(
            reverse("v1:auth-login"),
            {"email": "other@example.com", "password": "StrongPassword123!"},
            format="json",
        )
        resp = self.client.get(
            reverse("v1:conversation-messages", kwargs={"conversation_id": self.conversation.id})
        )
        self.assertEqual(resp.status_code, status.HTTP_404_NOT_FOUND)
