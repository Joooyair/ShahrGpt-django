from asgiref.sync import sync_to_async
from drf_spectacular.utils import extend_schema
from rest_framework import generics, status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from agent.api.serializers import (
    ConversationDetailSerializer,
    ConversationListSerializer,
    MessageSerializer,
)
from agent.models import Conversation
from agent.services.chat_persistence import archive_conversation, create_conversation


class ConversationListCreateView(generics.ListCreateAPIView):
    permission_classes = [IsAuthenticated]
    serializer_class = ConversationListSerializer

    def get_queryset(self):
        return Conversation.objects.filter(
            user=self.request.user,
            is_archived=False,
        )

    @extend_schema(
        summary="List conversations",
        responses={200: ConversationListSerializer(many=True)},
    )
    def get(self, request, *args, **kwargs):
        return super().get(request, *args, **kwargs)

    @extend_schema(
        summary="Create an empty conversation",
        responses={201: ConversationListSerializer},
    )
    def post(self, request, *args, **kwargs):
        title = (request.data.get("title") or "").strip()
        conversation = create_conversation(request.user, title=title)
        serializer = self.get_serializer(conversation)
        return Response(serializer.data, status=status.HTTP_201_CREATED)


class ConversationDetailView(generics.RetrieveDestroyAPIView):
    permission_classes = [IsAuthenticated]
    serializer_class = ConversationDetailSerializer
    lookup_field = "public_id"
    lookup_url_kwarg = "pk"

    def get_queryset(self):
        return Conversation.objects.filter(
            user=self.request.user,
            is_archived=False,
        ).prefetch_related(
            "messages__tool_calls",
            "messages__run_metrics",
        )

    @extend_schema(
        summary="Get conversation with full message history",
        responses={200: ConversationDetailSerializer},
    )
    def get(self, request, *args, **kwargs):
        return super().get(request, *args, **kwargs)

    @extend_schema(
        summary="Archive conversation (soft delete)",
        responses={204: None},
    )
    def delete(self, request, *args, **kwargs):
        conversation = self.get_object()
        archived = archive_conversation(request.user, conversation.public_id)
        if not archived:
            return Response(status=status.HTTP_404_NOT_FOUND)
        return Response(status=status.HTTP_204_NO_CONTENT)


class ConversationMessageListView(generics.ListAPIView):
    permission_classes = [IsAuthenticated]
    serializer_class = MessageSerializer

    def get_queryset(self):
        conversation_public_id = self.kwargs["conversation_id"]
        return Conversation.objects.filter(
            public_id=conversation_public_id,
            user=self.request.user,
            is_archived=False,
        )

    @extend_schema(
        summary="List messages in a conversation",
        responses={200: MessageSerializer(many=True)},
    )
    def get(self, request, *args, **kwargs):
        conversation = self.get_queryset().first()
        if conversation is None:
            return Response(status=status.HTTP_404_NOT_FOUND)

        messages = conversation.messages.prefetch_related(
            "tool_calls",
            "run_metrics",
        )
        serializer = self.get_serializer(messages, many=True)
        return Response(serializer.data)
