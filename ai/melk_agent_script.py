from .factory import create_agent
from .config import GAP_GPT_URL
import os
import asyncio

api_key = os.getenv("GAP_GPT_API_KEY")

agent = create_agent(
    ai_model_url= GAP_GPT_URL,
    api_key= api_key,
    model_name= "gpt-5-nano"
)

user_input = "با همین اطلاعاتی ک بهت دادم سرپ کن و سوال نپرس. آپارتمان یک خوابه زیر ۵ میلیارد با پارکینگ میخوام"

async def handle_request(user_input):

    result = await agent.run(user_input)
    return result.output

async def main():
    result = await handle_request(user_input)
    json_str = [item.model_dump_json() for item in result]
    print(json_str)

# 4. This tells Python to start the event loop and run your async function
if __name__ == "__main__":
    asyncio.run(main())