from ai.agent_factory.factory import create_agent
from ai.config import GAP_GPT_URL

import os

# Initialize the agent once when the server starts (or on the first request)
api_key = os.getenv("GAP_GPT_API_KEY")

_agent = create_agent(
    ai_model_url=GAP_GPT_URL,
    api_key=api_key,
    model_name="gpt-5-nano"
)

async def get_agent_response(user_input: str):
    """
    This is the async function Django view will await.
    """
    result = await _agent.run(user_input)
    json_str = [item.model_dump() for item in result.output]

    return json_str