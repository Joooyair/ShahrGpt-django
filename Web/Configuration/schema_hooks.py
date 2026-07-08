HISTORY_TURN_SCHEMA = {
    "type": "object",
    "properties": {
        "user_input": {"type": "string"},
        "agent_response": {"type": "string"},
    },
    "required": ["user_input", "agent_response"],
}

AGENT_REQUEST_SCHEMA = {
    "type": "object",
    "properties": {
        "user_input": {
            "type": "string",
            "description": "The current user message.",
        },
        "history": {
            "type": "array",
            "description": "Optional. Up to 5 prior turns (user + assistant pairs).",
            "maxItems": 5,
            "items": HISTORY_TURN_SCHEMA,
        },
    },
    "required": ["user_input"],
}

PROPERTY_SCHEMA = {
    "type": "object",
    "properties": {
        "title": {"type": "string"},
        "image_url": {"type": "string"},
        "price": {"type": "string", "nullable": True},
        "mortgage": {"type": "string", "nullable": True},
        "rent": {"type": "string", "nullable": True},
        "measure": {"type": "number", "nullable": True},
        "rooms": {"type": "integer", "nullable": True},
        "floor": {"type": "string", "nullable": True},
        "location": {"type": "string", "nullable": True},
        "facilities": {"type": "string", "nullable": True},
        "agent": {"type": "string", "nullable": True},
        "agent_phonenumber": {"type": "string", "nullable": True},
        "summary": {"type": "string", "nullable": True},
        "property_url": {"type": "string"},
    },
}

AGENT_SUCCESS_RESPONSE_SCHEMA = {
    "oneOf": [
        {
            "type": "object",
            "title": "NormalResponse",
            "properties": {
                "explanation": {"type": "string"},
            },
            "required": ["explanation"],
        },
        {
            "type": "object",
            "title": "PropertySearchFinalResponse",
            "properties": {
                "properties": {
                    "type": "array",
                    "items": PROPERTY_SCHEMA,
                },
                "explanation": {"type": "string", "nullable": True},
            },
            "required": ["properties"],
        },
    ]
}

ERROR_DETAIL_SCHEMA = {
    "type": "object",
    "properties": {"detail": {"type": "string"}},
    "required": ["detail"],
}

ERROR_MESSAGE_SCHEMA = {
    "type": "object",
    "properties": {
        "error": {"type": "string"},
        "message": {"type": "string"},
    },
    "required": ["error", "message"],
}


def add_agent_async_view(result, generator, request, public):
    paths = result.setdefault("paths", {})

    paths["/agent/response/"] = {
        "post": {
            "operationId": "agent_response",
            "tags": ["agent"],
            "summary": "Get agent response",
            "description": (
                "Send the current user message and optionally up to 5 prior turns. "
                "The frontend manages history; nothing is stored on the server."
            ),
            "requestBody": {
                "required": True,
                "content": {
                    "application/json": {
                        "schema": AGENT_REQUEST_SCHEMA,
                        "examples": {
                            "first_message": {
                                "summary": "First message",
                                "value": {
                                    "user_input": "آپارتمان دو خوابه زیر ۵ میلیارد میخوام",
                                },
                            },
                            "follow_up": {
                                "summary": "Follow-up with history",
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
                        },
                    }
                },
            },
            "responses": {
                "200": {
                    "description": "Agent response",
                    "content": {
                        "application/json": {
                            "schema": AGENT_SUCCESS_RESPONSE_SCHEMA,
                            "examples": {
                                "text_answer": {
                                    "summary": "Text answer",
                                    "value": {
                                        "explanation": "برای خرید آپارتمان در تهران بهتر است بودجه، محله و متراژ را مشخص کنید.",
                                    },
                                },
                                "property_list_sale": {
                                    "summary": "Property search result (sale)",
                                    "value": {
                                        "properties": [
                                            {
                                                "title": "آپارتمان ۸۵ متری",
                                                "image_url": "https://example.com/image.jpg",
                                                "price": "4500000000",
                                                "measure": 85,
                                                "rooms": 2,
                                                "location": "سعادت‌آباد",
                                                "property_url": "https://goooya.ir/property/123",
                                            }
                                        ],
                                        "explanation": "کدام ویژگی برایتان مهم‌تر است؟",
                                    },
                                },
                                "property_list_rent": {
                                    "summary": "Property search result (rent)",
                                    "value": {
                                        "properties": [
                                            {
                                                "title": "آپارتمان ۷۵ متری",
                                                "image_url": "https://example.com/image.jpg",
                                                "mortgage": "300000000",
                                                "rent": "45000000",
                                                "measure": 75,
                                                "rooms": 2,
                                                "location": "ونک",
                                                "property_url": "https://goooya.ir/property/456",
                                            }
                                        ],
                                        "explanation": "کدام ویژگی برایتان مهم‌تر است؟",
                                    },
                                },
                            },
                        }
                    },
                },
                "400": {
                    "description": "Invalid request",
                    "content": {
                        "application/json": {
                            "schema": ERROR_DETAIL_SCHEMA,
                            "examples": {
                                "missing_input": {
                                    "summary": "Missing user_input",
                                    "value": {"detail": "user_input is required"},
                                },
                                "invalid_history": {
                                    "summary": "Invalid history",
                                    "value": {"detail": "history must be a list"},
                                },
                            },
                        }
                    },
                },
                "499": {
                    "description": "Request cancelled",
                    "content": {
                        "application/json": {"schema": ERROR_MESSAGE_SCHEMA}
                    },
                },
                "500": {
                    "description": "Agent failure",
                    "content": {
                        "application/json": {"schema": ERROR_MESSAGE_SCHEMA}
                    },
                },
                "504": {
                    "description": "Timeout",
                    "content": {
                        "application/json": {"schema": ERROR_MESSAGE_SCHEMA}
                    },
                },
            },
        }
    }

    return result
