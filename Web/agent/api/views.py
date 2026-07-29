import asyncio
import json
import logging
from django.http import HttpResponse, JsonResponse
from django.views import View
from django.utils.decorators import method_decorator
from django.views.decorators.csrf import csrf_exempt

from agent.constants import (
    AGENT_TIMEOUT_SECONDS,
    ANONYMOUS_LIMIT_CODE,
    ANONYMOUS_LIMIT_DETAIL,
    ANONYMOUS_LIMIT_MESSAGE,
)
from agent.services import agent_service
from agent.services.anonymous_limit import (
    async_anonymous_limit_exceeded,
    async_mark_anonymous_message_used,
)
from agent.services.auth import get_authenticated_user
from agent.services.chat_persistence import (
    create_conversation,
    get_conversation_for_user,
    load_history_turns,
    parse_conversation_public_id,
    persist_agent_turn,
)
from agent.services.history import parse_history

logger = logging.getLogger(__name__)


async def async_json_response(data, status=200, json_dumps_params=None):
    if json_dumps_params is None:
        json_dumps_params = {"ensure_ascii": False}

    content = await asyncio.to_thread(json.dumps, data, **json_dumps_params)
    return HttpResponse(content, content_type="application/json", status=status)


async def _resolve_authenticated_conversation(request, body: dict):
    """Load history from DB and bind a conversation for authenticated chat."""
    user = await get_authenticated_user(request)
    if user is None:
        raise ValueError("Authentication required for persisted chat")

    raw_conversation_id = body.get("conversation_id")
    conversation = None

    if raw_conversation_id is not None:
        try:
            public_id = parse_conversation_public_id(raw_conversation_id)
        except ValueError as exc:
            raise ValueError(str(exc))
        conversation = await asyncio.to_thread(
            get_conversation_for_user, user, public_id
        )
        if conversation is None:
            raise ValueError("conversation not found")
    else:
        conversation = await asyncio.to_thread(create_conversation, user)

    history = await asyncio.to_thread(load_history_turns, conversation)
    return history, conversation


@method_decorator(csrf_exempt, name="dispatch")
class GetAgentResponseView(View):
    async def post(self, request, *args, **kwargs):
        try:
            body = await asyncio.to_thread(json.loads, request.body)
        except json.JSONDecodeError:
            return JsonResponse({"detail": "Invalid JSON"}, status=400)

        user_input = body.get("user_input")

        if not user_input:
            return JsonResponse({"detail": "user_input is required"}, status=400)

        user = await get_authenticated_user(request)

        if body.get("conversation_id") is not None and user is None:
            return JsonResponse(
                {"detail": "Authentication required for conversation_id"},
                status=401,
            )

        if user is None:
            if await async_anonymous_limit_exceeded(request):
                return JsonResponse(
                    {
                        "detail": ANONYMOUS_LIMIT_DETAIL,
                        "message": ANONYMOUS_LIMIT_MESSAGE,
                        "code": ANONYMOUS_LIMIT_CODE,
                    },
                    status=401,
                )
            history = []
            conversation = None
        else:
            try:
                history, conversation = await _resolve_authenticated_conversation(
                    request,
                    body,
                )
            except ValueError as e:
                return JsonResponse({"detail": str(e)}, status=400)

        try:
            run = await asyncio.wait_for(
                agent_service.get_agent_response(user_input, history=history),
                timeout=AGENT_TIMEOUT_SECONDS,
            )

            response_payload = dict(run.payload)
            if conversation is not None:
                await asyncio.to_thread(
                    persist_agent_turn,
                    conversation=conversation,
                    user_input=user_input,
                    run=run,
                )
                response_payload["conversation_id"] = str(conversation.public_id)
            elif user is None:
                await async_mark_anonymous_message_used(request)

            return await async_json_response(response_payload, status=200)

        except asyncio.TimeoutError:
            return await async_json_response(
                {
                    "error": "timeout",
                    "message": "درخواست شما بیش از حد معمول طول کشید. لطفا چند لحظه دیگر تلاش کنید. ",
                },
                status=504,
            )

        except asyncio.CancelledError:
            return await async_json_response(
                {
                    "error": "cancelled",
                    "message": "Request was cancelled.",
                },
                status=499,
            )

        except Exception as e:
            await asyncio.to_thread(
                logger.error, "An error occurred in the agent view", exc_info=e
            )

            return await async_json_response(
                {
                    "error": "agent_failure",
                    "message": "در پردازش درخواست شما مشکلی پیش آمد. لطفا بعدا تلاش کنید",
                },
                status=500,
            )


@method_decorator(csrf_exempt, name="dispatch")
class GetAgentWidgetResponseView(View):
    """Unauthenticated widget endpoint — no server-side history persistence."""

    async def post(self, request, *args, **kwargs):
        try:
            body = await asyncio.to_thread(json.loads, request.body)
        except json.JSONDecodeError:
            return JsonResponse({"detail": "Invalid JSON"}, status=400)

        user_input = body.get("user_input")

        if not user_input:
            return JsonResponse({"detail": "user_input is required"}, status=400)

        try:
            history = parse_history(body.get("history"))
        except ValueError as e:
            return JsonResponse({"detail": str(e)}, status=400)

        try:
            run = await asyncio.wait_for(
                agent_service.get_agent_response(user_input, history=history),
                timeout=AGENT_TIMEOUT_SECONDS,
            )

            return await async_json_response(run.payload, status=200)

        except asyncio.TimeoutError:
            return await async_json_response(
                {
                    "error": "timeout",
                    "message": "درخواست شما بیش از حد معمول طول کشید. لطفا چند لحظه دیگر تلاش کنید. ",
                },
                status=504,
            )

        except asyncio.CancelledError:
            return await async_json_response(
                {
                    "error": "cancelled",
                    "message": "Request was cancelled.",
                },
                status=499,
            )

        except Exception as e:
            await asyncio.to_thread(
                logger.error, "An error occurred in the agent view", exc_info=e
            )

            return await async_json_response(
                {
                    "error": "agent_failure",
                    "message": "در پردازش درخواست شما مشکلی پیش آمد. لطفا بعدا تلاش کنید",
                },
                status=500,
            )
