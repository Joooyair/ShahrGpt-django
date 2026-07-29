import uuid

from django.urls import reverse
from rest_framework import status
from rest_framework.test import APIClient, APITestCase

from agent.models import AgentRunMetrics, Conversation, Message, ToolCall
from agent.tests.helpers import create_user, get_access_token


class ConversationApiTests(APITestCase):
    def setUp(self):
        self.client = APIClient()
        self.user = create_user(phonenumber="09121010101", password="testpass123")
        self.other_user = create_user(phonenumber="09121010102", password="testpass123")
        self.access = get_access_token(self.client, "09121010101", "testpass123")
        self.list_url = reverse("Agent:conversation-list-create")
        self.conversation = Conversation.objects.create(
            user=self.user,
            title="اجاره در تهران",
        )
        Message.objects.create(
            conversation=self.conversation,
            role=Message.Role.USER,
            content="ملک برای اجاره",
        )
        assistant = Message.objects.create(
            conversation=self.conversation,
            role=Message.Role.ASSISTANT,
            content="چند ملک پیدا شد",
            display_payload={"explanation": "چند ملک پیدا شد"},
        )
        AgentRunMetrics.objects.create(
            message=assistant,
            response_path=AgentRunMetrics.ResponsePath.SEARCH,
            total_duration_seconds=1.5,
            step_timings=[{"step": "llm_model_request", "duration_seconds": 0.8}],
        )
        ToolCall.objects.create(
            message=assistant,
            tool_name="search_properties",
            arguments={"transaction_type": "rent"},
            result={"count": 2, "titles": ["ملک ۱", "ملک ۲"]},
            duration_seconds=0.9,
            order=0,
        )

    def test_list_conversations_requires_authentication(self):
        response = self.client.get(self.list_url)
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_list_conversations_returns_only_current_user_threads(self):
        Conversation.objects.create(user=self.other_user, title="Other chat")
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {self.access}")
        response = self.client.get(self.list_url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data), 1)
        self.assertEqual(response.data[0]["title"], "اجاره در تهران")
        self.assertEqual(response.data[0]["last_message_preview"], "چند ملک پیدا شد")

    def test_create_conversation(self):
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {self.access}")
        response = self.client.post(
            self.list_url,
            data={"title": "  New thread  "},
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data["title"], "New thread")
        self.assertFalse(response.data["is_archived"])

    def test_conversation_detail_returns_metadata_only(self):
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {self.access}")
        detail_url = reverse(
            "Agent:conversation-detail",
            kwargs={"pk": self.conversation.public_id},
        )
        response = self.client.get(detail_url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["title"], "اجاره در تهران")
        self.assertNotIn("messages", response.data)

    def test_conversation_detail_for_other_user_returns_404(self):
        other_access = get_access_token(self.client, "09121010102", "testpass123")
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {other_access}")
        detail_url = reverse(
            "Agent:conversation-detail",
            kwargs={"pk": self.conversation.public_id},
        )
        response = self.client.get(detail_url)
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    def test_delete_conversation_archives_thread(self):
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {self.access}")
        detail_url = reverse(
            "Agent:conversation-detail",
            kwargs={"pk": self.conversation.public_id},
        )
        response = self.client.delete(detail_url)
        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)
        self.conversation.refresh_from_db()
        self.assertTrue(self.conversation.is_archived)

        list_response = self.client.get(self.list_url)
        self.assertEqual(len(list_response.data), 0)

    def test_message_list_endpoint_returns_paginated_messages(self):
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {self.access}")
        messages_url = reverse(
            "Agent:conversation-messages",
            kwargs={"conversation_id": self.conversation.public_id},
        )
        response = self.client.get(messages_url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data["results"]), 2)
        self.assertFalse(response.data["has_more"])
        self.assertIsNone(response.data["next_cursor"])
        self.assertEqual(response.data["results"][0]["role"], "user")
        assistant = response.data["results"][1]
        self.assertEqual(assistant["role"], "assistant")
        self.assertEqual(len(assistant["tool_calls"]), 1)
        self.assertEqual(assistant["tool_calls"][0]["tool_name"], "search_properties")
        self.assertEqual(assistant["run_metrics"]["response_path"], "search")

    def test_message_list_cursor_loads_older_messages(self):
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {self.access}")
        messages_url = reverse(
            "Agent:conversation-messages",
            kwargs={"conversation_id": self.conversation.public_id},
        )

        for index in range(3, 8):
            Message.objects.create(
                conversation=self.conversation,
                role=Message.Role.USER,
                content=f"user {index}",
            )
            Message.objects.create(
                conversation=self.conversation,
                role=Message.Role.ASSISTANT,
                content=f"assistant {index}",
            )

        first_page = self.client.get(messages_url, {"limit": 6})
        self.assertEqual(first_page.status_code, status.HTTP_200_OK)
        self.assertTrue(first_page.data["has_more"])
        self.assertIsNotNone(first_page.data["next_cursor"])
        self.assertEqual(len(first_page.data["results"]), 6)

        second_page = self.client.get(
            messages_url,
            {"limit": 6, "before": first_page.data["next_cursor"]},
        )
        self.assertEqual(second_page.status_code, status.HTTP_200_OK)
        self.assertEqual(len(second_page.data["results"]), 6)
        self.assertFalse(second_page.data["has_more"])

        oldest_first_page_id = first_page.data["results"][0]["id"]
        newest_second_page_id = second_page.data["results"][-1]["id"]
        self.assertLess(newest_second_page_id, oldest_first_page_id)

    def test_message_list_invalid_before_returns_400(self):
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {self.access}")
        messages_url = reverse(
            "Agent:conversation-messages",
            kwargs={"conversation_id": self.conversation.public_id},
        )
        response = self.client.get(messages_url, {"before": "not-an-int"})
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_message_list_unknown_before_cursor_returns_400(self):
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {self.access}")
        messages_url = reverse(
            "Agent:conversation-messages",
            kwargs={"conversation_id": self.conversation.public_id},
        )
        response = self.client.get(messages_url, {"before": 999999})
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_message_list_for_unknown_conversation_returns_404(self):
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {self.access}")
        messages_url = reverse(
            "Agent:conversation-messages",
            kwargs={"conversation_id": uuid.uuid4()},
        )
        response = self.client.get(messages_url)
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)
