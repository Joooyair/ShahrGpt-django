import os
from pathlib import Path

_PROJECT_ROOT = Path(__file__).resolve().parent.parent

system_prompt_path= r"ai/agent_factory/systemPrompt.txt"
business_context_path = r"ai/agent_factory/business_context.txt"

GAP_GPT_URL="https://api.gapgpt.app/v1"
# GAP_GPT_URL="https://api.openai.com/v1"

gooya_api_base_url = "https://api.goooya.ir/"
gooya_base_url = "https://goooya.ir/"

embeddingUrl = os.environ.get('EMBEDDING_URL')
qdrantUrl = os.environ.get('QDRANT_URL')

# Set AGENT_LOGGING=false to disable agent debug logs in the terminal/file.
AGENT_LOGGING_ENABLED = os.environ.get("AGENT_LOGGING", "false").lower() in (
    "1", "true", "yes", "on",
)

# Agent process log file (step timings + tool/LLM details). Override with AGENT_LOG_FILE.
AGENT_LOG_FILE = Path(
    os.environ.get("AGENT_LOG_FILE", str(_PROJECT_ROOT / "logs" / "agent.log"))
)

# Model that picks tools (search / FAQ). Keep this fast — most of user wait is here.
AGENT_MODEL = os.environ.get("AGENT_MODEL", "gpt-4o-mini")

# Cheap/fast model for the tool-free final explanation (after search).
LIGHT_REPLY_MODEL = os.environ.get("LIGHT_REPLY_MODEL", "gpt-4o-mini")

# When FAQ RAG top-hit score is >= this, skip the second LLM and return the FAQ answer.
FAQ_DIRECT_ANSWER_MIN_SCORE = float(
    os.environ.get("FAQ_DIRECT_ANSWER_MIN_SCORE", "0.55")
)
# Or when this fraction of query tokens match the FAQ question/keywords (e.g. گویا چیه → گویا چیست).
FAQ_DIRECT_ANSWER_MIN_LEXICAL = float(
    os.environ.get("FAQ_DIRECT_ANSWER_MIN_LEXICAL", "0.75")
)

# embeddingUrl = "http://127.0.0.1:11434"
# qdrantUrl = "http://localhost:6333"