"""Types shared between agent execution and chat persistence."""

from dataclasses import dataclass
from typing import Any

from ai.agent_factory.agent_logging import AgentRunTimer
from ai.agent_factory.deps import ToolRunRecord


@dataclass
class AgentRunResult:
    """Full agent turn: API payload plus data for chat persistence and analytics."""

    payload: dict
    response_path: str
    timer: AgentRunTimer
    tool_runs: list[ToolRunRecord]
    usage_record: dict | None
