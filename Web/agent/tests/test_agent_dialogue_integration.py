"""
Live multi-turn agent dialogue integration test.

Runs FAQ + property-search turns with accumulating history, checks that
follow-ups reuse prior context, and writes the full result (timings, replies,
search tool params, PASS/FAIL checks) to:

  logs/agent_dialogue_test.log

Terminal output stays minimal (Django ok/FAIL only). Agent step spam is muted
for this test; open the report file for details.

Requires GAP_GPT_API_KEY (and FAQ needs EMBEDDING_URL + QDRANT_URL).
Skipped automatically when credentials are missing.

Run inside Docker (from project root):

  .\test-dialogue.ps1
"""

from __future__ import annotations

import json
import logging
import os
import re
import unittest
from pathlib import Path
from time import monotonic
from typing import Any

from django.test import AsyncClient, SimpleTestCase
from django.urls import reverse

from ai.config import AGENT_MODEL, FAQ_REPLY_MODEL, SEARCH_REPLY_MODEL
from agent.tests.dialogue_report import DialogueTestReport


def _project_root() -> Path:
    return Path(__file__).resolve().parents[3]


def _load_dotenv_if_present() -> None:
    """Load key=value pairs from project .env into os.environ (no overwrite)."""
    env_path = _project_root() / ".env"
    if not env_path.is_file():
        return
    try:
        text = env_path.read_text(encoding="utf-8")
    except OSError:
        return
    for raw in text.splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        key = key.strip()
        value = value.strip().strip('"').strip("'")
        if key and key not in os.environ:
            os.environ[key] = value


_load_dotenv_if_present()


def _has_llm() -> bool:
    return bool(os.environ.get("GAP_GPT_API_KEY", "").strip())


def _has_faq_stack() -> bool:
    return bool(
        os.environ.get("EMBEDDING_URL", "").strip()
        and os.environ.get("QDRANT_URL", "").strip()
    )


# Each step: user message + what we expect from that turn.
# First turns mirror a real production chat (rent → FAQ → budget follow-up).
DIALOGUE_STEPS: list[dict[str, Any]] = [
    {
        "user_input": "ملک میخوام برای اجاره",
        "kind": "search",
        "expect_properties": True,
        "memory": False,
    },
    {
        "user_input": "گویا چیه",
        "kind": "faq",
        "expect_properties": False,
        "memory": False,
        "explanation_hints": ("گویا", "ملک", "املاک", "پلتفرم", "سایت"),
    },
    {
        # Relies on prior rent intent from history; budget should map to rent fields.
        "user_input": "میخوام قیمتش زیر ۳۰ میل باشع",
        "kind": "search_followup",
        "expect_properties": True,
        "memory": True,
        "memory_hints": ("اجاره", "رهن", "میلیون", "بودجه", "دماوند"),
    },
    {
        # FAQ follow-up — should stay on Gooya how-to, not restart cold.
        "user_input": "چجوری توش ملک آگهی کنم؟",
        "kind": "faq_followup",
        "expect_properties": False,
        "memory": True,
        "explanation_hints": (
            "آگهی",
            "ثبت",
            "حساب",
            "ورود",
            "اپ",
            "سایت",
            "گویا",
            "ملک",
        ),
    },
    {
        # Cross-topic memory: resume rent search with parking.
        "user_input": "همون اجاره قبلی رو دوباره بگرد، این بار با پارکینگ",
        "kind": "search_memory",
        "expect_properties": True,
        "memory": True,
        "memory_hints": ("اجاره", "پارکینگ", "میلیون", "رهن"),
    },
]


def _explanation_of(payload: dict | None) -> str:
    if not payload:
        return ""
    return str(payload.get("explanation") or "").strip()


def _has_properties(payload: dict | None) -> bool:
    if not payload:
        return False
    props = payload.get("properties")
    return isinstance(props, list)


def _contains_any(text: str, hints: tuple[str, ...]) -> bool:
    lowered = text.casefold()
    return any(h.casefold() in lowered for h in hints)


_PARAMS_LOG_RE = re.compile(
    r"LLM-filled Gooya API params:\s*(\{.*\})\s*\Z",
    re.DOTALL,
)
_FAQ_SNIPPETS_LOG_RE = re.compile(
    r"FAQ snippets returned by Qdrant:\s*(\[.*\])\s*\Z",
    re.DOTALL,
)


