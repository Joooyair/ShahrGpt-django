"""OpenAPI contract for POST /agent/response/."""

from typing import Literal

from pydantic import BaseModel, Field

from agent.constants import AGENT_TIMEOUT_SECONDS
from ai.agent_factory.param_types import NormalResponse, PropertySearchFinalResponse

AGENT_ENDPOINT_PATH = "/agent/response/"


class HistoryTurn(BaseModel):
    user_input: str = Field(description="Prior user message.")
    agent_response: str = Field(description="Prior assistant reply shown to the user.")


class AgentRequestBody(BaseModel):
    user_input: str = Field(description="The current user message.")
    conversation_id: str | None = Field(
        default=None,
        description=(
            "Optional. When authenticated, continue an existing conversation "
            "(UUID). Omit to start a new persisted conversation (requires JWT)."
        ),
    )
    history: list[HistoryTurn] | None = Field(
        default=None,
        max_length=5,
        description=(
            "Optional client-managed history (max 5 turns). "
            "Ignored on `/agent/response/` (server loads history for authenticated users). "
            "Use `/agent/widget/` for unauthenticated multi-turn client history."
        ),
    )


class AgentDetailError(BaseModel):
    detail: str


class AgentErrorBody(BaseModel):
    error: Literal["timeout", "cancelled", "agent_failure"]
    message: str


def _register_schema(components_schemas: dict, model: type[BaseModel]) -> str:
    schema = model.model_json_schema(ref_template="#/components/schemas/{model}")
    defs = schema.pop("$defs", None) or {}
    for name, def_schema in defs.items():
        components_schemas.setdefault(name, def_schema)
    name = schema.get("title", model.__name__)
    components_schemas[name] = schema
    return f"#/components/schemas/{name}"


def _schema_ref(components_schemas: dict, model: type[BaseModel]) -> dict:
    return {"$ref": _register_schema(components_schemas, model)}


REQUEST_EXAMPLES = {
    "first_message": {
        "summary": "First message (authenticated, new conversation)",
        "value": {
            "user_input": "آپارتمان دو خوابه زیر ۵ میلیارد میخوام",
        },
    },
    "continue_conversation": {
        "summary": "Continue persisted conversation (JWT required)",
        "value": {
            "user_input": "حالا با پارکینگ هم بگرد",
            "conversation_id": "a8098c1a-4f2e-4b5c-9d3e-1f2a3b4c5d6e",
        },
    },
    "follow_up_legacy": {
        "summary": "Unauthenticated follow-up with client history",
        "value": {
            "user_input": "حالا با پارکینگ هم بگرد",
            "history": [
                {
                    "user_input": "آپارتمان دو خوابه زیر ۵ میلیارد میخوام",
                    "agent_response": "چند ملک پیدا شد. محله مدنظرتون کجاست؟",
                }
            ],
        },
    },
}

SUCCESS_EXAMPLES = {
    "text_answer": {
        "summary": "Text-only answer",
        "description": "Returned when the agent answers without a property search result.",
        "value": {
            "explanation": "برای خرید آپارتمان در تهران بهتر است بودجه، محله و متراژ را مشخص کنید.",
        },
    },
    "property_list_sale": {
        "summary": "Property search result (sale)",
        "description": "Returned after search_properties runs for a purchase query.",
        "value": {
            "properties": [
                {
                    "title": "آپارتمان ۸۵ متری",
                    "image_url": "https://example.com/image.jpg",
                    "price": "4500000000",
                    "mortgage": None,
                    "rent": None,
                    "measure": 85,
                    "rooms": 2,
                    "floor": "۳ از ۴",
                    "location": "سعادت‌آباد",
                    "facilities": "پارکینگ، انباری",
                    "agent": "علی رضایی",
                    "agent_phonenumber": "09121234567",
                    "summary": "آپارتمان ۸۵ متری",
                    "property_url": "https://goooya.ir/properties/sample-sale",
                }
            ],
            "explanation": "کدام ویژگی برایتان مهم‌تر است؟",
        },
    },
    "property_list_rent": {
        "summary": "Property search result (rent)",
        "description": "Returned after search_properties runs for a rental query.",
        "value": {
            "properties": [
                {
                    "title": "آپارتمان ۷۵ متری",
                    "image_url": "https://example.com/image.jpg",
                    "price": None,
                    "mortgage": "300000000",
                    "rent": "45000000",
                    "measure": 75,
                    "rooms": 2,
                    "floor": "۲ از ۵",
                    "location": "ونک",
                    "facilities": "آسانسور، پارکینگ",
                    "agent": "مریم احمدی",
                    "agent_phonenumber": "09129876543",
                    "summary": "آپارتمان ۷۵ متری",
                    "property_url": "https://goooya.ir/properties/sample-rent",
                }
            ],
            "explanation": "کدام ویژگی برایتان مهم‌تر است؟",
        },
    },
}

BAD_REQUEST_EXAMPLES = {
    "invalid_json": {
        "summary": "Malformed JSON body",
        "value": {"detail": "Invalid JSON"},
    },
    "missing_input": {
        "summary": "Missing user_input",
        "value": {"detail": "user_input is required"},
    },
    "invalid_history_type": {
        "summary": "history is not a list",
        "value": {"detail": "history must be a list"},
    },
    "invalid_history_item": {
        "summary": "history item is not an object",
        "value": {"detail": "each history item must be an object"},
    },
    "invalid_history_fields": {
        "summary": "history fields are not strings",
        "value": {"detail": "user_input and agent_response must be strings"},
    },
    "empty_history_fields": {
        "summary": "Blank history values",
        "value": {"detail": "user_input and agent_response cannot be empty"},
    },
}

