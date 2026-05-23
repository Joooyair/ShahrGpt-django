from factory import create_agent
from config import model_base_url
import os

api_key = os.getenv("AGENT_API_KEY")

print(api_key)
agent = create_agent(
    model_base_url= model_base_url,
    api_key= api_key,
    model_name= "gpt-5-nano"
)
result = agent.run_sync(
    "با همین اطلاعاتی ک بهت دادم سرپ کن و سوال نپرس. آپارتمان یک خوابه زیر ۵ میلیارد با پارکینگ میخوام",
)

print(result.output)
