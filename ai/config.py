import os

system_prompt_path= r"ai/agent_factory/systemPrompt.txt"
business_context_path = r"ai/agent_factory/business_context.txt"

GAP_GPT_URL="https://api.gapgpt.app/v1"
# GAP_GPT_URL="https://api.openai.com/v1"

gooya_api_base_url = "https://api.goooya.ir/"
gooya_base_url = "https://goooya.ir/"

embeddingUrl = os.environ.get('EMBEDDING_URL')
qdrantUrl = os.environ.get('QDRANT_URL')

# embeddingUrl = "http://127.0.0.1:11434"
# qdrantUrl = "http://localhost:6333"