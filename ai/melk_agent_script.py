"""
Dev-only smoke script. Production traffic goes through
Web/agent/services/agent_service.get_agent_response (early-exit + FAQ reply).

This script runs the raw pydantic-ai agent end-to-end and does not mirror
the production reply pipeline.
"""

import asyncio
import json
import os
import time

from ai.agent_factory.factory import create_agent
from ai.agent_factory.deps import AgentDeps
from ai.config import AGENT_MODEL, GAP_GPT_URL
from ai.http_client import agent_http_client

api_key = os.getenv("GAP_GPT_API_KEY")

agent = create_agent(
    ai_model_url=GAP_GPT_URL,
    api_key=api_key,
    model_name=AGENT_MODEL,
)

user_input = "آپارتمان یک خوابه زیر ۵ میلیارد با پارکینگ میخوام"


async def handle_request(text: str):
    async with agent_http_client() as client:
        deps = AgentDeps(http_client=client)
        result = await agent.run(text, deps=deps)
        output = result.output.model_dump()

        if deps.search_was_called:
            return {
                "properties": [
                    p.model_dump(exclude_none=True) for p in deps.properties
                ],
                "explanation": output["explanation"],
            }
        return output


async def main():
    output = await handle_request(user_input)
    print(json.dumps(output, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    start = time.time()
    asyncio.run(main())
    print(f"took {time.time() - start} seconds")
