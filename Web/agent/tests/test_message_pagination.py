"""Unit tests for cursor-based message pagination."""

from django.test import TestCase

from Accounts.models import User
from agent.models import Conversation, Message
from agent.services.message_pagination import paginate_conversation_messages


class MessagePaginationTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            phonenumber="09120000003",
            password="testpass123",
        )
        self.conversation = Conversation.objects.create(user=self.user)
        self.message_ids = []
        for index in range(5):
            user_msg = Message.objects.create(
                conversation=self.conversation,
                role=Message.Role.USER,
                content=f"user {index}",
            )
            assistant_msg = Message.objects.create(
                conversation=self.conversation,
                role=Message.Role.ASSISTANT,
                content=f"assistant {index}",
            )
            self.message_ids.extend([user_msg.pk, assistant_msg.pk])

    def test_first_page_returns_newest_messages_chronologically(self):
        messages, next_cursor, has_more = paginate_conversation_messages(
            self.conversation,
            limit=4,
        )
        self.assertEqual(len(messages), 4)
        self.assertEqual(messages[0].content, "user 3")
        self.assertEqual(messages[-1].content, "assistant 4")
        self.assertTrue(has_more)
        self.assertEqual(next_cursor, messages[0].pk)

    def test_before_cursor_returns_older_page(self):
        _, next_cursor, _ = paginate_conversation_messages(
            self.conversation,
            limit=4,
        )
        messages, older_cursor, has_more = paginate_conversation_messages(
            self.conversation,
            before_id=next_cursor,
            limit=4,
        )
        self.assertEqual(len(messages), 4)
        self.assertEqual(messages[0].content, "user 1")
        self.assertTrue(has_more)
        self.assertIsNotNone(older_cursor)

        final_messages, final_cursor, final_has_more = paginate_conversation_messages(
            self.conversation,
            before_id=older_cursor,
            limit=4,
        )
        self.assertEqual(len(final_messages), 2)
        self.assertEqual(final_messages[0].content, "user 0")
        self.assertEqual(final_messages[-1].content, "assistant 0")
        self.assertFalse(final_has_more)
        self.assertIsNone(final_cursor)

    def test_invalid_before_raises(self):
        with self.assertRaises(ValueError):
            paginate_conversation_messages(
                self.conversation,
                before_id=999999,
                limit=4,
            )
