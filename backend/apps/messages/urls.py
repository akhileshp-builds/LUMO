"""URL routing for Message endpoints nested under conversations."""

from django.urls import path

from apps.messages.views import (
    EditMessageStreamView,
    MessageListCreateView,
    RegenerateMessageStreamView,
    StreamMessageView,
)

urlpatterns = [
    path(
        "<uuid:conversation_id>/messages/",
        MessageListCreateView.as_view(),
        name="conversation-messages",
    ),
    path(
        "<uuid:conversation_id>/messages/stream/",
        StreamMessageView.as_view(),
        name="conversation-messages-stream",
    ),
    path(
        "<uuid:conversation_id>/messages/regenerate/",
        RegenerateMessageStreamView.as_view(),
        name="conversation-messages-regenerate",
    ),
    path(
        "<uuid:conversation_id>/messages/<uuid:message_id>/edit/",
        EditMessageStreamView.as_view(),
        name="conversation-message-edit",
    ),
]
