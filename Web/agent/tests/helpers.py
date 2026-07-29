"""Shared helpers for agent app tests."""

from django.contrib.auth import get_user_model
from django.urls import reverse
from rest_framework.test import APIClient

from agent.services.run_types import AgentRunResult
from ai.agent_factory.agent_logging import AgentRunTimer
from ai.agent_factory.deps import ToolRunRecord


def create_user(**params):
    defaults = {
        "phonenumber": "09120000099",
        "password": "testpass123",
    }
    defaults.update(params)
    return get_user_model().objects.create_user(**defaults)


def get_access_token(client: APIClient, phone: str, password: str) -> str:
    response = client.post(
        reverse("Accounts:login"),
        data={"phonenumber": phone, "password": password},
        format="json",
    )
    assert response.status_code == 200
    return response.data["access"]


def make_agent_run_result(
    payload: dict | None = None,
    *,
    response_path: str = "text",
    tool_runs: list[ToolRunRecord] | None = None,
    usage_record: dict | None = None,
) -> AgentRunResult:
    return AgentRunResult(
        payload=payload or {"explanation": "پاسخ آزمایشی"},
        response_path=response_path,
        timer=AgentRunTimer(),
        tool_runs=tool_runs or [],
        usage_record=usage_record,
    )
