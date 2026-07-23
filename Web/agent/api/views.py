import asyncio
import json
import logging
from django.http import HttpResponse, JsonResponse
from django.views import View
from django.utils.decorators import method_decorator
from django.views.decorators.csrf import csrf_exempt

from agent.constants import AGENT_TIMEOUT_SECONDS
from agent.services import agent_service
from agent.services.history import parse_history

logger = logging.getLogger(__name__)

async def async_json_response(data, status=200, json_dumps_params=None):
    if json_dumps_params is None:
        json_dumps_params = {"ensure_ascii": False}
        
    content = await asyncio.to_thread(json.dumps, data, **json_dumps_params)
    return HttpResponse(content, content_type="application/json", status=status)


@method_decorator(csrf_exempt, name='dispatch')
class GetAgentResponseView(View):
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
            agent_response = await asyncio.wait_for(
                agent_service.get_agent_response(user_input, history=history),
                timeout=AGENT_TIMEOUT_SECONDS
            )

            return await async_json_response(agent_response, status=200)

        except asyncio.TimeoutError:
            return await async_json_response({
                "error": "timeout",
                "message": "درخواست شما بیش از حد معمول طول کشید. لطفا چند لحظه دیگر تلاش کنید. "
            }, status=504)

        except asyncio.CancelledError:
            return await async_json_response({
                "error": "cancelled",
                "message": "Request was cancelled."
            }, status=499)

        except Exception as e:
            await asyncio.to_thread(logger.error, "An error occurred in the agent view", exc_info=e)
            

            return await async_json_response({
                "error": "agent_failure",
                "message": "در پردازش درخواست شما مشکلی پیش آمد. لطفا بعدا تلاش کنید"
            }, status=500)


@method_decorator(csrf_exempt, name='dispatch')
class GetAgentWidgetResponseView(View):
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
            agent_response = await asyncio.wait_for(
                agent_service.get_agent_response(user_input, history=history),
                timeout=AGENT_TIMEOUT_SECONDS
            )

            return await async_json_response(agent_response, status=200)

        except asyncio.TimeoutError:
            return await async_json_response({
                "error": "timeout",
                "message": "درخواست شما بیش از حد معمول طول کشید. لطفا چند لحظه دیگر تلاش کنید. "
            }, status=504)

        except asyncio.CancelledError:
            return await async_json_response({
                "error": "cancelled",
                "message": "Request was cancelled."
            }, status=499)

        except Exception as e:
            await asyncio.to_thread(logger.error, "An error occurred in the agent view", exc_info=e)
            

            return await async_json_response({
                "error": "agent_failure",
                "message": "در پردازش درخواست شما مشکلی پیش آمد. لطفا بعدا تلاش کنید"
            }, status=500)