"""Cursor pagination for conversation messages (scroll-up / load older)."""

from __future__ import annotations

from agent.models import Conversation, Message

DEFAULT_MESSAGE_PAGE_SIZE = 30
MAX_MESSAGE_PAGE_SIZE = 100


def _clamp_limit(raw_limit) -> int:
    try:
        limit = int(raw_limit)
    except (TypeError, ValueError):
        return DEFAULT_MESSAGE_PAGE_SIZE
    return max(1, min(limit, MAX_MESSAGE_PAGE_SIZE))


def paginate_conversation_messages(
    conversation: Conversation,
    *,
    before_id: int | None = None,
    limit: int = DEFAULT_MESSAGE_PAGE_SIZE,
) -> tuple[list[Message], int | None, bool]:
    """
    Return a chronological page of messages ending before `before_id`.

    - No `before_id`: newest `limit` messages.
    - With `before_id`: next `limit` messages older than that cursor.
    - `next_cursor`: pass as `before` on the next request to load older messages.
    """
    limit = _clamp_limit(limit)
    base_qs = conversation.messages.all()

    if before_id is not None:
        if not base_qs.filter(pk=before_id).exists():
            raise ValueError("before cursor not found in this conversation")
        page_qs = base_qs.filter(pk__lt=before_id)
    else:
        page_qs = base_qs

    messages = list(
        page_qs.order_by("-created_at", "-id")[:limit].prefetch_related(
            "tool_calls",
            "run_metrics",
        )
    )
    messages.reverse()

    if not messages:
        return [], None, False

    oldest_id = messages[0].pk
    has_more = base_qs.filter(pk__lt=oldest_id).exists()
    next_cursor = oldest_id if has_more else None
    return messages, next_cursor, has_more
