from django.test import SimpleTestCase

from agent.services.history import MAX_HISTORY_TURNS, build_message_history, parse_history
from pydantic_ai.messages import ModelRequest, ModelResponse


class ParseHistoryTests(SimpleTestCase):
    def test_parse_history_none_returns_empty_list(self):
        self.assertEqual(parse_history(None), [])

    def test_parse_history_valid_turns(self):
        turns = parse_history(
            [
                {
                    "user_input": "  سلام  ",
                    "agent_response": "  درود  ",
                }
            ]
        )
        self.assertEqual(turns, [{"user_input": "سلام", "agent_response": "درود"}])

    def test_parse_history_limits_to_max_turns(self):
        raw = [
            {
                "user_input": f"user {index}",
                "agent_response": f"assistant {index}",
            }
            for index in range(MAX_HISTORY_TURNS + 3)
        ]
        turns = parse_history(raw)
        self.assertEqual(len(turns), MAX_HISTORY_TURNS)
        self.assertEqual(turns[0]["user_input"], "user 3")

    def test_parse_history_rejects_non_list(self):
        with self.assertRaisesMessage(ValueError, "history must be a list"):
            parse_history("bad")

    def test_parse_history_rejects_empty_user_input(self):
        with self.assertRaisesMessage(ValueError, "user_input and agent_response cannot be empty"):
            parse_history([{"user_input": "   ", "agent_response": "ok"}])


class BuildMessageHistoryTests(SimpleTestCase):
    def test_build_message_history_creates_alternating_messages(self):
        turns = [
            {"user_input": "سلام", "agent_response": "درود"},
            {"user_input": "ملک", "agent_response": "چه نوع؟"},
        ]
        messages = build_message_history(turns)
        self.assertEqual(len(messages), 4)
        self.assertIsInstance(messages[0], ModelRequest)
        self.assertIsInstance(messages[1], ModelResponse)
        self.assertIsInstance(messages[2], ModelRequest)
        self.assertIsInstance(messages[3], ModelResponse)
