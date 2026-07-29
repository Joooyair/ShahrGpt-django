"""
Shared state for one agent request.

Tools write here (listings / FAQ snippets). The service reads these flags after
each router step to decide how to build the final user-facing text — the router
LLM does not write that text when a tool ran.
"""

from dataclasses import dataclass, field
from typing import Any

import httpx

from ai.agent_factory.response_types import PropertySearchResponseParams
from ai.agent_factory.usage_logging import UsageTracker


@dataclass
class ToolRunRecord:
    """One tool invocation within an agent turn (for persistence and analytics)."""

    tool_name: str
    arguments: dict[str, Any]
    result: Any
    duration_seconds: float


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
    # Ordered tool runs for this turn (search_properties, retrieve_context, …)
    tool_runs: list[ToolRunRecord] = field(default_factory=list)
