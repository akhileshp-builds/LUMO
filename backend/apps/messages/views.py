"""API views for listing, sending, streaming, editing, and regenerating messages."""

import json

from django.http import StreamingHttpResponse
from drf_spectacular.utils import extend_schema
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.renderers import BaseRenderer, JSONRenderer
from rest_framework.views import APIView

from apps.common.pagination import StandardPagePagination
from apps.common.permissions import IsActiveAccount
from apps.common.responses import success_response
from apps.messages.selectors import list_conversation_messages
from apps.messages.serializers import (
    EditMessageSerializer,
    MessageSerializer,
    RegenerateMessageSerializer,
    SendMessageSerializer,
)
from apps.messages.services import ChatService
from apps.messages.streaming_service import StreamingService


class EventStreamRenderer(BaseRenderer):
    """Allow DRF content negotiation for Accept: text/event-stream requests."""

    media_type = "text/event-stream"
    format = "event-stream"
    charset = "utf-8"

    def render(self, data, accepted_media_type=None, renderer_context=None):
        """Serialize error or dict responses as JSON if an error occurs before streaming."""
        if data is None:
            return b""
        if isinstance(data, (bytes, bytearray)):
            return bytes(data)
        if isinstance(data, str):
            return data.encode(self.charset)
        return json.dumps(data).encode(self.charset)


def _build_sse_response(event_iterator) -> StreamingHttpResponse:
    """Wrap an SSE iterator in a properly configured StreamingHttpResponse."""
    response = StreamingHttpResponse(
        streaming_content=event_iterator,
        content_type="text/event-stream",
    )
    response["Cache-Control"] = "no-cache"
    response["X-Accel-Buffering"] = "no"
    return response


class MessagePagination(StandardPagePagination):
    """Pagination defaults tailored for chronological message history."""

    page_size = 50


class MessageListCreateView(APIView):
    """List conversation messages (paginated) or send a message synchronously."""

    permission_classes = [IsAuthenticated, IsActiveAccount]

    def get_throttles(self):
        if getattr(self.request, "method", None) == "POST":
            self.throttle_scope = "chat_generation"
        else:
            self.throttle_scope = None
        return super().get_throttles()

    @extend_schema(summary="List messages in conversation", tags=["Messages"])
    def get(self, request, conversation_id):
        messages = list_conversation_messages(
            user=request.user,
            conversation_id=conversation_id,
        )
        paginator = MessagePagination()
        page = paginator.paginate_queryset(messages, request, view=self)
        serializer = MessageSerializer(page, many=True)
        return paginator.get_paginated_response(serializer.data)

    @extend_schema(
        summary="Send message (non-streaming)",
        request=SendMessageSerializer,
        tags=["Messages"],
    )
    def post(self, request, conversation_id):
        serializer = SendMessageSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        user_msg, assistant_msg, usage_record = ChatService.send_message_sync(
            user=request.user,
            conversation_id=conversation_id,
            content=serializer.validated_data["content"],
        )
        return success_response(
            data={
                "user_message": MessageSerializer(user_msg).data,
                "assistant_message": MessageSerializer(assistant_msg).data,
                "conversation_title": user_msg.conversation.title,
                "usage": {
                    "input_tokens": usage_record.input_tokens,
                    "output_tokens": usage_record.output_tokens,
                    "total_tokens": usage_record.total_tokens,
                },
            },
            request=request,
            status_code=status.HTTP_201_CREATED,
        )


class StreamMessageView(APIView):
    """Send a user message and stream the assistant response via Server-Sent Events."""

    permission_classes = [IsAuthenticated, IsActiveAccount]
    renderer_classes = [JSONRenderer, EventStreamRenderer]
    throttle_scope = "chat_generation"

    @extend_schema(
        summary="Send message and stream SSE response",
        request=SendMessageSerializer,
        tags=["Messages"],
    )
    def post(self, request, conversation_id):
        serializer = SendMessageSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        iterator = StreamingService.stream_new_message(
            user=request.user,
            conversation_id=conversation_id,
            content=serializer.validated_data["content"],
        )
        return _build_sse_response(iterator)


class RegenerateMessageStreamView(APIView):
    """Regenerate the assistant response via Server-Sent Events."""

    permission_classes = [IsAuthenticated, IsActiveAccount]
    renderer_classes = [JSONRenderer, EventStreamRenderer]
    throttle_scope = "chat_generation"

    @extend_schema(
        summary="Regenerate assistant response (SSE)",
        request=RegenerateMessageSerializer,
        tags=["Messages"],
    )
    def post(self, request, conversation_id):
        serializer = RegenerateMessageSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        iterator = StreamingService.stream_regenerate(
            user=request.user,
            conversation_id=conversation_id,
            assistant_message_id=serializer.validated_data.get("assistant_message_id"),
        )
        return _build_sse_response(iterator)


class EditMessageStreamView(APIView):
    """Edit a user message, discard subsequent turns, and stream a fresh response."""

    permission_classes = [IsAuthenticated, IsActiveAccount]
    renderer_classes = [JSONRenderer, EventStreamRenderer]
    throttle_scope = "chat_generation"

    @extend_schema(
        summary="Edit user message and stream new response (SSE)",
        request=EditMessageSerializer,
        tags=["Messages"],
    )
    def post(self, request, conversation_id, message_id):
        serializer = EditMessageSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        iterator = StreamingService.stream_edit_and_resend(
            user=request.user,
            conversation_id=conversation_id,
            message_id=message_id,
            new_content=serializer.validated_data["content"],
        )
        return _build_sse_response(iterator)
