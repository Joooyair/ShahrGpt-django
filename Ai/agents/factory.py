from pydantic_ai import Agent
from pydantic_ai.models.openai import OpenAIChatModel
from pydantic_ai.providers.openai import OpenAIProvider
from services.external_services import search_properties

def create_agent(base_url:str, api_key:str, model_name:str) -> Agent:
    provider = OpenAIProvider(
    base_url,
    api_key,
    )

    model = OpenAIChatModel(
        model_name,
        provider=provider
    )

    agent = Agent(
        model,
        tools=[search_properties, ]
    )

    return agent

# import json
# results = requests.get('http://api.goooya.ir/api/properties/options/cities',verify = False).json()
# with open('embedding/cities.json', 'w', encoding='utf-8') as file:
#     json.dump(results, file, ensure_ascii=False)

# results = requests.get('/api/properties/options/locations').json()

# resp = requests.post('http://localhost:11434/v1/chat/completions')
# print(resp.content)