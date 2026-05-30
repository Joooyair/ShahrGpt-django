import json
from django.http import JsonResponse
from django.views import View

from agent.services import agent_service


class GetAgentResponseView(View):
    async def post(self, request, *args, **kwargs):
        try:
            body = json.loads(request.body)
        except json.JSONDecodeError:
            return JsonResponse({"detail": "Invalid JSON"}, status=400)

        user_input = body.get("user_input")

        if not user_input:
            return JsonResponse({"detail": "user_input is required"}, status=400)

        agent_response = await agent_service.get_agent_response(user_input)
        return JsonResponse(agent_response, safe=False, json_dumps_params={"ensure_ascii": False})
