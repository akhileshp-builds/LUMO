"""Conversation domain services."""

from django.db import transaction

from apps.conversations.models import Conversation
from apps.conversations.selectors import get_user_conversation
from apps.users.services import get_or_create_user_settings


@transaction.atomic
def create_conversation(
    *,
    user,
    title: str = "New Chat",
    model: str | None = None,
    system_prompt_override: str | None = None,
) -> Conversation:
    """Create a new conversation inheriting model defaults from UserSettings."""
    user_settings = get_or_create_user_settings(user)
    resolved_model = model or user_settings.preferred_model

    return Conversation.objects.create(
        user=user,
        title=title.strip() or "New Chat",
        model=resolved_model,
        system_prompt_override=system_prompt_override,
    )


@transaction.atomic
def update_conversation(*, user, conversation_id, **validated_data) -> Conversation:
    """Update mutable properties of a user-owned conversation."""
    conversation = get_user_conversation(user=user, conversation_id=conversation_id)
    update_fields = []
    for field, value in validated_data.items():
        setattr(conversation, field, value)
        update_fields.append(field)

    if update_fields:
        update_fields.append("updated_at")
        conversation.save(update_fields=update_fields)

    return conversation


@transaction.atomic
def delete_conversation(*, user, conversation_id) -> None:
    """Delete a user-owned conversation (cascade messages; set null on usage_records)."""
    conversation = get_user_conversation(user=user, conversation_id=conversation_id)
    conversation.delete()
