from ai.factory import create_agent
from ai.config import AI_MODEL_URL
import os

# Initialize the agent once when the server starts (or on the first request)
api_key = os.getenv("AGENT_API_KEY")
_agent = create_agent(
    ai_model_url=AI_MODEL_URL,
    api_key=api_key,
    model_name="gpt-5-nano"
)

async def get_agent_response(user_input: str):
    """
    This is the async function Django view will await.
    """
    # agent.run is async, so we await it
    result = await _agent.run(user_input)
    
    # Return just the data
    return result.output