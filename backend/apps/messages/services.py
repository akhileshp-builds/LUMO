"""Synchronous chat orchestration and message persistence services."""

import time

from django.db import transaction
from django.db.models import Max
from django.utils import timezone

from apps.ai_providers.exceptions import AIProviderError
from apps.ai_providers.registry import ProviderRegistry, get_provider_registry
from apps.common.exceptions import AppException, ResourceNotFoundError
from apps.conversations.models import Conversation
from apps.conversations.selectors import get_user_conversation
from apps.conversations.title_generator import generate_conversation_title
from apps.messages.context_service import ContextManagementService
from apps.messages.models import Message
from apps.usage.models import UsageRecord
from apps.usage.services import enforce_daily_usage_quota, record_usage
from apps.users.services import get_or_create_user_settings


def _next_sequence_number(conversation: Conversation) -> int:
    """Compute next monotonic sequence_number inside a locked conversation transaction."""
    max_seq = (
        Message.objects.filter(conversation=conversation).aggregate(max_seq=Max("sequence_number"))[
            "max_seq"
        ]
        or 0
    )
    return max_seq + 1


def _lock_user_conversation(*, user, conversation_id) -> Conversation:
    """Acquire an exclusive row lock on an active user-owned conversation."""
    conversation = (
        Conversation.objects.select_for_update()
        .filter(id=conversation_id, user=user, deleted_at__isnull=True)
        .first()
    )
    if conversation is None:
        raise ResourceNotFoundError(message="Conversation not found.")
    return conversation


def _create_assistant_placeholder(
    *,
    conversation: Conversation,
    sequence_number: int,
    assistant_status: str,
) -> Message:
    """Create the pending/streaming assistant message placeholder for a turn."""
    return Message.objects.create(
        conversation=conversation,
        sequence_number=sequence_number,
        role=Message.Role.ASSISTANT,
        content="",
        model=conversation.model,
        status=assistant_status,
    )


