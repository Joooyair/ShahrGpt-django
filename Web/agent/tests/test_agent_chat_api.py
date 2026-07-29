import asyncio
import json
import uuid
from unittest.mock import AsyncMock, patch

from django.test import AsyncClient, TransactionTestCase
from django.urls import reverse

from agent.models import Conversation, Message
from agent.tests.helpers import create_user, get_access_token, make_agent_run_result
from rest_framework.test import APIClient


class AgentChatApiTests(TransactionTestCase):
    def setUp(self):
        self.async_client = AsyncClient()
        self.api_client = APIClient()
        self.user = create_user(phonenumber="09122020201", password="testpass123")
        self.access = get_access_token(self.api_client, "09122020201", "testpass123")
        self.agent_url = reverse("Agent:get-agent-response")
        self.widget_url = reverse("Agent:get-agent-widget-response")

    @patch(
        "agent.api.views.agent_service.get_agent_response",
        new_callable=AsyncMock,
    )
    async def test_unauthenticated_first_message_allowed_without_persistence(
        self,
        mock_get_agent_response,
    ):
        mock_get_agent_response.return_value = make_agent_run_result(
            payload={"explanation": "پاسخ بدون ذخیره"},
        )

        response = await self.async_client.post(
            self.agent_url,
            data=json.dumps(
                {
                    "user_input": "سلام",
                    "history": [
                        {
                            "user_input": "قبلی",
                            "agent_response": "پاسخ قبلی",
                        }
                    ],
                }
            ),
            content_type="application/json",
        )

        self.assertEqual(response.status_code, 200)
        payload = json.loads(response.content)
        self.assertEqual(payload["explanation"], "پاسخ بدون ذخیره")
        self.assertNotIn("conversation_id", payload)
        mock_get_agent_response.assert_awaited_once()
        history_arg = mock_get_agent_response.await_args.kwargs["history"]
        self.assertEqual(history_arg, [])
        count = await asyncio.to_thread(Conversation.objects.count)
        self.assertEqual(count, 0)

    @patch(
        "agent.api.views.agent_service.get_agent_response",
        new_callable=AsyncMock,
    )
    async def test_unauthenticated_second_message_returns_401(
        self,
        mock_get_agent_response,
    ):
        mock_get_agent_response.return_value = make_agent_run_result(
            payload={"explanation": "پاسخ اول"},
        )

        first = await self.async_client.post(
            self.agent_url,
            data=json.dumps({"user_input": "پیام اول"}),
            content_type="application/json",
        )
        self.assertEqual(first.status_code, 200)

        second = await self.async_client.post(
            self.agent_url,
            data=json.dumps({"user_input": "پیام دوم"}),
            content_type="application/json",
        )
        self.assertEqual(second.status_code, 401)
        payload = json.loads(second.content)
        self.assertEqual(payload["code"], "anonymous_limit_exceeded")
        self.assertEqual(mock_get_agent_response.await_count, 1)

    async def test_conversation_id_without_auth_returns_401(self):
        response = await self.async_client.post(
            self.agent_url,
            data=json.dumps(
                {
                    "user_input": "سلام",
                    "conversation_id": str(uuid.uuid4()),
                }
            ),
            content_type="application/json",
        )
        self.assertEqual(response.status_code, 401)

    @patch(
        "agent.api.views.get_authenticated_user",
        new_callable=AsyncMock,
    )
    @patch(
        "agent.api.views.agent_service.get_agent_response",
        new_callable=AsyncMock,
    )
    async def test_authenticated_request_creates_conversation_and_persists_turn(
        self,
        mock_get_agent_response,
        mock_get_user,
    ):
        mock_get_user.return_value = self.user
        mock_get_agent_response.return_value = make_agent_run_result(
            payload={"explanation": "پاسخ ذخیره شده"},
            response_path="text",
        )

        response = await self.async_client.post(
            self.agent_url,
            data=json.dumps({"user_input": "اولین پیام"}),
            content_type="application/json",
            headers={"Authorization": f"Bearer {self.access}"},
        )

        self.assertEqual(response.status_code, 200)
        payload = json.loads(response.content)
        self.assertEqual(payload["explanation"], "پاسخ ذخیره شده")
        self.assertIn("conversation_id", payload)

        conversation = await asyncio.to_thread(
            Conversation.objects.get,
            public_id=uuid.UUID(payload["conversation_id"]),
        )
        self.assertEqual(conversation.user_id, self.user.pk)
        message_count = await asyncio.to_thread(conversation.messages.count)
        self.assertEqual(message_count, 2)
        user_message = await asyncio.to_thread(
            conversation.messages.filter(role=Message.Role.USER).first
        )
        self.assertEqual(user_message.content, "اولین پیام")

    @patch(
        "agent.api.views.get_authenticated_user",
        new_callable=AsyncMock,
    )
    @patch(
        "agent.api.views.agent_service.get_agent_response",
        new_callable=AsyncMock,
    )
    async def test_authenticated_continue_loads_history_from_database(
        self,
        mock_get_agent_response,
        mock_get_user,
    ):
        mock_get_user.return_value = self.user
        conversation = await asyncio.to_thread(
            Conversation.objects.create,
            user=self.user,
            title="چت قبلی",
        )
        await asyncio.to_thread(
            Message.objects.create,
            conversation=conversation,
            role=Message.Role.USER,
            content="ملک برای اجاره",
        )
        await asyncio.to_thread(
            Message.objects.create,
            conversation=conversation,
            role=Message.Role.ASSISTANT,
            content="چند ملک پیدا شد",
            display_payload={"explanation": "چند ملک پیدا شد"},
        )
        mock_get_agent_response.return_value = make_agent_run_result(
            payload={"explanation": "ادامه چت"},
        )

        response = await self.async_client.post(
            self.agent_url,
            data=json.dumps(
                {
                    "user_input": "با پارکینگ",
                    "conversation_id": str(conversation.public_id),
                }
            ),
            content_type="application/json",
            headers={"Authorization": f"Bearer {self.access}"},
        )

        self.assertEqual(response.status_code, 200)
        mock_get_agent_response.assert_awaited_once()
        history = mock_get_agent_response.await_args.kwargs["history"]
        self.assertEqual(len(history), 1)
        self.assertEqual(history[0]["user_input"], "ملک برای اجاره")
        self.assertEqual(history[0]["agent_response"], "چند ملک پیدا شد")
        message_count = await asyncio.to_thread(conversation.messages.count)
        self.assertEqual(message_count, 4)

    @patch(
        "agent.api.views.get_authenticated_user",
        new_callable=AsyncMock,
    )
    @patch(
        "agent.api.views.agent_service.get_agent_response",
        new_callable=AsyncMock,
    )
    async def test_invalid_conversation_id_returns_400(
        self,
        mock_get_agent_response,
        mock_get_user,
    ):
        mock_get_user.return_value = self.user
        response = await self.async_client.post(
            self.agent_url,
            data=json.dumps(
                {
                    "user_input": "سلام",
                    "conversation_id": str(uuid.uuid4()),
                }
            ),
            content_type="application/json",
            headers={"Authorization": f"Bearer {self.access}"},
        )
        self.assertEqual(response.status_code, 400)
        mock_get_agent_response.assert_not_awaited()

    @patch(
        "agent.api.views.agent_service.get_agent_response",
        new_callable=AsyncMock,
    )
    async def test_widget_allows_multiple_unauthenticated_messages(
        self,
        mock_get_agent_response,
    ):
        mock_get_agent_response.return_value = make_agent_run_result(
            payload={"explanation": "پاسخ ویجت"},
        )

        for _ in range(2):
            response = await self.async_client.post(
                self.widget_url,
                data=json.dumps({"user_input": "سلام"}),
                content_type="application/json",
            )
            self.assertEqual(response.status_code, 200)

        self.assertEqual(mock_get_agent_response.await_count, 2)

    @patch(
        "agent.api.views.agent_service.get_agent_response",
        new_callable=AsyncMock,
    )
    async def test_widget_endpoint_does_not_persist(
        self,
        mock_get_agent_response,
    ):
        mock_get_agent_response.return_value = make_agent_run_result(
            payload={"explanation": "پاسخ ویجت"},
        )

        response = await self.async_client.post(
            self.widget_url,
            data=json.dumps({"user_input": "سلام"}),
            content_type="application/json",
            headers={"Authorization": f"Bearer {self.access}"},
        )

        self.assertEqual(response.status_code, 200)
        count = await asyncio.to_thread(Conversation.objects.count)
        self.assertEqual(count, 0)

    async def test_missing_user_input_returns_400(self):
        response = await self.async_client.post(
            self.agent_url,
            data=json.dumps({}),
            content_type="application/json",
        )
        self.assertEqual(response.status_code, 400)
