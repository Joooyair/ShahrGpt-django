"""Persist and load chat history from PostgreSQL."""

from __future__ import annotations

import uuid
from typing import Any

from django.db import transaction

from agent.models import AgentRunMetrics, Conversation, Message, ToolCall
from agent.services.run_types import AgentRunResult
from agent.services.history import MAX_HISTORY_TURNS

DEFAULT_TITLE_MAX_LEN = 60


def parse_conversation_public_id(raw) -> uuid.UUID:
    if isinstance(raw, uuid.UUID):
        return raw
    try:
        return uuid.UUID(str(raw))
    except (TypeError, ValueError, AttributeError):
        raise ValueError("conversation_id must be a valid UUID")


def _truncate_title(text: str, max_len: int = DEFAULT_TITLE_MAX_LEN) -> str:
    stripped = text.strip()
    if len(stripped) <= max_len:
        return stripped
    return stripped[: max_len - 1].rstrip() + "…"


def _step_timings_payload(timer) -> list[dict[str, Any]]:
    return [
        {"step": step_name, "duration_seconds": round(duration_s, 4)}
        for step_name, duration_s in timer.steps
    ]


def _assistant_explanation(payload: dict) -> str:
    explanation = payload.get("explanation")
    if isinstance(explanation, str) and explanation.strip():
        return explanation.strip()
    if payload.get("properties"):
        return "Property search results"
    return ""


def get_conversation_for_user(user, public_id: uuid.UUID) -> Conversation | None:
    return Conversation.objects.filter(
        public_id=public_id,
        user=user,
        is_archived=False,
    ).first()


def create_conversation(user, title: str = "") -> Conversation:
    return Conversation.objects.create(user=user, title=title.strip())


def load_history_turns(conversation: Conversation, limit: int = MAX_HISTORY_TURNS) -> list[dict]:
    """Build {user_input, agent_response} turns from stored messages for the LLM."""
    messages = list(
        conversation.messages.order_by("-created_at").values(
            "role", "content", "display_payload"
        )[: limit * 2]
    )
    messages.reverse()

    turns: list[dict] = []
    pending_user: str | None = None

    for row in messages:
        role = row["role"]
        content = (row["content"] or "").strip()
        if role == Message.Role.USER:
            pending_user = content
        elif role == Message.Role.ASSISTANT and pending_user:
            display_payload = row.get("display_payload") or {}
            response_text = content or _assistant_explanation(display_payload)
            if response_text:
                turns.append(
                    {
                        "user_input": pending_user,
                        "agent_response": response_text,
                    }
                )
                pending_user = None

    if len(turns) > limit:
        turns = turns[-limit:]
    return turns


@transaction.atomic
def persist_agent_turn(
    *,
    conversation: Conversation,
    user_input: str,
    run: AgentRunResult,
) -> tuple[Message, Message]:
    user_message = Message.objects.create(
        conversation=conversation,
        role=Message.Role.USER,
        content=user_input.strip(),
    )

    payload = run.payload
    assistant_content = _assistant_explanation(payload)
    assistant_message = Message.objects.create(
        conversation=conversation,
        role=Message.Role.ASSISTANT,
        content=assistant_content,
        display_payload=payload,
    )

    response_path = run.response_path
    valid_paths = {choice.value for choice in AgentRunMetrics.ResponsePath}
    if response_path not in valid_paths:
        response_path = AgentRunMetrics.ResponsePath.TEXT

    AgentRunMetrics.objects.create(
        message=assistant_message,
        response_path=response_path,
        total_duration_seconds=round(run.timer.total_s, 4),
        step_timings=_step_timings_payload(run.timer),
        token_usage=run.usage_record,
    )

    for index, tool_run in enumerate(run.tool_runs):
        ToolCall.objects.create(
            message=assistant_message,
            tool_name=tool_run.tool_name,
            arguments=tool_run.arguments,
            result=tool_run.result,
            duration_seconds=round(tool_run.duration_seconds, 4),
            order=index,
        )

    title_update_fields: list[str] = ["updated_at"]
    if not conversation.title:
        conversation.title = _truncate_title(user_input)
        title_update_fields.append("title")
    conversation.save(update_fields=title_update_fields)

    return user_message, assistant_message


def archive_conversation(user, public_id: uuid.UUID) -> bool:
    updated = Conversation.objects.filter(
        public_id=public_id,
        user=user,
        is_archived=False,
    ).update(is_archived=True)
    return updated > 0
