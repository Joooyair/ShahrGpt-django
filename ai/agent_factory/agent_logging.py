import json
import logging
from contextlib import contextmanager
from logging.handlers import RotatingFileHandler
from pathlib import Path
from time import monotonic
from typing import Iterator, Optional

from ai.config import AGENT_LOG_FILE, AGENT_LOGGING_ENABLED

logger = logging.getLogger("shahrgpt.agent")


def is_agent_logging_enabled() -> bool:
    return AGENT_LOGGING_ENABLED


def _ensure_logging_configured() -> None:
    """Attach console + file handlers when Django LOGGING has not configured us."""
    if logger.handlers:
        return
    if logging.getLogger().handlers:
        return

    formatter = logging.Formatter(
        "[%(asctime)s] [%(name)s] %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )

    stream_handler = logging.StreamHandler()
    stream_handler.setFormatter(formatter)
    logger.addHandler(stream_handler)

    log_path = Path(AGENT_LOG_FILE)
    log_path.parent.mkdir(parents=True, exist_ok=True)
    file_handler = RotatingFileHandler(
        log_path,
        maxBytes=5 * 1024 * 1024,
        backupCount=5,
        encoding="utf-8",
    )
    file_handler.setFormatter(formatter)
    logger.addHandler(file_handler)

    logger.setLevel(logging.INFO)
    logger.propagate = False


class AgentRunTimer:
    """Tracks wall-clock duration of each agent graph step within one run."""

    def __init__(self) -> None:
        self._run_started_at = monotonic()
        self.steps: list[tuple[str, float]] = []

    @contextmanager
    def step(self, name: str) -> Iterator[None]:
        started_at = monotonic()
        try:
            yield
        finally:
            duration_s = monotonic() - started_at
            self.steps.append((name, duration_s))
            log_agent_step(name, duration_s)

    @property
    def total_s(self) -> float:
        return monotonic() - self._run_started_at


def describe_agent_node(node) -> str:
    """Human-readable label for a pydantic-ai graph node about to be executed."""
    from pydantic_ai import Agent

    if Agent.is_user_prompt_node(node):
        return "prepare_user_prompt"
    if Agent.is_model_request_node(node):
        return "llm_model_request"
    if Agent.is_call_tools_node(node):
        tool_names = _tool_names_from_call_tools_node(node)
        if tool_names:
            return f"call_tools[{', '.join(tool_names)}]"
        return "call_tools[final_output]"
    if Agent.is_end_node(node):
        return "end"
    return type(node).__name__


def _tool_names_from_call_tools_node(node) -> list[str]:
    model_response = getattr(node, "model_response", None)
    if model_response is None:
        return []
    names: list[str] = []
    for part in getattr(model_response, "parts", []) or []:
        tool_name = getattr(part, "tool_name", None)
        if tool_name:
            names.append(tool_name)
    return names


def log_agent_step(step_name: str, duration_s: float, detail: str | None = None) -> None:
    if not is_agent_logging_enabled():
        return

    _ensure_logging_configured()
    if detail:
        logger.info("STEP %-40s %7.2f s  | %s", step_name, duration_s, detail)
    else:
        logger.info("STEP %-40s %7.2f s", step_name, duration_s)


def log_agent_run_start(user_input: str, history_turns: int) -> None:
    if not is_agent_logging_enabled():
        return

    _ensure_logging_configured()
    logger.info("=" * 60)
    logger.info("AGENT RUN START")
    logger.info("user_input: %r", user_input)
    logger.info("history_turns: %s", history_turns)
    logger.info("log_file: %s", AGENT_LOG_FILE)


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


def log_property_search_timing(total_s: float) -> None:
    if not is_agent_logging_enabled():
        return

    _ensure_logging_configured()
    logger.info("search_properties timing: total=%.2f s", total_s)


def log_retrieve_context(user_input: str, collection: str, hit_count: int) -> None:
    if not is_agent_logging_enabled():
        return

    _ensure_logging_configured()
    logger.info("--- retrieve_context tool ---")
    logger.info("user_input: %r", user_input)
    logger.info("collection: %s", collection)
    logger.info("FAQ hits: %s", hit_count)


def log_retrieve_context_timing(
    embed_s: Optional[float],
    search_s: Optional[float],
    total_s: float,
    cache_hit: bool,
) -> None:
    if not is_agent_logging_enabled():
        return

    _ensure_logging_configured()
    logger.info(
        "retrieve_context timing: cache_hit=%s embed=%s search=%s total=%.2f s",
        cache_hit,
        f"{embed_s:.2f} s" if embed_s is not None else "n/a",
        f"{search_s:.2f} s" if search_s is not None else "n/a",
        total_s,
    )


def log_faq_hits(user_input: str, hits) -> None:
    if not is_agent_logging_enabled():
        return

    _ensure_logging_configured()
    from ai.RAG.faq_rank import lexical_score

    for index, hit in enumerate(hits, start=1):
        logger.info(
            "FAQ hit %s: vector=%.3f lexical=%.3f question=%r",
            index,
            hit.score,
            lexical_score(user_input, hit),
            hit.question,
        )


def log_faq_short_circuit(
    score: float,
    answer: str,
    min_score: float,
    *,
    lexical: float | None = None,
    min_lexical: float | None = None,
    question: str | None = None,
) -> None:
    if not is_agent_logging_enabled():
        return

    _ensure_logging_configured()
    preview = answer if len(answer) <= 200 else answer[:200] + "..."
    logger.info(
        "FAQ short-circuit: vector=%.3f (min=%.3f) lexical=%s (min=%s) question=%r",
        score,
        min_score,
        f"{lexical:.3f}" if lexical is not None else "n/a",
        f"{min_lexical:.3f}" if min_lexical is not None else "n/a",
        question,
    )
    logger.info("FAQ direct answer: %s", preview)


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


def log_agent_run_finish(
    deps,
    payload: dict,
    timer: AgentRunTimer | None = None,
) -> None:
    if not is_agent_logging_enabled():
        return

    _ensure_logging_configured()

    if deps.search_was_called:
        logger.info(
            "final response type: property search (%s listings)",
            len(deps.properties),
        )
    elif getattr(deps, "faq_direct_answer", None):
        logger.info(
            "final response type: FAQ RAG short-circuit (score=%s)",
            getattr(deps, "faq_direct_score", None),
        )
    else:
        logger.info("final response type: text only")

    explanation = payload.get("explanation", "")
    if explanation:
        preview = explanation
        if len(preview) > 400:
            preview = preview[:400] + "..."
        logger.info("final explanation: %s", preview)

    if timer is not None:
        logger.info("--- timing summary ---")
        for step_name, duration_s in timer.steps:
            logger.info("  %-40s %7.2f s", step_name, duration_s)
        logger.info("  %-40s %7.2f s", "TOTAL", timer.total_s)

    logger.info("AGENT RUN END")
    logger.info("=" * 60)
