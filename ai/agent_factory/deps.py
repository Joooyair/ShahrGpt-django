from dataclasses import dataclass, field

from ai.agent_factory.param_types import PropertySearchResponseParams


@dataclass
class AgentDeps:
    search_was_called: bool = False
    properties: list[PropertySearchResponseParams] = field(default_factory=list)
