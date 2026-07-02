from dataclasses import dataclass, field

import httpx

from ai.agent_factory.param_types import PropertySearchResponseParams


@dataclass
class AgentDeps:
    http_client: httpx.AsyncClient
    search_was_called: bool = False
    properties: list[PropertySearchResponseParams] = field(default_factory=list)