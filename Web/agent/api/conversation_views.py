from drf_spectacular.utils import OpenApiParameter, OpenApiResponse, extend_schema
from rest_framework import generics, status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from agent.api.serializers import (
    ConversationDetailSerializer,
    ConversationListSerializer,
    PaginatedMessageListSerializer,
)
from agent.models import Conversation
from agent.services.chat_persistence import archive_conversation, create_conversation
from agent.services.message_pagination import (
    DEFAULT_MESSAGE_PAGE_SIZE,
    MAX_MESSAGE_PAGE_SIZE,
    paginate_conversation_messages,
)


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
        )

    @extend_schema(
        summary="Get conversation metadata",
        description=(
            "Returns conversation fields only. "
            "Load messages via `GET /agent/conversations/{id}/messages/` (cursor-paginated)."
        ),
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


class ConversationMessageListView(generics.GenericAPIView):
    permission_classes = [IsAuthenticated]
    serializer_class = PaginatedMessageListSerializer

    def get_conversation(self):
        return Conversation.objects.filter(
            public_id=self.kwargs["conversation_id"],
            user=self.request.user,
            is_archived=False,
        ).first()

    @extend_schema(
        summary="List messages in a conversation (cursor pagination)",
        description=(
            "Returns messages in chronological order (oldest → newest within the page).\n\n"
            "- **First load:** omit `before` to fetch the newest page.\n"
            "- **Load older:** pass `before` = `next_cursor` from the previous response.\n"
            "- Stop when `has_more` is `false`."
        ),
        parameters=[
            OpenApiParameter(
                name="before",
                type=int,
                location=OpenApiParameter.QUERY,
                required=False,
                description=(
                    "Message id cursor. Returns messages older than this id. "
                    "Use `next_cursor` from the prior page."
                ),
            ),
            OpenApiParameter(
                name="limit",
                type=int,
                location=OpenApiParameter.QUERY,
                required=False,
                description=(
                    f"Page size (default {DEFAULT_MESSAGE_PAGE_SIZE}, "
                    f"max {MAX_MESSAGE_PAGE_SIZE})."
                ),
            ),
        ],
        responses={
            200: PaginatedMessageListSerializer,
            400: OpenApiResponse(description="Invalid `before` cursor."),
            404: OpenApiResponse(description="Conversation not found."),
        },
    )
    def get(self, request, *args, **kwargs):
        conversation = self.get_conversation()
        if conversation is None:
            return Response(status=status.HTTP_404_NOT_FOUND)

        raw_before = request.query_params.get("before")
        before_id = None
        if raw_before is not None:
            try:
                before_id = int(raw_before)
            except (TypeError, ValueError):
                return Response(
                    {"detail": "before must be an integer message id"},
                    status=status.HTTP_400_BAD_REQUEST,
                )

        try:
            messages, next_cursor, has_more = paginate_conversation_messages(
                conversation,
                before_id=before_id,
                limit=request.query_params.get("limit", DEFAULT_MESSAGE_PAGE_SIZE),
            )
        except ValueError as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_400_BAD_REQUEST)

        payload = {
            "results": messages,
            "next_cursor": next_cursor,
            "has_more": has_more,
        }
        serializer = self.get_serializer(payload)
        return Response(serializer.data)
