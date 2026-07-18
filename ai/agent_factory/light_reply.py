"""
Second-pass LLM: cheap model, no tools, tiny prompts.

Heavy agent only picks tools. This writes the short user-facing line.
"""

from __future__ import annotations

import os

import httpx

from ai.config import GAP_GPT_URL, LIGHT_REPLY_MODEL

# Listing cards are already in the API response — this call only writes a short note.
_SEARCH_SYSTEM = """\
You are Gooya's real-estate assistant (Persian).
Write one short message for the user after a property search.
Rules:
- Persian only, friendly and concise (1–3 sentences).
- Do NOT list or repeat property titles/details; cards are shown in the UI.
- If results exist: briefly say some matches were found, then ask ONE refine question
  (neighborhood, size, budget, floor, elevator, or buy-vs-rent purpose).
- If no results: suggest widening price, size, or area.
- Plain text only. No JSON, markdown, or bullet lists.
"""

_FAQ_SYSTEM = """\
You are Gooya's real-estate assistant (Persian).
Answer using ONLY the provided FAQ context.
Rules:
- Persian only, concise.
- Do not invent facts missing from the context.
- Plain text only. No JSON or markdown fences.
"""


def _search_user_message(user_input: str, titles: list[str]) -> str:
    titles_block = "\n".join(f"- {t}" for t in titles) if titles else "(none)"
    return (
        f"User asked: {user_input}\n"
        f"Result count: {len(titles)}\n"
        f"Titles (for your awareness only — do not repeat them):\n{titles_block}"
    )


def _faq_user_message(user_input: str, contexts: list[str]) -> str:
    return f"User asked: {user_input}\n\nFAQ context:\n" + "\n\n".join(contexts)


async def write_light_reply(
    client: httpx.AsyncClient,
    *,
    user_input: str,
    kind: str,
    titles: list[str] | None = None,
    faq_contexts: list[str] | None = None,
) -> str:
    if kind == "search":
        system = _SEARCH_SYSTEM
        user_content = _search_user_message(user_input, titles or [])
    elif kind == "faq":
        system = _FAQ_SYSTEM
        user_content = _faq_user_message(user_input, faq_contexts or [])
    else:
        raise ValueError(f"unknown light reply kind: {kind}")

    api_key = os.getenv("GAP_GPT_API_KEY")
    url = GAP_GPT_URL.rstrip("/") + "/chat/completions"

    response = await client.post(
        url,
        headers={
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
        },
        json={
            "model": LIGHT_REPLY_MODEL,
            "messages": [
                {"role": "system", "content": system},
                {"role": "user", "content": user_content},
            ],
            "temperature": 0.4,
        },
    )
    response.raise_for_status()
    text = (
        response.json()
        .get("choices", [{}])[0]
        .get("message", {})
        .get("content", "")
        .strip()
    )
    if not text:
        raise RuntimeError("light reply model returned empty content")
    return text
