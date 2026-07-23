"""
Second-pass LLM calls: no tools, small prompts.

The router agent only picks tools. After a tool runs, these helpers write the
user-facing Persian explanation from compact context on AgentDeps.

- FAQ: Q/A snippets (FAQ_REPLY_MODEL)
- Search: listing titles (+ user input + short history) (LIGHT_REPLY_MODEL)
"""

from __future__ import annotations

import os
from dataclasses import dataclass

import httpx

from ai.config import (
    FAQ_REPLY_MODEL,
    GAP_GPT_URL,
    LIGHT_REPLY_MODEL,
    LIGHT_REPLY_REASONING_EFFORT,
)
from ai.agent_factory.usage_logging import UsageSnapshot, snapshot_from_openai_usage

_FAQ_SYSTEM = """\
You are Gooya's real-estate assistant. Reply in professional Persian
(ادبی و مؤدبانه، خطاب با «شما» — نه لحن خودمانی یا محاوره‌ای).

You get a few FAQ snippets (Q/A). Write a clear, polished answer for the user.

Rules:
- Persian only; formal professional tone. Avoid slang and spoken shortenings
  (e.g. avoid «اینه»، «بهت»، «می‌کنه»، «می‌شن» — use complete formal forms).
- Answer the user's actual question. Ground every claim in the snippets —
  do not invent facts, numbers, policies, or services that are not there.
- When the snippets contain useful detail, you may write a fuller reply
  (a short paragraph or a few sentences) and weave in relevant points smoothly.
- Prefer the best-matching snippet(s); skip irrelevant ones. Do not force every
  snippet in, and do not stitch FAQ sentences into a checklist of capabilities.
- For how-to questions (چجوری / چگونه / چطور), prefer procedural snippets over
  yes/no disclaimers, and explain the steps clearly when the snippets allow it.
- If snippets are thin or off-topic, keep the answer short and honest rather than
  padding with guesses.
- Plain text only. No JSON, bullets, or markdown fences.
"""

_SEARCH_SYSTEM = """\
You are Gooya's real-estate assistant (Persian).
The UI already shows property listing cards to the user. You only write a short
accompanying message (explanation), not the cards themselves.
Rules:
- Persian only; a few short sentences.
- Acknowledge the search result using the titles you are given (or that none matched).
- Do not invent prices, addresses, amenities, or other facts not in the titles.
- Do not paste a long numbered dump of every title; at most mention one or two
  if it helps, then guide the user (narrow filters, change budget/area, etc.).
- Use recent chat history when it clarifies what they wanted.
- Plain text only. No JSON or markdown fences.
"""


@dataclass(frozen=True)
class LightReplyResult:
    text: str
    usage: UsageSnapshot


def _faq_user_message(user_input: str, contexts: list[str]) -> str:
    numbered = "\n\n".join(
        f"[{i}]\n{block}" for i, block in enumerate(contexts, start=1)
    )
    return (
        f"User asked: {user_input}\n\n"
        f"FAQ snippets (best first):\n{numbered}\n\n"
        "Write a professional formal Persian reply (شما), "
        "grounded only in these snippets. "
        "Use as much relevant detail as the snippets provide; "
        "do not invent anything missing from them. "
        "Skip irrelevant snippets. Avoid colloquial spoken Persian."
    )


def _format_history(history: list[dict] | None) -> str:
    if not history:
        return "(none)"
    lines: list[str] = []
    for i, turn in enumerate(history, start=1):
        user = turn.get("user_input", "")
        agent = turn.get("agent_response", "")
        lines.append(f"Turn {i}\nUser: {user}\nAssistant: {agent}")
    return "\n\n".join(lines)


def _search_user_message(
    user_input: str,
    titles: list[str],
    history: list[dict] | None,
) -> str:
    if titles:
        titled = "\n".join(f"- {t}" for t in titles)
        result_block = f"Found {len(titles)} listing(s):\n{titled}"
    else:
        result_block = "Found 0 listings (no matches)."
    return (
        f"Recent history:\n{_format_history(history)}\n\n"
        f"Current user message: {user_input}\n\n"
        f"{result_block}\n\n"
        "Write the short Persian explanation that accompanies the listing cards."
    )


def _uses_reasoning_effort(model: str) -> bool:
    """GPT-5 / o-series accept reasoning_effort; sampling params often rejected."""
    name = model.lower()
    return name.startswith("gpt-5") or name.startswith("o1") or name.startswith("o3") or name.startswith("o4")


async def _chat_completion(
    client: httpx.AsyncClient,
    *,
    model: str,
    system: str,
    user: str,
    timeout_s: float,
    temperature: float,
    reasoning_effort: str | None = None,
) -> LightReplyResult:
    api_key = os.getenv("GAP_GPT_API_KEY")
    url = GAP_GPT_URL.rstrip("/") + "/chat/completions"

    payload: dict = {
        "model": model,
        "messages": [
            {"role": "system", "content": system},
            {"role": "user", "content": user},
        ],
    }
    # Chat Completions: top-level reasoning_effort (not reasoning.effort).
    # Keep light replies fast — "minimal" / "low", not medium/high.
    if reasoning_effort and _uses_reasoning_effort(model):
        payload["reasoning_effort"] = reasoning_effort
    else:
        payload["temperature"] = temperature

    response = await client.post(
        url,
        headers={
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
        },
        json=payload,
        timeout=timeout_s,
    )
    response.raise_for_status()
    body = response.json()
    text = (
        body.get("choices", [{}])[0]
        .get("message", {})
        .get("content", "")
        .strip()
    )
    if not text:
        raise RuntimeError("Light reply model returned empty content")
    return LightReplyResult(
        text=text,
        usage=snapshot_from_openai_usage(body.get("usage")),
    )


async def write_faq_reply(
    client: httpx.AsyncClient,
    *,
    user_input: str,
    faq_contexts: list[str],
    timeout_s: float = 30.0,
) -> LightReplyResult:
    return await _chat_completion(
        client,
        model=FAQ_REPLY_MODEL,
        system=_FAQ_SYSTEM,
        user=_faq_user_message(user_input, faq_contexts),
        timeout_s=timeout_s,
        temperature=0.4,
        reasoning_effort=LIGHT_REPLY_REASONING_EFFORT,
    )


async def write_search_reply(
    client: httpx.AsyncClient,
    *,
    user_input: str,
    titles: list[str],
    history: list[dict] | None = None,
    timeout_s: float = 12.0,
) -> LightReplyResult:
    return await _chat_completion(
        client,
        model=LIGHT_REPLY_MODEL,
        system=_SEARCH_SYSTEM,
        user=_search_user_message(user_input, titles, history),
        timeout_s=timeout_s,
        temperature=0.4,
        reasoning_effort=LIGHT_REPLY_REASONING_EFFORT,
    )
