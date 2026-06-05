from ai.agent_factory.factory import create_agent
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

    result = await agent.run(user_input)
    return result.output

async def main():
    output = await handle_request(user_input)

    if isinstance(output, list):
        # Case: PropertySearchResponseParams list
        json_data = [item.model_dump() for item in output]
    else:
        # Case: NormalResponse
        json_data = output.model_dump()

    import json
    print(json.dumps(json_data, ensure_ascii=False, indent=2))

if __name__ == "__main__":
    start = time.time()
    asyncio.run(main())
    print(f'took {time.time()-start} seconds')