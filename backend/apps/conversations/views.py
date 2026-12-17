"""API views for Conversation CRUD and paginated history retrieval."""

from drf_spectacular.utils import extend_schema
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.views import APIView

from apps.common.pagination import StandardPagePagination
from apps.common.permissions import IsActiveAccount
from apps.common.responses import success_response
from apps.conversations.selectors import get_user_conversation, list_user_conversations
from apps.conversations.serializers import (
    ConversationSerializer,
    CreateConversationSerializer,
    UpdateConversationSerializer,
)
from apps.conversations.services import (
    create_conversation,
    delete_conversation,
    update_conversation,
)


class ConversationListCreateView(APIView):
    """List user conversations (paginated) or create a new conversation."""

    permission_classes = [IsAuthenticated, IsActiveAccount]

    @extend_schema(summary="List conversations", tags=["Conversations"])
    def get(self, request):
        search = request.query_params.get("search", "")
        archived = request.query_params.get("archived", "false")

        queryset = list_user_conversations(
            user=request.user,
            search=search,
            archived=archived,
        )

        paginator = StandardPagePagination()
        page = paginator.paginate_queryset(queryset, request, view=self)
        serializer = ConversationSerializer(page, many=True)
        return paginator.get_paginated_response(serializer.data)

    @extend_schema(
        summary="Create conversation",
        request=CreateConversationSerializer,
        tags=["Conversations"],
    )
    def post(self, request):
        serializer = CreateConversationSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        conversation = create_conversation(
            user=request.user,
            **serializer.validated_data,
        )
        return success_response(
            data=ConversationSerializer(conversation).data,
            request=request,
            status_code=status.HTTP_201_CREATED,
        )


class ConversationDetailView(APIView):
    """Retrieve, update, or delete a single user-owned conversation."""

    permission_classes = [IsAuthenticated, IsActiveAccount]

    @extend_schema(summary="Get conversation", tags=["Conversations"])
    def get(self, request, conversation_id):
        conversation = get_user_conversation(
            user=request.user,
            conversation_id=conversation_id,
        )
        return success_response(
            data=ConversationSerializer(conversation).data,
            request=request,
        )

    @extend_schema(
        summary="Update conversation",
        request=UpdateConversationSerializer,
        tags=["Conversations"],
    )
    def patch(self, request, conversation_id):
        serializer = UpdateConversationSerializer(data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)

        conversation = update_conversation(
            user=request.user,
            conversation_id=conversation_id,
            **serializer.validated_data,
        )
        return success_response(
            data=ConversationSerializer(conversation).data,
            request=request,
        )

    @extend_schema(summary="Delete conversation", tags=["Conversations"])
    def delete(self, request, conversation_id):
        delete_conversation(user=request.user, conversation_id=conversation_id)
        return success_response(data={"deleted": True}, request=request)
