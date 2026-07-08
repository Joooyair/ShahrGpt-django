from ai.agent_factory.factory import create_agent
from ai.agent_factory.deps import AgentDeps
from ai.agent_factory.agent_logging import (
    log_agent_run_start,
    log_agent_messages,
    log_agent_run_finish,
)
from ai.config import GAP_GPT_URL
from ai.http_client import agent_http_client

from agent.services.history import build_message_history

_agent = create_agent(
    ai_model_url=GAP_GPT_URL,
    model_name="gpt-5.1"
)


def build_agent_payload(output: dict, deps: AgentDeps) -> dict:
    if deps.search_was_called:
        return {
            "properties": [p.model_dump(exclude_none=True) for p in deps.properties],
            "explanation": output["explanation"],
        }
    return output


async def get_agent_response(user_input: str, history: list | None = None):
    """
    This is the async function Django view will await.
    """
    message_history = build_message_history(history or [])
    run_kwargs = {"message_history": message_history} if message_history else {}

    log_agent_run_start(user_input, len(message_history) // 2)

    async with agent_http_client() as client:
        deps = AgentDeps(http_client=client)
        result = await _agent.run(user_input, deps=deps, **run_kwargs)

    log_agent_messages(result)
    payload = build_agent_payload(result.output.model_dump(), deps)
    log_agent_run_finish(deps, payload)
    return payload