"""
HTTP entry for one chat turn.

Pipeline (read this first):
  1. Router LLM + tools  →  may call search_properties or retrieve_context
  2. Tool writes results onto AgentDeps (listings or FAQ snippets)
  3. We STOP the router graph and build the user-facing explanation:
       - search  → fixed Persian template (cards are already in the JSON)
       - FAQ     → cheap second LLM over the retrieved Q/A snippets
       - no tool → use the router's own NormalResponse text
"""

from dataclasses import dataclass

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
from ai.agent_factory.light_reply import write_faq_reply
from ai.config import AGENT_MODEL, GAP_GPT_URL
from ai.http_client import agent_http_client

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


async def get_agent_response(user_input: str, history: list | None = None):
    message_history = build_message_history(history or [])
    run_kwargs = {"message_history": message_history} if message_history else {}

    log_agent_run_start(user_input, len(message_history) // 2)
    log_agent_step("config", 0.0, detail=f"agent_model={AGENT_MODEL}")
    timer = AgentRunTimer()

    async with agent_http_client() as client:
        deps = AgentDeps(http_client=client)
        result = await _run_router_then_reply(
            user_input,
            deps=deps,
            timer=timer,
            client=client,
            **run_kwargs,
        )

    log_agent_messages(result)
    payload = build_agent_payload(result.output.model_dump(), deps)
    log_agent_run_finish(deps, payload, timer=timer)
    return payload


async def _run_router_then_reply(
    user_input: str,
    *,
    deps: AgentDeps,
    timer: AgentRunTimer,
    client,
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
                explanation = _search_explanation(deps, timer)
                return AgentResult(output=NormalResponse(explanation=explanation))

            if deps.faq_contexts:
                explanation = await _faq_explanation(
                    client, user_input, deps, timer
                )
                return AgentResult(output=NormalResponse(explanation=explanation))

        # No tool ran — router already produced NormalResponse
        return agent_run.result


def _search_explanation(deps: AgentDeps, timer: AgentRunTimer) -> str:
    """Instant template; listings are already attached in build_agent_payload."""
    with timer.step("search_reply_template"):
        if deps.properties:
            return (
                f"{len(deps.properties)} ملک پیدا شد. "
                "محله، متراژ یا بودجه دقیق‌تری مدنظرتون هست؟"
            )
        return (
            "ملکی با این مشخصات پیدا نشد. "
            "می‌خواید فیلترها را کمی بازتر کنیم؟"
        )


async def _faq_explanation(client, user_input, deps: AgentDeps, timer) -> str:
    try:
        with timer.step("faq_reply_llm"):
            return await write_faq_reply(
                client,
                user_input=user_input,
                faq_contexts=deps.faq_contexts,
                timeout_s=8.0,
            )
    except Exception as exc:
        log_agent_step("faq_reply_fallback", 0.0, detail=str(exc))
        first = deps.faq_contexts[0]
        for line in first.splitlines():
            if line.startswith("A:"):
                return line[2:].strip()
        return first
