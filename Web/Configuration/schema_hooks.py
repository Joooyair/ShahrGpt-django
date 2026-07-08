from agent.api.openapi import add_agent_endpoint_to_schema


def add_agent_async_view(result, generator, request, public):
    return add_agent_endpoint_to_schema(result, generator, request, public)
