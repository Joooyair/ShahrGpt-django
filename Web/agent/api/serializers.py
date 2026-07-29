from rest_framework import serializers

from agent.models import AgentRunMetrics, Conversation, Message, ToolCall


class ToolCallSerializer(serializers.ModelSerializer):
    class Meta:
        model = ToolCall
        fields = (
            "id",
            "tool_name",
            "arguments",
            "result",
            "duration_seconds",
            "order",
            "created_at",
        )
        read_only_fields = fields


class AgentRunMetricsSerializer(serializers.ModelSerializer):
    class Meta:
        model = AgentRunMetrics
        fields = (
            "response_path",
            "total_duration_seconds",
            "step_timings",
            "token_usage",
            "created_at",
        )
        read_only_fields = fields


class MessageSerializer(serializers.ModelSerializer):
    tool_calls = ToolCallSerializer(many=True, read_only=True)
    run_metrics = AgentRunMetricsSerializer(read_only=True)

    class Meta:
        model = Message
        fields = (
            "id",
            "role",
            "content",
            "display_payload",
            "tool_calls",
            "run_metrics",
            "created_at",
        )
        read_only_fields = fields


class ConversationListSerializer(serializers.ModelSerializer):
    id = serializers.UUIDField(source="public_id", read_only=True)
    last_message_preview = serializers.SerializerMethodField()

    class Meta:
        model = Conversation
        fields = (
            "id",
            "title",
            "is_archived",
            "created_at",
            "updated_at",
            "last_message_preview",
        )
        read_only_fields = fields

    def get_last_message_preview(self, obj: Conversation) -> str | None:
        last = obj.messages.order_by("-created_at").first()
        if not last:
            return None
        preview = (last.content or "").strip()
        if len(preview) > 120:
            return preview[:119] + "…"
        return preview or None


class ConversationDetailSerializer(serializers.ModelSerializer):
    id = serializers.UUIDField(source="public_id", read_only=True)

    class Meta:
        model = Conversation
        fields = (
            "id",
            "title",
            "is_archived",
            "created_at",
            "updated_at",
        )
        read_only_fields = fields


class PaginatedMessageListSerializer(serializers.Serializer):
    results = MessageSerializer(many=True)
    next_cursor = serializers.IntegerField(
        allow_null=True,
        help_text="Message id to pass as `before` to load older messages.",
    )
    has_more = serializers.BooleanField(
        help_text="True when older messages exist beyond this page.",
    )
