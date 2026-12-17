"""Read-only selectors for user-scoped Conversation queries."""

from django.db.models import F

from apps.common.exceptions import ResourceNotFoundError
from apps.conversations.models import Conversation


def list_user_conversations(*, user, search: str = "", archived: str = "false"):
    """Return user's conversations filtered by archive state and optional title search."""
    queryset = Conversation.objects.filter(
        user=user,
        deleted_at__isnull=True,
    )

    normalized_archived = str(archived).strip().lower()
    if normalized_archived in ("1", "true", "yes"):
        queryset = queryset.filter(is_archived=True)
    elif normalized_archived != "all":
        queryset = queryset.filter(is_archived=False)

    if search:
        queryset = queryset.filter(title__icontains=search.strip())

    return queryset.order_by(
        "-is_pinned",
        F("last_message_at").desc(nulls_last=True),
        "-created_at",
    )


def get_user_conversation(*, user, conversation_id) -> Conversation:
    """Return a single conversation owned by user or raise ResourceNotFoundError."""
    conversation = Conversation.objects.filter(
        id=conversation_id,
        user=user,
        deleted_at__isnull=True,
    ).first()
    if conversation is None:
        raise ResourceNotFoundError(message="Conversation not found.")
    return conversation
