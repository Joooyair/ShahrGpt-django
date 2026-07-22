"""
FAQ-only second LLM call: no tools, small prompts.

The router agent only picks tools. After retrieve_context, this writes the
user-facing Persian answer from the FAQ snippets stored on AgentDeps.

Property search does NOT use this module — it uses a fixed template in
agent_service (listing cards are already in the API payload).
"""

from __future__ import annotations

import os

import httpx

from ai.config import GAP_GPT_URL, LIGHT_REPLY_MODEL

_FAQ_SYSTEM = """\
You are Gooya's real-estate assistant (Persian).
You receive several FAQ snippets (Q/A). Write one helpful answer for the user.
Rules:
- Persian only, clear and practical (a few short sentences is fine).
- Use the snippets that best match the user's intent; ignore irrelevant ones.
- For how-to questions (چجوری / چگونه / چطور), prefer procedural / how-to snippets
  over yes/no disclaimer snippets.
- Do not invent facts that are not in the snippets.
- Plain text only. No JSON or markdown fences.
"""


def _faq_user_message(user_input: str, contexts: list[str]) -> str:
    numbered = "\n\n".join(
        f"[{i}]\n{block}" for i, block in enumerate(contexts, start=1)
    )
    return (
        f"User asked: {user_input}\n\n"
        f"FAQ snippets:\n{numbered}\n\n"
        "Answer the user's question using the most relevant snippet(s)."
    )


async def write_faq_reply(
    client: httpx.AsyncClient,
    *,
    user_input: str,
    faq_contexts: list[str],
    timeout_s: float = 8.0,
) -> str:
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
                {"role": "system", "content": _FAQ_SYSTEM},
                {
                    "role": "user",
                    "content": _faq_user_message(user_input, faq_contexts),
                },
            ],
            "temperature": 0.4,
        },
        timeout=timeout_s,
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
        raise RuntimeError("FAQ reply model returned empty content")
    return text