class ChatService:
    """Coordinates conversation locking, message persistence, AI calls, and usage logging."""

    @staticmethod
    @transaction.atomic
    def prepare_new_turn(
        *,
        user,
        conversation_id,
        content: str,
        assistant_status: str = Message.Status.PENDING,
    ) -> tuple[Conversation, Message, Message]:
        """Persist a user message and an assistant placeholder atomically."""
        conversation = _lock_user_conversation(user=user, conversation_id=conversation_id)
        next_seq = _next_sequence_number(conversation)
        now = timezone.now()

        user_message = Message.objects.create(
            conversation=conversation,
            sequence_number=next_seq,
            role=Message.Role.USER,
            content=content,
            status=Message.Status.COMPLETED,
        )
        assistant_message = _create_assistant_placeholder(
            conversation=conversation,
            sequence_number=next_seq + 1,
            assistant_status=assistant_status,
        )

        update_fields = ["last_message_at", "updated_at"]
        conversation.last_message_at = now
        if conversation.title == "New Chat":
            conversation.title = generate_conversation_title(content)
            update_fields.append("title")
        conversation.save(update_fields=update_fields)

        return conversation, user_message, assistant_message

    @staticmethod
    @transaction.atomic
    def prepare_regenerate(
        *,
        user,
        conversation_id,
        assistant_message_id=None,
        assistant_status: str = Message.Status.STREAMING,
    ) -> tuple[Conversation, Message, Message]:
        """Remove trailing assistant turn(s) after target user message and create placeholder."""
        conversation = _lock_user_conversation(user=user, conversation_id=conversation_id)

        if assistant_message_id:
            target_assistant = Message.objects.filter(
                id=assistant_message_id,
                conversation=conversation,
                role=Message.Role.ASSISTANT,
            ).first()
            if target_assistant is None:
                raise ResourceNotFoundError(message="Assistant message not found.")
            target_user = (
                Message.objects.filter(
                    conversation=conversation,
                    role=Message.Role.USER,
                    sequence_number__lt=target_assistant.sequence_number,
                )
                .order_by("-sequence_number")
                .first()
            )
        else:
            target_user = (
                Message.objects.filter(conversation=conversation, role=Message.Role.USER)
                .order_by("-sequence_number")
                .first()
            )

        if target_user is None:
            raise AppException(message="No user prompt found to regenerate.")

        Message.objects.filter(
            conversation=conversation,
            sequence_number__gt=target_user.sequence_number,
        ).delete()

        assistant_message = _create_assistant_placeholder(
            conversation=conversation,
            sequence_number=_next_sequence_number(conversation),
            assistant_status=assistant_status,
        )
        return conversation, target_user, assistant_message

    @staticmethod
    @transaction.atomic
    def prepare_edit_and_resend(
        *,
        user,
        conversation_id,
        message_id,
        new_content: str,
        assistant_status: str = Message.Status.STREAMING,
    ) -> tuple[Conversation, Message, Message]:
        """Update a user message, discard subsequent turns, and create assistant placeholder."""
        conversation = _lock_user_conversation(user=user, conversation_id=conversation_id)

        user_message = Message.objects.filter(
            id=message_id,
            conversation=conversation,
            role=Message.Role.USER,
        ).first()
        if user_message is None:
            raise ResourceNotFoundError(message="User message not found.")

        user_message.content = new_content
        user_message.status = Message.Status.COMPLETED
        user_message.save(update_fields=["content", "status", "updated_at"])

        Message.objects.filter(
            conversation=conversation,
            sequence_number__gt=user_message.sequence_number,
        ).delete()

        assistant_message = _create_assistant_placeholder(
            conversation=conversation,
            sequence_number=_next_sequence_number(conversation),
            assistant_status=assistant_status,
        )
        return conversation, user_message, assistant_message

    @staticmethod
    def send_message_sync(
        *,
        user,
        conversation_id,
        content: str,
        registry: ProviderRegistry | None = None,
    ) -> tuple[Message, Message, UsageRecord]:
        """Send a user message synchronously and persist the assistant response & usage."""
        # Verify ownership and daily usage quota before creating locked transaction
        get_user_conversation(user=user, conversation_id=conversation_id)
        enforce_daily_usage_quota(user)
        conversation, user_message, assistant_message = ChatService.prepare_new_turn(
            user=user,
            conversation_id=conversation_id,
            content=content,
            assistant_status=Message.Status.PENDING,
        )

        user_settings = get_or_create_user_settings(user)
        provider_registry = registry or get_provider_registry()
        ai_request = ContextManagementService.build_ai_request(
            conversation=conversation,
            user_settings=user_settings,
        )
        provider = provider_registry.get_provider_for_model(ai_request.model)

        started = time.monotonic()
        try:
            ai_response = provider.generate(ai_request)
        except AIProviderError as exc:
            latency_ms = int((time.monotonic() - started) * 1000)
            assistant_message.status = Message.Status.FAILED
            assistant_message.metadata = {"error_code": exc.code}
            assistant_message.save(update_fields=["status", "metadata", "updated_at"])

            record_usage(
                user=user,
                conversation=conversation,
                message=assistant_message,
                provider=provider.provider_name,
                model=ai_request.model,
                latency_ms=latency_ms,
                status=UsageRecord.Status.ERROR,
            )
            raise

        assistant_message.content = ai_response.content
        assistant_message.model = ai_response.model
        assistant_message.status = Message.Status.COMPLETED
        assistant_message.metadata = {"stop_reason": ai_response.stop_reason}
        assistant_message.save(
            update_fields=["content", "model", "status", "metadata", "updated_at"]
        )

        conversation.last_message_at = timezone.now()
        conversation.save(update_fields=["last_message_at", "updated_at"])

        usage_record = record_usage(
            user=user,
            conversation=conversation,
            message=assistant_message,
            provider=ai_response.provider,
            model=ai_response.model,
            input_tokens=ai_response.usage.input_tokens,
            output_tokens=ai_response.usage.output_tokens,
            latency_ms=ai_response.latency_ms,
            status=UsageRecord.Status.SUCCESS,
        )
        return user_message, assistant_message, usage_record
