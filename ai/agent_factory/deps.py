from dataclasses import dataclass, field

import httpx

from ai.agent_factory.param_types import PropertySearchResponseParams


@dataclass
class AgentDeps:
    http_client: httpx.AsyncClient
    search_was_called: bool = False
    properties: list[PropertySearchResponseParams] = field(default_factory=list)
    # FAQ snippets (Q+A) for the light model to synthesize a reply.
    faq_contexts: list[str] = field(default_factory=list)
