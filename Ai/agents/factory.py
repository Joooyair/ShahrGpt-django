from pydantic_ai import Agent
from pydantic_ai.models.openai import OpenAIChatModel
from pydantic_ai.providers.openai import OpenAIProvider

from tools import search_properties, retrieve_context
from tools import PropertySearchResponseParams
from config import system_prompt_path

with open(system_prompt_path, 'r', encoding='utf-8') as file:
    systemPrompt = file.read()   

def create_agent(model_base_url:str, api_key:str, model_name:str) -> Agent:
    provider = OpenAIProvider(
    model_base_url,
    api_key,
    )

    model = OpenAIChatModel(
        model_name,
        provider=provider
    )

    agent = Agent(
        model,
        instructions=systemPrompt,
        tools=[retrieve_context, search_properties],
        output_type=list[PropertySearchResponseParams],
    )

    return agent