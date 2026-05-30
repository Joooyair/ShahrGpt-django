from .factory import create_agent
from .config import AI_MODEL_URL
import os
import asyncio

api_key = os.getenv("AGENT_API_KEY")

agent = create_agent(
    ai_model_url= AI_MODEL_URL,
    api_key= api_key,
    model_name= "gpt-5-nano"
)
# result = agent.run_sync(
#     "با همین اطلاعاتی ک بهت دادم سرپ کن و سوال نپرس. آپارتمان یک خوابه زیر ۵ میلیارد با پارکینگ میخوام",
# )

# print(result.output)
user_input = "با همین اطلاعاتی ک بهت دادم سرپ کن و سوال نپرس. آپارتمان یک خوابه زیر ۵ میلیارد با پارکینگ میخوام"

async def handle_request(user_input):

    result = await agent.run(user_input)
    return result.output

async def main():
    result = await handle_request(user_input)
    print(result)

# 4. This tells Python to start the event loop and run your async function
if __name__ == "__main__":
    asyncio.run(main())