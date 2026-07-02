from pydantic_ai.messages import ModelRequest, ModelResponse, TextPart, UserPromptPart

MAX_HISTORY_TURNS = 5


def parse_history(raw:list|None) -> list[dict]:
    if raw is None:
        return []
    if not isinstance(raw, list):
        raise ValueError("history must be a list")

    turns = []
    for item in raw[-MAX_HISTORY_TURNS:]:
        if not isinstance(item, dict):
            raise ValueError("each history item must be an object")

        user_input = item.get("user_input")
        agent_response = item.get("agent_response")
        if not isinstance(user_input, str) or not isinstance(agent_response, str):
            raise ValueError("user_input and agent_response must be strings")
        if not user_input.strip() or not agent_response.strip():
            raise ValueError("user_input and agent_response cannot be empty")

        turns.append({
            "user_input": user_input.strip(),
            "agent_response": agent_response.strip(),
        })

    return turns


def build_message_history(turns: list[dict]) -> list:
    messages = []
    for turn in turns:
        messages.append(
            ModelRequest(parts=[UserPromptPart(content=turn["user_input"])])
        )
        messages.append(
            ModelResponse(parts=[TextPart(content=turn["agent_response"])])
        )
    return messages
