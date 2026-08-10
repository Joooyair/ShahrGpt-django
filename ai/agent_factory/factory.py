"""Build the router agent (tool picker). Final user text is built in agent_service."""

import os

import httpx
from pydantic_ai import Agent
from pydantic_ai.models.openai import OpenAIChatModel, OpenAIChatModelSettings
from pydantic_ai.providers.openai import OpenAIProvider

from pydantic_ai.providers.google import GoogleProvider
from pydantic_ai.models.google import GoogleModel

from ai.agent_factory.tools import search_properties, retrieve_context
from ai.agent_factory.param_types import NormalResponse
from ai.agent_factory.deps import AgentDeps
from ai.config import (
    AGENT_REASONING_EFFORT,
    ROUTER_HTTP_CONNECT_TIMEOUT_S,
    ROUTER_HTTP_TIMEOUT_S,
    system_prompt_path,
    business_context_path,
    PROVIDER,
)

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
        api_key = os.getenv("AGENT_API_KEY")

    http_client = httpx.AsyncClient(
        timeout=httpx.Timeout(
            ROUTER_HTTP_TIMEOUT_S,
            connect=ROUTER_HTTP_CONNECT_TIMEOUT_S,
        )
    )

    if PROVIDER in ("google", "Google"):
        provider = GoogleProvider(
            base_url=ai_model_url,
            api_key=api_key,
            http_client=http_client,
        )
        model = GoogleModel(model_name, provider=provider)

    else:
        provider = OpenAIProvider(
            base_url=ai_model_url,
            api_key=api_key,
            http_client=http_client,
        )
        model = OpenAIChatModel(model_name, provider=provider)

    model_settings = None
    name = model_name.lower()
    if name.startswith("gpt-5") or name.startswith(("o1", "o3", "o4")):
        model_settings = OpenAIChatModelSettings(
            openai_reasoning_effort=AGENT_REASONING_EFFORT,
        )

    return Agent(
        model,
        instructions=[systemPrompt, businessContext],
        tools=[retrieve_context, search_properties],
        deps_type=AgentDeps,
        # Used only when no tool runs; after tools, agent_service builds the text.
        output_type=NormalResponse,
        model_settings=model_settings,
    )
