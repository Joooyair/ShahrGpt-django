"""
Shared state for one agent request.

Tools write here (listings / FAQ snippets). The service reads these flags after
each router step to decide how to build the final user-facing text — the router
LLM does not write that text when a tool ran.
"""

from dataclasses import dataclass, field

import httpx

from ai.agent_factory.response_types import PropertySearchResponseParams
from ai.agent_factory.usage_logging import UsageTracker


@dataclass
class AgentDeps:
    http_client: httpx.AsyncClient | None = None
    # Set by search_properties
    search_was_called: bool = False
    properties: list[PropertySearchResponseParams] = field(default_factory=list)
    # Set by retrieve_context — Q/A blocks for the FAQ reply LLM
    faq_contexts: list[str] = field(default_factory=list)
    # Token / cost accumulator for this request
    usage: UsageTracker = field(default_factory=UsageTracker)
