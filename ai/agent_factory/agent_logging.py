import json
import logging
from typing import Optional

from ai.config import AGENT_LOGGING_ENABLED

logger = logging.getLogger("shahrgpt.agent")


def is_agent_logging_enabled() -> bool:
    return AGENT_LOGGING_ENABLED


def _ensure_logging_configured() -> None:
    if logger.handlers:
        return
    if logging.getLogger().handlers:
        return

    handler = logging.StreamHandler()
    handler.setFormatter(logging.Formatter("[%(name)s] %(message)s"))
    logger.addHandler(handler)
    logger.setLevel(logging.INFO)
    logger.propagate = False


def log_agent_run_start(user_input: str, history_turns: int) -> None:
    if not is_agent_logging_enabled():
        return

    _ensure_logging_configured()
    logger.info("=" * 60)
    logger.info("AGENT RUN START")
    logger.info("user_input: %r", user_input)
    logger.info("history_turns: %s", history_turns)


def log_property_search_params(query_params: dict) -> None:
    if not is_agent_logging_enabled():
        return

    _ensure_logging_configured()
    logger.info("--- search_properties tool ---")
    logger.info(
        "LLM-filled Gooya API params:\n%s",
        json.dumps(query_params, ensure_ascii=False, indent=2),
    )


def log_property_search_result(count: int, titles: list[str]) -> None:
    if not is_agent_logging_enabled():
        return

    _ensure_logging_configured()
    logger.info("Gooya API returned %s listing(s)", count)
    if titles:
        logger.info("listing titles: %s", titles)


def log_retrieve_context(user_input: str, collection: str, hit_count: int) -> None:
    if not is_agent_logging_enabled():
        return

    _ensure_logging_configured()
    logger.info("--- retrieve_context tool ---")
    logger.info("user_input: %r", user_input)
    logger.info("collection: %s", collection)
    logger.info("FAQ hits: %s", hit_count)


def log_retrieve_context_timing(
    embed_ms: Optional[float],
    search_ms: Optional[float],
    total_ms: float,
    cache_hit: bool,
) -> None:
    if not is_agent_logging_enabled():
        return

    _ensure_logging_configured()
    logger.info(
        "retrieve_context timing: cache_hit=%s embed_ms=%s search_ms=%s total_ms=%.1f",
        cache_hit,
        f"{embed_ms:.1f}" if embed_ms is not None else "n/a",
        f"{search_ms:.1f}" if search_ms is not None else "n/a",
        total_ms,
    )


def log_agent_messages(result) -> None:
    if not is_agent_logging_enabled():
        return

    _ensure_logging_configured()

    if not hasattr(result, "new_messages"):
        return

    try:
        from pydantic_ai.messages import ModelResponse, ToolCallPart, TextPart
    except ImportError:
        logger.info("pydantic_ai messages unavailable; skipping message log")
        return

    for index, message in enumerate(result.new_messages(), start=1):
        if not isinstance(message, ModelResponse):
            continue

        logger.info("--- model step %s ---", index)
        for part in message.parts:
            if isinstance(part, ToolCallPart):
                logger.info("LLM chose tool: %s", part.tool_name)
                logger.info(
                    "tool arguments:\n%s",
                    json.dumps(part.args, ensure_ascii=False, indent=2, default=str),
                )
            elif isinstance(part, TextPart) and part.content:
                preview = part.content
                if len(preview) > 300:
                    preview = preview[:300] + "..."
                logger.info("LLM text: %s", preview)


def log_agent_run_finish(deps, payload: dict) -> None:
    if not is_agent_logging_enabled():
        return

    _ensure_logging_configured()

    if deps.search_was_called:
        logger.info(
            "final response type: property search (%s listings)",
            len(deps.properties),
        )
    else:
        logger.info("final response type: text only")

    explanation = payload.get("explanation", "")
    if explanation:
        preview = explanation
        if len(preview) > 400:
            preview = preview[:400] + "..."
        logger.info("final explanation: %s", preview)

    logger.info("AGENT RUN END")
    logger.info("=" * 60)
