"""Read-only selectors for user-scoped conversation messages."""

from apps.conversations.selectors import get_user_conversation
from apps.messages.models import Message


def list_conversation_messages(*, user, conversation_id):
    """Return ordered messages for a conversation strictly owned by user."""
    conversation = get_user_conversation(user=user, conversation_id=conversation_id)
    return Message.objects.filter(conversation=conversation).order_by("sequence_number")
