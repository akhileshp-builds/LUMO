"""Integration tests for conversation creation, history, actions, and cross-user isolation."""

from types import SimpleNamespace
from unittest.mock import patch

from django.test import override_settings
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from apps.conversations.models import Conversation
from apps.conversations.title_generator import generate_conversation_title
from apps.messages.models import Message
from apps.usage.models import UsageRecord
from apps.users.models import CustomUser


@override_settings(
    DEFAULT_AI_MODEL="claude-sonnet-4-20250514",
    ANTHROPIC_API_KEY="sk-ant-test-key",
    ANTHROPIC_MODEL="claude-sonnet-4-20250514",
)
class ConversationHistoryTests(APITestCase):
    """Verify full lifecycle of persistent conversation history and security isolation."""

    def setUp(self):
        self.user = CustomUser.objects.create_user(
            email="history@example.com",
            password="StrongPassword123!",
            full_name="History User",
        )
        self.other_user = CustomUser.objects.create_user(
            email="intruder@example.com",
            password="StrongPassword123!",
            full_name="Other User",
        )
        self.list_create_url = reverse("v1:conversation-list-create")
        self.client.post(
            reverse("v1:auth-login"),
            {"email": "history@example.com", "password": "StrongPassword123!"},
            format="json",
        )

    def test_configurable_title_generation_without_ai_calls(self):
        title = generate_conversation_title("# PostgreSQL Indexing Strategy\nMore details here")
        self.assertEqual(title, "PostgreSQL Indexing Strategy")

        long_title = generate_conversation_title(
            "Explain how to structure composite indexes for "
            "multi-tenant SaaS databases in PostgreSQL"
        )
        self.assertTrue(long_title.endswith("..."))
        self.assertLessEqual(len(long_title), 63)

        with override_settings(CONVERSATION_TITLE_STRATEGY="static"):
            self.assertEqual(generate_conversation_title("Anything here"), "New Chat")

    @patch("apps.ai_providers.providers.anthropic_provider.anthropic.Anthropic")
    def test_conversation_creation_persistence_and_continuation(self, mock_anthropic_cls):
        mock_anthropic_cls.return_value.messages.create.side_effect = [
            SimpleNamespace(
                content=[SimpleNamespace(type="text", text="Initial reply")],
                model="claude-sonnet-4-20250514",
                stop_reason="end_turn",
                usage=SimpleNamespace(input_tokens=10, output_tokens=5),
            ),
            SimpleNamespace(
                content=[SimpleNamespace(type="text", text="Follow-up reply")],
                model="claude-sonnet-4-20250514",
                stop_reason="end_turn",
                usage=SimpleNamespace(input_tokens=20, output_tokens=8),
            ),
        ]

        create_resp = self.client.post(self.list_create_url, {}, format="json")
        self.assertEqual(create_resp.status_code, status.HTTP_201_CREATED)
        conv_id = create_resp.data["data"]["id"]
        self.assertEqual(create_resp.data["data"]["title"], "New Chat")

        messages_url = reverse("v1:conversation-messages", kwargs={"conversation_id": conv_id})
        turn1 = self.client.post(
            messages_url, {"content": "# Design PostgreSQL Schema"}, format="json"
        )
        self.assertEqual(turn1.status_code, status.HTTP_201_CREATED)
        self.assertEqual(turn1.data["data"]["conversation_title"], "Design PostgreSQL Schema")

        # Continue conversation with turn 2
        turn2 = self.client.post(messages_url, {"content": "Add indexes too"}, format="json")
        self.assertEqual(turn2.status_code, status.HTTP_201_CREATED)

        # Confirm full conversation history persisted in sequence
        history_resp = self.client.get(messages_url)
        self.assertEqual(history_resp.status_code, status.HTTP_200_OK)
        msgs = history_resp.data["data"]
        self.assertEqual([m["sequence_number"] for m in msgs], [1, 2, 3, 4])
        self.assertEqual(
            [m["content"] for m in msgs],
            [
                "# Design PostgreSQL Schema",
                "Initial reply",
                "Add indexes too",
                "Follow-up reply",
            ],
        )

        # Second Claude call received prior conversation turns
        second_call_msgs = mock_anthropic_cls.return_value.messages.create.call_args_list[1].kwargs[
            "messages"
        ]
        self.assertEqual(len(second_call_msgs), 3)

    def test_history_pagination_and_search(self):
        for i in range(1, 6):
            Conversation.objects.create(
                user=self.user,
                title=f"Architecture Topic {i}" if i <= 3 else f"Frontend Guide {i}",
            )

        page1 = self.client.get(self.list_create_url, {"page": 1, "page_size": 2})
        self.assertEqual(page1.status_code, status.HTTP_200_OK)
        self.assertEqual(len(page1.data["data"]), 2)
        self.assertEqual(page1.data["meta"]["pagination"]["count"], 5)
        self.assertEqual(page1.data["meta"]["pagination"]["total_pages"], 3)
        self.assertIsNotNone(page1.data["meta"]["pagination"]["next"])

        page3 = self.client.get(self.list_create_url, {"page": 3, "page_size": 2})
        self.assertEqual(len(page3.data["data"]), 1)
        self.assertIsNone(page3.data["meta"]["pagination"]["next"])

        search_resp = self.client.get(self.list_create_url, {"search": "frontend"})
        self.assertEqual(search_resp.status_code, status.HTTP_200_OK)
        self.assertEqual(len(search_resp.data["data"]), 2)

    def test_rename_archive_restore_and_delete_preserves_usage(self):
        conv = Conversation.objects.create(user=self.user, title="Original Name")
        msg = Message.objects.create(
            conversation=conv,
            sequence_number=1,
            role=Message.Role.USER,
            content="Hello",
            status=Message.Status.COMPLETED,
        )
        usage = UsageRecord.objects.create(
            user=self.user,
            conversation=conv,
            message=msg,
            provider=UsageRecord.Provider.ANTHROPIC,
            model="claude-sonnet-4-20250514",
            input_tokens=10,
            output_tokens=5,
            total_tokens=15,
        )

        detail_url = reverse("v1:conversation-detail", kwargs={"conversation_id": conv.id})

        # Rename
        rename_resp = self.client.patch(detail_url, {"title": "Renamed Chat"}, format="json")
        self.assertEqual(rename_resp.status_code, status.HTTP_200_OK)
        self.assertEqual(rename_resp.data["data"]["title"], "Renamed Chat")

        # Blank title rejected
        blank_resp = self.client.patch(detail_url, {"title": "   "}, format="json")
        self.assertEqual(blank_resp.status_code, status.HTTP_400_BAD_REQUEST)

        # Archive
        archive_resp = self.client.patch(detail_url, {"is_archived": True}, format="json")
        self.assertEqual(archive_resp.status_code, status.HTTP_200_OK)
        self.assertTrue(archive_resp.data["data"]["is_archived"])

        active_list = self.client.get(self.list_create_url, {"archived": "false"})
        self.assertEqual(len(active_list.data["data"]), 0)
        archived_list = self.client.get(self.list_create_url, {"archived": "true"})
        self.assertEqual(len(archived_list.data["data"]), 1)

        # Restore
        restore_resp = self.client.patch(detail_url, {"is_archived": False}, format="json")
        self.assertEqual(restore_resp.status_code, status.HTTP_200_OK)
        self.assertFalse(restore_resp.data["data"]["is_archived"])

        # Delete cascades messages but preserves UsageRecord with SET NULL
        del_resp = self.client.delete(detail_url)
        self.assertEqual(del_resp.status_code, status.HTTP_200_OK)
        self.assertFalse(Conversation.objects.filter(id=conv.id).exists())
        self.assertFalse(Message.objects.filter(id=msg.id).exists())
        usage.refresh_from_db()
        self.assertIsNone(usage.conversation)
        self.assertIsNone(usage.message)

    def test_cross_user_access_prevented_across_all_history_endpoints(self):
        owned_conv = Conversation.objects.create(user=self.user, title="Private Thread")
        owned_msg = Message.objects.create(
            conversation=owned_conv,
            sequence_number=1,
            role=Message.Role.USER,
            content="Secret",
            status=Message.Status.COMPLETED,
        )

        # Authenticate as other_user
        self.client.post(
            reverse("v1:auth-login"),
            {"email": "intruder@example.com", "password": "StrongPassword123!"},
            format="json",
        )

        # List excludes user's conversations
        list_resp = self.client.get(self.list_create_url, {"archived": "all"})
        self.assertEqual(len(list_resp.data["data"]), 0)

        detail_url = reverse("v1:conversation-detail", kwargs={"conversation_id": owned_conv.id})
        self.assertEqual(self.client.get(detail_url).status_code, status.HTTP_404_NOT_FOUND)
        self.assertEqual(
            self.client.patch(detail_url, {"title": "Hijacked"}, format="json").status_code,
            status.HTTP_404_NOT_FOUND,
        )
        self.assertEqual(self.client.delete(detail_url).status_code, status.HTTP_404_NOT_FOUND)

        msgs_url = reverse("v1:conversation-messages", kwargs={"conversation_id": owned_conv.id})
        self.assertEqual(self.client.get(msgs_url).status_code, status.HTTP_404_NOT_FOUND)
        self.assertEqual(
            self.client.post(msgs_url, {"content": "Inject"}, format="json").status_code,
            status.HTTP_404_NOT_FOUND,
        )

        stream_url = reverse(
            "v1:conversation-messages-stream", kwargs={"conversation_id": owned_conv.id}
        )
        self.assertEqual(
            self.client.post(stream_url, {"content": "Inject"}, format="json").status_code,
            status.HTTP_404_NOT_FOUND,
        )

        edit_url = reverse(
            "v1:conversation-message-edit",
            kwargs={"conversation_id": owned_conv.id, "message_id": owned_msg.id},
        )
        self.assertEqual(
            self.client.post(edit_url, {"content": "Edit"}, format="json").status_code,
            status.HTTP_404_NOT_FOUND,
        )

        owned_conv.refresh_from_db()
        self.assertEqual(owned_conv.title, "Private Thread")
