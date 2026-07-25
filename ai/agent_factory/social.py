"""Detect pure social / greeting messages that must not trigger tools."""

from __future__ import annotations

import re

# Bare greetings / thanks / bye — no property or FAQ intent.
_SOCIAL_ONLY = re.compile(
    r"""^
    [\s\W_]*
    (?:
        سلام(?:\s*علیک(?:وم|م))?
        | درود
        | صبح\s*بخیر
        | عصر\s*بخیر
        | شب\s*بخیر
        | خداحافظ
        | خدانگهدار
        | bye|goodbye
        | hi+|hello|hey
        | ممنون(?:م)?
        | مرسی
        | thanks|thank\s*you
        | خوبی\??
        | چطوری\??
        | چه\s*خبر\??
    )
    (?:\s+(?:خوبی\??|چطوری\??|چه\s*خبر\??|خوبم|مرسی|ممنون(?:م)?))*
    [\s\W_]*$
    """,
    re.IGNORECASE | re.UNICODE | re.VERBOSE,
)

_DEFAULT_GREETING = (
    "سلام! من شهرGPT، دستیار املاک گویا هستم. "
    "چطور می‌توانم کمکتان کنم؟ می‌توانید ملک جستجو کنید "
    "یا درباره خدمات گویا بپرسید."
)


def is_social_only_message(text: str) -> bool:
    """True when the message is only a greeting / thanks / short social phrase."""
    if not text or not text.strip():
        return False
    return bool(_SOCIAL_ONLY.match(text.strip()))


def social_only_reply(text: str) -> str:
    """Fixed formal Persian reply for social-only turns (no LLM / no tools)."""
    lowered = text.strip().lower()
    if any(w in lowered for w in ("ممنون", "مرسی", "thank", "thanks")):
        return (
            "خواهش می‌کنم. اگر سؤال دیگری درباره املاک یا گویا دارید، "
            "در خدمتم."
        )
    if any(w in lowered for w in ("خداحافظ", "خدانگهدار", "bye", "goodbye")):
        return "خداحافظ. هر زمان برای جستجوی ملک یا سؤال درباره گویا آماده‌ام."
    return _DEFAULT_GREETING