ERROR_EXAMPLES = {
    "timeout": {
        "summary": "Agent timeout",
        "value": {
            "error": "timeout",
            "message": "درخواست شما بیش از حد معمول طول کشید. لطفا چند لحظه دیگر تلاش کنید. ",
        },
    },
    "cancelled": {
        "summary": "Request cancelled",
        "value": {
            "error": "cancelled",
            "message": "Request was cancelled.",
        },
    },
    "agent_failure": {
        "summary": "Unhandled agent error",
        "value": {
            "error": "agent_failure",
            "message": "در پردازش درخواست شما مشکلی پیش آمد. لطفا بعدا تلاش کنید",
        },
    },
}


def add_agent_endpoint_to_schema(result: dict, generator, request, public) -> dict:
    components_schemas = result.setdefault("components", {}).setdefault("schemas", {})

    request_schema_ref = _schema_ref(components_schemas, AgentRequestBody)
    success_schema = {
        "oneOf": [
            _schema_ref(components_schemas, NormalResponse),
            _schema_ref(components_schemas, PropertySearchFinalResponse),
        ],
        "description": (
            "On success the payload is either a text-only answer (`NormalResponse`) "
            "or a property list with an optional follow-up question "
            "(`PropertySearchFinalResponse`)."
        ),
    }
    detail_schema_ref = _schema_ref(components_schemas, AgentDetailError)
    error_schema_ref = _schema_ref(components_schemas, AgentErrorBody)

    paths = result.setdefault("paths", {})
    paths[AGENT_ENDPOINT_PATH] = {
        "post": {
            "operationId": "agent_response",
            "tags": ["agent"],
            "summary": "Get agent response",
            "description": (
                "Async real-estate assistant endpoint.\n\n"
                "- Accepts the current `user_input`.\n"
                "- **Authenticated (JWT):** history is stored in PostgreSQL. "
                "Omit `conversation_id` to start a new chat; include it to continue. "
                "Response includes `conversation_id`.\n"
                "- **Unauthenticated:** one free message per browser session; "
                "further messages require JWT (`401`, code `anonymous_limit_exceeded`). "
                "Client `history` is ignored on this endpoint.\n"
                f"- Requests time out after {AGENT_TIMEOUT_SECONDS} seconds.\n\n"
                "**200 responses**\n"
                "- `NormalResponse`: `{ \"explanation\": \"...\" }`\n"
                "- `PropertySearchFinalResponse`: `{ \"properties\": [...], \"explanation\": \"...\"? }`\n"
                "  Property items use sale fields (`price`) and/or rent fields (`mortgage`, `rent`).\n"
                "- Persisted chats also return `conversation_id`."
            ),
            "security": [{"BearerAuth": []}, {}],
            "requestBody": {
                "required": True,
                "content": {
                    "application/json": {
                        "schema": request_schema_ref,
                        "examples": REQUEST_EXAMPLES,
                    }
                },
            },
            "responses": {
                "200": {
                    "description": (
                        "Successful agent response. Shape depends on whether a property search ran."
                    ),
                    "content": {
                        "application/json": {
                            "schema": success_schema,
                            "examples": SUCCESS_EXAMPLES,
                        }
                    },
                },
                "400": {
                    "description": "Invalid request body or history payload.",
                    "content": {
                        "application/json": {
                            "schema": detail_schema_ref,
                            "examples": BAD_REQUEST_EXAMPLES,
                        }
                    },
                },
                "401": {
                    "description": (
                        "Authentication required (invalid/missing JWT, "
                        "anonymous one-message limit exceeded, or conversation_id without auth)."
                    ),
                    "content": {
                        "application/json": {
                            "schema": detail_schema_ref,
                            "examples": {
                                "anonymous_limit": {
                                    "summary": "Anonymous message limit exceeded",
                                    "value": {
                                        "detail": "Authentication required",
                                        "message": "برای ادامه گفتگو لطفا وارد حساب کاربری خود شوید.",
                                        "code": "anonymous_limit_exceeded",
                                    },
                                },
                            },
                        }
                    },
                },
                "499": {
                    "description": "Client or server cancelled the in-flight agent request.",
                    "content": {
                        "application/json": {
                            "schema": error_schema_ref,
                            "examples": {"cancelled": ERROR_EXAMPLES["cancelled"]},
                        }
                    },
                },
                "500": {
                    "description": "Unexpected agent or upstream failure.",
                    "content": {
                        "application/json": {
                            "schema": error_schema_ref,
                            "examples": {"agent_failure": ERROR_EXAMPLES["agent_failure"]},
                        }
                    },
                },
                "504": {
                    "description": f"Agent did not finish within {AGENT_TIMEOUT_SECONDS} seconds.",
                    "content": {
                        "application/json": {
                            "schema": error_schema_ref,
                            "examples": {"timeout": ERROR_EXAMPLES["timeout"]},
                        }
                    },
                },
            },
        }
    }

    return result
