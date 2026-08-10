import os
from pathlib import Path

_PROJECT_ROOT = Path(__file__).resolve().parent.parent

system_prompt_path = r"ai/agent_factory/system_prompts/router_system.txt"
business_context_path = r"ai/agent_factory/system_prompts/business_context.txt"
faq_reply_system_path = r"ai/agent_factory/system_prompts/faq_reply_system.txt"
search_reply_system_path = r"ai/agent_factory/system_prompts/search_reply_system.txt"

PROVIDER = "openai"
# AI_MODEL_URL = "https://api.gapgpt.app/v1"
AI_MODEL_URL = "https://api.openai.com/v1"

gooya_api_base_url = "https://api.goooya.ir/"
gooya_base_url = "https://goooya.ir/"

embeddingUrl = os.environ.get("EMBEDDING_URL")
qdrantUrl = os.environ.get("QDRANT_URL")

# Set AGENT_LOGGING=true to enable agent debug logs in the terminal/file.
AGENT_LOGGING_ENABLED = os.environ.get("AGENT_LOGGING", "false").lower() in (
    "1",
    "true",
    "yes",
    "on",
)

# Agent process log file (step timings + tool/LLM details). Override with AGENT_LOG_FILE.
AGENT_LOG_FILE = Path(
    os.environ.get("AGENT_LOG_FILE", str(_PROJECT_ROOT / "logs" / "agent.log"))
)

# Per-request token/cost JSONL (one object per line). Default on; set false to disable.
AGENT_USAGE_LOGGING_ENABLED = os.environ.get("AGENT_USAGE_LOGGING", "true").lower() in (
    "1",
    "true",
    "yes",
    "on",
)
AGENT_USAGE_LOG_FILE = Path(
    os.environ.get(
        "AGENT_USAGE_LOG_FILE",
        str(_PROJECT_ROOT / "logs" / "agent_usage.jsonl"),
    )
)
# Durable running totals (easy to cat in prod). Same enable flag as JSONL.
AGENT_USAGE_SUMMARY_FILE = Path(
    os.environ.get(
        "AGENT_USAGE_SUMMARY_FILE",
        str(_PROJECT_ROOT / "logs" / "agent_usage_summary.json"),
    )
)

# Estimated USD per 1M tokens (GapGPT may differ; used for relative cost only).
# Defaults approximate OpenAI gpt-4o-mini list prices.
LLM_INPUT_USD_PER_1M = float(os.environ.get("LLM_INPUT_USD_PER_1M", "0.15"))
LLM_OUTPUT_USD_PER_1M = float(os.environ.get("LLM_OUTPUT_USD_PER_1M", "0.60"))
LLM_CACHED_INPUT_USD_PER_1M = float(
    os.environ.get("LLM_CACHED_INPUT_USD_PER_1M", "0.075")
)

# OpenAI SDK default connect timeout is 5s — too tight for GapGPT from some networks.
ROUTER_HTTP_CONNECT_TIMEOUT_S = float(
    os.environ.get("ROUTER_HTTP_CONNECT_TIMEOUT_S", "30")
)
ROUTER_HTTP_TIMEOUT_S = float(os.environ.get("ROUTER_HTTP_TIMEOUT_S", "120"))

# Router model: picks tools (search / FAQ). Most of user wait is often here.
AGENT_MODEL = os.environ.get("AGENT_MODEL", "gpt-4.1-mini")

# Router reasoning depth (pydantic-ai openai_reasoning_effort).
# "low" keeps tool-routing snappy; use "minimal" if GapGPT accepts it.
AGENT_REASONING_EFFORT = os.environ.get("AGENT_REASONING_EFFORT", "none")

# Second-pass model for property-search explanations (no tools).
SEARCH_REPLY_MODEL = os.environ.get("SEARCH_REPLY_MODEL", "gpt-4.1-nano")

# Second-pass model for FAQ answers (no tools).
FAQ_REPLY_MODEL = os.environ.get("FAQ_REPLY_MODEL", "gpt-4.1-nano")

# GPT-5 reasoning depth for light replies (Chat Completions: reasoning_effort).
# Default "low"; avoid medium/high here to keep replies fast/cheap.
LIGHT_REPLY_REASONING_EFFORT = os.environ.get(
    "LIGHT_REPLY_REASONING_EFFORT", "low"
)

# embeddingUrl = "http://127.0.0.1:11434"
# qdrantUrl = "http://localhost:6333"
