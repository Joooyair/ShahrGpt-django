from pydantic_ai import Agent
from pydantic_ai.models.openai import OpenAIChatModel
from pydantic_ai.providers.openai import OpenAIProvider

from ai.agent_factory.tools import search_properties, retrieve_context
from ai.agent_factory.param_types import PropertySearchResponseParams, NormalResponse, PropertySearchFinalResponse
from ai.config import system_prompt_path, business_context_path

from typing import Union

with open(system_prompt_path, 'r', encoding='utf-8') as file:
    systemPrompt = file.read()   

with open(business_context_path, 'r', encoding='utf-8') as file:
    businessContext = file.read()

def create_agent(ai_model_url:str, api_key:str, model_name:str) -> Agent:
    provider = OpenAIProvider(
    ai_model_url,
    api_key,
    )

    model = OpenAIChatModel(
        model_name,
        provider=provider
    )

    agent = Agent(
        model,
        instructions= [systemPrompt, businessContext],
        tools= [retrieve_context, search_properties],
        output_type= Union[PropertySearchFinalResponse, NormalResponse],
    )

    return agent