"""Build the router agent (tool picker). Final user text is built in agent_service."""

import os

from pydantic_ai import Agent
from pydantic_ai.models.openai import OpenAIChatModel
from pydantic_ai.providers.openai import OpenAIProvider

from ai.agent_factory.tools import search_properties, retrieve_context
from ai.agent_factory.param_types import NormalResponse
from ai.agent_factory.deps import AgentDeps
from ai.config import system_prompt_path, business_context_path

with open(system_prompt_path, "r", encoding="utf-8") as file:
    systemPrompt = file.read()

with open(business_context_path, "r", encoding="utf-8") as file:
    businessContext = file.read()


def create_agent(
    model_name: str,
    ai_model_url: str,
    api_key: str | None = None,
) -> Agent:
    if api_key is None:
        api_key = os.getenv("GAP_GPT_API_KEY")

    provider = OpenAIProvider(ai_model_url, api_key)
    model = OpenAIChatModel(model_name, provider=provider)

    return Agent(
        model,
        instructions=[systemPrompt, businessContext],
        tools=[retrieve_context, search_properties],
        deps_type=AgentDeps,
        # Used only when no tool runs; after tools, agent_service builds the text.
        output_type=NormalResponse,
    )