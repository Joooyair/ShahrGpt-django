from django.test import TestCase

from Accounts.models import User
from agent.models import AgentRunMetrics, Conversation, Message
from agent.services.chat_persistence import (
    archive_conversation,
    create_conversation,
    get_conversation_for_user,
    load_history_turns,
    parse_conversation_public_id,
    persist_agent_turn,
)
from agent.services.history import MAX_HISTORY_TURNS
from agent.services.run_types import AgentRunResult
from agent.tests.helpers import make_agent_run_result
from ai.agent_factory.agent_logging import AgentRunTimer
from ai.agent_factory.deps import ToolRunRecord


class ChatPersistenceTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            phonenumber="09120000001",
            password="testpass123",
        )
        self.other_user = User.objects.create_user(
            phonenumber="09120000002",
            password="testpass123",
        )
        self.conversation = Conversation.objects.create(user=self.user)

    def test_create_conversation_with_title(self):
        conversation = create_conversation(self.user, title="  My chat  ")
        self.assertEqual(conversation.title, "My chat")
        self.assertEqual(conversation.user, self.user)

    def test_get_conversation_for_user_returns_none_for_wrong_user(self):
        other_conversation = Conversation.objects.create(user=self.other_user)
        found = get_conversation_for_user(self.user, other_conversation.public_id)
        self.assertIsNone(found)

    def test_get_conversation_for_user_ignores_archived(self):
        self.conversation.is_archived = True
        self.conversation.save(update_fields=["is_archived"])
        found = get_conversation_for_user(self.user, self.conversation.public_id)
        self.assertIsNone(found)

    def test_archive_conversation_soft_deletes_for_owner(self):
        archived = archive_conversation(self.user, self.conversation.public_id)
        self.assertTrue(archived)
        self.conversation.refresh_from_db()
        self.assertTrue(self.conversation.is_archived)

    def test_archive_conversation_returns_false_for_other_user(self):
        archived = archive_conversation(self.other_user, self.conversation.public_id)
        self.assertFalse(archived)

    def test_persist_agent_turn_stores_messages_tools_and_metrics(self):
        timer = AgentRunTimer()
        with timer.step("llm_model_request"):
            pass
        run = AgentRunResult(
            payload={
                "explanation": "سلام، چطور می‌تونم کمکتون کنم؟",
            },
            response_path="text",
            timer=timer,
            tool_runs=[
                ToolRunRecord(
                    tool_name="retrieve_context",
                    arguments={"userInput": "گویا چیه", "collection_name": "FAQ"},
                    result={"hit_count": 1, "contexts": ["Q: ...\nA: ..."]},
                    duration_seconds=0.42,
                )
            ],
            usage_record={
                "path": "text",
                "totals": {"input": 100, "output": 50, "cached": 0, "usd": 0.001},
            },
        )

        user_message, assistant_message = persist_agent_turn(
            conversation=self.conversation,
            user_input="گویا چیه",
            run=run,
        )

        self.assertEqual(self.conversation.messages.count(), 2)
        self.assertEqual(user_message.role, Message.Role.USER)
        self.assertEqual(assistant_message.role, Message.Role.ASSISTANT)
        self.assertEqual(assistant_message.content, "سلام، چطور می‌تونم کمکتون کنم؟")
        self.assertEqual(assistant_message.display_payload["explanation"], run.payload["explanation"])
        self.assertEqual(assistant_message.tool_calls.count(), 1)
        tool = assistant_message.tool_calls.get()
        self.assertEqual(tool.tool_name, "retrieve_context")
        self.assertEqual(tool.arguments["collection_name"], "FAQ")
        self.assertEqual(tool.order, 0)
        self.assertEqual(tool.duration_seconds, 0.42)

        metrics = assistant_message.run_metrics
        self.assertEqual(metrics.response_path, AgentRunMetrics.ResponsePath.TEXT)
        self.assertIsNotNone(metrics.token_usage)
        self.assertEqual(len(metrics.step_timings), 1)
        self.assertEqual(metrics.step_timings[0]["step"], "llm_model_request")

        self.conversation.refresh_from_db()
        self.assertEqual(self.conversation.title, "گویا چیه")

    def test_persist_property_search_payload_uses_fallback_content(self):
        run = make_agent_run_result(
            payload={
                "properties": [{"title": "آپارتمان ۸۵ متری"}],
                "explanation": "",
            },
            response_path="search",
            tool_runs=[
                ToolRunRecord(
                    tool_name="search_properties",
                    arguments={"transaction_type": "rent"},
                    result={"count": 1, "titles": ["آپارتمان ۸۵ متری"]},
                    duration_seconds=1.2,
                )
            ],
        )
        persist_agent_turn(
            conversation=self.conversation,
            user_input="ملک اجاره",
            run=run,
        )
        assistant = self.conversation.messages.get(role=Message.Role.ASSISTANT)
        self.assertEqual(assistant.content, "Property search results")
        self.assertEqual(assistant.run_metrics.response_path, AgentRunMetrics.ResponsePath.SEARCH)

    def test_persist_does_not_overwrite_existing_title(self):
        self.conversation.title = "Existing title"
        self.conversation.save(update_fields=["title"])
        persist_agent_turn(
            conversation=self.conversation,
            user_input="پیام جدید",
            run=make_agent_run_result(),
        )
        self.conversation.refresh_from_db()
        self.assertEqual(self.conversation.title, "Existing title")

    def test_persist_unknown_response_path_defaults_to_text(self):
        run = make_agent_run_result(response_path="unknown_path")
        persist_agent_turn(
            conversation=self.conversation,
            user_input="سلام",
            run=run,
        )
        assistant = self.conversation.messages.get(role=Message.Role.ASSISTANT)
        self.assertEqual(assistant.run_metrics.response_path, AgentRunMetrics.ResponsePath.TEXT)

    def test_persist_truncates_long_title(self):
        long_input = "ا" * 80
        persist_agent_turn(
            conversation=self.conversation,
            user_input=long_input,
            run=make_agent_run_result(),
        )
        self.conversation.refresh_from_db()
        self.assertTrue(self.conversation.title.endswith("…"))
        self.assertLessEqual(len(self.conversation.title), 60)

    def test_load_history_turns_pairs_user_and_assistant_messages(self):
        Message.objects.create(
            conversation=self.conversation,
            role=Message.Role.USER,
            content="ملک میخوام",
        )
        Message.objects.create(
            conversation=self.conversation,
            role=Message.Role.ASSISTANT,
            content="چه نوع ملکی؟",
            display_payload={"explanation": "چه نوع ملکی؟"},
        )

        turns = load_history_turns(self.conversation)
        self.assertEqual(len(turns), 1)
        self.assertEqual(turns[0]["user_input"], "ملک میخوام")
        self.assertEqual(turns[0]["agent_response"], "چه نوع ملکی؟")

    def test_load_history_turns_uses_display_payload_when_content_empty(self):
        Message.objects.create(
            conversation=self.conversation,
            role=Message.Role.USER,
            content="جستجو",
        )
        Message.objects.create(
            conversation=self.conversation,
            role=Message.Role.ASSISTANT,
            content="",
            display_payload={
                "properties": [{"title": "ملک ۱"}],
                "explanation": "",
            },
        )

        turns = load_history_turns(self.conversation)
        self.assertEqual(len(turns), 1)
        self.assertEqual(turns[0]["agent_response"], "Property search results")

    def test_parse_conversation_public_id_accepts_uuid_string(self):
        value = parse_conversation_public_id(str(self.conversation.public_id))
        self.assertEqual(value, self.conversation.public_id)

    def test_parse_conversation_public_id_rejects_invalid_value(self):
        with self.assertRaisesMessage(ValueError, "conversation_id must be a valid UUID"):
            parse_conversation_public_id("not-a-uuid")

    def test_load_history_turns_respects_max_limit(self):
        for index in range(MAX_HISTORY_TURNS + 2):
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

        turns = load_history_turns(self.conversation)
        self.assertEqual(len(turns), MAX_HISTORY_TURNS)
        self.assertEqual(turns[0]["user_input"], "user 2")
        self.assertEqual(turns[-1]["user_input"], f"user {MAX_HISTORY_TURNS + 1}")

    def test_load_history_turns_skips_unpaired_messages(self):
        Message.objects.create(
            conversation=self.conversation,
            role=Message.Role.ASSISTANT,
            content="orphan assistant",
        )
        Message.objects.create(
            conversation=self.conversation,
            role=Message.Role.USER,
            content="paired user",
        )
        Message.objects.create(
            conversation=self.conversation,
            role=Message.Role.ASSISTANT,
            content="paired assistant",
        )

        turns = load_history_turns(self.conversation)
        self.assertEqual(len(turns), 1)
        self.assertEqual(turns[0]["user_input"], "paired user")
