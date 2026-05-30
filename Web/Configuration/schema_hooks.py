def add_agent_async_view(result, generator, request, public):
    # result is the OpenAPI dict drf-spectacular generated
    paths = result.setdefault("paths", {})

    paths["/agent/response/"] = {
        "post": {
            "operationId": "agent_response_async",
            "tags": ["agent"],
            "summary": "Get agent response (async)",
            "description": "Returns the agent response for the provided user_input.",
            "requestBody": {
                "required": True,
                "content": {
                    "application/json": {
                        "schema": {
                            "type": "object",
                            "properties": {
                                "user_input": {"type": "string"},
                            },
                            "required": ["user_input"],
                        }
                    }
                },
            },
            "responses": {
                "200": {
                    "description": "OK",
                    "content": {
                        "application/json": {
                            "schema": {
                                "type": "object",
                                "properties": {"agent-response": {"type": "string"}},
                            }
                        }
                    },
                },
                "400": {
                    "description": "Bad Request",
                    "content": {
                        "application/json": {
                            "schema": {
                                "type": "object",
                                "properties": {"detail": {"type": "string"}},
                                "required": ["detail"],
                            }
                        }
                    },
                },
            },
        }
    }

    return result
