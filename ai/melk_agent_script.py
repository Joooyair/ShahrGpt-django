from ai.agent_factory.factory import create_agent
from ai.agent_factory.deps import AgentDeps
from ai.http_client import agent_http_client
from config import GAP_GPT_URL
import os
import asyncio
import time

api_key = os.getenv("GAP_GPT_API_KEY")

agent = create_agent(
    ai_model_url= GAP_GPT_URL,
    api_key= api_key,
    model_name= "gpt-4o-mini"
)

user_input = "آپارتمان یک خوابه زیر ۵ میلیارد با پارکینگ میخوام"
# user_input = "آیا گویا فقط واسطه است؟"
async def handle_request(user_input):
    async with agent_http_client() as client:
        deps = AgentDeps(http_client=client)
        result = await agent.run(user_input, deps=deps)
        output = result.output.model_dump()

        if deps.search_was_called:
            return {
                "properties": [p.model_dump(exclude_none=True) for p in deps.properties],
                "explanation": output["explanation"],
            }
        return output

async def main():
    output = await handle_request(user_input)

    import json
    print(json.dumps(output, ensure_ascii=False, indent=2))

if __name__ == "__main__":
    start = time.time()
    asyncio.run(main())
    print(f'took {time.time()-start} seconds')