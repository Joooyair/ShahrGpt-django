"""
Agent entrypoint.

Flow:
1. Fast model + tools → decide search_properties / retrieve_context
2. After a tool runs, stop the agent graph
3. Final user text:
   - search → light model (titles only)
   - FAQ → light model synthesizes from all retrieved Q/A snippets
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
from ai.agent_factory.light_reply import write_light_reply
from ai.config import AGENT_MODEL, GAP_GPT_URL
from ai.http_client import agent_http_client

from agent.services.history import build_message_history

_agent = create_agent(
    ai_model_url=GAP_GPT_URL,
    model_name=AGENT_MODEL,
)


@dataclass
class DirectAgentResult:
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
        result = await _run_agent_with_timing(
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


async def _run_agent_with_timing(
    user_input: str,
    *,
    deps: AgentDeps,
    timer: AgentRunTimer,
    client,
    **run_kwargs,
):
    async with _agent.iter(user_input, deps=deps, **run_kwargs) as agent_run:
        next_node = agent_run.next_node
        while not isinstance(next_node, End):
            step_name = describe_agent_node(next_node)
            with timer.step(step_name):
                next_node = await agent_run.next(next_node)

            # Property search path unchanged: light reply from titles only
            if deps.search_was_called:
                explanation = await _light_search_explanation(
                    client, user_input, deps, timer
                )
                return DirectAgentResult(
                    output=NormalResponse(explanation=explanation)
                )

            # FAQ: give all retrieved snippets to the light model
            if deps.faq_contexts:
                explanation = await _light_faq_explanation(
                    client, user_input, deps, timer
                )
                return DirectAgentResult(
                    output=NormalResponse(explanation=explanation)
                )

        return agent_run.result


async def _light_search_explanation(client, user_input, deps, timer) -> str:
    """Instant template — listings are already in the API payload; no second GapGPT call."""
    titles = [p.title for p in deps.properties]
    with timer.step("light_reply_search_template"):
        if titles:
            return (
                f"{len(titles)} ملک پیدا شد. "
                "محله، متراژ یا بودجه دقیق‌تری مدنظرتون هست؟"
            )
        return (
            "ملکی با این مشخصات پیدا نشد. "
            "می‌خواید فیلترها را کمی بازتر کنیم؟"
        )


async def _light_faq_explanation(client, user_input, deps, timer) -> str:
    try:
        with timer.step("light_reply_faq"):
            return await write_light_reply(
                client,
                user_input=user_input,
                kind="faq",
                faq_contexts=deps.faq_contexts,
                timeout_s=8.0,
            )
    except Exception as exc:
        log_agent_step("light_reply_faq_fallback", 0.0, detail=str(exc))
        # Fallback: first snippet's answer line
        first = deps.faq_contexts[0]
        for line in first.splitlines():
            if line.startswith("A:"):
                return line[2:].strip()
        return first
