from ai.agent_factory.factory import create_agent
from ai.config import GAP_GPT_URL

from agent.services.history import build_message_history

_agent = create_agent(
    ai_model_url=GAP_GPT_URL,
    model_name="gpt-5.1"
)

async def get_agent_response(user_input: str, history: list | None = None):
    """
    This is the async function Django view will await.
    """
    message_history = build_message_history(history or [])
    run_kwargs = {"message_history": message_history} if message_history else {}

    result = await _agent.run(user_input, **run_kwargs)
    return result.output.model_dump()