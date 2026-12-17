"""Conversation context assembly and history window management."""

from django.conf import settings

from apps.ai_providers.dto import AIMessage, AIRequest
from apps.conversations.models import Conversation
from apps.messages.models import Message
from apps.users.models import UserSettings


class ContextManagementService:
    """Builds bounded, properly ordered AIRequest objects from conversation history."""

    @staticmethod
    def resolve_system_prompt(
        *, conversation: Conversation, user_settings: UserSettings
    ) -> str | None:
        """Select conversation-level system prompt override or fall back to user default."""
        override = (conversation.system_prompt_override or "").strip()
        if override:
            return override
        default_prompt = (user_settings.system_prompt or "").strip()
        return default_prompt or None

    @staticmethod
    def build_ai_request(
        *,
        conversation: Conversation,
        user_settings: UserSettings,
        max_messages: int | None = None,
        max_chars: int | None = None,
    ) -> AIRequest:
        """Load ordered completed turns, enforce limits, and construct AIRequest."""
        msg_limit = max_messages or int(getattr(settings, "CHAT_MAX_CONTEXT_MESSAGES", 40))
        char_limit = max_chars or int(getattr(settings, "CHAT_MAX_CONTEXT_CHARS", 80000))

        completed_turns = list(
            Message.objects.filter(
                conversation=conversation,
                status=Message.Status.COMPLETED,
                role__in=[Message.Role.USER, Message.Role.ASSISTANT],
            ).order_by("-sequence_number")[:msg_limit]
        )
        completed_turns.reverse()

        # Trim oldest turns while keeping total context within char_limit and preserving latest turn
        while len(completed_turns) > 1:
            total_chars = sum(len(turn.content) for turn in completed_turns)
            if total_chars <= char_limit:
                break
            completed_turns.pop(0)

        # Ensure conversation starts on a user turn as required by Anthropic Messages API
        while completed_turns and completed_turns[0].role != Message.Role.USER:
            completed_turns.pop(0)

        # Collapse any adjacent same-role turns (e.g., after deleted/failed turns)
        normalized_turns: list[AIMessage] = []
        for turn in completed_turns:
            if normalized_turns and normalized_turns[-1].role == turn.role:
                merged = f"{normalized_turns[-1].content}\n\n{turn.content}"
                normalized_turns[-1] = AIMessage(role=turn.role, content=merged)
            else:
                normalized_turns.append(AIMessage(role=turn.role, content=turn.content))

        system_prompt = ContextManagementService.resolve_system_prompt(
            conversation=conversation,
            user_settings=user_settings,
        )
        model_id = conversation.model or user_settings.preferred_model
        max_tokens = int(user_settings.max_tokens)

        from apps.ai_providers.registry import get_provider_registry

        model_spec = get_provider_registry().get_model_spec(model_id)
        if model_spec is not None:
            max_tokens = min(max_tokens, model_spec.max_output_tokens)

        return AIRequest(
            model=model_id,
            messages=normalized_turns,
            system_prompt=system_prompt,
            temperature=float(user_settings.temperature),
            max_tokens=max_tokens,
            metadata={"conversation_id": str(conversation.id)},
        )