class _AgentToolLogHandler(logging.Handler):
    """
    Same source as terminal/agent.log: listens to logger 'shahrgpt.agent'
    for search params (log_property_search_params) and FAQ snippets (log_faq_hits).
    """

    def __init__(self) -> None:
        super().__init__(level=logging.INFO)
        self.search_params: list[dict] = []
        self.faq_snippets: list[list[dict]] = []

    def emit(self, record: logging.LogRecord) -> None:
        try:
            message = record.getMessage()
        except Exception:
            return
        params_match = _PARAMS_LOG_RE.search(message)
        if params_match:
            try:
                self.search_params.append(json.loads(params_match.group(1)))
            except json.JSONDecodeError:
                return
            return
        faq_match = _FAQ_SNIPPETS_LOG_RE.search(message)
        if faq_match:
            try:
                parsed = json.loads(faq_match.group(1))
            except json.JSONDecodeError:
                return
            if isinstance(parsed, list):
                self.faq_snippets.append(parsed)


@unittest.skipUnless(_has_llm(), "GAP_GPT_API_KEY not set — skipping live agent dialogue test")
class AgentDialogueIntegrationTests(SimpleTestCase):
    """Live HTTP dialogue: search + FAQ + history memory, with timing report."""

    async def test_dialogue_history_memory_faq_and_search(self):
        # Needed so log_property_search_params() actually emits (same as agent.log).
        os.environ["AGENT_LOGGING"] = "true"
        import ai.config as ai_config
        import ai.agent_factory.agent_logging as agent_logging

        ai_config.AGENT_LOGGING_ENABLED = True
        agent_logging.AGENT_LOGGING_ENABLED = True

        if any(s["kind"].startswith("faq") for s in DIALOGUE_STEPS) and not _has_faq_stack():
            self.skipTest(
                "EMBEDDING_URL / QDRANT_URL not set — FAQ turns need the RAG stack"
            )

        report = DialogueTestReport()
        report.start(
            dialogue_name="faq_and_property_search_with_memory",
            models={
                "router": AGENT_MODEL,
                "search_reply": SEARCH_REPLY_MODEL,
                "faq_reply": FAQ_REPLY_MODEL,
            },
        )

        client = AsyncClient()
        url = reverse("Agent:get-agent-widget-response")
        history: list[dict[str, str]] = []
        soft_failures: list[str] = []

        # Same logger as agent.log / terminal — capture params for the report file,
        # but mute StreamHandlers so results are not dumped into the terminal.
        agent_logger = logging.getLogger("shahrgpt.agent")
        agent_logger.setLevel(logging.INFO)
        muted_console: list[logging.Handler] = []
        for handler in list(agent_logger.handlers):
            if isinstance(handler, logging.StreamHandler) and not isinstance(
                handler, logging.FileHandler
            ):
                agent_logger.removeHandler(handler)
                muted_console.append(handler)

        params_handler = _AgentToolLogHandler()
        agent_logger.addHandler(params_handler)

        # httpx request lines are noise for this test; keep them out of the terminal.
        httpx_logger = logging.getLogger("httpx")
        prev_httpx_level = httpx_logger.level
        httpx_logger.setLevel(logging.WARNING)

        try:
            for index, step in enumerate(DIALOGUE_STEPS, start=1):
                user_input = step["user_input"]
                body = {"user_input": user_input}
                if history:
                    body["history"] = history

                params_before = len(params_handler.search_params)
                faq_before = len(params_handler.faq_snippets)
                started = monotonic()
                status_code: int | None = None
                payload: dict | None = None
                error: str | None = None
                try:
                    response = await client.post(
                        url,
                        data=json.dumps(body, ensure_ascii=False),
                        content_type="application/json",
                    )
                    status_code = response.status_code
                    try:
                        payload = response.json()
                    except Exception:
                        payload = None
                        error = f"non-JSON body: {response.content[:300]!r}"
                except Exception as exc:
                    error = f"{type(exc).__name__}: {exc}"
                response_time_s = monotonic() - started

                tool_params = None
                if len(params_handler.search_params) > params_before:
                    tool_params = params_handler.search_params[-1]

                faq_snippets = None
                if len(params_handler.faq_snippets) > faq_before:
                    faq_snippets = params_handler.faq_snippets[-1]

                checks = self._evaluate_turn(
                    step,
                    status_code,
                    payload,
                    error,
                    tool_params=tool_params,
                    faq_snippets=faq_snippets,
                )
                for name, ok, detail in checks:
                    if not ok:
                        soft_failures.append(f"turn {index} [{name}]: {detail}")

                report.record_turn(
                    turn_index=index,
                    user_input=user_input,
                    history_turns=len(history),
                    response_time_s=response_time_s,
                    status_code=status_code,
                    payload=payload,
                    expected_kind=step["kind"],
                    checks=checks,
                    error=error,
                    tool_params=tool_params,
                    faq_snippets=faq_snippets,
                )

                # Grow history like a real client (even on soft failures).
                explanation = _explanation_of(payload)
                if status_code == 200 and explanation:
                    history.append(
                        {
                            "user_input": user_input,
                            "agent_response": explanation,
                        }
                    )
        finally:
            agent_logger.removeHandler(params_handler)
            for handler in muted_console:
                agent_logger.addHandler(handler)
            httpx_logger.setLevel(prev_httpx_level)

        report_path = report.finish()

        hard_errors = [
            f
            for f in soft_failures
            if "http_ok" in f or "non_empty_explanation" in f or "no_transport_error" in f
        ]
        if hard_errors:
            self.fail(
                "Dialogue integration hard failures:\n- "
                + "\n- ".join(hard_errors)
                + f"\nSee report: {report_path}"
            )

        # Memory / path checks are soft but still fail the test if any miss —
        # the report still contains full timings and replies.
        if soft_failures:
            self.fail(
                "Dialogue integration check failures:\n- "
                + "\n- ".join(soft_failures)
                + f"\nSee report: {report_path}"
            )

    def _evaluate_turn(
        self,
        step: dict[str, Any],
        status_code: int | None,
        payload: dict | None,
        error: str | None,
        *,
        tool_params: dict | None = None,
        faq_snippets: list[dict] | None = None,
    ) -> list[tuple[str, bool, str]]:
        checks: list[tuple[str, bool, str]] = []

        checks.append(
            (
                "no_transport_error",
                error is None,
                "ok" if error is None else error,
            )
        )
        checks.append(
            (
                "http_ok",
                status_code == 200,
                f"status={status_code}",
            )
        )

        explanation = _explanation_of(payload)
        checks.append(
            (
                "non_empty_explanation",
                bool(explanation),
                f"len={len(explanation)}",
            )
        )

        has_props = _has_properties(payload)
        if step.get("expect_properties"):
            checks.append(
                (
                    "search_returned_properties_key",
                    has_props,
                    "properties present" if has_props else "missing properties list",
                )
            )
            checks.append(
                (
                    "search_tool_params_logged",
                    isinstance(tool_params, dict) and bool(tool_params),
                    (
                        f"keys={sorted(tool_params)}"
                        if isinstance(tool_params, dict)
                        else "missing tool params"
                    ),
                )
            )
        else:
            checks.append(
                (
                    "faq_or_text_without_listings",
                    not has_props,
                    "no properties (expected for FAQ/text)"
                    if not has_props
                    else "unexpected properties on FAQ/text turn",
                )
            )
            if str(step.get("kind", "")).startswith("faq"):
                checks.append(
                    (
                        "faq_qdrant_snippets_logged",
                        isinstance(faq_snippets, list) and bool(faq_snippets),
                        (
                            f"count={len(faq_snippets)}"
                            if isinstance(faq_snippets, list)
                            else "missing FAQ snippets"
                        ),
                    )
                )

        hints = step.get("explanation_hints") or ()
        if hints and explanation:
            checks.append(
                (
                    "explanation_topic_hints",
                    _contains_any(explanation, tuple(hints)),
                    f"looked for any of {hints}",
                )
            )

        if step.get("memory"):
            # Follow-up must not collapse into a generic greeting / empty ask.
            generic_resets = (
                "سلام",
                "چطور می‌تونم کمکتون کنم",
                "چه کمکی از دستم برمیاد",
            )
            looks_reset = any(g in explanation for g in generic_resets) and len(
                explanation
            ) < 80
            memory_ok = bool(explanation) and not looks_reset
            detail = "continued conversation"
            memory_hints = step.get("memory_hints") or ()
            if memory_hints and explanation:
                hint_hit = _contains_any(explanation, tuple(memory_hints))
                # Soft: either wording overlap OR (for search) properties came back.
                memory_ok = memory_ok and (hint_hit or has_props)
                detail = (
                    f"hint_hit={hint_hit}, has_properties={has_props}"
                )
            checks.append(("remembers_prior_context", memory_ok, detail))

        return checks
