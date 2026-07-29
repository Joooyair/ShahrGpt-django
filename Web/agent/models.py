import uuid

from django.conf import settings
from django.db import models


class Conversation(models.Model):
    public_id = models.UUIDField(
        default=uuid.uuid4,
        editable=False,
        unique=True,
        db_index=True,
    )
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="conversations",
    )
    title = models.CharField(max_length=255, blank=True)
    is_archived = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-updated_at"]
        indexes = [
            models.Index(fields=["user", "-updated_at"]),
        ]

    def __str__(self) -> str:
        return f"{self.title or 'Conversation'} ({self.public_id})"


class Message(models.Model):
    class Role(models.TextChoices):
        SYSTEM = "system", "System"
        USER = "user", "User"
        ASSISTANT = "assistant", "Assistant"
        TOOL = "tool", "Tool"

    conversation = models.ForeignKey(
        Conversation,
        on_delete=models.CASCADE,
        related_name="messages",
    )
    role = models.CharField(max_length=20, choices=Role.choices)
    content = models.TextField(blank=True, default="")
    # Full API payload for assistant turns (properties + explanation, etc.)
    display_payload = models.JSONField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["created_at"]
        indexes = [
            models.Index(fields=["conversation", "created_at"]),
        ]

    def __str__(self) -> str:
        preview = self.content[:60] + ("..." if len(self.content) > 60 else "")
        return f"{self.role}: {preview}"


class AgentRunMetrics(models.Model):
    """Timing, token usage, and routing metadata for one assistant message."""

    class ResponsePath(models.TextChoices):
        SEARCH = "search", "Property search"
        FAQ = "faq", "FAQ"
        TEXT = "text", "Text only"
        SOCIAL_ONLY = "social_only", "Social only"

    message = models.OneToOneField(
        Message,
        on_delete=models.CASCADE,
        related_name="run_metrics",
    )
    response_path = models.CharField(max_length=32, choices=ResponsePath.choices)
    total_duration_seconds = models.FloatField()
    step_timings = models.JSONField(default=list)
    token_usage = models.JSONField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        indexes = [
            models.Index(fields=["response_path", "-created_at"]),
            models.Index(fields=["-created_at"]),
        ]

    def __str__(self) -> str:
        return f"RunMetrics for message {self.message_id} ({self.response_path})"


class ToolCall(models.Model):
    """One tool invocation within an assistant turn."""

    message = models.ForeignKey(
        Message,
        on_delete=models.CASCADE,
        related_name="tool_calls",
    )
    tool_name = models.CharField(max_length=128)
    arguments = models.JSONField(default=dict)
    result = models.JSONField(null=True, blank=True)
    duration_seconds = models.FloatField(null=True, blank=True)
    order = models.PositiveSmallIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["order", "created_at"]
        indexes = [
            models.Index(fields=["tool_name", "-created_at"]),
        ]

    def __str__(self) -> str:
        return f"{self.tool_name} (message {self.message_id})"
