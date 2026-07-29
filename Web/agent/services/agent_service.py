"""
HTTP entry for one chat turn.

Pipeline (read this first):
  1. Router LLM + tools  →  may call search_properties or retrieve_context
  2. Tool writes results onto AgentDeps (listings or FAQ snippets)
  3. We STOP the router graph and build the user-facing explanation:
       - search  → cheap second LLM over listing titles (+ history)
       - FAQ     → FAQ_REPLY_MODEL over the retrieved Q/A snippets
       - no tool → use the router's own NormalResponse text
"""

from dataclasses import dataclass
import inspect

from pydantic_graph import End

from ai.agent_factory.factory import create_agent
from ai.agent_factory.deps import AgentDeps
from ai.agent_factory.param_types import NormalResponse
from ai.agent_factory.agent_logging import (
    AgentRunTimer,
    describe_agent_node,
    log_agent_run_start,
    log_agent_messages,
    log_agent_run_finish,
    log_agent_step,
)
from ai.agent_factory.light_reply import write_faq_reply, write_search_reply
from ai.agent_factory.social import is_social_only_message, social_only_reply
from ai.agent_factory.usage_logging import (
    flush_usage_record,
    log_usage_summary_to_agent_log,
)
from ai.config import AGENT_MODEL, FAQ_REPLY_MODEL, GAP_GPT_URL, SEARCH_REPLY_MODEL
from ai.http_client import agent_http_client

from agent.services.run_types import AgentRunResult
from agent.services.history import build_message_history

_agent = create_agent(
    ai_model_url=GAP_GPT_URL,
    model_name=AGENT_MODEL,
)


@dataclass
class AgentResult:
    """Minimal stand-in for a pydantic-ai run result when we exit early after a tool."""

    output: NormalResponse

    def new_messages(self):
        return []


def build_agent_payload(output: dict, deps: AgentDeps) -> dict:
    if deps.search_was_called:
        return {
            "properties": [p.model_dump(exclude_none=True) for p in deps.properties],
            "explanation": output["explanation"],
        }
    return output


def _reply_path(deps: AgentDeps) -> str:
    if deps.search_was_called:
        return "search"
    if deps.faq_contexts:
        return "faq"
    return "text"


def _record_router_usage(deps: AgentDeps, agent_run) -> None:
    # pydantic-ai: usage is a property (may be a callable deprecation wrapper).
    # Only call real bound methods from older releases.
    usage = getattr(agent_run, "usage", None)
    if usage is None:
        return
    if inspect.ismethod(usage):
        try:
            usage = usage()
        except Exception:
            return
    deps.usage.add_from_pydantic_usage("router", AGENT_MODEL, usage)


def _search_explanation_fallback(deps: AgentDeps) -> str:
    if deps.properties:
        return f"{len(deps.properties)} ملک مطابق جستجوی شما پیدا شد."
    return (
        "ملکی با این مشخصات پیدا نشد. "
        "می‌توانید یکی از فیلترها را کمی بازتر کنید."
    )


