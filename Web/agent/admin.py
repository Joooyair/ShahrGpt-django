from django.contrib import admin

from agent.models import AgentRunMetrics, Conversation, Message, ToolCall


class MessageInline(admin.TabularInline):
    model = Message
    extra = 0
    readonly_fields = ("role", "content", "created_at")
    can_delete = False


class ToolCallInline(admin.TabularInline):
    model = ToolCall
    extra = 0
    readonly_fields = (
        "tool_name",
        "arguments",
        "result",
        "duration_seconds",
        "order",
        "created_at",
    )
    can_delete = False


@admin.register(Conversation)
class ConversationAdmin(admin.ModelAdmin):
    list_display = ("public_id", "title", "user", "is_archived", "updated_at")
    list_filter = ("is_archived", "created_at")
    search_fields = ("title", "user__phonenumber", "user__email")
    readonly_fields = ("created_at", "updated_at")
    inlines = [MessageInline]


@admin.register(Message)
class MessageAdmin(admin.ModelAdmin):
    list_display = ("id", "conversation", "role", "created_at")
    list_filter = ("role", "created_at")
    search_fields = ("content", "conversation__title")
    readonly_fields = ("created_at",)
    inlines = [ToolCallInline]


@admin.register(AgentRunMetrics)
class AgentRunMetricsAdmin(admin.ModelAdmin):
    list_display = (
        "message",
        "response_path",
        "total_duration_seconds",
        "created_at",
    )
    list_filter = ("response_path", "created_at")
    readonly_fields = ("created_at",)


@admin.register(ToolCall)
class ToolCallAdmin(admin.ModelAdmin):
    list_display = ("tool_name", "message", "duration_seconds", "order", "created_at")
    list_filter = ("tool_name", "created_at")
    readonly_fields = ("created_at",)
