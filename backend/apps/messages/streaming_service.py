"""Server-Sent Events streaming orchestration with cancellation and failure safety."""

import json
import logging
import time
from collections.abc import Iterator

from django.core.serializers.json import DjangoJSONEncoder
from django.utils import timezone

from apps.ai_providers.exceptions import AIProviderError
from apps.ai_providers.registry import ProviderRegistry, get_provider_registry
from apps.conversations.models import Conversation
from apps.messages.context_service import ContextManagementService
from apps.messages.models import Message
from apps.messages.serializers import MessageSerializer
from apps.messages.services import ChatService
from apps.usage.models import UsageRecord
from apps.usage.services import enforce_daily_usage_quota, record_usage
from apps.users.services import get_or_create_user_settings

logger = logging.getLogger(__name__)


def format_sse_event(event: str, data: dict) -> str:
    """Format a single Server-Sent Event frame."""
    return f"event: {event}\ndata: {json.dumps(data, cls=DjangoJSONEncoder)}\n\n"


class StreamingService:
    """Handles SSE streaming lifecycle, persistence, cancellation, and usage accounting."""

    @staticmethod
    def _stream_prepared_turn(
        *,
        user,
        conversation: Conversation,
        user_message: Message,
        assistant_message: Message,
        registry: ProviderRegistry | None = None,
    ) -> Iterator[str]:
        user_settings = get_or_create_user_settings(user)
        provider_registry = registry or get_provider_registry()
        ai_request = ContextManagementService.build_ai_request(
            conversation=conversation,
            user_settings=user_settings,
        )

        yield format_sse_event(
            "message.start",
            {
                "user_message_id": str(user_message.id),
                "assistant_message_id": str(assistant_message.id),
                "conversation_title": conversation.title,
                "model": ai_request.model,
                "sequence_number": assistant_message.sequence_number,
                "user_message": MessageSerializer(user_message).data,
            },
        )

        try:
            provider = provider_registry.get_provider_for_model(ai_request.model)
        except AIProviderError as exc:
            assistant_message.status = Message.Status.FAILED
            assistant_message.metadata = {"error_code": exc.code}
            assistant_message.save(update_fields=["status", "metadata", "updated_at"])
            yield format_sse_event(
                "error",
                {
                    "code": exc.code,
                    "message": exc.message,
                    "assistant_message_id": str(assistant_message.id),
                },
            )
            return

        accumulated_parts: list[str] = []
        started = time.monotonic()
        stream_iter = None
        completed_cleanly = False

        try:
            stream_iter = provider.stream(ai_request)
            for chunk in stream_iter:
                if chunk.delta_text:
                    accumulated_parts.append(chunk.delta_text)
                    yield format_sse_event("message.delta", {"delta": chunk.delta_text})

                if chunk.is_final:
                    latency_ms = int((time.monotonic() - started) * 1000)
                    final_content = "".join(accumulated_parts)
                    final_model = chunk.model or ai_request.model

                    assistant_message.content = final_content
                    assistant_message.model = final_model
                    assistant_message.status = Message.Status.COMPLETED
                    assistant_message.metadata = {"stop_reason": chunk.stop_reason}
                    assistant_message.save(
                        update_fields=["content", "model", "status", "metadata", "updated_at"]
                    )

                    conversation.last_message_at = timezone.now()
                    conversation.save(update_fields=["last_message_at", "updated_at"])

                    input_tokens = chunk.usage.input_tokens if chunk.usage else 0
                    output_tokens = chunk.usage.output_tokens if chunk.usage else 0
                    usage_record = record_usage(
                        user=user,
                        conversation=conversation,
                        message=assistant_message,
                        provider=provider.provider_name,
                        model=final_model,
                        input_tokens=input_tokens,
                        output_tokens=output_tokens,
                        latency_ms=latency_ms,
                        status=UsageRecord.Status.SUCCESS,
                    )

                    completed_cleanly = True
                    yield format_sse_event(
                        "message.completed",
                        {
                            "assistant_message_id": str(assistant_message.id),
                            "assistant_message": MessageSerializer(assistant_message).data,
                            "status": assistant_message.status,
                            "stop_reason": chunk.stop_reason,
                            "usage": {
                                "input_tokens": usage_record.input_tokens,
                                "output_tokens": usage_record.output_tokens,
                                "total_tokens": usage_record.total_tokens,
                            },
                        },
                    )

            # Guard against upstream stream ending without a final completion event.
            if not completed_cleanly:
                yield StreamingService._finalize_terminated_stream(
                    user=user,
                    conversation=conversation,
                    assistant_message=assistant_message,
                    provider_name=provider.provider_name,
                    model=ai_request.model,
                    accumulated_parts=accumulated_parts,
                    started=started,
                    message_status=Message.Status.FAILED,
                    usage_status=UsageRecord.Status.ERROR,
                    metadata={"error_code": "STREAM_INTERRUPTED"},
                    error_code="STREAM_INTERRUPTED",
                    error_message="The AI stream ended unexpectedly before completion.",
                )

        except GeneratorExit:
            # Client cancelled / closed SSE connection: never mark partial output as completed.
            if stream_iter is not None and hasattr(stream_iter, "close"):
                stream_iter.close()
            StreamingService._finalize_terminated_stream(
                user=user,
                conversation=conversation,
                assistant_message=assistant_message,
                provider_name=provider.provider_name,
                model=ai_request.model,
                accumulated_parts=accumulated_parts,
                started=started,
                message_status=Message.Status.CANCELLED,
                usage_status=UsageRecord.Status.CANCELLED,
                metadata={"stop_reason": "cancelled"},
            )
            raise

        except AIProviderError as exc:
            yield StreamingService._finalize_terminated_stream(
                user=user,
                conversation=conversation,
                assistant_message=assistant_message,
                provider_name=provider.provider_name,
                model=ai_request.model,
                accumulated_parts=accumulated_parts,
                started=started,
                message_status=Message.Status.FAILED,
                usage_status=UsageRecord.Status.ERROR,
                metadata={"error_code": exc.code},
                error_code=exc.code,
                error_message=exc.message,
            )

        except Exception:
            logger.exception("Unexpected failure while streaming assistant response")
            yield StreamingService._finalize_terminated_stream(
                user=user,
                conversation=conversation,
                assistant_message=assistant_message,
                provider_name=provider.provider_name,
                model=ai_request.model,
                accumulated_parts=accumulated_parts,
                started=started,
                message_status=Message.Status.FAILED,
                usage_status=UsageRecord.Status.ERROR,
                metadata={"error_code": "INTERNAL_SERVER_ERROR"},
                error_code="INTERNAL_SERVER_ERROR",
                error_message="An unexpected error occurred while generating the response.",
            )

    @staticmethod
    def _finalize_terminated_stream(
        *,
        user,
        conversation: Conversation,
        assistant_message: Message,
        provider_name: str,
        model: str,
        accumulated_parts: list[str],
        started: float,
        message_status: str,
        usage_status: str,
        metadata: dict,
        error_code: str | None = None,
        error_message: str | None = None,
    ) -> str:
        """Persist non-completed stream outcome, log usage record, and format error SSE frame."""
        latency_ms = int((time.monotonic() - started) * 1000)
        assistant_message.content = "".join(accumulated_parts)
        assistant_message.status = message_status
        assistant_message.metadata = metadata
        assistant_message.save(update_fields=["content", "status", "metadata", "updated_at"])
        record_usage(
            user=user,
            conversation=conversation,
            message=assistant_message,
            provider=provider_name,
            model=model,
            latency_ms=latency_ms,
            status=usage_status,
        )
        if error_code and error_message:
            return format_sse_event(
                "error",
                {
                    "code": error_code,
                    "message": error_message,
                    "assistant_message_id": str(assistant_message.id),
                },
            )
        return ""

    @staticmethod
    def stream_new_message(
        *,
        user,
        conversation_id,
        content: str,
        registry: ProviderRegistry | None = None,
    ) -> Iterator[str]:
        """Persist new user message and return SSE event iterator."""
        enforce_daily_usage_quota(user)
        conversation, user_message, assistant_message = ChatService.prepare_new_turn(
            user=user,
            conversation_id=conversation_id,
            content=content,
            assistant_status=Message.Status.STREAMING,
        )
        return StreamingService._stream_prepared_turn(
            user=user,
            conversation=conversation,
            user_message=user_message,
            assistant_message=assistant_message,
            registry=registry,
        )

    @staticmethod
    def stream_regenerate(
        *,
        user,
        conversation_id,
        assistant_message_id=None,
        registry: ProviderRegistry | None = None,
    ) -> Iterator[str]:
        """Prepare regeneration turn and return SSE event iterator."""
        enforce_daily_usage_quota(user)
        conversation, user_message, assistant_message = ChatService.prepare_regenerate(
            user=user,
            conversation_id=conversation_id,
            assistant_message_id=assistant_message_id,
            assistant_status=Message.Status.STREAMING,
        )
        return StreamingService._stream_prepared_turn(
            user=user,
            conversation=conversation,
            user_message=user_message,
            assistant_message=assistant_message,
            registry=registry,
        )

    @staticmethod
    def stream_edit_and_resend(
        *,
        user,
        conversation_id,
        message_id,
        new_content: str,
        registry: ProviderRegistry | None = None,
    ) -> Iterator[str]:
        """Edit user message, truncate subsequent turns, and return SSE event iterator."""
        enforce_daily_usage_quota(user)
        conversation, user_message, assistant_message = ChatService.prepare_edit_and_resend(
            user=user,
            conversation_id=conversation_id,
            message_id=message_id,
            new_content=new_content,
            assistant_status=Message.Status.STREAMING,
        )
        return StreamingService._stream_prepared_turn(
            user=user,
            conversation=conversation,
            user_message=user_message,
            assistant_message=assistant_message,
            registry=registry,
        )
