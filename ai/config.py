import os
from pathlib import Path

_PROJECT_ROOT = Path(__file__).resolve().parent.parent

system_prompt_path = r"ai/agent_factory/systemPrompt.txt"
business_context_path = r"ai/agent_factory/business_context.txt"

GAP_GPT_URL = "https://api.gapgpt.app/v1"
# GAP_GPT_URL = "https://api.openai.com/v1"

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

# Router model: picks tools (search / FAQ). Most of user wait is often here.
AGENT_MODEL = os.environ.get("AGENT_MODEL", "gpt-4o-mini")

# Second-pass model for FAQ answers only (no tools). Search uses a template.
LIGHT_REPLY_MODEL = os.environ.get("LIGHT_REPLY_MODEL", "gpt-4o-mini")

# embeddingUrl = "http://127.0.0.1:11434"
# qdrantUrl = "http://localhost:6333"
