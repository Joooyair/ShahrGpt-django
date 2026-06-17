import json
import asyncio
from django.http import JsonResponse
from django.views import View

from agent.services import agent_service


AGENT_TIMEOUT_SECONDS = 30

from django.utils.decorators import method_decorator
from django.views.decorators.csrf import csrf_exempt

@method_decorator(csrf_exempt, name='dispatch')
class GetAgentResponseView(View):
    async def post(self, request, *args, **kwargs):
        try:
            body = json.loads(request.body)
        except json.JSONDecodeError:
            return JsonResponse({"detail": "Invalid JSON"}, status=400)

        user_input = body.get("user_input")

        if not user_input:
            return JsonResponse({"detail": "user_input is required"}, status=400)

        try:
            agent_response = await asyncio.wait_for(
                agent_service.get_agent_response(user_input),
                timeout=AGENT_TIMEOUT_SECONDS
            )

            return JsonResponse(
                agent_response,
                safe=False,
                json_dumps_params={"ensure_ascii": False}
            )

        except asyncio.TimeoutError:
            # Agent took too long (LLM stall, tool loop, slow API)
            return JsonResponse(
                {
                    "error": "timeout",
                    "message": "درخواست شما بیش از حد معمول طول کشید. لطفا چند لحظه دیگر تلاش کنید. "
                },
                status=504
            )

        except asyncio.CancelledError:
            # Client disconnected mid-request
            return JsonResponse(
                {
                    "error": "cancelled",
                    "message": "Request was cancelled."
                },
                status=499
            )

        except Exception as e:
            print(e)
            import traceback
            traceback.print_exc()
            return JsonResponse(
                {
                    "error": "agent_failure",
                    "message": "در پردازش درخواست شما مشکلی پیش آمد. لطفا بعدا تلاش کنید"
                },
                status=500
            )