async def get_agent_response(user_input: str, history: list | None = None) -> AgentRunResult:
    turns = history or []
    message_history = build_message_history(turns)
    run_kwargs = {"message_history": message_history} if message_history else {}

    log_agent_run_start(user_input, len(message_history) // 2)
    log_agent_step(
        "config",
        0.0,
        detail=(
            f"router={AGENT_MODEL} "
            f"search_reply={SEARCH_REPLY_MODEL} "
            f"faq_reply={FAQ_REPLY_MODEL}"
        ),
    )
    timer = AgentRunTimer()

    # gpt-5-nano often ignores "no tool for greetings"; short-circuit reliably.
    if is_social_only_message(user_input):
        deps = AgentDeps(http_client=None)
        explanation = social_only_reply(user_input)
        log_agent_step("social_only_short_circuit", 0.0, detail="no tools")
        result = AgentResult(output=NormalResponse(explanation=explanation))
        log_agent_messages(result)
        payload = build_agent_payload(result.output.model_dump(), deps)
        log_agent_run_finish(deps, payload, timer=timer)
        record = flush_usage_record(deps.usage, path="text")
        log_usage_summary_to_agent_log(record)
        return AgentRunResult(
            payload=payload,
            response_path="social_only",
            timer=timer,
            tool_runs=list(deps.tool_runs),
            usage_record=record,
        )

    async with agent_http_client() as client:
        deps = AgentDeps(http_client=client)
        result = await _run_router_then_reply(
            user_input,
            deps=deps,
            timer=timer,
            client=client,
            history=turns,
            **run_kwargs,
        )

    log_agent_messages(result)
    payload = build_agent_payload(result.output.model_dump(), deps)
    log_agent_run_finish(deps, payload, timer=timer)

    path = _reply_path(deps)
    record = flush_usage_record(deps.usage, path=path)
    log_usage_summary_to_agent_log(record)
    return AgentRunResult(
        payload=payload,
        response_path=path,
        timer=timer,
        tool_runs=list(deps.tool_runs),
        usage_record=record,
    )


async def _run_router_then_reply(
    user_input: str,
    *,
    deps: AgentDeps,
    timer: AgentRunTimer,
    client,
    history: list | None = None,
    **run_kwargs,
):
    """Step the router until a tool filled deps, then build the final explanation."""
    async with _agent.iter(user_input, deps=deps, **run_kwargs) as agent_run:
        next_node = agent_run.next_node
        while not isinstance(next_node, End):
            step_name = describe_agent_node(next_node)
            with timer.step(step_name):
                next_node = await agent_run.next(next_node)

            if deps.search_was_called:
                _record_router_usage(deps, agent_run)
                explanation = await _search_explanation(
                    client, user_input, deps, timer, history=history
                )
                return AgentResult(output=NormalResponse(explanation=explanation))

            if deps.faq_contexts:
                _record_router_usage(deps, agent_run)
                explanation = await _faq_explanation(
                    client, user_input, deps, timer
                )
                return AgentResult(output=NormalResponse(explanation=explanation))

        # No tool ran — router already produced NormalResponse
        _record_router_usage(deps, agent_run)
        return agent_run.result


async def _search_explanation(
    client,
    user_input: str,
    deps: AgentDeps,
    timer: AgentRunTimer,
    *,
    history: list | None = None,
) -> str:
    titles = [p.title for p in deps.properties]
    try:
        with timer.step("search_reply_llm", detail=f"model={SEARCH_REPLY_MODEL}"):
            result = await write_search_reply(
                client,
                user_input=user_input,
                titles=titles,
                history=history,
                timeout_s=12.0,
            )
        deps.usage.add_call("light_reply", SEARCH_REPLY_MODEL, result.usage)
        return result.text
    except Exception as exc:
        log_agent_step(
            "search_reply_fallback",
            0.0,
            detail=f"model={SEARCH_REPLY_MODEL} error={exc}",
        )
        return _search_explanation_fallback(deps)


def _faq_answer_from_context(block: str) -> str:
    for line in block.splitlines():
        if line.startswith("A:"):
            return line[2:].strip()
    return block.strip()


async def _faq_explanation(client, user_input, deps: AgentDeps, timer) -> str:
    try:
        with timer.step("faq_reply_llm", detail=f"model={FAQ_REPLY_MODEL}"):
            result = await write_faq_reply(
                client,
                user_input=user_input,
                faq_contexts=deps.faq_contexts,
                timeout_s=30.0,
            )
        deps.usage.add_call("light_reply", FAQ_REPLY_MODEL, result.usage)
        return result.text
    except Exception as exc:
        # On timeout/errors, return Qdrant's top hit answer as-is.
        log_agent_step(
            "faq_reply_fallback",
            0.0,
            detail=f"model={FAQ_REPLY_MODEL} error={type(exc).__name__}: {exc}",
        )
        return _faq_answer_from_context(deps.faq_contexts[0])
