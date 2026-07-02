from ai.agent_factory.factory import create_agent
from ai.agent_factory.deps import AgentDeps
from ai.config import GAP_GPT_URL

from agent.services.history import build_message_history

_agent = create_agent(
    ai_model_url=GAP_GPT_URL,
    model_name="gpt-5.1"
)


def build_agent_payload(output: dict, deps: AgentDeps) -> dict:
    if deps.search_was_called:
        return {
            "properties": [p.model_dump() for p in deps.properties],
            "explanation": output["explanation"],
        }
    return output


async def get_agent_response(user_input: str, history: list | None = None):
    """
    This is the async function Django view will await.
    """
    message_history = build_message_history(history or [])
    run_kwargs = {"message_history": message_history} if message_history else {}
    deps = AgentDeps()

    result = await _agent.run(user_input, deps=deps, **run_kwargs)
    return build_agent_payload(result.output.model_dump(), deps)