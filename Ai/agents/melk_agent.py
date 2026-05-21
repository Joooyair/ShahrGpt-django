from factory import create_agent
from config import base_url
import os

api_key = os.getenv("AGENT_API_KEY")
api_key = "sk-TVrjGdSDdGgcOoTyOnF3PpoMlxIuf4hVOCZuAvQH4vUroQGS"
agent = create_agent(
    base_url= base_url,
    api_key= api_key,
    model_name= "gpt-5-nano"
)
result = agent.run_sync(
    "با همین اطلاعاتی ک بهت دادم سرپ کن و سوال نپرس. آپارتمان دو خوابه زیر ۵ میلیارد با پارکینگ میخوام",
)

# result = agent.run_sync("what is .net")

print(result.output)