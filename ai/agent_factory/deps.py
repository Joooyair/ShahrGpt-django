from dataclasses import dataclass, field

import httpx

from ai.agent_factory.param_types import PropertySearchResponseParams


@dataclass
class AgentDeps:
    http_client: httpx.AsyncClient
    search_was_called: bool = False
    properties: list[PropertySearchResponseParams] = field(default_factory=list)
    # Strong FAQ hit → return as-is (no second LLM).
    faq_direct_answer: str | None = None
    faq_direct_score: float | None = None
    # Weaker FAQ hits → light model writes the answer from these snippets.
    faq_contexts: list[str] = field(default_factory=list)
